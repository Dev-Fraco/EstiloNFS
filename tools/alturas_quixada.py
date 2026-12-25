"""Alturas do Open Buildings 2.5D para Quixada, lendo cada arquivo inteiro na janela (a leitura antiga perdia faixas em silencio). Uso: alturas_quixada.py PASTA_DE_DADOS"""
import os
_p=os.path.join(os.path.dirname(os.path.abspath(__file__)),"baixar_satelite.py"); __file__=_p; exec(open(_p).read().split("GANHO={")[0]); A=S
D2_=A+'sat2/'
def cel(k):
    i,j=k; E,N=grade(i,j,2048); H=np.zeros((2048,2048),'f4'); Q=H.copy(); n_=0
    for u,x0,y0,x1,y1 in OB:
        if not(x1>E.min() and x0<E.max() and y1>N.min() and y0<N.max()): continue
        d=op('/vsicurl/https://storage.googleapis.com/'+u[5:]); c0=max(int((max(E.min(),x0)-d.bounds.left)*2)-8,0); c1=min(int((min(E.max(),x1)-d.bounds.left)*2)+8,d.width); l0=max(int((d.bounds.top-min(N.max(),y1))*2)-8,0); l1=min(int((d.bounds.top-max(N.min(),y0))*2)+8,d.height)
        c1-=(c1-c0)%4; l1-=(l1-l0)%4
        for b,Z in((2,H),(3,Q)):
            a=d.read(b,window=Window(c0,l0,c1-c0,l1-l0)).astype('f4'); assert a.shape==(l1-l0,c1-c0); a=np.where(a<0,0,a).reshape(a.shape[0]//4,4,a.shape[1]//4,4).mean((1,3)); v=ndi.map_coordinates(a,[((d.bounds.top-N)*2-l0)/4-.5,((E-d.bounds.left)*2-c0)/4-.5],order=1,cval=0); np.maximum(Z,v,out=Z)
        n_+=1
    f=D2_+f'h{i}_{j}.npy'; ant=np.load(f) if os.path.exists(f) else np.zeros((2048,2048,2),'u1'); novo=np.stack([(H.clip(0,60)*4).astype('u1'),(Q.clip(0,1)*250).astype('u1')],-1); np.save(f,novo); r=(novo[...,1]>12).mean(1); return k,n_,'antes',round(float((ant[...,1]>50).mean()),4),'agora',round(float((novo[...,1]>50).mean()),4)
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(cel,[(i,j) for i in(-1,0,-2,-3,1) for j in(-1,0,1,-2)]): print(r,flush=True)
print('fim')
