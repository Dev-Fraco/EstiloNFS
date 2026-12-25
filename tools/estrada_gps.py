# Executado dentro de gerar_mundo.py: objetos reais da rodovia (estrada.json) e malha do GPS (malha.bin)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
E_=list(postos)
def lado(km,off,sent=1):   # ponto a direita de quem vai (sent=1) ou volta (-1)
    s=km*1000; a=np.array(rl.interpolate(max(s-4,0)).coords[0]); b=np.array(rl.interpolate(s+4).coords[0]); c_=np.array(rl.interpolate(s).coords[0]); t_=(b-a)/max(np.linalg.norm(b-a),.01)*sent
    n_=np.array([-t_[1],t_[0]]); base=c_
    if sent<0:   # pista dupla: usa a pista contraria
        for k in ptp.query(shapely.Point(c_).buffer(45)):
            if R['cls'][par_[k]] not in('trunk','motorway') or par_[k] in isroute: continue
            q_=np.array(pg[k].interpolate(pg[k].project(shapely.Point(c_))).coords[0]); 
            if (q_-c_)@n_>5 and abs((q_-c_)@t_)<4: base=q_; break
    for o in np.arange(off,off+26,1.):
        p=shapely.Point(base+n_*o); k=pt.query_nearest(p)
        if len(k) and p.distance(pieces[k[0]])<phw[k[0]]+.9: continue
        if btr2.query([p.x,p.y])[0]<3.5: continue
        return [round(p.x,1),round(p.y,1),round(math.atan2(-t_[0],-t_[1]),3)]
    return None
btr2=cKDTree(bl[:,:2])
def poe(t,km,off,sent=1,**k):
    i=orig[pt.query_nearest(rl.interpolate(km*1000))[0]]
    if i in eleva and np.interp(R['g'][i].project(rl.interpolate(km*1000)),eleva[i][0],eleva[i][1])>.8: return   # sem placa embaixo do viaduto
    p=lado(km,off,sent)
    if p: E_.append(dict(t=t,x=p[0],z=p[1],a=p[2],**k))
def hwr(km): i=pt.query_nearest(rl.interpolate(km*1000))[0]; return phw[i]
total=rl.length/1000; k122r=shapely.LineString(route[:[k for k,i in enumerate(rids) if any((r_['ref'] or '')=='BR-122' for r_ in (R['rt'][i] or []))][0]+2]).length/1000
for m_ in range(1,int(total)):   # marcos quilometricos com o km oficial
    if m_+KM0<k122r: poe('km',m_+KM0,6.3,1,n=str(m_),br='116')
    if k122r+m_<total-1: poe('km',k122r+m_,4.4,1,n=str(m_),br='122')
# limite de velocidade real por trecho, nos dois sentidos
vv=[]
for i,(a,b) in zip(rids,zip(route,route[1:])): vv.append((rl.project(shapely.Point(a))/1000,rec.get(i,(0,0,0,0,0))[4]))
ant=0;ult=-9
for s_,v_ in vv:
    if v_ and s_>1.6 and (v_!=ant and s_-ult>.35 or s_-ult>7): poe('vel',s_+.03,hwr(s_)+1.3,1,n=str(v_)); poe('vel',s_+.05,hwr(s_)+1.3,-1,n=str(v_)); ant=v_;ult=s_
for k_ in (16.5,18.8,25.8,27.301,56.7,70.44):   # fotossensores divulgados pelo DNIT/O Povo em jul/2026
    s_=k_+KM0; vr=([60]+[v for a,v in vv if a<=s_ and v])[-1]; poe('radar',s_,hwr(s_)+1.2,1,n=str(vr)); poe('vel',s_-.25,hwr(s_)+1.3,1,n=str(vr),radar=1)
# curvas fechadas
s_=k122r-4; ult=-9
while s_<total-3:
    f_=lambda u:np.array(rl.interpolate(u*1000).coords[0]); d1=f_(s_)-f_(s_-.05); d2=f_(s_+.12)-f_(s_+.07); an=math.atan2(d1[0]*d2[1]-d1[1]*d2[0],d1@d2)
    if abs(an)>.2 and s_-ult>.5: poe('curva',s_-.13,hwr(s_)+1.3,1,n='d' if an>0 else 'e'); poe('curva',s_+.28,hwr(s_)+1.3,-1,n='e' if an>0 else 'd'); ult=s_; [poe('seta',s_+u,hwr(s_)+1.4,1 if an<0 else -1,n='e' if an<0 else 'd') for u in(.02,.05,.08)]
    s_+=.02
DV=q(f"select geometry,names.primary nm,subtype st,class cls,population pp from '{D}/div.parquet' where subtype='locality'")
cid_=[]
for g,nm,cl in zip(DV['g'],DV['nm'],DV['cls']):
    s_=rl.project(g)/1000
    if (math.floor(g.x/CS),math.floor(g.y/CS)) in cset: cid_.append([nm,round(g.x),round(g.y),{'city':0,'town':1,'village':2}.get(cl,3)])
    if cl in('town','village') and rl.distance(g)<1800 and 3<s_<total-2: poe('cidade',s_-(1.6 if cl=='town' else .5),hwr(s_)+2.2,1,n=nm); poe('cidade',s_+(1.6 if cl=='town' else .5),hwr(s_)+2.2,-1,n=nm)
IF=q(f"select geometry,class cls from '{D}/infra.parquet' where class in('traffic_signals','bus_stop','guard_rail')")
nper=rl.buffer(70); shapely.prepare(nper)
def adir(p):   # via mais proxima e sua direcao
    k=int(pt.query_nearest(p)[0]); g=pieces[k]; s_=g.project(p); a=np.array(g.interpolate(max(s_-2,0)).coords[0]); b=np.array(g.interpolate(min(s_+2,g.length)).coords[0]); d=(b-a)/max(np.linalg.norm(b-a),.01); return k,np.array(g.interpolate(s_).coords[0]),d
ptodas=shapely.STRtree(pieces)
def livre(c_,folga=.0,menos=()):   # nao pode ficar em cima de nenhuma pista, nem no pe de um viaduto
    u=shapely.Point(c_)
    return all(orig[k] in menos or (u.distance(pieces[k])>phw[k]+folga and orig[k] not in eleva) for k in ptodas.query(u.buffer(12),predicate='intersects'))
usado=[]
for g,cl in zip(IF['g'],IF['cls']):
    if cl=='guard_rail':
        if nper.intersects(g) and g.geom_type=='LineString':
            C=shapely.get_coordinates(shapely.segmentize(shapely.simplify(g,.3),3)); L_=[]
            for c_ in list(C)+[None]:
                if c_ is not None and livre(c_): L_.append(c_); continue
                if len(L_)>1:
                    for w_ in range(0,len(L_)-1,18):
                        u=shapely.get_coordinates(shapely.simplify(shapely.LineString(L_[w_:w_+19]),.12)); E_.append(dict(t='defensa',x=round(u[0][0],1),z=round(u[0][1],1),p=np.round(u,1).tolist()))
                L_=[]
        continue
    g=g.centroid
    if (math.floor(g.x/CS),math.floor(g.y/CS)) not in cset: continue
    k,q_,d=adir(g)
    if g.distance(pieces[k])>14 or pr[k][0]>5 or any(math.hypot(g.x-u[0],g.y-u[1])<9 for u in usado): continue
    n_=np.array([-d[1],d[0]]); w_=phw[k]+(1. if cl=='traffic_signals' else 2.6); c_=q_+n_*w_
    kk=int(pt.query_nearest(shapely.Point(c_))[0])
    if shapely.Point(c_).distance(pieces[kk])<phw[kk]+.5: continue
    usado.append((g.x,g.y)); E_.append(dict(t='semaforo' if cl=='traffic_signals' else 'parada',x=round(c_[0],1),z=round(c_[1],1),a=round(math.atan2(-d[0],-d[1]),3),w=round(phw[k]*2,1)))
# passarelas reais sobre a rodovia
FW=q(f"select geometry,class cls,road_flags fl from '{D}/seg2.parquet' where subtype='road' and class in('footway','cycleway','path','pedestrian','steps')"); np_=0
big=[k for k,p in enumerate(pr) if p[0]<=1]; bt_=shapely.STRtree(pieces[big])
for g,fl in zip(FW['g'],FW['fl']):
    for f in fl or []:
        if 'is_bridge' not in f['values'] or not nper.intersects(g): continue
        a,b=f['between'] or(0.,1.); t_=substring(g,a,b,normalized=True); x=bt_.query(t_,predicate='intersects')
        if len(x) and t_.length>18: E_.append(dict(t='passarela',x=round(t_.centroid.x,1),z=round(t_.centroid.y,1),p=np.round(shapely.get_coordinates(shapely.simplify(t_,.3)),1).tolist())); np_+=1
# barreira central onde as duas pistas quase se encostam
for k,g in enumerate(pieces):
    i=orig[k]
    if pr[k][2]>>5!=2 or i not in isroute or g.length<30 or (i in eleva and eleva[i][1].max()>.3): continue
    L_=[]
    for s_ in np.arange(6,g.length-6,12):
        p=np.array(g.interpolate(s_).coords[0]); d=np.array(g.interpolate(s_+2).coords[0])-p; d/=np.linalg.norm(d); n_=np.array([d[1],-d[0]]); ok=None
        for o in ptp.query(shapely.Point(p).buffer(14)):
            if par_[o]==i or par_[o] in isroute or R['cls'][par_[o]] not in('trunk','motorway'): continue
            q_=np.array(pg[o].interpolate(pg[o].project(shapely.Point(p))).coords[0])-p
            if 6<q_@n_<13.5 and abs(q_@d)<2 and livre(p+q_/2,.6,(i,par_[o])): ok=p+q_/2
        if ok is not None: L_.append(ok)
        else:
            if len(L_)>2: E_.append(dict(t='muro',x=round(L_[0][0],1),z=round(L_[0][1],1),p=np.round(L_,1).tolist()))
            L_=[]
    if len(L_)>2: E_.append(dict(t='muro',x=round(L_[0][0],1),z=round(L_[0][1],1),p=np.round(L_,1).tolist()))
E_+=portal_foto()+[dict(t='loja',x=-5508.4,z=1127.1,a=-1.84,n='Peixada Recanto',w=5.5,h=3.7,c='preto',m=0,g=0),dict(t='loja',x=-5493.4,z=1024.4,a=.05,n='Boteco Meu Sertão',w=7.5,h=3.4,c='preto',m=0,g=0)]+LOJAS+pracas()+trilhos(); E_=[o for o in E_ if (math.floor(o['x']/CS),math.floor(o['z']/CS)) in cset]
log('objetos da estrada',collections.Counter(o['t'] for o in E_))
agua=[]
for g in [CEDRO]+[g for g,s in water if g.area>120000]+OCEAN:
    for u in shapely.get_parts(shapely.simplify(g,12)):
        if u.geom_type=='Polygon' and u.area>60000 and rl.distance(u)<4000: agua.append(np.round(shapely.get_coordinates(u.exterior)).astype(int).ravel().tolist())
json.dump(dict(km0=KM0,objetos=E_,cidades=cid_,agua=agua),open(OUT+'/estrada.json','w'),ensure_ascii=False,separators=(',',':'))
# ---------------- malha do GPS: so o conjunto em que tudo alcanca tudo
nid={};X_=[];ps=[]
def no_(c_):
    k=tuple(c_)
    if k not in nid: nid[k]=len(X_); X_.append(k)
    return nid[k]
for k,g in enumerate(pieces):
    if pr[k][0]==6 and g.length<25 and not pr[k][2]&2: pass
    C=shapely.get_coordinates(shapely.simplify(g,2.5)); C0=shapely.get_coordinates(g); a,b=no_(C0[0]),no_(C0[-1]); ps.append((k,a,b,C[1:-1]))
n_=len(X_); u=[p[1] for p in ps]+[p[2] for p in ps if not pr[p[0]][2]&1]; v=[p[2] for p in ps]+[p[1] for p in ps if not pr[p[0]][2]&1]
_,lab=connected_components(coo_matrix((np.ones(len(u)),(u,v)),shape=(n_,n_)),directed=True,connection='strong'); mai=np.bincount(lab).argmax(); ps=[p for p in ps if lab[p[1]]==mai and lab[p[2]]==mai]
re_={};XY=[]
def rn(a):
    if a not in re_: re_[a]=len(XY); XY.append(X_[a])
    return re_[a]
nomes={'':0};PB=bytearray();IX=[]
for k,a,b,mid_ in ps:
    nm=R['nm'][orig[k]] or ''; rf=[x for x in refs[orig[k]] if x]; nm=nm or (rf[0] if rf else '')
    if nm not in nomes: nomes[nm]=len(nomes)
    a2,b2=rn(a),rn(b); m0=len(XY); XY+= [tuple(c_) for c_ in mid_]; alca=any('is_link' in f['values'] for f in (R['fl'][orig[k]] or [])); PB+=struct.pack('<IIIHHBBBB',a2,b2,m0,len(mid_),nomes[nm],pr[k][0],pr[k][1],pr[k][2]&3|(4 if alca else 0),pr[k][4])
XY=np.array(XY,'<f4'); nt_='\n'.join(nomes).encode(); raw=struct.pack('<III',len(XY),len(ps),len(nt_))+XY.tobytes()+bytes(PB)+nt_
open(OUT+'/malha.bin','wb').write(struct.pack('<I',len(raw))+zlib.compress(raw,9)); log('malha GPS: nos',len(XY),'trechos',len(ps),'nomes',len(nomes),'de',len(pieces))
