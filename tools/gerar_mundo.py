"""Gera game/data/mundo.bin a partir de dados reais.
Uso: python gerar_mundo.py PASTA_DADOS
Ruas, construcoes, agua e pedras: Overture Maps/OpenStreetMap. Relevo: SRTM 30 m (Skadi/AWS).
Coordenadas do jogo: x = leste (m), z = sul (m), origem no centro de Quixada, escala 1:1."""
import pickle,sys,os,math,json,zlib,struct,heapq,collections,time
import numpy as np, shapely, duckdb
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
D=sys.argv[1]; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/data')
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
QX=box(-39.100,-5.008,-38.965,-4.922); FOR=box(-38.560,-3.800,-38.465,-3.712)
area=shapely.union_all([rl.buffer(1100,quad_segs=4),QX,FOR])
x0,z0,x1,z1=area.bounds
chunks=[(i,j) for i in range(math.floor(x0/CS),math.ceil(x1/CS)) for j in range(math.floor(z0/CS),math.ceil(z1/CS))]
cb=shapely.box(*(np.array([[i*CS,j*CS,i*CS+CS,j*CS+CS] for i,j in chunks]).T)); shapely.prepare(area)
chunks=[k for k,m in zip(chunks,shapely.intersects(area,cb)) if m]; cset=set(chunks); log('chunks',len(chunks))
allbox=shapely.box(*(np.array([[i*CS,j*CS,i*CS+CS,j*CS+CS] for i,j in chunks]).T)); ct=shapely.STRtree(allbox)

# ---------------------------------------------------------------- relevo
dem=np.vstack([np.hstack([np.fromfile(f'{D}/S{a}W{b}.hgt','>i2').reshape(3601,3601)[:3600,:3600] for b in('040','039')]) for a in('04','05')]).astype('f4')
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
OCEAN=[g.intersection(FOR.buffer(3000)).simplify(3) for g,n,s in wp if s=='ocean']
water=[(g,s) for g,n,s in wp if n!='Açude do Cedro' and (g.area>2500) and s!='ocean']
L=q(f"select geometry,class cls,names.primary nm from '{D}/land.parquet' where class in ('bare_rock','beach','sand','cliff')")
rock=[g for g,k in zip(L['g'],L['cls']) if k=='bare_rock' and g.geom_type!='Point']; sand=[g for g,k in zip(L['g'],L['cls']) if k in('beach','sand') and g.geom_type!='Point']
log('agua',len(water),'mar',len(OCEAN),'pedra',len(rock))

# ---------------------------------------------------------------- recorte das ruas
keep=np.unique(shapely.STRtree(R['g']).query(shapely.union_all(allbox),predicate='intersects')); log('ruas na area',len(keep))
CF=f'{D}/cache_construcoes.pkl'
if os.path.exists(CF): bx,bz,Bg,B=pickle.load(open(CF,'rb'))
else:
    B=q(f"select geometry,height h,num_floors nf from '{D}/bld.parquet'"); Bg=np.array(B['g']); Bc=shapely.centroid(Bg); bx,bz=shapely.get_x(Bc),shapely.get_y(Bc)
    ci=np.floor(bx/CS).astype(int); cj=np.floor(bz/CS).astype(int)
    m=np.array([(a,b) in cset for a,b in zip(ci,cj)])&(shapely.contains_xy(QX,bx,bz)|shapely.contains_xy(FOR,bx,bz)|(shapely.distance(Bc,rl)<1500)); k=np.nonzero(m)[0]
    o=np.concatenate([k,np.nonzero(~m)[0]]); bx,bz=bx[o],bz[o]; Bg=Bg[k]; B={'h':[B['h'][i] for i in k],'nf':[B['nf'][i] for i in k]}   # os da area vem primeiro
    pickle.dump((bx,bz,Bg,B),open(CF,'wb'))
idx=np.arange(len(Bg)); log('construcoes na area',len(idx))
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
rec={}
for k,i in enumerate(keep):
    s=R['sf'][i][0]['value'] if R['sf'][i] else None; cl=R['cls'][i]; dn=dens[k]
    big=cl in('motorway','trunk','primary','secondary')
    if i in isroute or cl in('motorway','trunk'): t=ASF
    elif s in('paving_stones',): t=CAL
    elif s in('unpaved','gravel','dirt'): t=TER
    elif s=='paved' or big: t=ASF
    elif cl=='track' : t=TER
    elif dn<14: t=TER
    elif cl in('tertiary',): t=ASF if (isF[k] or dn>90) else CAL
    elif isF[k]: t=CAL if nn[k]>.15 else ASF
    else: t=CAL if dn>30 or nn[k]>0 else TER
    w=WID[cl]
    if t==TER: w=min(w,6.2)
    if oneway[i] and cl in('trunk','primary','motorway'): w=min(w,9.)
    urban=dn>=30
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
                if nb==0: [ancora.add(tuple(v)) for v in coords[o] if math.dist(v,c_.coords[0])<160]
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
sobe={k:min(t,.15*chao.get(k,1e9)) for k,t in sobe.items()}; sobe={k:t for k,t in sobe.items() if t>.02}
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
log('vias elevadas',len(eleva),'altura max',max(sobe.values()))
# desenha tudo em pedacos entre cruzamentos
pieces=[];pr=[];orig=[]
for i in keep:
    P=coords[i]; s=0
    for k in range(1,len(P)):
        if k==len(P)-1 or cnt[tuple(P[k])]>1:
            seg=P[s:k+1]; s=k
            if len(seg)>1 and np.abs(seg[0]-seg[-1]).sum()+len(seg)>2.2: pieces.append(shapely.LineString(seg)); pr.append(rec[i]); orig.append(i)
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
# ---- barragem do Cedro: medidas SBRH/COGERH 415 m x 4 m x 20 m, raio 254 m
A=np.array([float(lx(-39.06484)),float(lz(-4.97945))]);Bp=np.array([float(lx(-39.06165)),float(lz(-4.97722))])
crest=lvl+2.0
# arco: passa pelo passeio do OSM; alarga ate 415 m com raio 254
wk=np.array([[-39.06449,-4.97935],[-39.06412,-4.97898],[-39.06401,-4.97861],[-39.06386,-4.97831],[-39.06362,-4.97799],[-39.06334,-4.97773],[-39.06307,-4.97754],[-39.06291,-4.97744],[-39.06273,-4.97737],[-39.06239,-4.97726],[-39.06183,-4.97719]])
wx=np.column_stack([lx(wk[:,0]),lz(wk[:,1])]); M=np.column_stack([2*wx,np.ones(len(wx))]); s_=np.linalg.lstsq(M,(wx**2).sum(1),rcond=None)[0]; r_=math.sqrt(s_[2]+s_[0]**2+s_[1]**2); log('raio medido no OSM',r_,'corda',np.linalg.norm(wx[0]-wx[-1]))
mc=wx.mean(0); vdir=mc-s_[:2]; vdir/=np.linalg.norm(vdir); apex=s_[:2]+vdir*r_; cen=apex-vdir*254.; a0=math.atan2(vdir[1],vdir[0]); ang=np.linspace(a0-207.5/254,a0+207.5/254,60)
dam=np.column_stack([cen[0]+254*np.cos(ang),cen[1]+254*np.sin(ang)])
dl_=shapely.LineString(dam)
# pe da barragem: lado de jusante 20 m abaixo do topo no meio
k=ptree.query(dl_.buffer(150),predicate='intersects'); q_=np.column_stack([fx[k],fz[k]]); dc=np.hypot(q_[:,0]-cen[0],q_[:,1]-cen[1]); sdm=dc-254; an=np.arctan2(q_[:,1]-cen[1],q_[:,0]-cen[0])-a0; an=(an+np.pi)%(2*np.pi)-np.pi; t=np.clip(np.abs(an)*254/207.5,0,1.4)
flo=crest-20+20*np.clip(t,0,1)**2.2
wd=np.clip(1-(np.abs(sdm)-25)/110,0,1)*(t<1.25); notdeep=wd>0
h[k]=np.where(notdeep,h[k]*(1-wd)+np.minimum(flo,crest-.3)*wd,h[k])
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
g=Bg[idx]; ob=shapely.oriented_envelope(g); ok=shapely.get_type_id(ob)==3; idx=idx[ok];ob=ob[ok]
co=shapely.get_coordinates(ob).reshape(-1,5,2); e1=co[:,1]-co[:,0]; e2=co[:,2]-co[:,1]; l1=np.hypot(*e1.T); l2=np.hypot(*e2.T); cx=(co[:,0]+co[:,2])/2
ok=(np.minimum(l1,l2)>2.2)&(l1*l2>14); idx,co,e1,e2,l1,l2,cx=[a[ok] for a in(idx,co,e1,e2,l1,l2,cx)]
fill=shapely.area(Bg[idx])/(l1*l2)
cp=shapely.points(cx); bi,ri=pt.query_nearest(cp,all_matches=False); near_=np.zeros(len(cp),int); near_[bi]=ri
np_=shapely.get_coordinates(shapely.line_interpolate_point(pieces[near_],shapely.line_locate_point(pieces[near_],cp))); v=np_-cx
u1=e1/l1[:,None];u2=e2/l2[:,None]
sc=np.stack([(v*u1).sum(1),(v*u2).sum(1)],1); useu1=np.abs(sc[:,0])>np.abs(sc[:,1])
front=np.where(useu1[:,None],u1*np.sign(sc[:,:1]+1e-9),u2*np.sign(sc[:,1:]+1e-9)); dep=np.where(useu1,l1,l2); wid=np.where(useu1,l2,l1)
# nada invade a pista: recua ou descarta
obb=shapely.polygons(co); dist=shapely.distance(obb,pieces[near_]); pen_=phw[near_]+1.6-dist
sh=np.clip(pen_,0,None); hard=sh>dep*.35; dep=dep-sh; cx=cx-front*(sh/2)[:,None]
hits=np.zeros(len(cx),bool); nb,nr=pt.query(shapely.buffer(shapely.points(cx),0.01),predicate='dwithin',distance=9.)
hits_d=shapely.distance(shapely.points(cx)[nb],pieces[nr])<phw[nr]+np.minimum(dep,wid)[nb]/2+.3; hits[nb[hits_d]]=1
# conferencia final do retangulo inteiro contra TODAS as vias: encolhe e, se nao couber, descarta
def ret(q):
    a=u1[q]*np.where(useu1[q],dep[q],wid[q])[:,None]/2; b=u2[q]*np.where(useu1[q],wid[q],dep[q])[:,None]/2; c=cx[q]; return shapely.polygons(np.stack([c-a-b,c+a-b,c+a+b,c-a+b],1))
sel=np.flatnonzero(~hard)
for it in range(9):
    r_=ret(sel); a_,b_=pt.query(r_,predicate='dwithin',distance=9.); m_=shapely.distance(r_[a_],pieces[b_])<phw[b_]+.35; sel=sel[np.unique(a_[m_])]
    if it==0: log('construcoes sobre via',len(sel))
    if it==8 or not len(sel): break
    dep[sel]*=.86; wid[sel]*=.86
hard[sel]=1; hard|=(dep<2.4)|(wid<2.4); log('descartadas',len(sel))
damk=shapely.dwithin(obb,dl_,6)
ok=~(hard|(hits&(sh>0))|damk)&(~shapely.dwithin(shapely.points(cx),CEDRO,4)); 
hh=np.array([B['h'][i] or 0 for i in idx]); nf=np.array([B['nf'][i] or 0 for i in idx]); ar=dep*wid
hh=np.where(hh>2.4,hh,np.where(nf>0,nf*3.,np.where(ar>600,7.,3.4+rng.random(len(ar))*1.0))); hh=np.where((hh<7.5)&(hh>5.2),6.6,hh); hh=np.clip(hh,2.9,95)
bd=density(cx[:,0],cx[:,1]); rcls=np.array([pr[i][0] for i in near_]); rs=np.array([pr[i][1] for i in near_]); rr=rng.random(len(cx))
ty=np.zeros(len(cx),int)                                # 0 casa de platibanda
ty[(rr<.38)&(ar<260)&(hh<5)]=1                          # 1 casa de telhado de barro
ty[(rs==TER)&(bd<30)&(ar<260)&(hh<5)]=2                 # 2 casa rural com alpendre
ty[(rs==ASF)&(rcls<=3)&(bd>=30)&(rr>.35)&(hh<13)]=3     # 3 comercio
ty[(ar>520)&(hh<13)]=4                                  # 4 galpao
ty[hh>=13]=5                                            # 5 predio
bl=np.column_stack([cx,np.arctan2(front[:,0],front[:,1]),wid,dep,hh,ty,rng.integers(0,256,len(cx))])[ok]; log('construcoes finais',len(bl),np.bincount(bl[:,6].astype(int)))

# ---------------------------------------------------------------- postos reais e posto da PRF
KM0=1.42   # marco zero oficial e marcos quilometricos do mapa: km real = km do jogo - 1,42
PL=q(f"select geometry,names.primary nm,basic_category bc,confidence cf from '{D}/places.parquet' where basic_category in ('gas_station','fueling_station') and confidence>.55")
postos=[]
def abre(p,tipo,nome,W_,D_):
    global bl
    s0=rl.project(p); a=np.array(rl.interpolate(s0).coords[0]); b=np.array(rl.interpolate(s0+4).coords[0]); t_=(b-a)/max(np.linalg.norm(b-a),.01); n_=np.array([-t_[1],t_[0]]); v=np.array(p.coords[0])-a; n_=n_*(1 if v@n_>=0 else -1)
    for rec_ in range(14,90,3):
        for ds in(0,18,-18,36,-36):
            c_=a+t_*ds+n_*rec_; cs_=[c_+t_*W_/2*u+n_*D_/2*w_ for u,w_ in((-1,-1),(1,-1),(1,1),(-1,1))]; pol=shapely.Polygon(cs_)
            if len(pt.query(pol.buffer(4),predicate='intersects')) or (math.floor(c_[0]/CS),math.floor(c_[1]/CS)) not in cset or any(math.hypot(c_[0]-x['x'],c_[1]-x['z'])<60 for x in postos): continue
            alt=[terra(*x) for x in cs_]
            if max(alt)-min(alt)>2.5: continue
            f_=shapely.dwithin(shapely.points(bl[:,:2]),pol,1.) | (shapely.distance(shapely.points(bl[:,:2]),pol)<np.minimum(bl[:,3],bl[:,4])/2+1); bl=bl[~f_]
            postos.append(dict(t=tipo,x=round(c_[0],1),z=round(c_[1],1),a=round(math.atan2(-n_[0],-n_[1]),3),n=nome,y=round(max(alt),2))); return
for g,nm in zip(PL['g'],PL['nm']):
    if rl.distance(g)<150: abre(g,'posto',nm,30,22)
abre(rl.interpolate((19+KM0)*1000),'prf','POLÍCIA RODOVIÁRIA FEDERAL',26,18); log('postos',len(postos))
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
        if len(btr.query_ball_point(cc,math.hypot(Lp,Dp)/2+4)) or len(pt.query(pol.buffer(1),predicate='intersects')) or clash(pol) or CEDRO.buffer(30).intersects(pol) or QX.distance(shapely.Point(cc))<0 and 0: continue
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
        if not len(btr.query_ball_point(cc,130)) and rng.random()<.7:   # casa do sitio
            hc=o+t_*(Lp/2+12)+n_*8; hp=shapely.Point(hc).buffer(8)
            if not len(pt.query(hp,predicate='intersects')) and not clash(hp) and hgt(*hc) is not None: newb.append([*hc,math.atan2(-n_[0],-n_[1]),rng.uniform(8,12),rng.uniform(7,9),3.4,2,rng.integers(0,256)])
bl=np.vstack([bl,np.array(newb)]); log('cercados',len(pads),'animais',len(animals),'sitios',len(newb))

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
gok=rng.random(len(P))<pr_; P=P[gok];k=k[gok];u_=u_[gok];s_k=s_k[gok]
bad=np.zeros(len(P),bool); pp=shapely.points(P); a_,b_=pt.query(pp,predicate='dwithin',distance=7.5); bb=shapely.distance(pp[a_],pieces[b_])<phw[b_]+1.7; bad[a_[bb]]=1
rad=np.hypot(bl[:,3],bl[:,4])/2; dd,ib=cKDTree(bl[:,:2]).query(P,k=4); bad|=(dd<rad[ib]*.85+1).any(1)
if pads: a_,_=shapely.STRtree(pads).query(pp,predicate='intersects') ; bad[a_]|=rng.random(len(a_))<.85
bad|=shapely.dwithin(pp,dl_,14)
P=P[~bad];u_=u_[~bad];s_k=s_k[~bad]; n2=noise(P[:,0],P[:,1],420.); r=rng.random(len(P)); coast=P[:,1]<lz(-3.95)
# 0 carnauba 1 catingueira 2 mandacaru 3 juazeiro 4 coqueiro 5 arbusto seco
t=np.where(r<.30,1,np.where(r<.74,5,np.where(r<.80,2,3))); t=np.where((n2>.55)&(r>.35),0,t); t=np.where(coast&(r<.45),4,t); t=np.where(s_k>0,4,t); t=np.where((u_>.3)&~coast,3,t); t=np.where((u_>.3)&coast&(r>=.45),3,t)
tr=np.column_stack([P,t,rng.integers(0,256,len(P))]); log('vegetacao',len(tr),np.bincount(t))
lamps=[]
for pj,(g,p) in enumerate(zip(pieces,pr)):
    if p[1]==TER or not p[2]&4 or p[0]>=6 or g.length<25: continue
    if orig[pj] in eleva and eleva[orig[pj]][1].max()>.8: continue
    s=12.; sd_=1
    while s<g.length-6:
        a=np.array(g.interpolate(s).coords[0]);b=np.array(g.interpolate(s+1).coords[0]);t_=b-a;n_=np.array([-t_[1],t_[0]])*sd_; q_=a+n_*(p[3]/2+.9)
        lamps.append([*q_,math.atan2(-n_[0],-n_[1])]); s+=38 if p[0]<=3 else 46
lamps=np.array(lamps); lp=shapely.points(lamps[:,:2]); a_,b_=pt.query(lp,predicate='dwithin',distance=6.5); bb=shapely.distance(lp[a_],pieces[b_])<phw[b_]+.5; ok=np.ones(len(lamps),bool); ok[a_[bb]]=0; lamps=lamps[ok]; log('postes',len(lamps))

# ---------------------------------------------------------------- grava
_pp=shapely.STRtree([shapely.Point(o['x'],o['z']).buffer(17) for o in postos]); _k=np.ones(len(tr),bool); _k[_pp.query(shapely.points(tr[:,:2]),predicate='intersects')[0]]=0; tr=tr[_k]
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
                if up.max()>.03 or pt_.any(): Y=np.round((np.array([terra(*c_) for c_ in C])+up+20)*50)*2+pt_
            rp[k_].append((pr[i],C,Y))
u16=lambda a:np.clip(np.round(a),0,65535).astype('<u2'); ANG=65535/(2*math.pi)
blob=bytearray();index=[]
for n,(ci_,cj_) in enumerate(chunks):
    o=np.array([ci_*CS,cj_*CS]); loc=lambda A:u16((A[:,:2]-o)/CS*65535)
    b_,t_,f_,a__,l_=gb[sb[n]:sb[n+1]],gt[st[n]:st[n+1]],gf[sf_[n]:sf_[n+1]],ga[sa[n]:sa[n+1]],gl[sl_[n]:sl_[n+1]]
    s_=slice(n*(N+1)**2,(n+1)*(N+1)**2)
    d=struct.pack('<6H',len(b_),len(rp[n]),len(t_),len(f_),len(a__),len(l_))
    d+=u16((h[s_]+20)*50).tobytes()+np.column_stack([np.clip(v_[s_]*255,0,255) for v_ in(urb,rk,mud,sd,wat*1.)]).astype('u1').tobytes()
    d+=np.column_stack([loc(b_),u16((b_[:,2]%(2*math.pi))*ANG),u16(b_[:,3]*100),u16(b_[:,4]*100),u16(b_[:,5]*100),u16(b_[:,6]+b_[:,7]*256)]).tobytes()
    d+=np.column_stack([loc(t_),u16(t_[:,2]+t_[:,3]*256)]).tobytes()
    d+=np.column_stack([loc(f_),u16((f_[:,2]%(2*math.pi))*ANG),u16(f_[:,3]*100)]).tobytes()
    d+=np.column_stack([loc(a__),u16((a__[:,2]%(2*math.pi))*ANG),u16(a__[:,3]+a__[:,4]*256)]).tobytes()
    d+=np.column_stack([loc(l_),u16((l_[:,2]%(2*math.pi))*ANG)]).tobytes()
    for (cl,sf,fl,wd_,vel),C,Y in rp[n]: d+=struct.pack('<5BH',cl,sf,fl|(16 if Y is not None else 0),int(wd_*10),vel,len(C))+u16((C-o)/CS*65535).tobytes()+(b'' if Y is None else u16(Y).tobytes())
    z=zlib.compress(d,9); index.append((ci_,cj_,len(blob),len(z),len(d))); blob+=z
os.makedirs(OUT,exist_ok=True)
with open(OUT+'/mundo.bin','wb') as f: f.write(struct.pack('<4sI',b'QXD2',len(index)));[f.write(struct.pack('<hhIII',*e)) for e in index];f.write(blob)
log('mundo.bin MB',(len(blob))/1e6)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'estrada_gps.py')).read())
# relevo distante, 90 m
FS=90.; fx0,fz0=math.floor((x0-9000)/FS)*FS,math.floor((z0-9000)/FS)*FS; nx,nzz=int((x1-x0+18000)/FS),int((z1-z0+18000)/FS)
X,Z=np.meshgrid(fx0+np.arange(nx)*FS,fz0+np.arange(nzz)*FS); F=samp(ndi.gaussian_filter(dem,.9),X.ravel(),Z.ravel())
for g in OCEAN: F[shapely.contains_xy(g,X.ravel(),Z.ravel())]=-3
gd=np.hypot(X.ravel()-gp[0],Z.ravel()-gp[1]); F=np.where(gd<190,np.minimum(F,gbase-10),F)
open(OUT+'/longe.bin','wb').write(struct.pack('<ffII',fx0,fz0,nx,nzz)+zlib.compress(u16((F+20)*50).tobytes(),9))
# rota + pontos
rc=shapely.get_coordinates(shapely.simplify(rl,2.5)); br122=0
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
json.dump({'rota':[[round(a,1),round(b,1)] for a,b in rc],'km':round(rl.length/1000,1),'km_br122':round(k122,1),
 'pontos':[['Fortaleza - Centro',onroute(.6)],['BR-116 - Messejana',onroute(town(-38.492,-3.831))],['BR-116 - Horizonte',onroute(town(-38.486,-4.095))],['BR-116 - Chorozinho',onroute(town(-38.497,-4.300))],['BR-122 - Sertão',onroute(rl.length/1000-38)],['Quixadá - Entrada',onroute(rl.length/1000-5)],['Quixadá - Centro',onroute(rl.length/1000-.3)],['Açude do Cedro',place(ced)],['Galinha Choca - carroçal',place(gal)],['Fazendas - carroçal',fazenda],['Quixadá - Bairro de calçamento',bairro]],
 'galinha':{'pos':[float(gp[0]),float(gp[1])],'base':gbase,'topo':top,'cabeca':[float(lx(-39.0704674)),float(lz(-4.98584))],'rabo':[float(lx(-39.0718928)),float(lz(-4.9866343))]},
 'barragem':{'arco':[[round(float(a),2),round(float(b),2)] for a,b in dam],'topo':crest,'centro':[float(cen[0]),float(cen[1])]}},open(OUT+'/mapa.json','w'),ensure_ascii=False)
log('fim, BR-122 a partir do km',k122)
