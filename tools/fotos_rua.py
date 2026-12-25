# Correcoes tiradas das fotos de rua de dezembro de 2025 (Panoramax, CC BY-SA 4.0, producao "Patricia UFBA").
# So anotacoes (cor, tipo, altura, arvores, pavimento); nenhuma foto entra no jogo. Roda dentro do gerar_mundo.py.
import json as _js
FT=_js.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fotos_quixada.json')))   # [n, x, z] de cada foto
_ft=np.array([v[1:] for v in FT],float); _fn=np.array([v[0] for v in FT])
def linha_fotos(a,b): return shapely.LineString(_ft[(_fn>=a)&(_fn<=b)])
def trechos(a,b,vao=90.):   # sem ligar em linha reta os saltos entre fotos
    P=_ft[(_fn>=a)&(_fn<=b)]; c=np.flatnonzero(np.linalg.norm(np.diff(P,axis=0),axis=1)>vao)+1; return shapely.union_all([shapely.LineString(q_) for q_ in np.split(P,c) if len(q_)>1])
F_ESTR=shapely.union_all([trechos(0,142),linha_fotos(158,172)]).buffer(13)
F_SUL=trechos(544,711).buffer(13)   # rua do bairro sul: amarela dupla, sem borda branca (via com 7,4 m: a pintura da borda so sai abaixo de 7 m)   # asfalto municipal, amarela dupla e borda branca
F_CEDRO=linha_fotos(172,233).buffer(16)                                                               # bloquete ate o patio
PORTAL_X=-3832.
def pavimento():
    """classe de pintura/piso das vias fotografadas: 5 bloquete, 6 asfalto municipal, 7 asfalto velho"""
    global pieces,pr,orig
    np_,npr,no_=[],[],[]; n=[0,0]
    for g,p,o in zip(pieces,pr,orig):
        L=[g]
        if p[0]<=6 and g.intersects(F_CEDRO):
            x=[c[0] for c in g.coords]
            if min(x)<PORTAL_X-3<PORTAL_X+3<max(x): L=[q_ for q_ in shapely.get_parts(shapely.ops.split(g,shapely.LineString([(PORTAL_X,700),(PORTAL_X,1100)]))) if q_.length>1]
        for q_ in L:
            pp_=p; f=lambda A:q_.intersection(A).length/max(q_.length,.1)
            if (p[2]>>5) not in(2,3,4,7):
                if f(F_CEDRO)>.7 and q_.centroid.x<PORTAL_X: pp_=type(p)([min(p[0],5),ASF,(p[2]&27)|5<<5,max(p[3],7.),*p[4:]]); n[0]+=q_.length
                elif f(F_ESTR)>.7: pp_=type(p)([min(p[0],5),ASF,(p[2]&31)|6<<5,max(p[3],6.8),*p[4:]]); n[1]+=q_.length
                elif f(F_SUL)>.6 or q_.intersection(F_SUL).length>250: pp_=type(p)([min(p[0],5),ASF,(p[2]&31)|6<<5,7.4,*p[4:]]); n[1]+=q_.length; print('  sul',p[0],p[1],round(q_.length),np.round(q_.bounds))
            np_.append(q_); npr.append(pp_); no_.append(o)
    log('fotos: bloquete (m)',round(n[0]),'asfalto municipal (m)',round(n[1])); return np_,npr,no_
# predios anotados: x da rua, z, lado (o = oeste, l = leste), tinta, barra (0 sem 1 escura 2 tijolo 3 azul), tipo, altura (0 = manter)
CASAS_FOTO=[
 (-440,2097,'l',0,3,0,3.6),(-440,2110,'l',1,3,0,3.4),(-440,2098,'o',5,2,0,4.2),(-441,2112,'o',5,2,1,3.6),(-442,2127,'o',6,2,1,6.3),(-442,2135,'l',2,0,0,3.4),
 (-444,2150,'l',5,0,0,4.6),(-444,2162,'l',6,0,0,4.2),(-446,2170,'l',1,0,1,3.4),(-446,2181,'l',5,0,1,3.4),(-446,2164,'o',9,0,3,6.2),(-447,2173,'o',11,0,0,3.6),(-447,2183,'o',0,3,0,3.4),(-448,2191,'o',9,0,0,3.4),
 (-449,2192,'l',5,0,0,3.4),(-449,2202,'l',1,0,0,3.4),(-449,2203,'o',1,0,1,3.8),(-450,2212,'o',6,0,1,6.6),(-452,2222,'l',5,0,0,3.4),(-453,2226,'o',12,0,0,6.3),(-456,2243,'o',10,0,3,6.6),(-456,2258,'o',0,0,3,3.8),(-456,2262,'l',5,0,0,6.2),(-458,2280,'o',9,0,3,4.),
 (206,2262,'l',0,0,0,3.6),(206,2310,'l',1,0,4,5.2),(206,2300,'o',13,0,0,3.6),(206,2435,'l',6,0,0,9.4),(206,2430,'o',0,0,0,3.8),(205,2510,'l',0,0,1,4.2),(205,2592,'l',7,0,4,5.),(205,2600,'o',15,0,1,3.6),
 (198,2925,'l',0,0,0,3.4),(198,2962,'l',1,0,4,5.),(199,2985,'l',0,0,0,3.3),(200,2995,'o',1,0,0,3.3),(200,3012,'o',0,0,0,3.4),(201,3040,'o',5,0,0,3.3),(201,3040,'l',5,0,0,3.2),(201,3085,'l',5,0,3,3.6),(201,3094,'l',14,0,3,3.4),(201,3088,'o',1,0,0,3.8),(201,3150,'l',0,0,0,2.8),(201,3310,'l',0,0,1,3.4)]
def casas_foto():
    global bl
    ok=0; usado=set(); fr=np.column_stack([np.sin(bl[:,2]),np.cos(bl[:,2])]); pf=bl[:,:2]+fr*bl[:,4:5]/2; F=np.flatnonzero(bl[:,6]<8); rj=np.random.default_rng(77)
    for x,z,l,t,b,tp,h in CASAS_FOTO:
        s=1 if l=='l' else -1; dx=(pf[F,0]-x)*s; dz=np.abs(pf[F,1]-z)-bl[F,3]/2; c=(dx>1.5)&(dx<34)&(dz<8)&(fr[F,0]*s<-.3); K=[k for k in F[c] if k not in usado]
        if not K: continue
        k=min(K,key=lambda k:abs(pf[k,1]-z)+abs(pf[k,0]-x)*.3); usado.add(k); ok+=1; bl[k,7]=t+16*(b+4*int(rj.integers(0,4)))
        if tp!=4 or bl[k,3]>8: bl[k,6]=tp
        if h: bl[k,5]=h
    log('fotos: casas anotadas',ok,'de',len(CASAS_FOTO))
def rua_pts(L,passo,lados,rec,z0=-1e9,z1=1e9,falha=0.,rg=np.random.default_rng(31)):
    """pontos nas margens da via mais proxima da linha das fotos"""
    out=[]; s=2.
    while s<L.length:
        q_=L.interpolate(s); s+=passo*rg.uniform(.8,1.25)
        if not z0<=q_.y<=z1: continue
        k=pt.query_nearest(q_)[0]; g=pieces[k]; u=g.project(q_); a=np.array(g.interpolate(u).coords[0]); u0=max(min(u,g.length-2),0); t_=np.array(g.interpolate(u0+2).coords[0])-np.array(g.interpolate(u0).coords[0]); t_=t_/max(np.linalg.norm(t_),.01); d=np.array(L.interpolate(min(s+3,L.length)).coords[0])-np.array(q_.coords[0]); t_=t_*(1 if t_@d>=0 else -1); n_=np.array([-t_[1],t_[0]])   # n_ = direita de quem segue as fotos
        for l in lados:
            if rg.random()>=falha: out.append([*(a+n_*l*(phw[k]+rec*rg.uniform(.85,1.3))),t_[0],t_[1],l])
    return np.array(out).reshape(-1,5)
def arvores_foto():
    C=[rua_pts(linha_fotos(174,229),5.5,(-1,1),2.2,falha=.10),rua_pts(linha_fotos(164,172),8.,(1,),3.,falha=.1),rua_pts(linha_fotos(546,650),7.5,(-1,),3.2,2790,2905),rua_pts(linha_fotos(546,650),7.5,(1,),3.2,2885,2940),rua_pts(linha_fotos(546,650),9.,(-1,1),2.8,3300,3430,.15)]
    P=np.vstack(C)[:,:2]; P=np.vstack([P,[(x+s*(4.6),z) for x,z,s in((-448,2183,1),(-450,2204,1),(-452,2219,1),(-453,2228,1),(-445,2160,-1),(-454,2229,-1),(-457,2264,-1),(-436,2062,-1))]])
    s_=shapely.points(P); a_,b_=pt.query(s_,predicate='dwithin',distance=9.); o=np.ones(len(P),bool); o[a_[shapely.distance(s_[a_],pieces[b_])<phw[b_]+1.2]]=0; d_,i_=cKDTree(bl[:,:2]).query(P,k=3); o&=~(d_<np.minimum(bl[:,3],bl[:,4])[i_]/2+.6).any(1); P=P[o]; log('fotos: arvores de rua',len(P)); return np.column_stack([P,np.where(P[:,0]<-3500,7,3),rng.integers(0,256,len(P))])
def postes_foto():
    K_=[pt.query_nearest(shapely.Point(v))[0] for v in _ft]; _js.dump({int(n_):[round(float(c),2) for c in pieces[k].interpolate(pieces[k].project(shapely.Point(v))).coords[0]] for n_,v,k in zip(_fn,_ft,K_)},open(D+'/foto_eixo.json','w'))
    P=np.vstack([rua_pts(linha_fotos(160,231),34.,(1,),1.),rua_pts(linha_fotos(546,650),42.,(1,),1.6,2240,3420)]); s_=shapely.points(P[:,:2]); a_,b_=pt.query(s_,predicate='dwithin',distance=9.); o=np.ones(len(P),bool); o[a_[shapely.distance(s_[a_],pieces[b_])<phw[b_]+.5]]=0
    if len(lamps): o&=cKDTree(np.array(lamps)[:,:2]).query(P[:,:2])[0]>24
    P=P[o]
    n_=np.column_stack([-P[:,3],P[:,2]])*P[:,4:5]; return np.column_stack([P[:,:2],np.arctan2(-n_[:,0],-n_[:,1])])
def portal_foto():
    k=min((k for k in pt.query(shapely.Point(PORTAL_X,901).buffer(25)) if pr[k][0]<6),key=lambda k:pieces[k].distance(shapely.Point(PORTAL_X,901))); g=pieces[k]; u=g.project(shapely.Point(PORTAL_X,901)); u=min(max(u,1.),g.length-1); c=np.array(g.interpolate(u).coords[0]); t_=np.array(g.interpolate(u+1).coords[0])-np.array(g.interpolate(u-1).coords[0]); t_=t_/np.linalg.norm(t_); t_=t_*(1 if t_[0]>0 else -1); d=np.array([-t_[1],t_[0]]); d=d*(1 if d[1]<0 else -1)   # d = norte
    return [dict(t='portal',x=round(c[0],1),z=round(c[1],1),a=round(math.atan2(t_[0],t_[1]),3),w=round(phw[k]*2,1)),dict(t='aviso',x=round(c[0]+t_[0]*7+d[0]*(phw[k]+1.6),1),z=round(c[1]+t_[1]*7+d[1]*(phw[k]+1.6),1),a=round(math.atan2(t_[0],t_[1]),3),l=['Açude do Cedro','a 1,7 km','Área Federal'])]
