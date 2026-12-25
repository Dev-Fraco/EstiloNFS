"""Baixa o satelite CBERS-4A WPM (INPE) e as alturas do Google Open Buildings 2.5D e monta um mosaico sem nuvens.
Uso: python tools/baixar_satelite.py PASTA_DE_DADOS [parte] [partes]   (gera PASTA/sat2/*.npy, lidos por satelite.py)"""
import os,sys,numpy as np,rasterio,json,math,time,concurrent.futures as cf,threading
from rasterio.windows import Window
from rasterio.enums import Resampling
from pyproj import Transformer
import scipy.ndimage as ndi
S=sys.argv[1].rstrip('/')+'/' if len(sys.argv)>1 else './'; AQUI=os.path.dirname(os.path.abspath(__file__))+'/satelite_dados/'; OUT=S+'sat/'; os.makedirs(OUT,exist_ok=True)
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MERGE_CONSECUTIVE_RANGES='YES',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='2',VSI_CACHE='TRUE')
LON0,LAT0=-39.0150,-4.9700; KX=111320*math.cos(math.radians(4.35)); KY=110574.
T=Transformer.from_crs(4326,32724,always_xy=True)
U='/vsicurl/https://brazil-eosats.s3.us-west-2.amazonaws.com/CBERS4A/WPM/198/%s/CBERS_4A_WPM_20250926_198_%s_L4/CBERS_4A_WPM_20250926_198_%s_L4_BAND%d.tif'
U2='/vsicurl/https://brazil-eosats.s3.us-west-2.amazonaws.com/CBERS4A/WPM/197/%s/CBERS_4A_WPM_%s_197_%s_L4/CBERS_4A_WPM_%s_197_%s_L4_BAND%d.tif'; D2={'118':'20240724','119':'20261008'}
OB=json.load(open(AQUI+'obt_sel.json')); sc=json.load(open(AQUI+'supercelas.json')); loc=threading.local()
def op(u):
    d=loc.__dict__.setdefault('d',{})
    if u not in d: d[u]=rasterio.open(u)
    return d[u]
def grade(i,j,n):
    s=4096/n; x=i*4096+(np.arange(n)+.5)*s; z=j*4096+(np.arange(n)+.5)*s; X,Z=np.meshgrid(x,z); return T.transform(X/KX+LON0,-Z/KY+LAT0)
def amostra(u,E,N,b=1,dec=1):
    d=op(u); r=d.res[0]; c=(E-d.bounds.left)/r-.5; l=(d.bounds.top-N)/r-.5; c0=math.floor(c.min())-2*dec;c1=math.ceil(c.max())+3*dec;l0=math.floor(l.min())-2*dec;l1=math.ceil(l.max())+3*dec
    c0,l0=max(c0,0),max(l0,0);c1,l1=min(c1,d.width),min(l1,d.height)
    if c1-c0<4 or l1-l0<4: return np.zeros(E.shape,'f4')
    A=d.read(b,window=Window(c0,l0,c1-c0,l1-l0),out_shape=((l1-l0)//dec,(c1-c0)//dec),resampling=Resampling.average).astype('f4')
    fy=A.shape[0]/(l1-l0);fx=A.shape[1]/(c1-c0); return ndi.map_coordinates(A,[(l-l0+.5)*fy-.5,(c-c0+.5)*fx-.5],order=1,cval=0)
GANHO={'118':[1.22,1.24,1.55,1.,1.1],'119':[.96,.96,.96,.97,.93]}
def base(k):
    i,j=k; f=OUT+f'{i}_{j}.npz'
    if os.path.exists(f): return 0
    try:
        E,N=grade(i,j,2048); e,n=grade(i,j,512); lat=-(j+.5)*4096/KY+LAT0; ordem=('118','119') if lat>-4.40 else ('119','118'); best=None
        for r in ordem:
            p=amostra(U%(r,r,r,0),E,N)
            if (p>0).mean()>.98 or best is not None and (p>0).mean()>(best[1]>0).mean() : best=(r,p); break
            if best is None: best=(r,p)
        r,p=best; ms=np.stack([amostra(U%(r,r,r,b),e,n) for b in(1,2,3,4)])
        ok=ndi.binary_erosion(np.all(ms>0,0),iterations=6,border_value=1)&ndi.binary_erosion(ndi.zoom((p>0).astype('u1'),.25,order=0)>0,iterations=6,border_value=1); falta=~ok
        if falta.mean()>.002:   # emenda com a passada vizinha, ajustando o brilho na area comum
            w=ndi.gaussian_filter(falta.astype('f4'),4); w=np.where(falta,1,np.clip(w*2,0,1)); W=ndi.zoom(w,4,order=1)
            for r2 in ordem:
                P2=amostra(U2%(r2,D2[r2],r2,D2[r2],r2,0),E,N); m2=np.stack([amostra(U2%(r2,D2[r2],r2,D2[r2],r2,b),e,n) for b in(1,2,3,4)])
                if (P2[W>.5]>0).mean()>.9: break
            G=GANHO[r2]; c=ok&np.all(m2>0,0)
            if c.sum()>20000: g=[np.median(ms[b][c])/np.median(m2[b][c]) for b in range(4)]; C=ndi.zoom(c.astype('u1'),4,order=0)>0; gp=np.median(p[C])/np.median(P2[C]); print('ganho',k,r2,np.round(g+[gp],2),flush=True)
            else: g,gp=G[:4],G[4]
            p=p*(1-W)+P2*gp*W; ms=np.stack([ms[b]*(1-w)+m2[b]*g[b]*w for b in range(4)])
        H=np.zeros((2048,2048),'f4');Q=H.copy(); a,b,c_,d_=E.min(),N.min(),E.max(),N.max()
        for u,x0,y0,x1,y1 in OB:
            if x1>a and x0<c_ and y1>b and y0<d_:
                v='/vsicurl/https://storage.googleapis.com/'+u[5:]; m=(E>=x0)&(E<x1)&(N>=y0)&(N<y1)
                if m.any():
                    ys,xs=np.nonzero(m); s=np.s_[ys.min():ys.max()+1,xs.min():xs.max()+1]
                    h=amostra(v,E[s],N[s],2,4);q=amostra(v,E[s],N[s],3,4); H[s]=np.where(m[s],np.maximum(h,H[s]),H[s]);Q[s]=np.where(m[s],np.maximum(q,Q[s]),Q[s])
        np.savez_compressed(f,pan=p.clip(0,65535).astype('u2'),ms=ms.clip(0,65535).astype('u2'),h=(H.clip(0,60)*4).astype('u1'),q=(Q.clip(0,1)*250).astype('u1'),r=int(r)); return 1
    except Exception as x: return repr(x)[:160]
U0='/vsicurl/https://brazil-eosats.s3.us-west-2.amazonaws.com/CBERS4A/WPM/%s/%s/CBERS_4A_WPM_%s_%s_%s_L4/CBERS_4A_WPM_%s_%s_%s_L4_BAND%d.tif'
C=[('198','118','20250926'),('198','119','20250926'),('198','119','20250826'),('198','119','20250726'),('198','119','20251027'),('198','119','20251127'),('198','119','20260702'),('197','119','20261008'),('197','119','20260907'),('197','119','20261209'),
('198','118','20240919'),('197','118','20240724'),('198','118','20250726'),('198','118','20250826'),('197','118','20230818'),('197','118','20261008')]
D2_=S+'sat2/'; os.makedirs(D2_,exist_ok=True)
def mosaico(k):
    i,j=k; f=S+f'sat/n{i}_{j}.npz'
    if os.path.exists(f): return
    d=np.load(S+f'sat/{i}_{j}.npz'); lat=-(j+.5)*4096/KY+LAT0; e,n=grade(i,j,512); E,N=grade(i,j,2048); A=[];V=[];cs=[]
    for c in C:
        if (c[1]=='119' and lat>-4.22) or (c[1]=='118' and lat<-4.5): continue
        u=lambda b:U0%(c[0],c[1],c[2],c[0],c[1],c[2],c[0],c[1],b)
        try: m=np.stack([amostra(u(b),e,n) for b in(1,2,3,4)])
        except Exception: continue
        v=np.all(m>0,0)&(m[0]>.5*m[1]); v=ndi.binary_erosion(v,iterations=7,border_value=1)
        if v.mean()<.06: continue
        A.append(m);V.append(v);cs.append(c)
    n_=len(A); A=np.stack(A);V=np.stack(V); 
    for r in range(2):   # equaliza as passadas pela mediana comum
        X=np.where(V[:,None],A,np.nan); M=np.nanmedian(X,0) if n_>2 else np.nanmin(X,0)
        for q in range(n_):
            for b in range(4): t=np.nanmedian(np.log(X[q,b]/M[b])); A[q,b]/=np.exp(t if np.isfinite(t) else 0)
    X=np.where(V[:,None],A,np.nan); M=np.nanmedian(X,0) if n_>2 else np.nanmin(X,0); M=np.where(np.isfinite(M),M,np.nanmedian(M,(1,2))[:,None,None]); dv=np.zeros((n_,512,512))
    for q in range(n_):
        l=np.log((A[q,:3].clip(20)/M[:3])).mean(0); l=ndi.gaussian_filter(np.where(V[q],l,0),2.5); bad=np.abs(l)>.13; bad=ndi.binary_opening(bad,iterations=2); bad=ndi.binary_dilation(bad,iterations=9)|~V[q]; dv[q]=bad*(1+np.abs(l))+(~V[q])*9
    # prioridade: a passada-base, depois as que tem mais area limpa
    pr=np.array([(dv[q]>0).mean()+(0 if q==0 else .05) for q in range(n_)]); od=np.argsort(pr); esc=np.full((512,512),-1); 
    for q in od: esc[(esc<0)&(dv[q]==0)]=q
    r=esc<0; esc[r]=dv.argmin(0)[r]; esc=np.where(r,esc,ndi.median_filter(esc,9)); W=np.stack([ndi.gaussian_filter((esc==q)*1.,3.)*V[q] for q in range(n_)]); W/=np.maximum(W.sum(0),1e-3)
    ms=np.zeros((4,512,512)); p=np.zeros((2048,2048)); us=[]
    for q in range(n_):
        if W[q].max()<.02: continue
        w=W[q]; aj=np.stack([np.exp(np.clip(ndi.gaussian_filter(np.where(V[q],np.log(M[b]/A[q,b].clip(20)),0),14),-.3,.3)) for b in range(4)]); m=A[q]*aj; ms+=m*w; c=cs[q]; P=amostra(U0%(c[0],c[1],c[2],c[0],c[1],c[2],c[0],c[1],0),E,N); G=ndi.zoom(P.reshape(512,4,512,4).mean((1,3)),1); ok=V[q]&(G>0); g=ndi.gaussian_filter(np.where(ok,m[:3].mean(0)/G.clip(30),0),6)/np.maximum(ndi.gaussian_filter(ok*1.,6),1e-3)
        p+=P*ndi.zoom(g,4,order=1)*ndi.zoom(w,4,order=1); us.append((c[2],round(float(w.mean()),2)))
    ms=ms.clip(0,65535).astype('u2'); np.savez_compressed(f,pan=p.clip(0,65535).astype('u2'),ms=ms,h=d['h'],q=d['q'])
    m=np.stack([ndi.zoom(ms[b].astype('f4'),4,order=1) for b in(2,1,0,3)]); pl=ndi.gaussian_filter(p,3.2); fz=(p/np.maximum(pl,1)).clip(.3,3); o=np.concatenate([m[:3]*fz,m[3:],p[None]]).clip(0,65535).astype('u2').transpose(1,2,0); np.save(D2_+f'{i}_{j}.npy',o); np.save(D2_+f'h{i}_{j}.npy',np.stack([d['h'],d['q']],-1)); return k,n_,round(float(r.mean()),3),us
def tudo(k):
    r=base(k)
    if r not in(0,1): return k,r
    try: mosaico(k)
    except Exception as x: return k,repr(x)[:160]
if __name__=='__main__':
    import warnings; warnings.simplefilter('ignore'); t=time.time(); p,n=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (0,1)
    with cf.ThreadPoolExecutor(3) as ex:
        for r in ex.map(tudo,sc[p::n]):
            if r: print(r,flush=True)
    print('fim',round(time.time()-t))
