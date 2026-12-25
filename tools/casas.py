"""Construcoes reais: cada planta do mapa vira um ou mais retangulos exatos, no mesmo lugar, com altura medida e cor de telhado do satelite.
Nenhuma casa e inventada; deteccoes automaticas que o satelite de altura nao confirma sao descartadas."""
import numpy as np, shapely, duckdb, pickle, os, math
from satelite import *
def girar(G,ang):
    n=shapely.get_num_coordinates(G); X=shapely.get_coordinates(G); a=np.repeat(ang,n); c,s=np.cos(a),np.sin(a); return shapely.set_coordinates(G.copy(),np.column_stack([X[:,0]*c+X[:,1]*s,-X[:,0]*s+X[:,1]*c]))
def fatiar(P,dono,niveis=3):
    """corta plantas em L, U, T... em retangulos (cortes nos proprios vertices da planta)"""
    fim=[];fd=[]
    for nv in range(niveis+1):
        b=shapely.bounds(P); A=shapely.area(P); C=(b[:,2]-b[:,0])*(b[:,3]-b[:,1]); bom=(A>C*.88)|(C-A<7.) if nv<niveis else np.ones(len(P),bool)
        fim.append(np.column_stack([b,A])[bom]); fd.append(dono[bom]); P=P[~bom];dono=dono[~bom];b=b[~bom];C=C[~bom]
        if not len(P): break
        n=shapely.get_num_coordinates(P); X=shapely.get_coordinates(P); q=np.repeat(np.arange(len(P)),n); cand=[]
        for e in(0,1):
            v=X[:,e]; ok=(v>b[q,e]+1.1)&(v<b[q,e+2]-1.1); cand.append(np.unique(np.column_stack([q[ok],np.full(ok.sum(),e),np.round(v[ok]*2)]),axis=0))
        c=np.vstack(cand); q=c[:,0].astype(int); e=c[:,1].astype(int); v=c[:,2]/2; bb=b[q]; m1=bb.copy();m2=bb.copy(); r=np.arange(len(q)); m1[r,e+2]=v; m2[r,e]=v
        a1=shapely.intersection(P[q],shapely.box(*m1.T)); a2=shapely.intersection(P[q],shapely.box(*m2.T)); b1=shapely.bounds(a1);b2=shapely.bounds(a2)
        cu=np.nan_to_num((b1[:,2]-b1[:,0])*(b1[:,3]-b1[:,1]))+np.nan_to_num((b2[:,2]-b2[:,0])*(b2[:,3]-b2[:,1])); o=np.lexsort([cu,q]); u,i=np.unique(q[o],return_index=True); k=o[i]; k=k[cu[k]<C[u]-3.]
        sem=np.setdiff1d(np.arange(len(P)),q[k]); fim.append(np.column_stack([b,shapely.area(P)])[sem]); fd.append(dono[sem])
        novo=np.concatenate([a1[k],a2[k]]); nd=np.concatenate([dono[q[k]]]*2); pt,ix=shapely.get_parts(novo,return_index=True); m=(shapely.get_type_id(pt)==3)&(shapely.area(pt)>5); P=pt[m];dono=nd[ix[m]]
        if not len(P): break
    return np.vstack(fim),np.concatenate(fd)
def carregar(D,LON0,LAT0,KX,KY,filtro):
    cf=f'{D}/cache_casas_qx.pkl'
    if os.path.exists(cf): return pickle.load(open(cf,'rb'))
    t=duckdb.sql(f"select geometry,height h,num_floors nf,class cl,sources[1].dataset ds from '{D}/bld2.parquet'").to_arrow_table()
    G=shapely.transform(shapely.from_wkb(t['geometry'].to_numpy()),lambda a:np.column_stack([(a[:,0]-LON0)*KX,-(a[:,1]-LAT0)*KY])); c=shapely.get_coordinates(shapely.centroid(G)); num=lambda k:np.nan_to_num(t[k].to_numpy().astype(float))
    h,nf=num('h'),num('nf'); osm=np.array([x=='OpenStreetMap' for x in t['ds'].to_pylist()]); cl=np.array([x or '' for x in t['cl'].to_pylist()])
    S=Satelite(D); m=filtro(c); G,c,h,nf,osm,cl=[a[m] for a in(G,c,h,nf,osm,cl)]; po=shapely.get_coordinates(shapely.point_on_surface(G)); H=[];Q=[]
    for u,v in((0,0),(3,0),(-3,0),(0,3),(0,-3)): a,b=S.altura(po[:,0]+u,po[:,1]+v); H.append(a);Q.append(b)
    H=np.array(H);Q=np.nan_to_num(np.array(Q)).max(0); prs=Q>=.2; ok=(osm|prs)&(shapely.area(G)>7)&(~np.isin(cl,['roof','carport','bridge'])|(shapely.area(G)>60)); print('plantas',len(G),'sem confirmacao do satelite',int((~osm&~prs).sum()),flush=True)
    G,h,nf,osm,cl=[a[ok] for a in(G,h,nf,osm,cl)]; ob=np.nanmedian(H[:,ok],0)
    # altura: medida do mapa; senao andares; senao satelite calibrado com as 755 mil casas que tem as duas medidas
    hs=np.interp(np.nan_to_num(ob,nan=4.),[2,4,5.5,6.6,8,12.5,24,52],[2.8,3.,3.4,4.6,6.6,12.5,24,52]); h=np.where(h>2.2,h,np.where(nf>0,nf*3.05,hs))
    G=shapely.simplify(shapely.make_valid(G),.35); G,ix=shapely.get_parts(G,return_index=True); k=(shapely.get_type_id(G)==3)&(shapely.area(G)>6); G=G[k];h=h[ix[k]];cl=cl[ix[k]]; G=shapely.normalize(shapely.polygons(shapely.get_exterior_ring(G)))
    ev=shapely.oriented_envelope(G); k=shapely.get_type_id(ev)==3; G,ev,h,cl=G[k],ev[k],h[k],cl[k]; co=shapely.get_coordinates(ev).reshape(-1,5,2); e=co[:,1]-co[:,0]; ang=np.arctan2(e[:,1],e[:,0])
    R,dn=fatiar(girar(G,ang),np.arange(len(G))); r=dict(G=G,h=h,cl=cl,ang=ang,R=R,dono=dn); pickle.dump(r,open(cf,'wb'),protocol=4); return r

def faltantes(D,G,vias,meia,chunks,CS=512):
    """telhados que o satelite confirma mas o cadastro nao traz: ocupa a mancha construida com lotes alinhados a rua mais proxima"""
    cf=f'{D}/cache_faltantes_qx.pkl'
    if os.path.exists(cf): return pickle.load(open(cf,'rb'))
    from rasterio import features; from affine import Affine
    S=Satelite(D); tg=shapely.STRtree(G); tv=shapely.STRtree(vias); O=[]; at=ac=0.
    for i,j in chunks:
        x0,z0=i*CS,j*CS; X,Z=np.meshgrid(x0+np.arange(256)*2+1,z0+np.arange(256)*2+1); q=np.nan_to_num(S.altura(X,Z)[1]).reshape(256,256)
        if (q>.55).sum()<20: continue
        b=shapely.box(x0-4,z0-4,x0+CS+4,z0+CS+4); T=Affine(2,0,x0,0,2,z0); g=tg.query(b); v=tv.query(b); forma=[(x,1) for x in shapely.buffer(G[g],2.)]+[(x,1) for x in shapely.buffer(vias[v],meia[v]+1.2)]; oc=features.rasterize(forma,(256,256),transform=T,all_touched=True) if forma else np.zeros((256,256))
        import scipy.ndimage as ndi
        m=(q>.55)&(oc==0); at+=(q>.55).sum()*4; m=ndi.binary_opening(m,np.ones((3,3))); ac+=m.sum()*4
        if m.sum()<9 or not len(v): continue
        lab,n=ndi.label(m)
        for k,sl in enumerate(ndi.find_objects(lab),1):
            r,c=np.nonzero(lab[sl]==k)
            if len(r)<9: continue
            P=np.column_stack([x0+(c+sl[1].start)*2+1,z0+(r+sl[0].start)*2+1.]); ce=shapely.Point(P.mean(0)); w=vias[v[np.argmin(shapely.distance(vias[v],ce))]]; s=w.project(ce); a=np.array(w.interpolate(max(s-4,0)).coords[0]);e=np.array(w.interpolate(min(s+4,w.length)).coords[0]); u=(e-a)/max(np.linalg.norm(e-a),.01); f=np.array([-u[1],u[0]]); l=np.column_stack([P@u,P@f]); lo=l.min(0); W=7.; col=np.floor((l[:,0]-lo[0]+1)/W).astype(int)
            for h in np.unique(col):   # cada faixa de 7 m vira uma casa, com a profundidade real da mancha
                y=np.sort(l[col==h,1]); xs=l[col==h,0]; ini=y[0]
                for cut in np.split(y,np.flatnonzero(np.diff(y)>4.1)+1):
                    d0,d1=cut[0]-1,cut[-1]+1; 
                    np_=max(1,int(np.ceil((d1-d0)/20)))
                    for t in range(np_):
                        ya,yb=d0+(d1-d0)*t/np_,d0+(d1-d0)*(t+1)/np_; xa,xb=xs.min()-1,xs.max()+1; ar=(xb-xa)*(yb-ya); nn=((cut>=ya)&(cut<yb)).sum()*4
                        if xb-xa<3.5 or yb-ya<4 or nn<ar*.6: continue
                        O.append([(q_:=u*(xa+xb)/2+f*(ya+yb)/2)[0],q_[1],math.atan2(u[1],u[0]),xb-xa-.3,yb-ya-.3])
    print('area construida vista',round(at/1e6,2),'km2, sem cadastro',round(ac/1e6,2),'km2, casas completadas',len(O),flush=True); O=np.array(O); pickle.dump(O,open(cf,'wb')); return O
