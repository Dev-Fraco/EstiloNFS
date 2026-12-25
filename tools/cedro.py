"""Acude do Cedro em tamanho real, a partir do contorno do OpenStreetMap e de fotos do lugar.
gerar_mundo.py usa relevo(), mata() e verde(); 'python tools/cedro.py' grava game/models/cedro*.glb e game/data/cedro.json"""
import math,json,os,struct,sys
import numpy as np, shapely
from shapely.geometry import Polygon,LineString,Point
from scipy import ndimage as ndi
AQUI=os.path.dirname(os.path.abspath(__file__)); O=np.array([-5400.,0.,1000.])   # origem das malhas
CRISTA=199.7; AGUA=193.6; PATIO=200.9
# contorno da Barragem Central no OSM (metros do jogo): lado do acude e lado seco
_ext=np.array([(-5460.5,1031.8),(-5455.8,995.5),(-5448.6,967.4),(-5440.2,946.7),(-5425.7,918.6),(-5399.8,882.7),(-5371.1,855.2),(-5337.8,830.3),(-5300.8,812.5),(-5260.6,800.2),(-5225.1,794.1),(-5199.1,791.2),(-5182.1,792.1)])
_int=np.array([(-5451.2,1032.4),(-5447.7,997.),(-5440.9,969.3),(-5433.6,949.7),(-5420.1,922.5),(-5394.5,886.9),(-5366.2,860.2),(-5334.3,835.1),(-5298.1,817.3),(-5259.3,805.8),(-5223.5,800.7),(-5198.1,798.6),(-5179.,800.4)])
def _eixo():
    m=(_ext+_int)/2; t=np.r_[0,np.cumsum(np.hypot(*np.diff(m,axis=0).T))]; from scipy.interpolate import UnivariateSpline as U
    fx,fz=U(t,m[:,0],s=6),U(t,m[:,1],s=6); u=np.linspace(0,t[-1],2001); p=np.column_stack([fx(u),fz(u)]); c=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; s=np.linspace(0,c[-1],int(round(c[-1]/3))+1); return np.column_stack([np.interp(s,c,p[:,0]),np.interp(s,c,p[:,1])]),s
EIXO,ES=_eixo(); COMP=ES[-1]; LINHA=LineString(EIXO)
_t=np.gradient(EIXO,axis=0); _t/=np.hypot(*_t.T)[:,None]; NORMAL=np.column_stack([_t[:,1],-_t[:,0]])   # aponta para o acude
if (NORMAL[len(ES)//2]@(np.array([-5600,600])-EIXO[len(ES)//2]))<0: NORMAL=-NORMAL
def alt(s): return 6.+14.*(1-np.abs(2*np.asarray(s)/COMP-1)**3)      # altura da parede em cada ponto
def ponto(s,r=0.): return np.array([np.interp(s,ES,EIXO[:,0])+r*np.interp(s,ES,NORMAL[:,0]),np.interp(s,ES,EIXO[:,1])+r*np.interp(s,ES,NORMAL[:,1])])
FALADEIRA=Polygon([(-5466.9,1036),(-5483.6,1044.7),(-5497.7,1041.4),(-5505.6,1044.1),(-5513.1,1048.9),(-5512.6,1062.1),(-5517.8,1069),(-5514.5,1084.3),(-5500.8,1097.7),(-5468.2,1096.7),(-5443.6,1093.5),(-5414.1,1088.1),(-5388.9,1086.7),(-5376.8,1078.9),(-5352.9,1068.3),(-5360,1052),(-5380.3,1039.8),(-5412.3,1030),(-5450.5,1027)])
CAMINHO=LineString([(-5422,1165),(-5470,1161),(-5500,1157),(-5510,1150),(-5517.5,1125),(-5527,1104),(-5534,1085),(-5531,1062),(-5521,1044),(-5505,1034),(-5480,1031),(-5456,1030)])
SANGRADOURO=LineString([(-5134,757.3),(-5068.8,715.7)]); MORRO=np.array([-5162.,794.]); TOPO_MORRO=206.4
SUL=LineString([(-5517,1131),(-5561,1210),(-5599,1286),(-5628,1340),(-5646,1372)])
CASAS={ # centro, comprimento, largura, angulo (graus) do cadastro real; tipo
 'galpao1':((-5434.6,1206.),44.,12.,93.1),'galpao2':((-5489.7,1224.2),41.,17.5,2.9),'galpao3':((-5449.9,1229.8),17.,8.,2.6),'casarao1':((-5435.,1147.3),21.,16.,3.6),'casarao2':((-5518.4,1178.8),33.,10.5,113.),
 'casa1':((-5501.6,1128.9),13.,7.,15.4),'casa2':((-5493.5,1019.),14.,10.,178.)}
def pegadas(): return shapely.union_all([shapely.affinity.rotate(shapely.box(c[0]-L/2,c[1]-D/2,c[0]+L/2,c[1]+D/2),a) for c,L,D,a in CASAS.values()]+[Point(MORRO).buffer(33),Point(-5511,1110).buffer(13),LINHA.buffer(9),FALADEIRA.buffer(2)])
import shapely.affinity
_ss=lambda a: (lambda a:a*a*(3-2*a))(np.clip(a,0,1))
def relevo(fx,fz,h,lvl):
    """molda o terreno (malha de 16 m) em volta das obras"""
    k=np.flatnonzero((fx>-6500)&(fx<-4800)&(fz>400)&(fz<1900)); p=shapely.points(fx[k],fz[k]); q=np.column_stack([fx[k],fz[k]]); g=h[k].copy()
    # patio dos casaroes, plano
    pat=Polygon([(-5535,1120),(-5505,1245),(-5420,1245),(-5405,1130),(-5460,1108)]); w=1-_ss(shapely.distance(p,pat)/45); g=g*(1-w)+PATIO*w
    for poly,b,f in((FALADEIRA,199.5,.22),(Point(MORRO).buffer(24),197.5,.12)): d=shapely.distance(p,poly); g=np.where(d<60,np.minimum(g,b+d*f+np.where(d<8,-2.,0)),g)
    # parede: fundo seco de um lado, leito do outro
    s=shapely.line_locate_point(LINHA,p); d=shapely.distance(p,LINHA); i=np.clip(np.round(s/3).astype(int),0,len(ES)-1); lado=((q-EIXO[i])*NORMAL[i]).sum(1); dentro=(s>1)&(s<COMP-1)
    fundo=CRISTA-alt(s)+np.where(lado<0,np.clip(-lado-22,0,None)*.05,0); w=dentro*(1-_ss((d-26)/np.where(lado<0,95,60))); g=g*(1-w)+np.minimum(fundo,np.where(d<26,fundo,g))*w
    # caminho em volta do pedrao ate a crista
    d=shapely.distance(p,CAMINHO); s=shapely.line_locate_point(CAMINHO,p)/CAMINHO.length; seco=~(dentro&(np.abs(lado)<30)&(q[:,0]>-5452)); w=(1-_ss((d-11)/20))*seco; g=g*(1-w)+(PATIO+(CRISTA-.05-PATIO)*_ss(s*1.6-.5))*w
    d=shapely.distance(p,SUL); w=1-_ss((d-9)/14); g=np.where(w>0,g*(1-w)+np.maximum(g,CRISTA+.2)*w,g)
    d=shapely.distance(p,SANGRADOURO); w=1-_ss((d-14)/40); g=g*(1-w)+np.minimum(g,CRISTA-5.5)*w
    # crista de granito ao lado da Galinha (Pedra do Pombo): a rocha entra por cima
    d=np.hypot(q[:,0]+6130,q[:,1]-1435); g=np.where(d<90,np.minimum(g,285+np.clip(d-50,0,None)*.4),g)
    h[k]=g; return h
CENTRO=np.array([-5600.,1250.])
def verde(x,z):
    """0..1: quanto do entorno aparece no verde da epoca de chuva, como nas fotos"""
    return 1-_ss((np.hypot(x-CENTRO[0],z-CENTRO[1])-1300)/900)
def mata(rng,florestas,livre):
    """arvores densas onde o mapa marca mata, mais ralas nas encostas; livre(p) diz onde pode"""
    P=[]
    for g in florestas:
        x0,z0,x1,z1=g.bounds; n=int((x1-x0)*(z1-z0)/16); c=np.column_stack([rng.uniform(x0,x1,n),rng.uniform(z0,z1,n)]); P.append(c[shapely.contains_xy(g,c[:,0],c[:,1])])
    n=26000; c=np.column_stack([rng.uniform(-7000,-4900,n),rng.uniform(500,2500,n)]); P.append(c[rng.random(n)<verde(c[:,0],c[:,1])*.8*(.25+.75*(np.sin(c[:,0]*.021)*np.sin(c[:,1]*.017+1.)>-.15))]); P=np.vstack(P)
    from scipy.spatial import cKDTree
    o=np.ones(len(P),bool)
    for a,b in sorted(cKDTree(P).query_pairs(4.2)):
        if o[a] and o[b]: o[b]=0
    P=P[o]; return P[livre(P)]

def encosta(x,z,rk,sl,ruido):
    """nas fotos os morros sao verdes, com lajes de pedra so nos trechos mais ingremes"""
    v=verde(x,z); return rk*(1-v)+v*np.clip((sl-.62)/.16,0,1)*np.clip((ruido-.42)/.12,0,1)

# ------------------------------------------------------------------ malhas
class Malha:
    def __init__(s): s.d={}
    def tri(s,sup,P,N,UV,C=(1,1,1)):   # listas de triangulos soltos; acerta o sentido pela normal
        P=np.asarray(P,float).reshape(-1,3,3); N=np.asarray(N,float); N=np.broadcast_to(N,(len(P),3,3)) if N.ndim==1 else N.reshape(-1,3,3); UV=np.asarray(UV,float).reshape(-1,3,2); C=np.asarray(C,float); C=np.broadcast_to(C,(len(P),3,3)) if C.ndim==1 else C.reshape(-1,3,3)
        g=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); f=(g*N.mean(1)).sum(1)<0; ix=np.where(f[:,None],[0,2,1],[0,1,2]); r=np.arange(len(P))[:,None]; ok=np.linalg.norm(g,axis=1)>1e-7
        a=s.d.setdefault(sup,[[],[],[],[]]); 
        for l,v in zip(a,(P[r,ix],N[r,ix],UV[r,ix],C[r,ix])): l.append(v[ok].reshape(-1,v.shape[-1]))
    def quad(s,sup,a,b,c,d,n=None,uv=None,C=(1,1,1)):
        a,b,c,d=[np.asarray(v,float) for v in(a,b,c,d)]; n=np.cross(b-a,d-a) if n is None else np.asarray(n,float); n=n/(np.linalg.norm(n)+1e-12)
        if uv is None: L=np.linalg.norm(b-a); H=np.linalg.norm(d-a); uv=((0,0),(L,0),(L,H),(0,H))
        s.tri(sup,[a,b,c,a,c,d],n,[uv[0],uv[1],uv[2],uv[0],uv[2],uv[3]],C)
    def caixa(s,sup,c,ex,ez,ey,C=(1,1,1),faces='xXzZY'):   # centro da base, meios-vetores horizontais, altura
        c,ex,ez=[np.asarray(v,float) for v in(c,ex,ez)]; y=np.array([0,ey,0.]); 
        F={'X':(ex-ez,ex+ez,ex),'x':(-ex+ez,-ex-ez,-ex),'Z':(ex+ez,-ex+ez,ez),'z':(-ex-ez,ex-ez,-ez)}
        for f in faces:
            if f in F: a,b,n=F[f]; s.quad(sup,c+a,c+b,c+b+y,c+a+y,n,None,C)
            else: o=y if f=='Y' else 0*y; s.quad(sup,c-ex-ez+o,c+ex-ez+o,c+ex+ez+o,c-ex+ez+o,(0,1 if f=='Y' else -1,0),None,C)
    def torno(s,sup,c,perfil,n=8,C=(1,1,1),ang=0.):   # perfil: (raio,altura)
        c=np.asarray(c,float); a=ang+np.arange(n+1)*math.tau/n; D=np.column_stack([np.cos(a),0*a,np.sin(a)])
        for (r0,y0),(r1,y1) in zip(perfil,perfil[1:]):
            nn=D*(y1-y0)+np.array([0,r0-r1,0]); nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
            for i in range(n):
                q=[c+D[i]*r0+[0,y0,0],c+D[i+1]*r0+[0,y0,0],c+D[i+1]*r1+[0,y1,0],c+D[i]*r1+[0,y1,0]]; m=[nn[i],nn[i+1],nn[i+1],nn[i]] ; u=[(i/n,y0),((i+1)/n,y0),((i+1)/n,y1),(i/n,y1)]
                for t in((0,1,2),(0,2,3)): s.tri(sup,[q[k] for k in t],[m[k] for k in t],[u[k] for k in t],C)
    def poli(s,sup,pg,M,n,C=(1,1,1),uv=None):   # poligono 2D (com furos) -> mundo por M(u,v)
        if pg.is_empty: return
        for g in shapely.get_parts(pg):
            if g.geom_type!='Polygon' or g.area<1e-5: continue
            T=np.array([t.exterior.coords[:3] for t in shapely.constrained_delaunay_triangles(g).geoms]).reshape(-1,2)
            s.tri(sup,[M(*t) for t in T],n,T if uv is None else [uv(*t) for t in T],C)
def grava(arq,nos):
    """glTF binario: nos={nome:Malha}; cada superficie vira um material com o nome dela"""
    B=bytearray();V=[];A=[];mats=[];ms=[];ns=[]
    def add(a,tp,ct,mm=False):
        V.append({'buffer':0,'byteOffset':len(B),'byteLength':a.nbytes}); B.extend(a.tobytes()); B.extend(b'\0'*(-len(B)%4)); d={'bufferView':len(V)-1,'componentType':ct,'count':len(a),'type':tp}
        if mm: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
        A.append(d); return len(A)-1
    tot=0
    for nome,m in nos.items():
        pr=[]
        for sup,(P,N,UV,C) in m.d.items():
            P=np.vstack(P)-O;N=np.vstack(N);UV=np.vstack(UV);C=np.vstack(C); X=np.column_stack([P,N,UV,C]).astype('f4'); K=np.round(X*[1e3]*1).astype('i8') if 0 else np.round(X*1000).astype('i8'); _,i,inv=np.unique(K,axis=0,return_index=True,return_inverse=True); X=X[i]; tot+=len(inv)//3
            if sup not in mats: mats.append(sup)
            nn=X[:,3:6]; nn=nn/(np.linalg.norm(nn,axis=1)[:,None]+1e-9); c4=np.column_stack([X[:,8:11],np.ones(len(X))]).astype('f4')
            pr.append({'attributes':{'POSITION':add(X[:,:3].copy(),'VEC3',5126,True),'NORMAL':add(nn.astype('f4'),'VEC3',5126),'TEXCOORD_0':add(X[:,6:8].copy(),'VEC2',5126),'COLOR_0':add(c4,'VEC4',5126)},'indices':add(inv.ravel().astype('u4'),'SCALAR',5125),'material':mats.index(sup)})
        ms.append({'name':nome,'primitives':pr}); ns.append({'name':nome,'mesh':len(ms)-1})
    J=json.dumps({'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':list(range(len(ns)))}],'nodes':ns,'meshes':ms,'materials':[{'name':m,'pbrMetallicRoughness':{}} for m in mats],'accessors':A,'bufferViews':V,'buffers':[{'byteLength':len(B)}]}).encode(); J+=b' '*(-len(J)%4)
    open(arq,'wb').write(struct.pack('<4sIIII',b'glTF',2,28+len(J)+len(B),len(J),0x4E4F534A)+J+struct.pack('<II',len(B),0x004E4942)+B); print(os.path.basename(arq),tot,'triangulos',round(len(B)/1e6,2),'MB')

# ------------------------------------------------------------------ barragem
def barragem(m,det):
    n=len(ES); W=lambda i,r,y: np.array([EIXO[i,0]+NORMAL[i,0]*r,y,EIXO[i,1]+NORMAL[i,1]*r]); N3=np.column_stack([NORMAL[:,0],0*ES,NORMAL[:,1]])
    def fita(sup,perf,suave=True,C=(1,1,1)):   # perfil por ponto: lista de (r,y); normais suaves ao longo do arco
        pf=[perf(i) for i in range(n)]; k=len(pf[0]); acc=np.zeros((n,k))
        for i in range(n):
            for j in range(1,k): acc[i,j]=acc[i,j-1]+math.dist(pf[i][j],pf[i][j-1])
        for j in range(k-1):
            for i in range(n-1):
                nn=[]
                for q in(i,i+1): dr=pf[q][j+1][0]-pf[q][j][0]; dy=pf[q][j+1][1]-pf[q][j][1]; v=N3[q]*(-dy)+np.array([0,dr,0]); v=v/(np.linalg.norm(v)+1e-9); nn.append(-v if sup_dir(pf[q][j],pf[q][j+1]) else v)
                a,b,c,d=W(i,*pf[i][j]),W(i+1,*pf[i+1][j]),W(i+1,*pf[i+1][j+1]),W(i,*pf[i][j+1]); ua,ub=(ES[i],acc[i,j]),(ES[i+1],acc[i+1,j]); uc,ud=(ES[i+1],acc[i+1,j+1]),(ES[i],acc[i,j+1])
                m.tri(sup,[a,b,c,a,c,d],[nn[0],nn[1],nn[1],nn[0],nn[1],nn[0]],[ua,ub,uc,ua,uc,ud],C)
    sup_dir=lambda a,b: False
    y=CRISTA; h=alt(ES)
    # perfis sempre de cima para baixo no lado do acude (+) e de baixo para cima no lado seco (-)
    fita('piso',lambda i:[(-2.0,y),(1.72,y)])
    fita('capa',lambda i:[(1.72,y),(1.72,y+.10),(2.42,y+.10),(2.42,y-.85),(2.12,y-.85)])
    fita('agua_pedra',lambda i:[(2.12,y-.85),(2.12+.05*h[i],y-h[i]*.5),(2.12+.14*h[i],y-h[i]-1.5)])
    fita('capa',lambda i:[(-2.0,y-.42),(-2.45,y-.42),(-2.45,y+.08),(-2.0,y+.08),(-2.0,y)])
    ND=16
    def seco(i):
        r=[];H=h[i]+1.5-.42; dy=1.25
        for q in range(ND,-1,-1):
            yb=min(q*dy,H); rr=-2.0-.27*(q); r+=[(rr-.25,y-.42-min((q+1)*dy,H)),(rr-.09,y-.42-yb)] if q else [(-2.05,y-.42-min(dy,H)),(-2.0,y-.42)]
        return r
    fita('seco',seco)
    # dentes de pedra sob a borda, lado seco
    for s in np.arange(1.,COMP-1,.95):
        c=ponto(s,-2.22); i=int(round(s/3)); e=N3[i]; t=np.array([-e[2],0,e[0]]); m.caixa('capa',(c[0],y-1.05,c[1]),t*.24,e*.2,.64,(.8,.8,.8),'xXzy')
    # pontas: patamar que encosta no pedrao e no morro
    for s,dr in((0,-1),(COMP,1)):
        i=0 if s==0 else n-1; e=N3[i]; t=np.array([_t[i,0],0,_t[i,1]])*dr; c=np.array([EIXO[i,0],y-7,EIXO[i,1]])+t*4.; m.caixa('capa',c,t*4.2,e*2.6,7.-.0,(1,1,1)); m.quad('piso',*[c+[0,7.02,0]+a*t*4.2+b*e*2.6 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))],n=(0,1,0))
    # largo de entrada, por onde o carro vira do caminho para a crista: piso, rampas e mureta do lado seco
    q=y+.10; x0,x1,z0,z1=-5470.,-5457.2,1016.5,1037.; m.caixa('capa',((x0+x1)/2,y-6,(z0+z1)/2),((x1-x0)/2,0,0),(0,0,(z1-z0)/2),6.09); m.quad('piso',(x0,q,z0),(x1,q,z0),(x1,q,z1),(x0,q,z1),(0,1,0)); m.quad('piso',(x0-4,y-.35,z0),(x0,q,z0),(x0,q,z1),(x0-4,y-.35,z1),(-.1,1,0))
    for i in range(0,5): a,b=W(i,3.2,q),W(i+1,3.2,q); c,d=W(i+1,.6,y),W(i,.6,y); m.quad('piso',a,b,c,d,(0,1,0))
    i=0; e=N3[0]; t=-np.array([_t[0,0],0,_t[0,1]]); c=np.array([EIXO[0,0],y,EIXO[0,1]]); m.caixa('capa',c+t*4.2-e*2.42,t*4.3,e*.2,.95); m.caixa('capa',c+t*8.2-e*.2,t*.2,e*2.4,.95)
    # torre das comportas
    s=float(shapely.line_locate_point(LINHA,Point(-5443,956))); i=int(round(s/3)); e=N3[i]; t=np.array([-e[2],0,e[0]]); c=ponto(s,0); c=np.array([c[0],0,c[1]]); base=y-alt(s)-1.5
    m.caixa('torre',c+e*4.3+[0,base,0],t*1.75,e*2.5,y+.1-base); m.caixa('capa',c+e*4.35+[0,y+.1,0],t*2.0,e*2.75,.28,(1,1,1),'xXzZYy'); m.caixa('capa',c+e*4.35+[0,y-1.1,0],t*1.9,e*2.62,.25,(1,1,1),'xXzZYy')
    m.caixa('torre',c+e*7.6+[0,base,0],t*2.3,e*2.2,AGUA+2.2-base); m.caixa('capa',c+e*7.6+[0,AGUA+2.2,0],t*2.45,e*2.35,.25,(1,1,1),'xXzZYy')
    for lado in(-1,1):
        f=c+t*lado*1.78; m.quad('madeira_azul',f+e*3.6+[0,y-5.2,0],f+e*4.9+[0,y-5.2,0],f+e*4.9+[0,y-3.4,0],f+e*3.6+[0,y-3.4,0],t*lado,((0,0),(1,0),(1,1),(0,1))); m.caixa('ferro',f+e*4.25+[0,y-9,0],t*.05,e*.05,8.)
    for a in np.linspace(-1.8,1.8,5):
        for b in(6.9,): m.torno('prata',c+t*a+e*b+[0,y+.38,0],[(.05,0),(.05,1.0)],5)
    for b in(3.6,5.2):
        for a in(-1.8,1.8): m.torno('prata',c+t*a+e*b+[0,y+.38,0],[(.05,0),(.05,1.0)],5)
    for yy in(.72,1.36): m.caixa('prata',c+e*6.9+[0,y+yy,0],t*1.85,e*.035,.06,(1,1,1),'zZYy'); [m.caixa('prata',c+t*a+e*5.0+[0,y+yy,0],t*.035,e*1.9,.06,(1,1,1),'xXYy') for a in(-1.8,1.8)]
    # 83 colunas com correntes, lado do acude
    sc=np.linspace(17.,COMP-2,83); torre_s=s; topo=[]
    for k,s_ in enumerate(sc):
        p=ponto(s_,2.06); i=int(round(s_/3)); a=math.atan2(N3[i][2],N3[i][0])+math.pi/4; q=np.array([p[0],y+.1,p[1]])
        det.torno('coluna',q,[(.36,0),(.36,.13),(.27,.18)],4,ang=a); det.torno('coluna',q,[(.25,.16),(.15,.36),(.13,.50),(.24,.76),(.27,.80),(.27,.87),(.18,.90)],8,ang=a); det.torno('coluna',q,[(.18,.90),(.21,.98),(.15,1.10),(.0,1.17)],8,ang=a); topo.append(q+[0,.74,0])
    for a,b in zip(topo,topo[1:]):
        if abs(np.linalg.norm(b-a))>9: continue
        L=[a+(b-a)*f-np.array([0,.34*4*f*(1-f),0]) for f in np.linspace(0,1,9)]; d=(b-a)/np.linalg.norm(b-a); lat=np.cross(d,[0,1,0])
        for u,v in zip(L,L[1:]):
            for w in(lat*.022,np.array([0,.022,0])): x=np.linalg.norm(u-a); det.quad('corrente',u-w,v-w,v+w,u+w,np.cross(d,w)+1e-6,((x,0),(x+.6,0),(x+.6,1),(x,1)))
    # gradil: painel vazado (textura) + balaustres com bola em instancias
    G=[]; S=np.arange(0,COMP+.01,2.)
    for a,b in zip(S,S[1:]): p,q=ponto(a,-2.2),ponto(b,-2.2); det.quad('grade',(p[0],y+.08,p[1]),(q[0],y+.08,q[1]),(q[0],y+1.12,q[1]),(p[0],y+1.12,p[1]),None,((a/.8,1),(b/.8,1),(b/.8,0),(a/.8,0)))
    for s_ in np.arange(.2,COMP,.4): p=ponto(s_,-2.2); i=min(int(round(s_/3)),n-1); G.append([round(p[0]-O[0],3),round(y+.08,3),round(p[1]-O[2],3),round(math.atan2(NORMAL[i,0],NORMAL[i,1]),3)])
    # postes finos com luminaria de LED, junto ao gradil
    L=[]
    for k,s_ in enumerate(np.arange(12.,COMP-6,27.)):
        p=ponto(s_,-1.85); i=int(round(s_/3)); e=N3[i]; q=np.array([p[0],y,p[1]]); m.torno('poste',q,[(.09,0),(.06,7.2)],6); d=e*1.5+np.array([0,.45,0]); lat=np.array([-e[2],0,e[0]])*.03
        m.quad('poste',q+[0,7.1,0]-lat,q+[0,7.1,0]+lat,q+[0,7.1,0]+d+lat,q+[0,7.1,0]+d-lat,(0,1,0)); m.quad('poste',q+[0,7.1,0]-lat,q+[0,7.1,0]+lat,q+[0,7.1,0]+d+lat,q+[0,7.1,0]+d-lat,(0,-1,0)); c=q+[0,7.5,0]+e*1.8; t=np.array([-e[2],0,e[0]]); m.caixa('poste',c,e*.38,t*.14,.07); m.caixa('lampada',c-[0,.015,0],e*.3,t*.10,.012,(1,1,1),'y'); L.append([round(float(v),2) for v in(c-O)])
    return G,L
def muro(m):
    """barreira so de colisao: o carro raspa na grade em vez de voar por cima"""
    for r,h,i0 in((-2.05,3.2,0),(1.80,1.6,5)):
        for i in range(i0,len(ES)-1): p,q=[EIXO[k]+NORMAL[k]*r for k in(i,i+1)]; m.quad('muro',(p[0],CRISTA-.4,p[1]),(q[0],CRISTA-.4,q[1]),(q[0],CRISTA+h,q[1]),(p[0],CRISTA+h,p[1]))
    for x0,z0,x1,z1 in((-5450.9,1031,-5452.8,1041),):m.quad('muro',(x0,CRISTA-.4,z0),(x1,CRISTA-.4,z1),(x1,CRISTA+3.2,z1),(x0,CRISTA+3.2,z0))
def sangradouro(m):
    a,b=[np.array([p[0],0,p[1]]) for p in SANGRADOURO.coords]; t=(b-a)/np.linalg.norm(b-a); e=np.array([-t[2],0,t[0]]); c=(a+b)/2; L=np.linalg.norm(b-a)/2; m.caixa('torre',c+[0,CRISTA-9,0],t*L,e*1.3,6.6); m.caixa('capa',c+[0,CRISTA-2.4,0],t*(L+.1),e*1.5,.35,(1,1,1),'xXzZYy')
    for s in(-1,1): m.caixa('torre',c+t*s*(L+1.2)+[0,CRISTA-9,0],t*1.3,e*2.2,9.6)
    for k in range(9): m.caixa('torre',c+t*L*(k/4-1)*.98+[0,CRISTA-9,0],t*.6,e*2.4,5.8)

# ------------------------------------------------------------------ casaroes
def abre(tp,x,w,h,sill=0.,arco=True):
    if not arco: return tp,shapely.box(x-w/2,sill,x+w/2,sill+h)
    r=w/2; f=.62; a=np.linspace(0,math.pi,9); return tp,Polygon([(x-r,sill),(x+r,sill)]+[(x+r*math.cos(q),sill+h-r*f+r*f*math.sin(q)) for q in a])
def parede(m,sup,a,b,n,contorno,vaos,mad,C=(1,1,1),mold='cantaria',esp=.28,u0=0.):
    a,b,n=[np.asarray(v,float) for v in(a,b,n)]; t=(b-a)/np.linalg.norm(b-a); M=lambda w:(lambda u,v:a+t*u+np.array([0,v,0])+n*w); pg=contorno
    for _,v in vaos: pg=pg.difference(v)
    m.poli(sup,pg,M(0),n,C,lambda u,v:(u+u0,v))
    for tp,v in vaos:
        x0,y0,x1,y1=v.bounds; c=np.array(v.exterior.coords)[:-1]; cen=c.mean(0)
        for p,q in zip(c,np.roll(c,-1,0)):
            d=np.array([-(q-p)[1],(q-p)[0]]); d=d if d@(cen-(p+q)/2)>0 else -d; m.quad(mold,M(0)(*p),M(0)(*q),M(-esp)(*q),M(-esp)(*p),t*d[0]+np.array([0,d[1],0]),None,(.85,.85,.85))
        if tp!='vazio': m.poli(mad,v,M(-esp),n,(1,1,1) if tp=='porta' else (.9,1.,1.),lambda u,v_:((u-x0)/(x1-x0),(v_-y0)/(y1-y0)))
        anel=v.buffer(.17,join_style=2).difference(v)
        if tp!='janela': anel=anel.intersection(shapely.box(x0-1,0,x1+1,99))
        m.poli(mold,anel,M(.06),n); f=v.buffer(.17,join_style=2).exterior; c=np.array(f.coords)
        for p,q in zip(c,c[1:]):
            d=(p+q)/2-cen; m.quad(mold,M(0)(*p),M(0)(*q),M(.06)(*q),M(.06)(*p),t*d[0]+np.array([0,d[1],0]))
def telhado(m,c,u,w,L,D,y0,sobe,aguas=2,beiral=.55,C=(1,1,1)):
    """u,w: eixos unitarios; L ao longo da cumeeira"""
    k=sobe/(D/2); l,d=L/2+(beiral if aguas==4 else 0),D/2+beiral; yb=y0-beiral*k; P=lambda a,b,y:c+u*a+w*b+np.array([0,y,0]); r=max(L/2-D/2*(1 if aguas==4 else 0),0) if aguas==4 else l; yt=y0+sobe; esp=.12
    for s in(-1,1):
        n=w*s*k+np.array([0,1,0]); H=math.hypot(d,yt-yb); m.quad('telha',P(-l,s*d,yb),P(l,s*d,yb),P(r,0,yt),P(-r,0,yt),n,((-l,H),(l,H),(r,0),(-r,0)),C); m.quad('madeira',P(-l,s*d,yb-esp),P(l,s*d,yb-esp),P(l,s*d,yb),P(-l,s*d,yb),w*s,None,(.8,.7,.6)); m.quad('madeira',P(-l,s*d,yb-esp),P(l,s*d,yb-esp),P(r,0,yt-esp),P(-r,0,yt-esp),-n,None,(.6,.5,.45))
        if aguas==4: k2=sobe/(l-r); n=u*s*k2+np.array([0,1,0]); H=math.hypot(l-r,yt-yb); m.quad('telha',P(s*l,-d,yb),P(s*l,d,yb),P(s*r,0,yt),P(s*r,0,yt),n,((-d,H),(d,H),(0,0),(0,0)),C); m.quad('madeira',P(s*l,-d,yb-esp),P(s*l,d,yb-esp),P(s*l,d,yb),P(s*l,-d,yb),u*s,None,(.8,.7,.6))
    m.caixa('telha',P(0,0,yt-.03),u*(r+.05),w*.13,.13,(.9,.9,.9))
def pinaculo(m,p,sup='caiado',e=1.):
    m.torno(sup,p,[(.30*e,0),(.30*e,.22*e),(.16*e,.30*e),(.12*e,.5*e),(.2*e,.62*e),(.2*e,.7*e),(.12*e,.78*e),(.17*e,.95*e),(.10*e,1.12*e),(0,1.25*e)],8)
def eixos(a): a=math.radians(a); u=np.array([math.cos(a),0,math.sin(a)]); return u,np.array([-u[2],0,u[0]])
def predio(m,c,L,D,ang,y,hp,sobe,sup,mad,vl,vd,oitao='duas',C=(1,1,1),alp=(),mold='cantaria',CT=(1,1,1),fund=2.5):
    """vl: vaos dos lados compridos, vd: vaos das pontas; oitao: duas | quatro | coroa"""
    u,w=eixos(ang); c=np.array([c[0],y,c[1]]); 
    for s in(-1,1):
        for (e1,e2,LL,DD,vv,ponta) in((u,w*s,L,D,vl[(s+1)//2],False),(w,u*s,D,L,vd[(s+1)//2],True)):
            a=c-e1*LL/2+e2*DD/2; b=c+e1*LL/2+e2*DD/2; ct=shapely.box(0,-fund,LL,hp)
            if ponta and oitao=='duas': ct=ct.union(Polygon([(0,hp-.01),(LL,hp-.01),(LL/2,hp+sobe)]))
            if ponta and oitao in('coroa','empena'):
                q=.55; ct=ct.union(Polygon([(0,hp-.01),(LL,hp-.01),(LL,hp+q),(LL*.80,hp+q+sobe*.22),(LL*.72,hp+q+sobe*.62),(LL/2,hp+q+sobe),(LL*.28,hp+q+sobe*.62),(LL*.20,hp+q+sobe*.22),(0,hp+q)]))
            parede(m,sup,a,b,e2,ct,[abre(*v) for v in vv],mad,C,mold,u0=17.*s+(40 if ponta else 0))
            m.poli('cantaria',shapely.box(-.05,-fund,LL+.05,.45).difference(shapely.union_all([abre(*v)[1].buffer(.17,join_style=2) for v in vv] or [Point(0,-99)])),lambda p,q,a=a,e1=e1,e2=e2:a+e1*p+e2*.08+np.array([0,q,0]),e2,(.8,.78,.75))
            if not(ponta) or oitao=='quatro': m.poli(mold,shapely.box(0,hp-.28,LL,hp),lambda p,q,a=a,e1=e1,e2=e2:a+e1*p+e2*.10+np.array([0,q,0]),e2); m.quad(mold,a+[0,hp-.28,0],b+[0,hp-.28,0],b+e2*.1+[0,hp-.28,0],a+e2*.1+[0,hp-.28,0],(0,-1,0))
            if ponta and oitao in('coroa','empena'):   # parapeito com espessura, capeado, e pinaculos
                X=[(0,hp+q),(LL*.20,hp+q+sobe*.22),(LL*.28,hp+q+sobe*.62),(LL/2,hp+q+sobe),(LL*.72,hp+q+sobe*.62),(LL*.80,hp+q+sobe*.22),(LL,hp+q)]; T=lambda p,z,a=a,e1=e1,e2=e2:a+e1*p[0]+e2*z+np.array([0,p[1],0])
                m.poli(sup,ct.intersection(shapely.box(0,hp-1,LL,99)),lambda p,q_,T=T:T((p,q_),-.42),-e2,C)
                for p1,p2 in zip(X,X[1:]): v=(p2[0]-p1[0],p2[1]-p1[1]); nn=np.array([0,v[0],0])-e1*v[1]; g=lambda p,o:(p[0],p[1]+o); m.quad('caiado',T(g(p1,.12),.12),T(g(p2,.12),.12),T(g(p2,.12),-.52),T(g(p1,.12),-.52),nn); m.quad('caiado',T(p1,.12),T(p2,.12),T(g(p2,.12),.12),T(g(p1,.12),.12),e2); m.quad('caiado',T(p1,-.52),T(p2,-.52),T(g(p2,.12),-.52),T(g(p1,.12),-.52),-e2)
                if oitao=='coroa':
                    for p,e in zip(X,(1.1,.8,.8,1.35,.8,.8,1.1)): pinaculo(m,T((p[0],p[1]+.1),-.2),e=e)
    telhado(m,c,u,w,L-(.9 if oitao in('coroa','empena') else 0)+(1.0 if oitao=='duas' else 0),D,hp,sobe,4 if oitao=='quatro' else 2,C=CT)
    for lado,prof in alp:   # alpendre: telhado de uma agua com colunas de alvenaria
        e1,e2,LL,DD={'w':(u,w,L,D),'-w':(u,-w,L,D),'u':(w,u,D,L),'-u':(w,-u,D,L)}[lado]; a=c+e2*DD/2; y1,y0_=hp-.35,hp-.35-prof*.32; l=LL/2+.3; n=e2*.32+np.array([0,1,0]); H=math.hypot(prof+.4,y1-y0_); Q=lambda s,d,yy:a+e1*s+e2*d+np.array([0,yy,0])
        m.quad('telha',Q(-l,prof+.4,y0_-.13),Q(l,prof+.4,y0_-.13),Q(l,0,y1),Q(-l,0,y1),n,((-l,H),(l,H),(l,0),(-l,0)),CT); m.quad('madeira',Q(-l,prof+.4,y0_-.25),Q(l,prof+.4,y0_-.25),Q(l,0,y1-.12),Q(-l,0,y1-.12),-n,None,(.6,.5,.45)); m.quad('madeira',Q(-l,prof+.4,y0_-.25),Q(l,prof+.4,y0_-.25),Q(l,prof+.4,y0_-.13),Q(-l,prof+.4,y0_-.13),e2,None,(.8,.7,.6))
        nc=max(3,int(round(LL/3.2))+1); m.caixa('capa',a+e2*prof/2+[0,-fund,0],e1*(LL/2+.15),e2*(prof/2+.1),fund+.12)
        for k in range(nc): p=Q(-LL/2+.2+(LL-.4)*k/(nc-1),prof-.1,.1); m.caixa(sup if sup!='galpao' else 'caiado',p,e1*.17,e2*.17,y0_-.35,C); m.caixa(mold,p+[0,y0_-.42,0],e1*.25,e2*.25,.16)
        m.caixa('madeira',Q(0,prof-.1,y0_-.28),e1*(LL/2),e2*.09,.16,(.6,.5,.45),'xXzZy')
def fileira(L,n,w,h,sill=0.,tp='janela',porta=()): return [(('porta',(k+.5)*L/n,w*1.15,2.75,0.) if k in porta else (tp,(k+.5)*L/n,w,h,sill)) for k in range(n)]
def rancho(m,c,L,D,ang,y,sup,h,mureta=False):
    """galpao aberto de bar: esteios de madeira, telha de barro e mureta"""
    u,w=eixos(ang); c=np.array([c[0],y,c[1]]); telhado(m,c,u,w,L,D,h,D*.2,4 if mureta else 2,.7); m.caixa('capa',c-[0,2.5,0],u*(L/2+.3),w*(D/2+.3),2.6); n=max(3,round(L/3)+1)
    for s in(-1,1):
        for k in range(n): m.caixa('madeira' if mureta else sup,c+u*((k/(n-1)-.5)*(L-.3))+w*s*(D/2-.15),u*.11,w*.11,h+.05,(.7,.6,.5) if mureta else (1,1,1))
        if mureta: m.caixa(sup,c+w*s*(D/2-.15)+[0,.1,0],u*L/2,w*.09,.95); m.caixa(sup,c+u*s*(L/2-.1)+[0,.1,0],u*.09,w*(D/2-(.9 if s>0 else 0)),.95)
    for k in range(int(L//3)):   # mesas
        for s in(-1,1): t=c+u*((k+.7)*3-L/2)+w*s*D*.22; m.caixa('madeira',t+[0,.78,0],u*.45,w*.45,.05); m.caixa('madeira',t+[0,.1,0],u*.05,w*.05,.7)
    if not mureta: e=c-w*(D/2-.1); m.caixa(sup,e+[0,.1,0],u*L/2,w*.1,h-.1)
def chale(m,c,L,D,ang,y):
    """Chale da Comissao: amarelo, molduras e cunhais brancos, folhas verdes de veneziana, platibanda com vasos e frontao em volutas"""
    u,w=eixos(ang); c=np.array([c[0],y,c[1]]); hp=4.4; pb=1.05; am,br,ve='amarelo','caiado','madeira_verde'
    for s in(-1,1):
        for e1,e2,LL,DD,ponta in((u,w*s,L,D,False),(w,u*s,D,L,True)):
            a=c-e1*LL/2+e2*DD/2; b=c+e1*LL/2+e2*DD/2; T=lambda p,q,z=0.,a=a,e1=e1,e2=e2:a+e1*p+e2*z+np.array([0,q,0]); ct=shapely.box(0,-2.5,LL,hp+pb); n=3 if ponta else 6; xs=[(k+.5)*LL/n for k in range(n)]
            vv=[abre('porta',x,1.15,2.9) if not(ponta) and k in(1,4) else abre('janela',x,1.05,2.45,.45) for k,x in enumerate(xs) if not(ponta and k==1)]; parede(m,am,a,b,e2,ct,vv,ve,mold=br); fu=shapely.union_all([v[1].buffer(.2,join_style=2) for v in vv])
            for y0,y1,z in((-2.5,.38,.09),(2.35,2.62,.05),(hp-.42,hp-.30,.10),(hp-.16,hp+.02,.20),(hp+.02,hp+.12,.30),(hp+pb-.16,hp+pb,.14)):   # embasamento, faixa e cornijas
                f=shapely.box(-z,y0,LL+z,y1); f=f.difference(fu) if y0<3 else f; m.poli(br,f,lambda p,q,z=z:T(p,q,z),e2)
                if y0>=2: m.quad(br,T(-z,y0,0),T(LL+z,y0,0),T(LL+z,y0,z),T(-z,y0,z),(0,-1,0)); m.quad(br,T(-z,y1,0),T(LL+z,y1,0),T(LL+z,y1,z),T(-z,y1,z),(0,1,0))
            m.quad(br,T(0,hp+pb,.14),T(LL,hp+pb,.14),T(LL,hp+pb,-.35),T(0,hp+pb,-.35),(0,1,0)); m.quad(am,T(0,hp-.2,-.35),T(LL,hp-.2,-.35),T(LL,hp+pb,-.35),T(0,hp+pb,-.35),-e2)
            for x in(.32,LL-.32): m.caixa(br,T(x,-2.5,.0),e1*.36,e2*.13,hp+pb+2.62)
            m.torno(br,T(0,hp+pb+.1,-.1),[(.34,0),(.34,.15),(.15,.22),(.13,.42),(.34,.62),(.42,.80),(.40,.88),(.20,.95),(.12,1.08),(0,1.12)],10)
            if ponta:   # corpo central saliente com a porta, cunhais denteados e frontao
                x0,x1,z=LL/2-1.65,LL/2+1.65,.55; po=[abre('porta',1.65,1.3,3.05)]; parede(m,am,T(x0,0,z),T(x1,0,z),e2,shapely.box(0,-2.5,3.3,hp+pb),po,ve,mold=br)
                for x,d in((x0,-1),(x1,1)):
                    m.quad(am,T(x,-2.5,0),T(x,-2.5,z),T(x,hp+pb,z),T(x,hp+pb,0),e1*d)
                    for k in range(10): r=.30 if k%2 else .20; m.caixa(br,T(x-d*(r-.05),.42+k*.40,z-.1),e1*r,e2*.16,.34)
                    m.caixa(br,T(x-d*.24,hp+.1,z-.1),e1*.28,e2*.18,pb+.12); m.torno(br,T(x-d*.24,hp+pb+.2,z-.1),[(.28,0),(.28,.12),(.13,.18),(.11,.36),(.30,.55),(.36,.7),(.17,.82),(0,.98)],10)
                for y0,y1,q in((hp-.16,hp+.02,.20),(hp+.02,hp+.12,.30),(hp+pb-.16,hp+pb,.14)): m.caixa(br,T(LL/2,y0,z/2),e1*(1.65+q),e2*(z/2+q),y1-y0)
                P0=Point(LL/2,hp+pb+.05); fr=shapely.affinity.scale(P0.buffer(1.),1.25,.95).intersection(shapely.box(0,hp+pb-.02,LL,99)).difference(shapely.affinity.translate(P0,0,.62).buffer(.36)).difference(shapely.box(LL/2-.2,hp+pb+.6,LL/2+.2,99)); m.poli(br,fr,lambda p,q:T(p,q,z+.05),e2); m.poli(br,fr,lambda p,q:T(p,q,z-.25),-e2)
                for g in shapely.get_parts(fr):
                    X=np.array(g.exterior.coords)
                    for p,q in zip(X,X[1:]): d=np.array([-(q-p)[1],(q-p)[0]]); d=-d if g.contains(Point((p+q)/2+d/max(np.hypot(*d),1e-6)*.01)) else d; m.quad(br,T(*p,z+.05),T(*q,z+.05),T(*q,z-.25),T(*p,z-.25),e1*d[0]+np.array([0,d[1],0]))
                for k in range(3): m.caixa('capa',T(LL/2,-2.5,z+.25+.32*(2-k)/1),e1*(2.4-.3*k),e2*.35,2.5-.36+.17*k)
    m.caixa('cantaria',c+[0,hp-.25,0],u*(L/2-.3),w*(D/2-.3),.12,(1,1,1),'Y')
def casaroes(m):
    P=PATIO; G=lambda k:(CASAS[k][0],CASAS[k][1],CASAS[k][2],CASAS[k][3])
    # galpoes de pedra das oficinas e do almoxarifado da obra (1890-1906)
    c,L,D,a=G('galpao1'); por=[('porta',D/2,3.0,3.7),('janela',D*.18,1.2,2.2,1.4),('janela',D*.82,1.2,2.2,1.4),('janela',D/2,1.5,1.5,5.2)]; predio(m,c,L,D,a,P,5.2,3.3,'galpao','madeira',[fileira(L,11,1.35,2.5,1.2,porta=(5,)),fileira(L,11,1.35,2.5,1.2,porta=(2,8))],[por,por],'empena',CT=(.72,.66,.62))
    c,L,D,a=G('galpao2'); por=[('porta',D/2,3.2,3.9),('porta',D*.2,1.6,2.8),('porta',D*.8,1.6,2.8),('janela',D/2,1.6,1.6,5.5)]; predio(m,c,L,D,a,P,4.9,4.2,'galpao','madeira',[fileira(L,10,1.4,2.4,1.2,porta=(4,5)),fileira(L,10,1.4,2.4,1.2,porta=(1,8))],[por,por],'empena',CT=(.62,.56,.52))
    c,L,D,a=G('galpao3'); predio(m,c,L,D,a,P,3.8,2.0,'galpao','madeira',[fileira(L,5,1.2,1.9,1.1,porta=(2,)),fileira(L,5,1.2,1.9,1.1)],[[('porta',D/2,1.6,2.6)],[('janela',D/2,1.2,1.8,1.1)]],'duas',CT=(.7,.62,.58))
    # casaroes de moradia dos engenheiros: alvenaria caiada, alpendre e telha de barro
    c,L,D,a=G('casarao1'); fr=fileira(L,7,1.1,2.1,.9,porta=(1,3,5)); la=fileira(D,5,1.1,2.1,.9); predio(m,c,L,D,a,P+.6,4.3,3.0,'ocre','madeira_azul',[fr,fr],[la,la],'quatro',alp=(('-w',2.8),('w',2.8)),mold='caiado')
    c,L,D,a=G('casarao2'); fr=fileira(L,11,1.05,2.1,.9,porta=(2,5,8)); la=fileira(D,3,1.1,2.1,.9); predio(m,c,L,D,a,P+.5,4.2,2.6,'caiado','madeira_azul',[fr,fr],[la,la],'quatro',alp=(('-w',3.0),),mold='ocre')
    # Peixada Recanto (amarela de barra vermelha) e Boteco Meu Sertao (aberto, mureta de tijolo), como nas fotos de 2025
    c,L,D,a=G('casa1'); y=P+.3; predio(m,c,L,D,a,y,3.0,1.2,'amarelo','madeira',[[v+(() if v[0]=='porta' and 0 else (False,)) for v in fileira(L,4,1.5,1.3,1.1,porta=(2,))],[v+(False,) for v in fileira(L,4,1.5,1.3,1.1,porta=(1,))]],[[('janela',D/2,2.4,1.3,1.1,False)]]*2,'duas',mold='caiado'); u,w=eixos(a); q=np.array([c[0],y,c[1]])
    for s in(-1,1): m.caixa('vermelho',q+w*s*(D/2+.03)+[0,.75,0],u*(L/2+.05),w*.03,.32); m.caixa('vermelho',q+u*s*(L/2+.03)+[0,.75,0],u*.03,w*(D/2+.05),.32)
    rancho(m,(-5514.,1111.),15.,5.,65.7,P-.1,'amarelo',2.3)
    c,L,D,a=G('casa2'); rancho(m,c,L,D,a,CRISTA-.6,'terracota',2.7,True)
    # antigo chale da administracao, no alto do morro da ponta da barragem (hoje restaurante): fachada em coroa com pinaculos
    y=TOPO_MORRO; chale(m,(-5167.6,790.6),18.,9.,128.9-180,y+.35)
    def quiosque(c,r,n,y,az):
        q=np.array([c[0],y,c[1]]); m.torno('capa',q-[0,3,0],[(r+.3,0),(r+.3,3.15),(0,3.16)],n)
        for k in range(n): a=k*math.tau/n; m.torno('caiado',q+[math.cos(a)*r*.9,.1,math.sin(a)*r*.9],[(.14,0),(.12,2.5)],6)
        A=np.arange(n+1)*math.tau/n; R=r+.7
        for k in range(n):
            a,b=[q+np.array([math.cos(x)*R,2.4,math.sin(x)*R]) for x in A[k:k+2]]; t=q+[0,2.4+r*.62,0]; nn=np.cross(b-a,t-a); nn=nn if nn[1]>0 else -nn; w=np.linalg.norm(b-a)/2; H=np.linalg.norm(t-(a+b)/2); m.tri('telha',[a,b,t],nn/np.linalg.norm(nn),[(-w,H),(w,H),(0,0)]); m.tri('madeira',[a,b,t],-nn/np.linalg.norm(nn),[(-w,H),(w,H),(0,0)],(.6,.5,.45))
        if az: m.torno('azul',q+[0,.1,0],[(.95,0),(1.05,1.1),(1.05,1.2),(0,1.35)],12)
    quiosque((-5153.,797.),2.6,8,y,True); u,w=eixos(35.); c=np.array([-5148.,y-.7,806.]); telhado(m,c,u,w,7.,5.,2.7,1.2,2,.4); m.caixa('capa',c-[0,3,0],u*3.8,w*2.8,3.1)
    for a in(-3.2,0,3.2):
        for b in(-2.2,2.2): m.caixa('caiado',c+u*a+w*b,u*.13,w*.13,2.75)
    # terraco de lajes e escadaria ingreme da crista ate o chale
    _u,_w=eixos(128.9-180); m.caixa('capa',np.array([-5167.6,y-3.6,790.6])-_u*5.2,_u*13.6,_w*9.,3.72,(.50,.49,.47))
    a=np.array([-5178.,CRISTA,799.2]); b=np.array([-5170.5,y+.1,808.6]); n=36; d=(b-a)/n; h=np.array([d[0],0,d[2]]); l=np.array([-h[2],0,h[0]]); l=l/np.linalg.norm(l)
    for k in range(n): m.caixa('capa',a+d*k+[0,-1.6,0],h*.62,l*1.1,1.6+d[1],(1,1,1),'xXzZY')
    for s in(-1,1):
        for k in range(0,n+1,4): m.torno('prata',a+d*k+l*s*1.05,[(.035,0),(.035,1.0)],5)
        p,q=a+l*s*1.05+[0,1.0,0],b+l*s*1.05+[0,1.0,0]; v=np.array([0,.03,0]); m.quad('prata',p-v,q-v,q+v,p+v,l); m.quad('prata',p-v,q-v,q+v,p+v,-l)

# ------------------------------------------------------------------ monolitos
def rocha(m,nome,x0,x1,z0,z1,y0,y1,st,campo,rug=1.,sem=3,capa=14.):
    from skimage import measure
    X,Y,Z=np.mgrid[x0:x1+st:st,y0:y1+st:st,z0:z1+st:st]; f=campo(X,Y,Z); rg=np.random.default_rng(sem); no=lambda s:(lambda q:q/q.std())(ndi.gaussian_filter(rg.standard_normal(X.shape),s))
    # caneluras verticais (agua escorrendo ha milhoes de anos), lascas e ondulacao larga
    r=2./st; n=1.5*no((9*r,9*r,9*r))+.95*no((1.7*r,14*r,1.7*r))+.55*no((3.4*r,26*r,3.4*r))+.45*no((1.6*r,1.2*r,1.6*r)); F=f+n*rug*np.clip((Y-y0)/6,.2,1); v,t,_,_=measure.marching_cubes(F,0.); g=np.stack([ndi.map_coordinates(a,v.T,order=1) for a in np.gradient(ndi.gaussian_filter(F,.6))],1); g/=np.linalg.norm(g,axis=1)[:,None]+1e-9
    ao=np.clip(.55+ndi.map_coordinates(ndi.gaussian_filter(np.minimum(F,capa),4/st*2),v.T,order=1)*.16,0,1); P=v*st+[x0,y0,z0]; m.tri(nome,P[t],g[t],np.zeros((len(t),3,2)),np.repeat(ao[t][:,:,None],3,2)); print(nome,len(t),'altura',P[:,1].min().round(1),P[:,1].max().round(1))
def ell(X,Y,Z,c,r,p=2.,rot=0.,inc=0.):
    x,y,z=X-c[0],Y-c[1],Z-c[2]; a=math.radians(rot); x,z=x*math.cos(a)+z*math.sin(a),-x*math.sin(a)+z*math.cos(a); a=math.radians(inc); x,y=x*math.cos(a)+y*math.sin(a),-x*math.sin(a)+y*math.cos(a)
    return ((np.abs(x/r[0])**p+np.abs(y/r[1])**p+np.abs(z/r[2])**p)**(1/p)-1)*min(r)
def su(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def pedras(nos):
    nova=lambda k:nos.setdefault(k,Malha())
    B=CRISTA
    def fala(X,Y,Z):
        a=ell(X,Y,Z,(-5482,B-6,1067),(29,69,28),2.5,0,0); b=ell(X,Y,Z,(-5447,B-6,1066.5),(41,62,30),2.3,4,-9); c=ell(X,Y,Z,(-5404,B-8,1061),(50,32,23),2.1,5,-6)
        f=su(b,c,9); fenda=np.abs(X+5459.5+(Y-B)*.06+np.sin(Z*.12)*1.2+np.sin(Y*.21)*.5)-.55; f=su(a,f,13.); f=np.maximum(f,-np.where(Y>B+12,np.maximum(fenda,ell(X,Y,Z,(-5461,B+30,1032),(9,60,10),2.)),9))
        d=np.abs((Y-B-7)-(X+5440)*(-.32))-.7; f=np.maximum(f,-np.maximum(d,ell(X,Y,Z,(-5435,B+9,1036),(38,22,7),2.)))   # laje solta em diagonal na base
        return su(f,ell(X,Y,Z,(-5497,B-4,1086),(16,20,13)),4)
    rocha(nova('faladeira'),'pedrao',-5526,-5344,1022,1104,B-9,B+72,1.6,fala,1.1)
    def morro(X,Y,Z):
        f=su(ell(X,Y,Z,(MORRO[0],B-8,MORRO[1]),(26,17.5,26),2.6),ell(X,Y,Z,(-5140,B-8,780),(16,17,14)),6); f=su(f,ell(X,Y,Z,(-5180,B-9,776),(12,12,9)),4); return np.maximum(f,Y-(TOPO_MORRO-.35))
    rocha(nova('morro'),'pedra',-5200,-5118,758,828,B-10,B+11,1.6,morro,.55,5)
    def margem(X,Y,Z):
        f=np.full(X.shape,99.)
        for c,r,a in(((-5556,B-6,1066),(9,11,14),20),((-5545,B-6,1082),(7,10,16),-15),((-5569,B-6,1080),(10,9,8),0),((-5561,B-7,1052),(8,8,6),40),((-5530,B-8,1006),(5,7,4),0),((-5571,B-7,1092),(6,7,9),10)): f=np.minimum(f,ell(X,Y,Z,c,r,2.2,a))
        return f
    rocha(nova('margem'),'pedra',-5584,-5520,996,1112,B-12,B+8,1.4,margem,.6,7); rocha(nova('margem'),'pedra',-5596,-5572,948,972,B-14,B+0,1.2,lambda X,Y,Z:ell(X,Y,Z,(-5584,B-11,960),(6,9,5)),.5,8)
    # Pedra do Pombo: crista que sobe para noroeste e termina num bloco arredondado
    def pombo(X,Y,Z):
        f=su(ell(X,Y,Z,(-6078,262,1466),(100,46,38),2.2,-24,-19),ell(X,Y,Z,(-6130,282,1438),(46,44,34),2.2,-24,-14),10); f=su(f,ell(X,Y,Z,(-6150,322,1430),(20,21,19),2.2),5); f=np.maximum(f,-(np.abs(X+6138+(Y-300)*.25)-1.8+np.clip(300-Y,0,99))); return f
    rocha(nova('pombo'),'pedrao',-6210,-5970,1390,1530,236,350,3.,pombo,1.7,11)
def agua(m,ced,lvl):
    p=shapely.segmentize(shapely.simplify(ced.buffer(4),2.),25.); i=shapely.simplify(p.buffer(-40),4.); M=lambda x,z:np.array([x,lvl,z]); ib=i.buffer(.6)
    m.poli('agua',i,M,(0,1,0),(1,1,1)); an=p.difference(i)
    for g in shapely.get_parts(an):
        if g.geom_type!='Polygon': continue
        T=np.array([t.exterior.coords[:3] for t in shapely.constrained_delaunay_triangles(g).geoms]).reshape(-1,2); c=np.maximum(shapely.contains_xy(ib,T[:,0],T[:,1])*1.,shapely.dwithin(shapely.points(T),LINHA,30)*1.); m.tri('agua',[M(*t) for t in T],(0,1,0),T,np.repeat(c[:,None],3,1))
def textura_ondas(n=512):
    """normal de ondinhas de vento que se repete sem emenda (espectro de cristas curtas)"""
    from PIL import Image
    rg=np.random.default_rng(4); k=np.fft.fftfreq(n)*n; KX,KY=np.meshgrid(k,k); K=np.hypot(KX,KY)+1e-9; an=np.abs(KX*.85+KY*.52)/K; A=np.where((K>3)&(K<120),np.exp(-(3.5/K)**2)*K**-1.55*(.25+an**2),0); h=np.real(np.fft.ifft2(np.fft.fft2(rg.standard_normal((n,n)))*A)); h/=h.std(); h=np.where(h>0,np.abs(h)**1.25,h*.8)
    dx=(np.roll(h,-1,1)-np.roll(h,1,1));dy=(np.roll(h,-1,0)-np.roll(h,1,0)); s=1.7/np.percentile(np.hypot(dx,dy),95)*.6; N=np.dstack([-dx*s,dy*s,np.ones_like(h)]); N/=np.linalg.norm(N,axis=2)[...,None]; Image.fromarray(((N*.5+.5)*255).astype('u1')).save(os.path.join(AQUI,'../game/textures/ondas_nor.png'))
def textura_grade():
    """painel vazado do gradil: arcos ogivais entrelacados e argolas, 0,8 m x 1,04 m"""
    from PIL import Image,ImageDraw
    W,H=512,668; e=2; im=Image.new('L',(W*e,H*e),0); d=ImageDraw.Draw(im); X=lambda a:a*W*e; K=lambda v:v*H*e; L=int(W*e*.045)
    for y,w in((.03,.05),(.33,.035),(.95,.055)): d.rectangle((0,K(y),W*e,K(y+w)),fill=255)
    for k in(-1,0,1,2):   # dois balaustres por painel
        x=(k+.5)*.5; d.rectangle((X(x)-L*.8,0,X(x)+L*.8,K(1)),fill=255)
        for s in(-1,1):   # ogivas
            pts=[(X(x+s*.25*(1-math.cos(t))*1.0),K(.90-.50*math.sin(t))) for t in np.linspace(0,math.pi/2,24)]; d.line(pts,fill=235,width=L,joint='curve'); d.line([(X(x+s*.25*u),K(.93-.23*math.sin(u*math.pi)))for u in np.linspace(0,1,24)],fill=215,width=int(L*.8),joint='curve')
        for y,r in((.20,.082),(.62,.075)): d.ellipse((X(x+.25)-X(r),K(y)-X(r),X(x+.25)+X(r),K(y)+X(r)),outline=245,width=int(L*.9)); d.ellipse((X(x+.25)-X(.022),K(y)-X(.022),X(x+.25)+X(.022),K(y)+X(.022)),fill=245)
        d.line([(X(x+.25),K(.06)),(X(x+.25),K(.12))],fill=235,width=L); d.line([(X(x+.25),K(.28)),(X(x+.25),K(.54))],fill=235,width=int(L*.8)); d.line([(X(x+.25),K(.70)),(X(x+.25),K(.96))],fill=235,width=int(L*.8))
    a=np.asarray(im.resize((W,H),Image.LANCZOS)).astype(float)/255; g=ndi.gaussian_filter(a,4); r=np.clip(.62+ (np.roll(g,-3,0)-np.roll(g,3,0))*-1.6+a*.25,0,1); Image.fromarray((np.dstack([r,r,r*1.01,a]).clip(0,1)*255).astype('u1'),'RGBA').save(os.path.join(AQUI,'../game/textures/gradil.png'))
if __name__=='__main__':
    D=sys.argv[1]; import duckdb
    LX=lambda c:np.column_stack([(c[:,0]+39.0150)*111320*math.cos(math.radians(4.35)),-(c[:,1]+4.97)*110574.])
    ced=[shapely.transform(shapely.from_wkb(bytes(g)),LX) for g, in duckdb.sql(f"select ST_AsWKB(geometry) from '{D}/water.parquet' where names.primary='Açude do Cedro'").fetchall()][0].buffer(0)
    print('parede: comprimento',round(COMP,1),'m'); d,det,cs,ag=[Malha() for _ in range(4)]; pe={}; G,L=barragem(d,det); sangradouro(d); mu=Malha(); muro(mu); casaroes(cs); pedras(pe); agua(ag,ced,AGUA); textura_grade(); textura_ondas(); M=os.path.join(AQUI,'../game/models/'); grava(M+'cedro.glb',{'barragem':d,'detalhe':det,'casaroes':cs,'muro':mu}); grava(M+'cedro_pedras.glb',pe); grava(M+'cedro_agua.glb',{'agua':ag})
    json.dump({'origem':[float(O[0]),float(O[2])],'crista':CRISTA,'agua':AGUA,'eixo':EIXO.round(2).tolist(),'grade':G,'luzes':L,'arvores':[[x-O[0],y-.3,z-O[2],e] for x,y,z,e in ((-5158,TOPO_MORRO,783,1.),(-5152,TOPO_MORRO,787.5,.85),(-5146.5,TOPO_MORRO-.4,793,1.05),(-5143,TOPO_MORRO-1.4,800,.9),(-5150,TOPO_MORRO-.6,811.5,1.1),(-5158,TOPO_MORRO-.6,813,.95),(-5165,TOPO_MORRO-.6,814.,1.),(-5176.,TOPO_MORRO-.5,784,.8),(-5171,TOPO_MORRO-.3,779.5,.95),(-5182.,TOPO_MORRO-1.8,790,.7),(-5163,TOPO_MORRO-.4,776.5,1.05),(-5141,TOPO_MORRO-3,786,1.),(-5180,TOPO_MORRO-2.2,809,.8))],'margem':np.array(max(shapely.get_parts(shapely.simplify(ced,6.)),key=lambda g:g.area).exterior.coords).round(1).tolist()},open(os.path.join(AQUI,'../game/data/cedro.json'),'w'))
