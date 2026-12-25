"""Gera game/data/mundo.bin a partir de dados reais.
Uso: python gerar_mundo.py PASTA_DADOS
Ruas, construcoes, agua e pedras: Overture Maps/OpenStreetMap. Relevo: SRTM 30 m (Skadi/AWS).
Coordenadas do jogo: x = leste (m), z = sul (m), origem no centro de Quixada, escala 1:1."""
import pickle,sys,os,math,json,zlib,struct,heapq,collections,time
import numpy as np, shapely, duckdb
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import casas, satelite, io
import cedro, catedral, cruzeiro
from PIL import Image
D=sys.argv[1]; SAT=satelite.Satelite(D); OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/data')
T0=time.time()
def log(*a): print(f'[{time.time()-T0:5.1f}s]',*a,flush=True)
rng=np.random.default_rng(116)
LON0,LAT0=-39.0150,-4.9700
KX=111320*math.cos(math.radians(4.35)); KY=110574.
CS=512.; N=32; STEP=CS/N
def lx(lon): return (np.asarray(lon)-LON0)*KX
def lz(lat): return -(np.asarray(lat)-LAT0)*KY
def proj(g): return shapely.transform(g,lambda a:np.column_stack([lx(a[:,0]),lz(a[:,1])]))
c=duckdb.connect()
def q(s):
    t=c.sql(s).to_arrow_table(); d={k:t[k].to_pylist() for k in t.column_names}
    d['g']=proj(shapely.from_wkb(d.pop('geometry'))); return d

# ---------------------------------------------------------------- ruas
R=q(f"select geometry,class cls,names.primary nm,road_surface sf,road_flags fl,access_restrictions ar,routes rt,speed_limits sl,level_rules lr from '{D}/seg2.parquet' where subtype='road' and class in ('motorway','trunk','primary','secondary','tertiary','residential','living_street','unclassified','service','track','unknown')")
nR=len(R['g']); log('ruas',nR)
pen={'motorway':.55,'trunk':.55,'primary':.8,'secondary':1.1}
oneway=[any(a['access_type']=='denied' and a['when'] and a['when']['heading']=='backward' and not a['when']['using'] and not a['when']['mode'] and not a['when']['vehicle'] for a in (x or [])) for x in R['ar']]
coords=[np.round(shapely.get_coordinates(g),1) for g in R['g']]
adj=collections.defaultdict(list); cnt=collections.Counter()
for i,P in enumerate(coords):
    P=[tuple(p) for p in P]
    for p in P: cnt[p]+=1
    for k in (0,-1): cnt[P[k]]+=1
    w=pen.get(R['cls'][i],2.2)
    for a,b in zip(P,P[1:]):
        d=math.dist(a,b); adj[a].append((b,d*w,i))
        adj[b].append((a,d*w*(6 if oneway[i] else 1),i))
nodes=np.array(list(adj)); nt=cKDTree(nodes)
def near(lon,lat): return tuple(nodes[nt.query([lx(lon),lz(lat)])[1]])
def dijk(s,t):
    dist={s:0};prev={};h=[(0,s)]
    while h:
        d,n=heapq.heappop(h)
        if n==t:break
        if d>dist[n]:continue
        for m,w,i in adj[n]:
            if d+w<dist.get(m,1e18): dist[m]=d+w;prev[m]=(n,i);heapq.heappush(h,(d+w,m))
    path=[t];ids=[]
    while path[-1]!=s: n,i=prev[path[-1]];path.append(n);ids.append(i)
    return path[::-1],ids[::-1]
route,rids=dijk(near(-38.5267,-3.7400),near(-39.0150,-4.9700))
ced,cids=dijk(near(-39.0150,-4.9700),near(-39.0612,-4.9766))
gal,gids=dijk(near(-39.0150,-4.9700),near(-39.0680,-4.9905))
isroute=set(rids)
rl=shapely.LineString(route); log('rota km',rl.length/1000)

# ---------------------------------------------------------------- quais chunks existem
def box(lon0,lat0,lon1,lat1): return shapely.box(float(lx(lon0)),float(lz(lat1)),float(lx(lon1)),float(lz(lat0)))
QX=box(-39.100,-5.008,-38.965,-4.922)
area=QX   # so a cidade de Quixada, com o Cedro e a Galinha Choca
x0,z0,x1,z1=area.bounds
chunks=[(i,j) for i in range(math.floor(x0/CS),math.ceil(x1/CS)) for j in range(math.floor(z0/CS),math.ceil(z1/CS))]
cb=shapely.box(*(np.array([[i*CS,j*CS,i*CS+CS,j*CS+CS] for i,j in chunks]).T)); shapely.prepare(area)
chunks=[k for k,m in zip(chunks,shapely.intersects(area,cb)) if m]; cset=set(chunks); log('chunks',len(chunks))
allbox=shapely.box(*(np.array([[i*CS,j*CS,i*CS+CS,j*CS+CS] for i,j in chunks]).T)); ct=shapely.STRtree(allbox)

# ---------------------------------------------------------------- relevo
dem=np.vstack([np.hstack([np.fromfile(f'{D}/S{a}W{b}.hgt','>i2').reshape(3601,3601)[:3600,:3600] for b in('040','039')]) for a in('04','05','06')]).astype('f4')
dem[dem<-50]=0   # S04 = lat -4..-3 ; S05 = lat -5..-4
extra=np.repeat(dem[-1:],60,0); dem=np.vstack([dem,extra])
gy,gx=np.gradient(ndi.gaussian_filter(dem,1.2),30.); slope=np.hypot(gx,gy)
soft=ndi.gaussian_filter(dem,3.2); wt=np.clip((slope-.13)/.2,0,1); wt=ndi.gaussian_filter(wt,1.5)
demS=soft*(1-wt)+ndi.gaussian_filter(dem,.6)*wt
def samp(A,x,z,o=1):
    lon=np.asarray(x)/KX+LON0; lat=-np.asarray(z)/KY+LAT0
    return ndi.map_coordinates(A,[(-3-lat)*3600,(lon+40)*3600],order=o,mode='nearest')

# ---------------------------------------------------------------- agua / pedras
W=q(f"select geometry,subtype st,class cls,names.primary nm from '{D}/water.parquet' where st_ok(subtype)" if 0 else f"select geometry,subtype st,class cls,names.primary nm from '{D}/water.parquet' where subtype in ('ocean','lake','pond','reservoir','river','water')")
wp=[(g,n,s) for g,n,s in zip(W['g'],W['nm'],W['st']) if g.geom_type in('Polygon','MultiPolygon')]
CEDRO=[g for g,n,s in wp if n=='Açude do Cedro'][0].buffer(0)
OCEAN=[]
water=[(g,s) for g,n,s in wp if n!='Açude do Cedro' and (g.area>2500) and s!='ocean']
L=q(f"select geometry,class cls,names.primary nm from '{D}/land.parquet' where class in ('bare_rock','beach','sand','cliff')")
rock=[g for g,k in zip(L['g'],L['cls']) if k=='bare_rock' and g.geom_type!='Point']; sand=[g for g,k in zip(L['g'],L['cls']) if k in('beach','sand') and g.geom_type!='Point']
log('agua',len(water),'mar',len(OCEAN),'pedra',len(rock))

# ---------------------------------------------------------------- recorte das ruas
keep=np.unique(shapely.STRtree(R['g']).query(shapely.union_all(allbox),predicate='intersects')); log('ruas na area',len(keep))
_cod=set(i*10000+j for i,j in chunks)
CZ=casas.carregar(D,LON0,LAT0,KX,KY,lambda c:np.isin(np.floor(c[:,0]/CS)*10000+np.floor(c[:,1]/CS),list(_cod)))
Bg=CZ['G']; Bc=shapely.get_coordinates(shapely.centroid(Bg)); bx,bz=Bc.T; log('construcoes reais',len(Bg),'retangulos',len(CZ['R']))
bt=cKDTree(np.column_stack([bx,bz]))
def density(x,z): return bt.query_ball_point(np.column_stack([x,z]),140,return_length=True,workers=-1)
# ruido espacial para bairros com calcamento
nz=ndi.gaussian_filter(rng.standard_normal((900,700)),2.2); nz/=nz.std()
def noise(x,z,s=260.): return ndi.map_coordinates(nz,[np.asarray(z)/s+560+0*np.asarray(z),np.asarray(x)/s+60],order=1,mode='wrap')
WID={'motorway':10.5,'trunk':10.5,'primary':10,'secondary':9.5,'tertiary':8.5,'residential':7.2,'living_street':6.5,'unclassified':6.5,'service':5,'track':4.2,'unknown':5.5}
CID={'motorway':0,'trunk':0,'primary':1,'secondary':2,'tertiary':3,'residential':4,'living_street':4,'unclassified':5,'service':6,'track':7,'unknown':5}
ASF,CAL,TER=0,1,2
mid=np.array([shapely.get_coordinates(R['g'][i].interpolate(.5,normalized=True))[0] for i in keep]); dens=density(mid[:,0],mid[:,1]); nn=noise(mid[:,0],mid[:,1])
isF=mid[:,1]<lz(-3.90)
refs={i:[x['ref'] or '' for x in (R['rt'][i] or [])] for i in keep}
par_=[i for i in keep if oneway[i] and R['cls'][i] in('trunk','motorway','primary','secondary')]; pg=np.array([R['g'][i] for i in par_]); ptp=shapely.STRtree(pg)
def sepw(i):   # espaco livre ate a pista paralela mais proxima
    g=R['g'][i]; b=99.
    for t in(.25,.5,.75):
        p=g.interpolate(t,normalized=True); a=np.array(g.interpolate(max(g.length*t-3,0)).coords[0]); e=np.array(g.interpolate(min(g.length*t+3,g.length)).coords[0]); d=(e-a)/max(np.linalg.norm(e-a),.01)
        for k in ptp.query(p.buffer(16)):
            if par_[k]==i or g.touches(pg[k]) or g.crosses(pg[k]): continue
            q=np.array(pg[k].interpolate(pg[k].project(p)).coords[0])-np.array(p.coords[0]); L=np.linalg.norm(q)
            if 4<L<16 and abs(q@d)<L*.35: b=min(b,L-.8)
    return b
# espaco livre real entre o eixo da rua e as fachadas (so a parte mais apertada de cada rua)
_kg=np.array([R['g'][i] for i in keep]); _a,_b=shapely.STRtree(Bg).query(_kg,predicate='dwithin',distance=13.); _d=shapely.distance(_kg[_a],Bg[_b]); vao=np.full(len(keep),np.nan)
_o=np.lexsort([_d,_a]); _a,_d=_a[_o],_d[_o]; _u,_i,_n=np.unique(_a,return_index=True,return_counts=True)
for u_,i__,n__ in zip(_u,_i,_n):
    x_=_d[i__:i__+n__]; x_=x_[x_>1.]
    if len(x_)>=3: vao[u_]=np.percentile(x_,12)
log('vao medido em',int((~np.isnan(vao)).sum()),'ruas, mediana',float(np.nanmedian(vao)))
# terra ou pavimento pela cor: vizinhos mais parecidos entre as ruas que o mapa informa
_f=np.linspace(.1,.9,13); _P=np.stack([shapely.get_coordinates(shapely.line_interpolate_point(_kg,f,normalized=True)) for f in _f],1); _c=SAT.cor(_P[...,0],_P[...,1]).reshape(len(_kg),13,5)
with np.errstate(all='ignore'):
    _m=np.nanmedian(_c,1); _s=np.nanstd(_c[:,:,4],1); _r=(_m[:,:3]-satelite.NEVOA).clip(5); X_=np.column_stack([np.log(_r[:,0]/_r[:,1]),np.log(_r[:,1]/_r[:,2]),satelite.ndvi(_m)*2,np.log(_m[:,4].clip(5)),_s/60]); ok_=np.isfinite(X_).all(1); X_=np.where(np.isfinite(X_),X_,0); X_=(X_-X_[ok_].mean(0))/X_[ok_].std(0)
_t=np.array([(R['sf'][i][0]['value'] if R['sf'][i] else '') or '' for i in keep]); _cl=np.array([R['cls'][i] for i in keep]); tr_=ok_&np.isin(_t,['paved','paving_stones','unpaved','gravel','dirt'])&~np.isin(_cl,['trunk','motorway','primary']); ehT=np.isin(_t,['unpaved','gravel','dirt'])
pterra=np.full(len(keep),np.nan)
for reg in(False,):
    q_=tr_&(isF==reg); _,v_=cKDTree(X_[q_]).query(X_[ok_&(isF==reg)],k=25); pterra[ok_&(isF==reg)]=ehT[q_][v_].mean(1)
log('piso pelo satelite: provavel terra',int((pterra>.55).sum()),'de',int(ok_.sum()))
rec={}
for k,i in enumerate(keep):
    s=R['sf'][i][0]['value'] if R['sf'][i] else None; cl=R['cls'][i]; dn=dens[k]
    big=cl in('motorway','trunk','primary','secondary')
    if i in isroute or cl in('motorway','trunk'): t=ASF
    elif s in('paving_stones',): t=CAL
    elif s in('unpaved','gravel','dirt'): t=TER
    elif s=='paved' or big: t=ASF
    elif cl=='track' : t=TER
    elif pterra[k]>.55+.3*min(dn/90,1): t=TER
    elif dn<14: t=ASF if pterra[k]<.3 and cl in('tertiary','secondary') else TER
    elif cl in('tertiary',): t=ASF if (isF[k] or dn>90) else CAL
    elif isF[k]: t=CAL if nn[k]>.15 else ASF
    else: t=CAL if dn>30 or nn[k]>0 else TER
    w=WID[cl]
    if t==TER: w=min(w,6.2)
    if oneway[i] and cl in('trunk','primary','motorway'): w=min(w,9.)
    urban=dn>=30
    if cl not in('motorway','trunk','track') and i not in isroute and vao[k]==vao[k]:   # calcada de ~1 m de cada lado
        lim=2*(vao[k]-(1.7 if big else 1.)); w=min(w,max(lim,6. if big else 3.6 if cl=='service' else 4.2)) if lim<w else (min(lim-2.5,w+3.5) if big and not oneway[i] and lim-2.5>w else w)
    lk=any('is_bridge' in f['values'] for f in (R['fl'][i] or [])); alca=any('is_link' in f['values'] for f in (R['fl'][i] or [])); pf=1 if oneway[i] else 0
    # secao transversal: BR-116 dupla (2x3,6 m + acostamento), BR-116 simples (2x3,6 + 2x2,4), BR-122 estreita sem acostamento
    if alca: w=5.6
    elif cl in('trunk','motorway'):
        br=refs[i]; km=rl.project(R['g'][i].interpolate(.5,normalized=True))/1000; perto=rl.distance(R['g'][i].interpolate(.5,normalized=True))<60
        if oneway[i]: pf,w=2,min(10.4,max(7.4,sepw(i)))
        elif 'BR-122' in br or (perto and km>73): pf,w=4,7.6
        elif 'BR-116' in br or perto: pf,w=3,12.
    elif oneway[i] and cl in('primary','secondary'): w=min(w,max(6.4,sepw(i)))
    vel=[x['max_speed']['value'] for x in (R['sl'][i] or []) if x['max_speed'] and not x['when']]; vel=int(vel[0]) if vel else 0
    rec[i]=(CID[cl],t,(1 if oneway[i] else 0)|(2 if i in isroute else 0)|(4 if urban else 0)|(8 if lk else 0)|(pf<<5),w,vel)
# ---------------------------------------------------------------- viadutos e pontes reais (trecho e nivel vindos do mapa)
from shapely.ops import substring
pont=[]   # (via, geometria do trecho, a, b, nivel)
for i in keep:
    for f in (R['fl'][i] or []):
        if 'is_bridge' in f['values']:
            a,b=f['between'] or (0.,1.); nv=1
            for l in (R['lr'][i] or []):
                la,lb=l['between'] or (0.,1.)
                if la<=(a+b)/2<=lb: nv=max(1,l['value'])
            g=R['g'][i]; pont.append((i,substring(g,a,b,normalized=True),a*g.length,b*g.length,nv))
kg=np.array([R['g'][i] for i in keep]); kt=shapely.STRtree(kg); rail=q(f"select geometry,class cls from '{D}/seg2.parquet' where subtype='rail'"); rt_=shapely.STRtree(rail['g'])
def nivel(i,p):
    for k,g,a,b,nv in pont_i.get(i,[]):
        s=R['g'][i].project(p)
        if a-1<=s<=b+1: return nv
    return 0
pont_i=collections.defaultdict(list)
for t in pont: pont_i[t[0]].append(t)
alvo=[];ancora=set();rio=[]
for i,g,a,b,nv in pont:
    mx=0
    for k in kt.query(g,predicate='intersects'):
        o=keep[k]
        if o==i: continue
        x=g.intersection(kg[k])
        for c_ in shapely.get_parts(x):
            c_=c_.centroid
            if min(math.dist(c_.coords[0],e) for e in (R['g'][i].coords[0],R['g'][i].coords[-1],kg[k].coords[0],kg[k].coords[-1]))<1.5: continue
            nb=nivel(o,c_)
            if nb<nv:
                mx=max(mx,nv)
                if nb==0: [ancora.add(tuple(v)) for v in coords[o] if math.dist(v,c_.coords[0])<80]
    if len(rt_.query(g,predicate='intersects')): mx=max(mx,nv)
    if mx: alvo.append((i,a,b,6.1*mx))
    elif g.length>14: rio.append((i,g))
log('viadutos',len(alvo),'pontes sobre rio',len(rio))
# rampas: a altura desce 6,5% ao longo da rede; vias que passam por baixo ficam no chao
zona=shapely.union_all([R['g'][i].buffer(260) for i,*_ in alvo]) ; shapely.prepare(zona); G_=collections.defaultdict(list); denso={}
for i in keep[shapely.intersects(kg,zona)]:
    g=R['g'][i]; L=[0.]
    for a_,b_ in zip(coords[i],coords[i][1:]): L.append(L[-1]+math.dist(a_,b_))
    s_=[];
    for u,v in zip(L,L[1:]): n_=max(1,math.ceil((v-u)/10)); s_+=[u+(v-u)*k/n_ for k in range(n_)]
    s_.append(L[-1]); P=np.column_stack([np.interp(s_,L,coords[i][:,0]),np.interp(s_,L,coords[i][:,1])]); ks=[]; Ls={round(l,6):tuple(coords[i][j]) for j,l in enumerate(L)}
    for s1,p_ in zip(s_,P): ks.append(Ls.get(round(s1,6),(round(p_[0],3),round(p_[1],3))))
    denso[i]=(np.array(s_),ks)
    for u,v,a_,b_ in zip(ks,ks[1:],s_,s_[1:]): G_[u].append((v,b_-a_));G_[v].append((u,b_-a_))
sobe={}; hp=[]
for i,a,b,t in alvo:
    e=R['g'][i].length/max(denso[i][0][-1],.01)
    for s1,k in zip(*denso[i]):
        if a-4<=s1*e<=b+4: hp.append((-t,k))
heapq.heapify(hp)
while hp:
    t,k=heapq.heappop(hp); t=-t
    if t<=sobe.get(k,0): continue
    sobe[k]=t
    for v,l in G_[k]:
        if t-.065*l>max(sobe.get(v,0),0): heapq.heappush(hp,(-(t-.065*l),v))
chao={k:0. for k in ancora if k in G_}; hp=[(0.,k) for k in chao]
while hp:
    d,k=heapq.heappop(hp)
    if d>chao[k] or d>90: continue
    for v,l in G_[k]:
        if d+l<chao.get(v,1e9): chao[v]=d+l; heapq.heappush(hp,(d+l,v))
sobe={k:min(t,.12*chao.get(k,1e9)) for k,t in sobe.items()}; sobe={k:t for k,t in sobe.items() if t>.02}
eleva={}   # via -> (s, altura extra, ponte?)
for i in keep:
    pi_=pont_i.get(i,[])
    if i in denso: s_,ks=denso[i]; l_=np.array([sobe.get(k,0.) for k in ks])
    elif pi_: s_=np.linspace(0,R['g'][i].length,max(2,int(R['g'][i].length/10)+1)); l_=np.zeros(len(s_))
    else: continue
    if l_.max()<=.02 and not pi_: continue
    m_=np.zeros(len(s_),bool)
    for _,_,a,b,_ in pi_: m_|=(s_>=a-3)&(s_<=b+3)
    eleva[i]=(s_,l_,m_)
log('vias elevadas',len(eleva),'altura max',max(sobe.values(),default=0))
# desenha tudo em pedacos entre cruzamentos
pieces=[];pr=[];orig=[]
for i in keep:
    P=coords[i]; s=0
    for k in range(1,len(P)):
        if k==len(P)-1 or cnt[tuple(P[k])]>1:
            seg=P[s:k+1]; s=k
            if len(seg)>1 and np.abs(seg[0]-seg[-1]).sum()+len(seg)>2.2: pieces.append(shapely.LineString(seg)); pr.append(rec[i]); orig.append(i)
# caminho real da portaria ate a barragem, contornando a Pedra Faladeira
_a=np.array(cedro.CAMINHO.coords); _p,_e=min(((k,e) for k,g in enumerate(pieces) for e in(0,-1)),key=lambda v:math.dist(pieces[v[0]].coords[v[1]],_a[0])); _a[0]=pieces[_p].coords[_e]; log('caminho do Cedro ligado na rua a',math.dist(_a[0],cedro.CAMINHO.coords[0])); _g=shapely.segmentize(shapely.LineString(_a),8); pieces.append(_g); pr.append(type(pr[_p])([6,ASF,7<<5,4.8,*pr[_p][4:]])); orig.append(orig[_p])
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fotos_rua.py')).read()); pieces,pr,orig=pavimento()
pieces=np.array(pieces); log('pedacos',len(pieces)); pt=shapely.STRtree(pieces); phw=np.array([p[3]/2 for p in pr])
surfm=collections.Counter()
for g,p in zip(pieces,pr): surfm[p[1]]+=g.length/1000
log('km asfalto/calcamento/terra',{k:round(v) for k,v in surfm.items()})

# ---------------------------------------------------------------- alturas
H={}
carve=[];
for g,p in zip(pieces,pr):
    if p[0]<=3 or p[2]&2: carve.append(shapely.get_coordinates(shapely.segmentize(g,12)))
log('perfil'); carve=np.unique(np.vstack(carve),axis=0)
prof=ndi.gaussian_filter(dem,3.6); cz=samp(prof,carve[:,0],carve[:,1]); ck=cKDTree(carve)
# suaviza ao longo das vias
dd,ii=ck.query(carve,k=24,distance_upper_bound=110); vv=np.append(cz,0)[ii]; ww=np.where(np.isfinite(dd),np.exp(-(np.minimum(dd,999)/60)**2),0); cz=(vv*ww).sum(1)/ww.sum(1)
log('grade'); CH=np.array(chunks); ax=np.arange(N+1)*STEP
gxv=(CH[:,0,None,None]*CS+ax[None,None,:]).repeat(N+1,1); gzv=(CH[:,1,None,None]*CS+ax[None,:,None]).repeat(N+1,2)
fx,fz=gxv.ravel(),gzv.ravel()
h=samp(demS,fx,fz,1)
d,i_=ck.query(np.column_stack([fx,fz]),distance_upper_bound=70); f=np.isfinite(d); w=np.zeros_like(h); w[f]=1-np.clip((d[f]-24)/46,0,1); w=w*w*(3-2*w)
h[f]=h[f]*(1-w[f])+cz[i_[f]]*w[f]
pts=shapely.points(fx,fz); ptree=shapely.STRtree(pts)
wat=np.zeros(len(h),bool);mud=np.zeros(len(h));rk=np.zeros(len(h));sd=np.zeros(len(h))
for g,s in water:
    k=ptree.query(g,predicate='contains')
    if len(k) and np.ptp(h[k])<9: lv=np.percentile(h[k],30)-.4; ok=d[k]>20; wat[k[ok]]=1; h[k[ok]]=lv
for g in OCEAN:
    k=ptree.query(g,predicate='contains'); wat[k]=1; h[k]=-1.
# Fortaleza: faixa de praia
if OCEAN:
    o=shapely.union_all(OCEAN); k=ptree.query(o.buffer(400),predicate='contains'); k=k[~wat[k]]; do=shapely.distance(pts[k],o); sd[k[do<75]]=1; h[k]=np.maximum(h[k],np.minimum(do*.03,1.6)); 
# ---- Acude do Cedro seco: fundo escavado a partir da margem
k=ptree.query(CEDRO.buffer(60),predicate='contains'); de=shapely.distance(pts[k],CEDRO.exterior); ins=shapely.contains(CEDRO,pts[k])
inner=k[ins&(de>120)]; lvl=float(np.median(samp(dem,fx[inner],fz[inner]))) ; log('nivel do espelho Cedro (m)',lvl)
dp=np.minimum(15.,14*(1-np.exp(-de/170)))
h[k]=np.where(ins,lvl-dp+.5*np.sin(fx[k]/47)*np.cos(fz[k]/39),np.maximum(h[k],lvl+np.minimum(de*.03,1.5)))
mud[k]=np.where(ins,np.clip(de/25,0.25,1),np.clip(1-de/40,0,1)*.6)
for g in rock:
    k=ptree.query(g.buffer(6),predicate='contains'); rk[k]=1
sl=samp(slope,fx,fz); rk=np.maximum(rk,np.clip((sl-.32)/.2,0,1)); rk[fz<lz(-4.05)]*=.6
for g in sand: sd[ptree.query(g,predicate='contains')]=1
urb=np.clip((bt.query_ball_point(np.column_stack([fx,fz]),70,return_length=True,workers=-1)-3)/16,0,1)
urb=np.where(mud>0,0,urb); log('relevo ok')
# ---- barragem, pedroes, casaroes e caminho do Cedro (tools/cedro.py)
log('Cedro: crista - espelho',cedro.CRISTA-lvl); h=cedro.relevo(fx,fz,h,lvl); rk=np.where(cedro.verde(fx,fz)>0,cedro.encosta(fx,fz,rk,sl,noise(fx,fz,75.)),rk); dl_=cedro.LINHA; h=cruzeiro.relevo(fx,fz,h); PEG=shapely.union_all([cedro.pegadas(),cruzeiro.PG.buffer(-6)])   # nada construido nem plantado em cima da Pedra do Cruzeiro
# ---- Galinha Choca: tira o topo do relevo, a escultura em tamanho real entra por cima
gp=np.array([float(lx(-39.0712387)),float(lz(-4.9862735))]); gd=np.hypot(fx-gp[0],fz-gp[1]); gbase=300.
top=float(h[gd<60].max()); h=np.where(gd<190,np.minimum(h,gbase+ (h-gbase)*np.clip((gd-120)/70,0,1)),h); log('topo SRTM Galinha',top)
# altura das pistas elevadas usa o terreno antes de abrir o leito dos rios
h0=h.reshape(-1,N+1,N+1).copy(); ch0=dict(zip(chunks,h0))
def terra(x,z):   # mesma interpolacao triangular do jogo
    i=math.floor(x/CS);j=math.floor(z/CS); a=ch0.get((i,j))
    if a is None:   # ponto na borda: usa o bloco vizinho que existe
        for u,v in((-1e-3,0),(0,-1e-3),(-1e-3,-1e-3),(1e-3,0),(0,1e-3)):
            i=math.floor((x+u)/CS);j=math.floor((z+v)/CS); a=ch0.get((i,j))
            if a is not None: break
        else: return float(samp(demS,[x],[z])[0])
    fx_=min(max((x-i*CS)/STEP,0),N-1e-4);fz_=min(max((z-j*CS)/STEP,0),N-1e-4); q=int(fx_);w=int(fz_);u=fx_-q;v=fz_-w; A_,B_,C_,D_=a[w,q],a[w,q+1],a[w+1,q],a[w+1,q+1]
    return float(A_+(B_-A_)*u+(C_-A_)*v if u+v<=1 else D_+(C_-D_)*(1-u)+(B_-D_)*(1-v))
livre=np.array([k for k,i in enumerate(orig) if i not in eleva]); lt_=shapely.STRtree(pieces[livre])
for i,g in rio:
    c_=substring(g,5,max(g.length-5,6)) ; k=ptree.query(c_.buffer(26),predicate='contains'); 
    if not len(k): continue
    a_,b_=lt_.query(pts[k],predicate='dwithin',distance=24); ruim=np.zeros(len(k),bool); ruim[a_]=1; k=k[~ruim]; d_=shapely.distance(pts[k],c_); alv=h0.reshape(-1)[k]-4.2*np.clip(1.25-d_/24,0,1); h[k]=np.minimum(h[k],alv)
H=h.reshape(-1,N+1,N+1)

# ---------------------------------------------------------------- construcoes
FT=casas.faltantes(D,Bg,pieces,phw,chunks); nG=len(Bg)   # completa o cadastro com o que o satelite confirma
_h=np.interp(np.nan_to_num(SAT.altura(FT[:,0],FT[:,1])[0],nan=4.),[2,4,5.5,6.6,8,12.5,24,52],[2.8,3.,3.4,4.6,6.6,12.5,24,52]); _c,_s=np.cos(FT[:,2]),np.sin(FT[:,2]); _x=FT[:,0]*_c+FT[:,1]*_s; _z=-FT[:,0]*_s+FT[:,1]*_c
CZ['R']=np.vstack([CZ['R'],np.column_stack([_x-FT[:,3]/2,_z-FT[:,4]/2,_x+FT[:,3]/2,_z+FT[:,4]/2,FT[:,3]*FT[:,4]])]); CZ['dono']=np.concatenate([CZ['dono'],nG+np.arange(len(FT))]); CZ['ang']=np.concatenate([CZ['ang'],FT[:,2]]); CZ['h']=np.concatenate([CZ['h'],_h]); Bc=np.vstack([Bc,FT[:,:2]]); Bg=np.concatenate([Bg,shapely.buffer(shapely.points(FT[:,:2]),FT[:,3]/2,quad_segs=2)])
dn=CZ['dono']; RT=CZ['R']; an=CZ['ang'][dn]; ca,sa_=np.cos(an),np.sin(an); lx_=(RT[:,0]+RT[:,2])/2; lz_=(RT[:,1]+RT[:,3])/2; l1=RT[:,2]-RT[:,0]; l2=RT[:,3]-RT[:,1]; cx=np.column_stack([lx_*ca-lz_*sa_,lx_*sa_+lz_*ca])
u1=np.column_stack([ca,sa_]);u2=np.column_stack([-sa_,ca]); ntr=np.array([p[0]!=7 for p in pr]); pv=np.flatnonzero(ntr)
gc=shapely.points(Bc); bi,ri=shapely.STRtree(pieces[pv]).query_nearest(gc,all_matches=False); nb_=np.zeros(len(Bg),int); nb_[bi]=pv[ri]; near_=nb_[dn]
v=shapely.get_coordinates(shapely.line_interpolate_point(pieces[nb_],shapely.line_locate_point(pieces[nb_],gc)))-Bc; v=v[dn]   # a casa inteira olha para a mesma rua
sc=np.stack([(v*u1).sum(1),(v*u2).sum(1)],1); area_=shapely.area(Bg); useu1=np.abs(sc[:,0])>np.abs(sc[:,1])
front=np.where(useu1[:,None],u1*np.sign(sc[:,:1]+1e-9),u2*np.sign(sc[:,1:]+1e-9)); dep=np.where(useu1,l1,l2).copy(); wid=np.where(useu1,l2,l1).copy()
def ret(q):
    a=front[q]*dep[q][:,None]/2; n_=np.column_stack([-front[q][:,1],front[q][:,0]]); b=n_*wid[q][:,None]/2; c=cx[q]; return shapely.polygons(np.stack([c-a-b,c+a-b,c+a+b,c-a+b],1))
# quem encosta na pista perde so a faixa que encosta (posicao e fundos continuam exatos)
q0=ret(np.arange(len(cx))); dono_=dn; sel=np.arange(len(cx)); fora=np.zeros(len(cx),bool); ini=dep*wid
for it in range(7):
    r_=ret(sel); a_,b_=pt.query(r_,predicate='dwithin',distance=9.); m_=shapely.distance(r_[a_],pieces[b_])<phw[b_]+.3; a_,b_=a_[m_],b_[m_]; q_=sel[a_]; ses=np.unique(q_)
    if it==0: log('blocos encostando na pista',len(ses))
    if not len(ses): break
    if it==6: fora[ses]=1; break
    w_=shapely.get_coordinates(shapely.line_interpolate_point(pieces[b_],shapely.line_locate_point(pieces[b_],shapely.points(cx[q_]))))-cx[q_]; fa=(w_*front[q_]).sum(1); la=(w_*np.column_stack([-front[q_][:,1],front[q_][:,0]])).sum(1); u,k_=np.unique(q_,return_index=True); fa,la=fa[k_],la[k_]
    pf_=np.abs(fa)/dep[u]>np.abs(la)/wid[u]; c1=np.where(pf_,.16*dep[u],0);c2=np.where(pf_,0,.16*wid[u]); dep[u]-=c1;wid[u]-=c2; cx[u]-=front[u]*(np.sign(fa)*c1/2)[:,None]+np.column_stack([-front[u][:,1],front[u][:,0]])*(np.sign(la)*c2/2)[:,None]; sel=ses
log('blocos sobre o eixo da rua, retirados',int(fora.sum()))
ok=~fora&(dep>1.6)&(wid>1.6)&(dep*wid>5.)&~shapely.dwithin(q0,dl_,6)&~shapely.dwithin(shapely.points(cx),CEDRO,4)&~shapely.intersects(q0,PEG)
# parte da frente: a que tem a fachada mais perto da rua; o resto e fundos (sem porta nem letreiro)
df=shapely.distance(shapely.points(cx+front*(dep/2)[:,None]),pieces[near_])-phw[near_]; mn=np.full(len(Bg),1e9); np.minimum.at(mn,dn[ok],df[ok]); bd=density(cx[:,0],cx[:,1]); frente=(df<mn[dn]+1.2)&((df<13)|(bd<30))&(wid>2.6)
hh=np.clip(CZ['h'][dn],2.6,95); hh=np.where(frente|(hh<5.5),hh,hh); ar=area_[dn]
# telhado: cor media do satelite dentro do bloco
am=np.stack([SAT.cor(*(cx+front*(dep*a)[:,None]+np.column_stack([-front[:,1],front[:,0]])*(wid*b)[:,None]).T) for a,b in((0,0),(.28,.28),(-.28,.28),(.28,-.28),(-.28,-.28))],1); am=np.where((dep*wid<30)[:,None,None],am[:,:1],am); am=np.nan_to_num(np.nanmedian(am,1),nan=200.); rf=satelite.refletancia(am); nd=satelite.ndvi(am)
_l=rf.mean(1,keepdims=True); rf=np.clip(_l+(rf-_l)*1.9,.01,1.)*np.array([1.06,.98,.92])   # a cor vem de pontos de 8 m: recupera a saturacao diluida
lum=rf@[.3,.5,.2]; verm=rf[:,0]/rf[:,1]; ruim=((nd>.33)&(lum<.12))|(lum<.05)   # copa de arvore ou sombra em cima: usa a cor tipica dos vizinhos
bons=np.flatnonzero(~ruim&ok); _,vz=cKDTree(cx[bons]).query(cx[ruim],k=5); rf[ruim]=np.median(rf[bons[vz]],1); lum=rf@[.3,.5,.2]; verm=rf[:,0]/rf[:,1]
barro=(verm>1.42)&(lum<.42); log('telhado de barro',float(barro[ok].mean()),'claro/metal',float((lum[ok]>.4).mean()),'sob copa/sombra',float(ruim[ok].mean()))
rcls=np.array([pr[i][0] for i in near_]); rs=np.array([pr[i][1] for i in near_]); rr=rng.random(len(Bg))[dn]; bar_=np.zeros(len(Bg)); np.maximum.at(bar_,dn,barro*1.)
ty=np.zeros(len(cx),int)                                          # 0 platibanda / laje
ty[barro&(hh<7.5)&((dep<13)&(rr<.55)|~frente|(bd<30))]=1          # 1 telhado de barro aparente
ty[(rs==TER)&(bd<30)&(ar<260)&(hh<5)&barro&frente]=2              # 2 casa rural com alpendre
ty[(rs==ASF)&(rcls<=3)&(bd>=30)&(rr>.45)&(hh<13)&frente]=3        # 3 comercio
ty[(ar>520)&(dep*wid>250)&(hh<13)]=4                              # 4 galpao
ty[hh>=13]=5                                                      # 5 predio
rgb=np.round(satelite.srgb(rf)*[31,63,31]).astype(int); c565=rgb[:,0]*2048+rgb[:,1]*32+rgb[:,2]
seed=rng.integers(0,256,len(Bg))[dn]; bl=np.column_stack([cx,np.arctan2(front[:,0],front[:,1]),wid,dep,hh,ty+8*~frente,seed,c565])[ok]; log('blocos finais',len(bl),'casas',len(np.unique(dn[ok])),np.bincount(ty[ok]),'fachadas',int(frente[ok].sum()),'area mantida',float((dep*wid)[ok].sum()/ini.sum()))

# ---------------------------------------------------------------- postos reais e posto da PRF
KM0=1.42   # marco zero oficial e marcos quilometricos do mapa: km real = km do jogo - 1,42
PL=q(f"select geometry,names.primary nm,basic_category bc,confidence cf from '{D}/places.parquet' where basic_category in ('gas_station','fueling_station') and confidence>.55")
postos=[]
def abre(p,tipo,nome,W_,D_,rl=rl):   # o lugar livre mais perto do ponto real
    global bl
    s0=rl.project(p); a=np.array(rl.interpolate(s0).coords[0]); b=np.array(rl.interpolate(s0+4).coords[0]); t_=(b-a)/max(np.linalg.norm(b-a),.01); n_=np.array([-t_[1],t_[0]]); v=np.array(p.coords[0])-a; n_=n_*(1 if v@n_>=0 else -1)
    for rec_,ds in sorted([(r__,d__) for r__ in range(14,60,3) for d__ in range(-36,37,6)],key=lambda v:np.hypot(*(a+t_*v[1]+n_*v[0]-np.array(p.coords[0])))):
        if 1:
            c_=a+t_*ds+n_*rec_; cs_=[c_+t_*W_/2*u+n_*D_/2*w_ for u,w_ in((-1,-1),(1,-1),(1,1),(-1,1))]; pol=shapely.Polygon(cs_)
            if len(pt.query(pol.buffer(4),predicate='intersects')) or (math.floor(c_[0]/CS),math.floor(c_[1]/CS)) not in cset or any(math.hypot(c_[0]-x['x'],c_[1]-x['z'])<60 for x in postos): continue
            alt=[terra(*x) for x in cs_]
            if max(alt)-min(alt)>2.5: continue
            f_=shapely.dwithin(shapely.points(bl[:,:2]),pol,1.) | (shapely.distance(shapely.points(bl[:,:2]),pol)<np.minimum(bl[:,3],bl[:,4])/2+1); bl=bl[~f_]
            postos.append(dict(t=tipo,x=round(c_[0],1),z=round(c_[1],1),a=round(math.atan2(-n_[0],-n_[1]),3),n=nome,y=round(max(alt),2))); return
casas_foto()
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'quixada.py')).read())
# ---------------------------------------------------------------- cercados e animais (interior)
hts=dict(zip(chunks,H))
def hgt(x,z):
    i=math.floor(x/CS);j=math.floor(z/CS); a=hts.get((i,j))
    return a[int((z-j*CS)/STEP),int((x-i*CS)/STEP)] if a is not None else None
btr=cKDTree(bl[:,:2]); pads=[];ptz=set();fences=[];animals=[];newb=[]
grid=collections.defaultdict(list)
order=rng.permutation(len(pieces))
def clash(pol):
    a,b_,c_,d_=pol.bounds
    for i in range(int(a//250),int(c_//250)+1):
        for j in range(int(b_//250),int(d_//250)+1):
            for o in grid[(i,j)]:
                if o.intersects(pol): return True
    return False
for pi in order:
    g=pieces[pi];cl,sf,fl,wd_,_=pr[pi]
    if g.length<70 or (sf!=TER and not (cl<=3 and not fl&4)): continue
    s=rng.random()*60+10
    while s<g.length-20:
        a=np.array(g.interpolate(s).coords[0]);b=np.array(g.interpolate(s+4).coords[0]);t_=(b-a)/max(np.linalg.norm(b-a),.01); side=1 if rng.random()<.5 else -1; n_=np.array([-t_[1],t_[0]])*side
        s+=rng.uniform(110,260)
        if (math.floor(a[0]/CS),math.floor(a[1]/CS)) not in cset: continue
        Lp,Dp=rng.uniform(32,60)*2//4*4,rng.uniform(36,68)//4*4; o=a+n_*(wd_/2+(9 if cl<=3 else 3.5))
        p=[o-t_*Lp/2,o+t_*Lp/2,o+t_*Lp/2+n_*Dp,o-t_*Lp/2+n_*Dp]; pol=shapely.Polygon(p)
        cc=np.mean(p,0)
        if len(btr.query_ball_point(cc,math.hypot(Lp,Dp)/2+4)) or len(pt.query(pol.buffer(1),predicate='intersects')) or clash(pol) or CEDRO.buffer(30).intersects(pol) or PEG.buffer(20).intersects(pol) or QX.distance(shapely.Point(cc))<0 and 0: continue
        hs=[hgt(*v_) for v_ in p]
        if None in hs or max(hs)-min(hs)>5: continue
        for i in range(int(pol.bounds[0]//250),int(pol.bounds[2]//250)+1):
            for j in range(int(pol.bounds[1]//250),int(pol.bounds[3]//250)+1): grid[(i,j)].append(pol)
        pads.append(pol)
        for u,v_ in zip(p,p[1:]+p[:1]):
            LL=np.linalg.norm(v_-u);k_=max(1,round(LL/4)); e=(v_-u)/k_
            for z in range(k_): fences.append([*(u+e*(z+.5)),math.atan2(e[0],e[1]),LL/k_])
        kind=rng.choice([0,0,0,1,1,2]); 
        for _ in range(rng.integers(3,9)):
            r1,r2=rng.uniform(-.42,.42),rng.uniform(.1,.9); animals.append([*(o+t_*Lp*r1+n_*Dp*r2),rng.uniform(0,6.28),kind,rng.integers(0,256)])
log('cercados',len(pads),'animais',len(animals))

# ---------------------------------------------------------------- vegetacao e postes
tr=[]
def scatter(n,fn=None):
    c_=CH[rng.integers(0,len(CH),n)]; return c_*CS+rng.random((n,2))*CS
P=scatter(900000); 
# mais mato perto da pista
sel=pieces[rng.choice(len(pieces),430000,p=np.array([g.length if p[1]==TER or not p[2]&4 else 0 for g,p in zip(pieces,pr)])/sum(g.length for g,p in zip(pieces,pr) if p[1]==TER or not p[2]&4))]
Q=shapely.get_coordinates(shapely.line_interpolate_point(sel,rng.random(len(sel)),normalized=True)); Q=Q+rng.normal(0,1,(len(Q),2))*rng.choice([14,34],(len(Q),1)); P=np.vstack([P,Q])
fi=np.full((CH[:,0].max()-CH[:,0].min()+1,CH[:,1].max()-CH[:,1].min()+1),-1); fi[CH[:,0]-CH[:,0].min(),CH[:,1]-CH[:,1].min()]=np.arange(len(CH))
def cid(P):
    a=np.floor(P/CS).astype(int)-CH.min(0); ok=(a>=0).all(1)&(a[:,0]<fi.shape[0])&(a[:,1]<fi.shape[1]); r=np.full(len(P),-1); r[ok]=fi[a[ok,0],a[ok,1]]; return r
def at(A,P,k):
    l=P-CH[k]*CS; return A.reshape(-1,N+1,N+1)[k,np.clip(np.round(l[:,1]/STEP),0,N).astype(int),np.clip(np.round(l[:,0]/STEP),0,N).astype(int)]
k=cid(P);P=P[k>=0];k=k[k>=0]
u_,r_k,w_,m_,s_k=at(urb,P,k),at(rk,P,k),at(wat*1.,P,k),at(mud,P,k),at(sd,P,k)
pr_=np.where(u_>.3,.13,1.)*(r_k<.35)*(w_==0)*(m_<.3)*np.where(s_k>0,.25,1)
_q=np.nan_to_num(SAT.cor(P[:,0],P[:,1]),nan=250.); nv_=satelite.ndvi(_q); _pn=[np.percentile(_q[u_<=.3,4],p__) for p__ in(8,62)]; esc_=np.clip((_pn[1]-_q[:,4])/(_pn[1]-_pn[0]),0,1); vz_=u_>.3; md_=[np.percentile(nv_[vz_==c_],[45,92]) for c_ in(False,True)]; lo_=np.where(vz_,md_[1][0],md_[0][0]*.7); hi_=np.where(vz_,md_[1][1],md_[0][1]); pr_=pr_*np.where(vz_,3.4,2.3)*np.maximum(np.clip((nv_-lo_)/(hi_-lo_),.04,1),np.where(vz_,0,esc_*.85))
gok=rng.random(len(P))<pr_; P=P[gok];k=k[gok];u_=u_[gok];s_k=s_k[gok]
bad=np.zeros(len(P),bool); pp=shapely.points(P); a_,b_=pt.query(pp,predicate='dwithin',distance=7.5); bb=shapely.distance(pp[a_],pieces[b_])<phw[b_]+1.7; bad[a_[bb]]=1
rad=np.hypot(bl[:,3],bl[:,4])/2; dd,ib=cKDTree(bl[:,:2]).query(P,k=4); bad|=(dd<rad[ib]*.85+1).any(1)
if pads: a_,_=shapely.STRtree(pads).query(pp,predicate='intersects') ; bad[a_]|=rng.random(len(a_))<.85
bad|=shapely.dwithin(pp,dl_,14)
P=P[~bad];u_=u_[~bad];s_k=s_k[~bad]; n2=noise(P[:,0],P[:,1],420.); r=rng.random(len(P)); coast=P[:,1]<lz(-3.95)
# 0 carnauba 1 catingueira 2 mandacaru 3 juazeiro 4 coqueiro 5 arbusto seco
t=np.where(r<.30,1,np.where(r<.74,5,np.where(r<.80,2,3))); t=np.where((n2>.55)&(r>.35),0,t); t=np.where(coast&(r<.45),4,t); t=np.where(s_k>0,4,t); t=np.where((u_>.3)&~coast,3,t); t=np.where((u_>.3)&coast&(r>=.45),3,t)
tr=np.column_stack([P,t,rng.integers(0,256,len(P))]); tr=tr[~shapely.intersects(shapely.points(tr[:,:2]),PEG)]
# mata fechada do Cedro (areas de mata do mapa)
_F=q(f"select geometry,class cls from '{D}/land.parquet' where class in ('wood','forest')")['g']; _F=[g for g in _F if g.intersects(shapely.Point(cedro.CENTRO).buffer(1500))]
def _livre(p):
    s_=shapely.points(p); k_=cid(p); o_=(k_>=0)&~shapely.intersects(s_,PEG)&~shapely.dwithin(s_,CEDRO,3); a_,b_=pt.query(s_,predicate='dwithin',distance=9.); o_[a_[shapely.distance(s_[a_],pieces[b_])<phw[b_]+2.2]]=0
    d_,i_=cKDTree(bl[:,:2]).query(p,k=4); o_&=~(d_<np.hypot(bl[:,3],bl[:,4])[i_]/2+2).any(1); o_&=at(rk,p,np.maximum(k_,0))<.5; return o_
_m=cedro.mata(rng,_F,_livre); _t=np.where(rng.random(len(_m))<.035,0,6); tr=np.vstack([tr[~((cedro.verde(tr[:,0],tr[:,1])>.5)&(cKDTree(_m).query(tr[:,:2])[0]<3))],np.column_stack([_m,_t,rng.integers(0,256,len(_m))])]); log('mata do Cedro',len(_m)); _s=t; log('vegetacao',len(tr),np.bincount(tr[:,2].astype(int)))
tr=np.vstack([tr,arvores_foto()])
lamps=[]
for pj,(g,p) in enumerate(zip(pieces,pr)):
    if p[1]==TER or not p[2]&4 or p[0]>=6 or g.length<25: continue
    if orig[pj] in eleva and eleva[orig[pj]][1].max()>.8: continue
    s=12.; sd_=1
    while s<g.length-6:
        a=np.array(g.interpolate(s).coords[0]);b=np.array(g.interpolate(s+1).coords[0]);t_=b-a;n_=np.array([-t_[1],t_[0]])*sd_; q_=a+n_*(p[3]/2+.9)
        lamps.append([*q_,math.atan2(-n_[0],-n_[1])]); s+=38 if p[0]<=3 else 46
lamps=np.vstack([lamps,postes_foto()]); lp=shapely.points(lamps[:,:2]); a_,b_=pt.query(lp,predicate='dwithin',distance=6.5); bb=shapely.distance(lp[a_],pieces[b_])<phw[b_]+.5; ok=np.ones(len(lamps),bool); ok[a_[bb]]=0; ok&=~shapely.intersects(lp,catedral.SEM_POSTE); lamps=lamps[ok]; log('postes',len(lamps))

# ---------------------------------------------------------------- grava
_pp=shapely.STRtree([shapely.Point(o['x'],o['z']).buffer(17) for o in postos]); _k=np.ones(len(tr),bool); _k[_pp.query(shapely.points(tr[:,:2]),predicate='intersects')[0]]=0; tr=tr[_k]
# perfil vertical suave: rampas e tabuleiros sem as lombadas do relevo de satelite
perto_={k:0. for k in sobe if k in G_}; hp=[(0.,k) for k in perto_]
while hp:
    d,k=heapq.heappop(hp)
    if d>perto_[k]: continue
    for v,l in G_[k]:
        if d+l<min(perto_.get(v,1e9),110) and v not in ancora: perto_[v]=d+l; heapq.heappush(hp,(d+l,v))
viz_=set(perto_)|{v for k in perto_ for v,_ in G_[k]}; ha_={k:terra(*k) for k in viz_}
for k in perto_: sobe.setdefault(k,0.)
hs_={k:ha_[k]+sobe.get(k,0.) for k in ha_}; livres=[k for k in sobe if k in hs_]; hr_=dict(hs_); piso_=set()
for i,a,b,t in alvo:
    e=R['g'][i].length/max(denso[i][0][-1],.01); piso_|={k for s1,k in zip(*denso[i]) if a-4<=s1*e<=b+4}
def incl(H): x=np.array([abs(H[u]-H[v])/l for u in livres for v,l in G_[u] if v in H and l>6]); return np.percentile(x if len(x) else [0.],[50,90,99,100]).round(3)
log('inclinacao antes',incl(hs_))
def suaviza(n_it,presos=()):
    for it_ in range(n_it):
        novo={}
        for k in livres:
            if k in presos: continue
            w=[(1/max(l,2.),v) for v,l in G_[k] if v in hs_]; m_=sum(a*hs_[v] for a,v in w)/sum(a for a,_ in w) if w else hs_[k]; x=.5*hs_[k]+.5*m_
            novo[k]=max(x,hr_[k]-1.1) if k in piso_ else max(x,ha_[k])
        hs_.update(novo)
suaviza(60)
log('inclinacao depois',incl(hs_)); habs={}
# pistas que se encostam (alcas, marginais) ficam no mesmo nivel: a menor acompanha a maior e se separa aos poucos
larg=collections.defaultdict(float)
for k_,i in enumerate(orig): larg[i]=max(larg[i],2*phw[k_])
SG=[]
for i in denso:
    if i in larg:
        ks=denso[i][1]
        for u,v in zip(ks,ks[1:]):
            if u in ha_ and v in ha_: SG.append((i,u,v))
sgt=shapely.STRtree([shapely.LineString([u,v]) for _,u,v in SG]); ordem_=sorted((i for i in denso if i in larg),key=lambda i:(-larg[i],i)); pos_={i:n for n,i in enumerate(ordem_)}
def nivela():
  feito=set(); mud_=0; pr_=set()
  for i in ordem_:
      for k in denso[i][1]:
          if k in feito or k not in hs_ : continue
          feito.add(k); pk=shapely.Point(k); mel=(0.,0.)
          for q_ in sgt.query(pk.buffer((larg[i]+16)/2+18)):
              o,u,v=SG[q_]
              if pos_[o]>=pos_[i]: continue
              L_=math.dist(u,v); t_=min(max(((k[0]-u[0])*(v[0]-u[0])+(k[1]-u[1])*(v[1]-u[1]))/max(L_*L_,.01),0),1); hu=hs_[u]+(hs_[v]-hs_[u])*t_; dd=math.dist(k,(u[0]+(v[0]-u[0])*t_,u[1]+(v[1]-u[1])*t_))-(larg[i]+larg[o])/2
              if dd<16 and abs(hu-hs_[k])<2.4: w=1-min(max((dd-1.2)/14.8,0),1); z_=1-min(max((abs(hu-hs_[k])-.9)/1.5,0),1); mel=max(mel,(w*w*(3-2*w)*z_,hu))
          if mel[0]>0:
              n_=hs_[k]+(mel[1]-hs_[k])*mel[0]
              if abs(n_-hs_[k])>.02: hs_[k]=max(n_,ha_[k]); hr_[k]=min(hr_[k],hs_[k]+.7); sobe[k]=max(hs_[k]-ha_[k],0.); mud_+=1
              if mel[0]>.8: pr_.add(k)
  return mud_,pr_
for r__ in range(4):
  mud_,pr_=nivela(); livres=[k for k in sobe if k in hs_]; suaviza(12,pr_ if r__<3 else ())
log('pontos nivelados com a pista vizinha',mud_,incl(hs_)); pior=sorted(((abs(hs_[u]-hs_[v])/l,u,v) for u in livres for v,l in G_[u] if v in hs_ and l>6),reverse=True)[:12:2]; log('piores',[(round(a,2),round(u[0]),round(u[1]),round(hs_[u]-ha_[u],1),round(hs_[v]-ha_[v],1),u in piso_,v in piso_) for a,u,v in pior])
if 'inclina' in sys.argv: sys.exit()
for i in denso:
    ks=denso[i][1]
    if any(k in sobe and k in hs_ and hs_[k]-ha_[k]>.03 for k in ks):
        s_,l_,m_=eleva.get(i,(denso[i][0],None,np.zeros(len(ks),bool))); habs[i]=np.array([hs_[k] if k in sobe and k in hs_ else np.nan for k in ks]); eleva[i]=(s_,np.array([hs_[k]-ha_[k] if k in sobe and k in hs_ else 0. for k in ks]),m_)
def group(A):
    A=np.asarray(A,float); k=cid(A[:,:2]); o=np.argsort(k,kind='stable'); A=A[o];k=k[o]; s=np.searchsorted(k,np.arange(len(CH)+1)); return A,s
gb,sb=group(bl);gt,st=group(tr);gf,sf_=group(fences);ga,sa=group(animals);gl,sl_=group(lamps)
rp=[[] for _ in CH]
a_,b_=ct.query(pieces,predicate='intersects')
dz=[shapely.segmentize(g,10.) if orig[k] in eleva else g for k,g in enumerate(pieces)]; dz=np.array(dz)
cl_=shapely.intersection(dz[a_],allbox[b_])
for i,k_,g in zip(a_,b_,cl_):
    for l in shapely.get_parts(g):
        if l.geom_type=='LineString' and l.length>.3:
            C=shapely.get_coordinates(l)
            # mantem o sentido original
            if shapely.line_locate_point(pieces[i],shapely.Point(C[0]))>shapely.line_locate_point(pieces[i],shapely.Point(C[-1])): C=C[::-1]
            Y=None
            if orig[i] in eleva:
                s_,l_,m_=eleva[orig[i]]; gi=R['g'][orig[i]]; e=s_[-1]/max(gi.length,.01); sp=np.array([gi.project(shapely.Point(c_))*e for c_ in C]); up=np.interp(sp,s_,l_); pt_=np.interp(sp,s_,m_*1.)>.5
                if up.max()>.03 or pt_.any():
                    ya=np.array([terra(*c_) for c_ in C])+up
                    if orig[i] in habs: yb=np.interp(sp,s_,habs[orig[i]]); ya=np.where(np.isfinite(yb),yb,ya)
                    Y=np.round((ya+20)*50)*2+pt_
            rp[k_].append((pr[i],C,Y))
u16=lambda a:np.clip(np.round(a),0,65535).astype('<u2'); ANG=65535/(2*math.pi)
# entorno do Cedro no verde das chuvas (as cenas de satelite sao da seca)
def tinge(c_,x_,z_):
    v_=cedro.verde(x_,z_)
    if v_.max()<=0: return c_
    l_=c_@[.3,.5,.2]; n_=noise(x_.ravel(),z_.ravel(),23.).reshape(x_.shape); n_=(n_-n_.min())/max(np.ptp(n_),1e-6); s_=np.clip((.40-l_)/.15,.0,1)*~shapely.contains_xy(CEDRO,x_,z_); g_=np.stack([l_*.66,l_*.88,l_*.24],-1)*(.55+.5*n_)[...,None]; w_=(v_*s_*.85)[...,None]; return c_*(1-w_)+g_*w_
# cor real do chao: 4 m por ponto, sem os telhados (preenchidos com o chao em volta)
def chao_(k):
    x_,z_=np.meshgrid(k[0]*CS+(np.arange(130)-.5)*4,k[1]*CS+(np.arange(130)-.5)*4); q_=sum(np.nan_to_num(SAT.cor(x_+a,z_+b)[:,:3],nan=0.) for a,b in((-1,-1),(1,-1),(-1,1),(1,1)))/4; r_=satelite.vivo(satelite.refletancia(q_)).reshape(130,130,3); m_=((SAT.altura(x_,z_)[1]<.35)&(q_[:,0]>0)).reshape(130,130)*1.
    m_*=(r_.mean(2)<.45); o_=r_*m_[...,None]
    for s_ in(2.,6.,20.): w_=ndi.gaussian_filter(m_,s_); f_=np.stack([ndi.gaussian_filter(r_[...,c_]*m_,s_) for c_ in range(3)],-1)/np.maximum(w_,1e-4)[...,None]; p_=np.clip(w_*3,0,1)[...,None]; o_=f_ if s_==2. else o_*pp_+f_*(1-pp_); pp_=p_ if s_==2. else np.maximum(pp_,p_)
    o_=np.where(m_[...,None]>0,r_,o_); o_=tinge(o_,x_.reshape(130,130),z_.reshape(130,130)); b_=io.BytesIO(); Image.fromarray((satelite.srgb(o_)*255).astype('u1')).save(b_,'WEBP',quality=62,method=2); return b_.getvalue()
import concurrent.futures as cf_
for k_ in {(math.floor(a*CS/4096),math.floor(b*CS/4096)) for a,b in chunks}: SAT._ab(f'{k_[0]}_{k_[1]}'); SAT._ab(f'h{k_[0]}_{k_[1]}')
with cf_.ThreadPoolExecutor(4) as ex_: chao=list(ex_.map(chao_,chunks))
log('chao MB',sum(map(len,chao))/1e6)
blob=bytearray();index=[]
for n,(ci_,cj_) in enumerate(chunks):
    o=np.array([ci_*CS,cj_*CS]); loc=lambda A:u16((A[:,:2]-o)/CS*65535)
    b_,t_,f_,a__,l_=gb[sb[n]:sb[n+1]],gt[st[n]:st[n+1]],gf[sf_[n]:sf_[n+1]],ga[sa[n]:sa[n+1]],gl[sl_[n]:sl_[n+1]]
    s_=slice(n*(N+1)**2,(n+1)*(N+1)**2)
    d=struct.pack('<6H',len(b_),len(rp[n]),len(t_),len(f_),len(a__),len(l_))
    d+=u16((h[s_]+20)*50).tobytes()+np.column_stack([np.clip(v_[s_]*255,0,255) for v_ in(urb,rk,mud,sd,wat*1.)]).astype('u1').tobytes()
    d+=np.column_stack([loc(b_),u16((b_[:,2]%(2*math.pi))*ANG),u16(b_[:,3]*100),u16(b_[:,4]*100),u16(b_[:,5]*100),u16(b_[:,6]+b_[:,7]*256),u16(b_[:,8])]).tobytes()
    d+=np.column_stack([loc(t_),u16(t_[:,2]+t_[:,3]*256)]).tobytes()
    d+=np.column_stack([loc(f_),u16((f_[:,2]%(2*math.pi))*ANG),u16(f_[:,3]*100)]).tobytes()
    d+=np.column_stack([loc(a__),u16((a__[:,2]%(2*math.pi))*ANG),u16(a__[:,3]+a__[:,4]*256)]).tobytes()
    d+=np.column_stack([loc(l_),u16((l_[:,2]%(2*math.pi))*ANG)]).tobytes()
    for (cl,sf,fl,wd_,vel),C,Y in rp[n]: d+=struct.pack('<5BH',cl,sf,fl|(16 if Y is not None else 0),int(wd_*10),vel,len(C))+u16((C-o)/CS*65535).tobytes()+(b'' if Y is None else u16(Y).tobytes())
    im_=chao[n]; d+=struct.pack('<I',len(im_))+im_
    z=zlib.compress(d,9); index.append((ci_,cj_,len(blob),len(z),len(d))); blob+=z
os.makedirs(OUT,exist_ok=True)
with open(OUT+'/mundo.bin','wb') as f: f.write(struct.pack('<4sI',b'QXD3',len(index)));[f.write(struct.pack('<hhIII',*e)) for e in index];f.write(blob)
log('mundo.bin MB',(len(blob))/1e6)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'estrada_gps.py')).read())
# relevo distante, 90 m
FS=90.; fx0,fz0=math.floor((x0-9000)/FS)*FS,math.floor((z0-9000)/FS)*FS; nx,nzz=int((x1-x0+18000)/FS),int((z1-z0+18000)/FS)
X,Z=np.meshgrid(fx0+np.arange(nx)*FS,fz0+np.arange(nzz)*FS); F=samp(ndi.gaussian_filter(dem,.9),X.ravel(),Z.ravel())
for g in OCEAN: F[shapely.contains_xy(g,X.ravel(),Z.ravel())]=-3
gd=np.hypot(X.ravel()-gp[0],Z.ravel()-gp[1]); F=np.where(gd<190,np.minimum(F,gbase-10),F)
open(OUT+'/longe.bin','wb').write(struct.pack('<ffII',fx0,fz0,nx,nzz)+zlib.compress(u16((F+20)*50).tobytes(),9))
# cor real do relevo distante: corredor a 64 m por ponto; fora dele, a cor da regiao mais proxima
_i=sorted({(math.floor(a*CS/4096),math.floor(b*CS/4096)) for a,b in chunks}); i0,j0=min(a for a,b in _i),min(b for a,b in _i); L_=np.zeros(((max(b for a,b in _i)-j0+1)*64,(max(a for a,b in _i)-i0+1)*64,3)); M_=np.zeros(L_.shape[:2])
for a,b in _i:
    A_=SAT._ab(f'{a}_{b}'); 
    if A_ is not None: q_=np.asarray(A_[::4,::4,:3]).reshape(64,8,64,8,3).mean((1,3)); _x,_z=np.meshgrid(a*4096+(np.arange(64)+.5)*64,b*4096+(np.arange(64)+.5)*64); L_[(b-j0)*64:(b-j0+1)*64,(a-i0)*64:(a-i0+1)*64]=tinge(satelite.vivo(satelite.refletancia(q_)),_x,_z); M_[(b-j0)*64:(b-j0+1)*64,(a-i0)*64:(a-i0+1)*64]=q_[...,0]>0
ii_=ndi.distance_transform_edt(M_==0,return_distances=False,return_indices=True); F_=L_[ii_[0],ii_[1]]; B_=np.stack([ndi.gaussian_filter(F_[...,c_],9) for c_ in range(3)],-1); w_=ndi.gaussian_filter(M_,1.5)[...,None]*M_[...,None]; Image.fromarray((satelite.srgb(F_*w_+B_*(1-w_))*255).astype('u1')).save(OUT+'/chao_longe.webp',quality=80); json.dump([i0*4096,j0*4096,L_.shape[1]*64,L_.shape[0]*64],open(OUT+'/chao_longe.json','w'))
# rota + pontos
_q=rl.intersection(QX.buffer(-50)); _q=max(shapely.get_parts(_q),key=lambda v:v.length); KI=rl.project(shapely.Point(_q.coords[0]))/1000; rc=shapely.get_coordinates(shapely.simplify(_q,1.)); br122=0
s=0;first=None
for i in rids:
    rt=[r_['ref'] for r_ in (R['rt'][i] or []) if r_['ref']]
def onroute(km):
    a=rl.interpolate(km*1000);b=rl.interpolate(km*1000+8); return [round(a.x,1),round(a.y,1),round(math.atan2(b.x-a.x,b.y-a.y),3)]
def place(path,back=40):
    l=shapely.LineString(path);a=l.interpolate(l.length-back);b=l.interpolate(l.length-back+6);return [round(a.x,1),round(a.y,1),round(math.atan2(b.x-a.x,b.y-a.y),3)]
mp=np.array([[*g.interpolate(.5,normalized=True).coords[0]] for g in pieces]); inq=shapely.contains_xy(QX,mp[:,0],mp[:,1]); sfp=np.array([p[1] for p in pr]); lg=shapely.length(pieces)
def melhor(sc,sel):
    k=np.nonzero(sel)[0]; g=pieces[k[np.argmax(sc[k])]]; a=g.interpolate(g.length*.15);b=g.interpolate(g.length*.15+5); return [round(a.x,1),round(a.y,1),round(math.atan2(b.x-a.x,b.y-a.y),3)]
np2=cKDTree(np.array([o.centroid.coords[0] for o in pads])).query_ball_point(mp,260,return_length=True); nb2=btr.query_ball_point(mp,90,return_length=True)
fazenda=melhor(np2*1.,(sfp==TER)&(lg>120)&(np.hypot(mp[:,0],mp[:,1])<30000)); bairro=melhor(nb2*1.,(sfp==CAL)&inq&(lg>90)); log('fazenda',fazenda,np2.max(),'bairro',bairro)
sw=[k for k,i in enumerate(rids) if any((r_['ref'] or '')=='BR-122' for r_ in (R['rt'][i] or []))]; k122=0
if sw: k122=shapely.LineString(route[:sw[0]+2]).length/1000
def town(lon,lat): p=shapely.Point(float(lx(lon)),float(lz(lat))); return rl.project(p)/1000
def rua(lon,lat):   # na rua mais perto do lugar, no sentido dela
    p=shapely.Point(float(lx(lon)),float(lz(lat))); k=[u for u in pt.query(p.buffer(90)) if pr[u][0]<=5 and pieces[u].length>25]; g=pieces[min(k,key=lambda u:pieces[u].distance(p))]; s=min(max(g.project(p),4),g.length-9); a=g.interpolate(s);b=g.interpolate(s+4); return [round(a.x,1),round(a.y,1),round(math.atan2(b.x-a.x,b.y-a.y),3)]
json.dump({'rota':[[round(a,1),round(b,1)] for a,b in rc],'km':round(rl.length/1000,1),'km_br122':round(k122,1),
 'km_ini':round(KI,3),'pontos':[[n_,p_] for n_,p_ in (('Centro - Praça Coronel Nanan',rua(-39.01301,-4.97003)),('Praça do Chalé da Pedra',rua(-39.01426,-4.97138)),('Praça da Estação',rua(-39.01253,-4.96806)),('Praça da Catedral',rua(-39.01745,-4.9682)),('Praça do Ginásio',rua(-39.02562,-4.96796)),('Entrada da cidade - BR-122',onroute(rl.length/1000-4.2)),('Bairro de calçamento',bairro),('Açude do Cedro',[-5484.,1031.2,1.571]),('Galinha Choca - carroçal',place(gal)),('Fazendas - carroçal',fazenda))],
 'galinha':{'pos':[float(gp[0]),float(gp[1])],'base':gbase,'topo':top,'cabeca':[float(lx(-39.0704674)),float(lz(-4.98584))],'rabo':[float(lx(-39.0718928)),float(lz(-4.9866343))]},
 'barragem':{'arco':[[round(float(a),2),round(float(b),2)] for a,b in cedro.EIXO[::2]],'topo':cedro.CRISTA}},open(OUT+'/mapa.json','w'),ensure_ascii=False)
log('fim, BR-122 a partir do km',k122)
