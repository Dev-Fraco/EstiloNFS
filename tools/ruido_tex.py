"""gera game/textures/ruido.png: R = fbm, G = ruido simples, periodo de 32 celulas (o mesmo ruido de ruido.gdshaderinc, ja pronto)"""
import os,numpy as np
from PIL import Image
N,P=1024,32; rg=np.random.default_rng(5); base=(np.arange(N)+.5)/N*P
def vn(mul,des):
    m=P*mul; L=rg.random((m,m)); c=base*mul+des; i=np.floor(c).astype(int); f=c-i; f=f*f*(3-2*f); a,b=i%m,(i+1)%m; fx,fy=f[None],f[:,None]
    return (L[np.ix_(a,a)]*(1-fx)+L[np.ix_(a,b)]*fx)*(1-fy)+(L[np.ix_(b,a)]*(1-fx)+L[np.ix_(b,b)]*fx)*fy
g=vn(1,0); f=vn(1,0)*.5+vn(2,.37)*.27+vn(4,.71)*.15+vn(8,.13)*.08
Image.fromarray((np.dstack([f,g,np.zeros_like(f)])*255+.5).astype(np.uint8)).save(os.path.join(os.path.dirname(__file__),'../game/textures/ruido.png'),optimize=True); print('ruido',f.mean(),f.std())
