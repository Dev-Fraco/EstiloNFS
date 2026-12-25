"""Leitura do corredor de satelite ja recortado na grade do jogo (gerado por baixar_satelite.py).
CBERS-4A WPM (INPE): R,G,B,infravermelho,pancromatico a 2 m.  Open Buildings 2.5D (Google, CC-BY): altura e presenca de construcao."""
import numpy as np, os, functools
LADO=4096; PASSO=2.
class Satelite:
    def __init__(s,D): s.d=f'{D}/sat2/'; s.c={}
    def _ab(s,n):
        if n not in s.c: f=s.d+n+'.npy'; s.c[n]=np.load(f,mmap_mode='r') if os.path.exists(f) else None
        return s.c[n]
    def _am(s,pre,x,z,k):
        x=np.asarray(x,float).ravel();z=np.asarray(z,float).ravel(); o=np.full((len(x),k),np.nan,'f4'); i=np.floor(x/LADO).astype(int);j=np.floor(z/LADO).astype(int)
        cod=i*10000+j; od=np.argsort(cod,kind='stable'); u,ini=np.unique(cod[od],return_index=True)
        for a,b in zip(ini,list(ini[1:])+[len(od)]):
            m=od[a:b]; A=s._ab(f'{pre}{i[m[0]]}_{j[m[0]]}')
            if A is None: continue
            l=((z[m]-j[m]*LADO)/PASSO).astype(int).clip(0,2047); c=((x[m]-i[m]*LADO)/PASSO).astype(int).clip(0,2047); q=np.argsort(l*2048+c); o[m[q]]=A[l[q],c[q]]
        return o
    def cor(s,x,z): return s._am('',x,z,5)            # contagem digital R,G,B,IV,PAN
    def altura(s,x,z): a=s._am('h',x,z,2); return a[:,0]/4,a[:,1]/250
# contagem digital -> refletancia: tira a nevoa (pixel escuro) e equilibra pelo asfalto velho da BR-116 (cinza neutro ~.13)
NEVOA=np.array([100.,110.,168.]); GANHO=np.array([1/1220.,1/860.,1/760.])
def refletancia(dn): return np.clip((np.asarray(dn)[...,:3]-NEVOA)*GANHO,.004,1.)
def srgb(r): r=np.clip(r,0,1); return np.where(r<=.0031308,r*12.92,1.055*np.power(np.maximum(r,1e-6),1/2.4)-.055)
def ndvi(dn): r=np.clip(dn[...,0]-NEVOA[0],5,None);n=np.clip(dn[...,3]-55.,5,None)*1.0; return (n-r)/(n+r)
def vivo(r): l=r.mean(-1,keepdims=True); return np.clip(l+(r-l)*1.55,.004,1)*np.array([1.10,.98,.84])   # o ar tira cor da foto; devolve o tom de terra
