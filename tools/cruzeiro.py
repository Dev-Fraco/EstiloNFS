"""Pedra do Cruzeiro, o pedrao do centro de Quixada. Contorno do OpenStreetMap; altura do topo tirada de duas fotos (o relevo de satelite achata pedra estreita).
gerar_mundo.py usa relevo(); 'python tools/cruzeiro.py' (depois dele) grava game/models/cruzeiro.glb e game/data/cruzeiro.json"""
import math,json,os,sys
import numpy as np, shapely
from shapely.geometry import Polygon
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
AQUI=os.path.dirname(os.path.abspath(__file__))
PG=Polygon([(-44,-351),(-81,-307),(-82,-287),(-90,-262),(-71,-244),(-48,-269),(-28,-269),(-12,-242),(7,-224),(28,-226),(46,-226),(90,-237),(141,-253),(170,-249),(192,-260),(200,-289),(208,-315),(233,-348),(239,-376),(219,-440),(182,-450),(151,-514),(122,-536),(117,-558),(76,-600),(49,-590),(28,-555),(20,-511),(-21,-482),(-27,-427),(-36,-394),(-44,-351)])
TOPO=(81.,-365.); BASE=197.
def dentro(x,z): x,z=np.asarray(x,float),np.asarray(z,float); p=shapely.points(x,z); return np.where(shapely.contains(PG,p),shapely.distance(PG.boundary,p),0.)
def relevo(x,z,h):   # o terreno sobe por baixo da rocha
    d=np.zeros_like(h); m=(x>-110)&(x<260)&(z>-620)&(z<-200); d[m]=dentro(x[m],z[m]); w=np.clip(d/60,0,1); return h+w*w*(3-2*w)*np.maximum(h-203,0)*1.12
if __name__=='__main__':
    sys.path.insert(0,AQUI); import cedro, terreno_jogo as tj; from skimage import measure
    cedro.O=np.array([TOPO[0],0.,TOPO[1]]); st=3.6; x0,x1,z0,z1=-112,262,-622,-200; gx=np.arange(x0,x1,st); gz=np.arange(z0,z1,st); GX,GZ=np.meshgrid(gx,gz,indexing='ij')
    H=np.vectorize(tj.y)(GX,GZ).astype(float); D=dentro(GX,GZ); rg=np.random.default_rng(12); no=lambda s:(lambda q:q/q.std())(ndi.gaussian_filter(rg.standard_normal(GX.shape),s/st))
    # paredes que sobem da borda, topo ondulado
    env=H-7+13*np.clip(D/15,0,1)**.6+no(26)*3.2*np.clip(D/25,0,1); env=np.where(D>0,env,H-9)
    gy=np.arange(188,float(env.max())+20,st); X,Y,Z=np.meshgrid(gx,gy,gz,indexing='ij'); E_=env[:,None,:]; gr=np.hypot(*np.gradient(ndi.gaussian_filter(env,2.),st))[:,None,:]; f=(Y-E_)/np.sqrt(1+np.clip(gr,0,1.6)**2)
    # blocos fraturados: cada bloco avanca ou recua, com fenda escura entre eles (fraturas inclinadas, como nas fotos)
    def blocos(esc,amp,fenda,sem,inc=.55):
        r=np.random.default_rng(sem); U=np.stack([X+(Y-200)*inc,(Y-200)*1.5,Z*.8+(Y-200)*.2],-1)/esc; lo=U.reshape(-1,3).min(0)-1; hi=U.reshape(-1,3).max(0)+1; P=r.uniform(lo,hi,(int(np.prod(hi-lo)),3)); d,i=cKDTree(P).query(U.reshape(-1,3),k=2,workers=2); of=r.normal(0,1,len(P))[i[:,0]].reshape(X.shape); bo=np.clip((d[:,1]-d[:,0]).reshape(X.shape)*esc/4.,0,1); return of*amp,(1-bo)*fenda
    a,b=blocos(27.,3.4,4.6,1); a2,b2=blocos(11.,1.2,1.7,2,.3); per=np.clip(D/9,0,1)[:,None,:]; F=f+(a+b+a2+b2)*per
    v,t,_,_=measure.marching_cubes(F,0.); g=np.stack([ndi.map_coordinates(q,v.T,order=1) for q in np.gradient(ndi.gaussian_filter(F,.55))],1); g/=np.linalg.norm(g,axis=1)[:,None]+1e-9; ao=np.clip(1.-.62*ndi.map_coordinates(((b/4.6+.6*b2/1.7)*per),v.T,order=1),.3,1); P=v*st+[x0,188.,z0]
    c=P[t].mean(1); chao=np.vectorize(tj.y)(c[:,0].clip(x0,x1),c[:,2].clip(z0,z1)); k=(c[:,1]>chao-2.5)&(dentro(c[:,0],c[:,2])>0); t=t[k]; m=cedro.Malha(); m.tri('pedra',P[t],g[t],np.zeros((len(t),3,2)),np.repeat(ao[t][:,:,None],3,2)); print('rocha',len(t),'triangulos; altura',P[t][...,1].min().round(1),P[t][...,1].max().round(1))
    # cruz e antenas no topo
    W=lambda x,z:float(P[t].reshape(-1,3)[(np.hypot(P[t].reshape(-1,3)[:,0]-x,P[t].reshape(-1,3)[:,2]-z)<4)][:,1].max()); d=cedro.Malha(); E=np.array([1.,0,0]); N=np.array([0,0,1.])
    x,z=62.,-352.; y=W(x,z)-1.5; d.caixa('caiado',np.array([x,y,z]),E*1.5,N*1.5,2.4); d.caixa('caiado',np.array([x,y+2,z]),E*.38,N*.38,10.5); d.caixa('caiado',np.array([x,y+8.6,z]),E*2.7,N*.36,.75,(1,1,1),'xXzZYy')
    for x,z,h in((112.,-387.,24.),(100.,-372.,19.),(126.,-396.,21.)):
        y=W(x,z)-1.5; q=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*1.; n=int(h/2)
        for i in range(n):
            r0,r1=[.9*(1-.8*j/n) for j in(i,i+1)]
            for a_,b_ in zip(q,np.roll(q,-1,0)):
                A,B=[np.array([x+p[0]*r0,y+2*i,z+p[1]*r0]) for p in(a_,b_)]; C_,D_=[np.array([x+p[0]*r1,y+2*i+2,z+p[1]*r1]) for p in(a_,b_)]; cor='vermelho' if (i//2)%2 else 'caiado'
                for u,v_,e in((A,C_,.10),(A,D_,.05)): s=np.cross(v_-u,[p for p in(E+N,)][0]); s=s/np.linalg.norm(s)*e; d.quad(cor,u-s,u+s,v_+s,v_-s)
    M=os.path.join(AQUI,'../game/'); cedro.grava(M+'models/cruzeiro.glb',{'rocha':m,'topo':d})
    # mato nas fendas e nos patamares, e em volta do pe
    T=P[t]; cn=T.mean(1); ny=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); ny=np.abs(ny[:,1])/np.linalg.norm(ny,axis=1); fe=ao[t].mean(1); dd=dentro(cn[:,0],cn[:,2]); A=[]
    for i in rg.permutation(len(cn)):
        if ny[i]<.45 or rg.random()>(.9 if fe[i]<.66 else .10 if dd[i]>20 else .5): continue
        if any((cn[i][0]-q[0])**2+(cn[i][2]-q[2])**2<30 for q in A): continue
        A.append([*cn[i],rg.uniform(.35,.8) if dd[i]>20 else rg.uniform(.6,1.)]); 
        if len(A)>=420: break
    json.dump({'origem':list(TOPO),'arvores':[[round(float(a[0]-TOPO[0]),1),round(float(a[1]-.6),1),round(float(a[2]-TOPO[1]),1),round(a[3],2)] for a in A]},open(M+'data/cruzeiro.json','w')); print('mato',len(A))
