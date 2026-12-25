"""Catedral de Jesus, Maria e Jose, Praca da Catedral e CEP, em tamanho real.
As medidas vem de tres fotos: a posicao de cada fotografo foi calculada com o contorno da igreja no OpenStreetMap e os meios-fios da praca,
e as fachadas foram lidas em metros. Partes que nenhuma foto mostra (fundo e lado norte) sao simples de proposito.
gerar_mundo.py usa LOTE e PRACA_*; 'python tools/catedral.py' (depois dele) grava game/models/catedral.glb e game/data/catedral.json"""
import math,json,os,sys
import numpy as np, shapely
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union
AQUI=os.path.dirname(os.path.abspath(__file__))
XC,ZF,Y0=-209.6,-292.,197.9          # eixo da igreja, frente da torre, nivel da base dos pilares
PATIO=box(-249.4,-341.3,-190.6,-289.7)
CEP=box(-177.6,-308.6,-148.4,-292.2); CAPELA=box(-186.2,-299.4,-178.6,-291.4)
LOTE=unary_union([box(-253,-342.4,-190.2,-288),CEP.buffer(.3),box(-190.2,-299.6,-177,-289.5)])
SEM_POSTE=box(-254,-343,-177,-270.5)   # as fotos nao mostram poste de concreto diante da igreja
# ---- praca, projetada da foto tirada do sobrado: canteiros, piso vermelho e arvores
ILHA=Point(-237.,-234.3).buffer(10.6,24)
PRACA_NORTE=box(-256,-275,-210,-218.5)
PRACA_CANT=[Polygon([(-245.6,-268.4),(-230.8,-268.4),(-231.6,-262.6),(-236,-259.9),(-241.5,-258.4),(-245.6,-261)]).buffer(-.5).buffer(.5),Polygon([(-249.9,-267.4),(-247.7,-267.4),(-246.9,-257.4),(-249.9,-255.4)]),
 Polygon([(-226.6,-268.4),(-216.8,-268.4),(-222.4,-259.4),(-227.6,-259.4)]).buffer(-.5).buffer(.5),Polygon([(-215.,-267.2),(-215.,-255.8),(-220.6,-258.8)]).buffer(-.3).buffer(.3),ILHA,Polygon([(-219.6,-245.6),(-215.,-248.6),(-215.,-221),(-221.6,-221),(-220.2,-234)]).buffer(-.6).buffer(.6)]
PRACA_TIJ=unary_union([Polygon([(-249.2,-253.6),(-246.4,-255.),(-242.2,-257.),(-236.8,-258.5),(-228.3,-258.2),(-222.,-257.7),(-217.8,-255.6),(-214.6,-253.2),(-216.,-249.6),(-222,-247.4),(-231,-246.4),(-243.7,-242.7),(-247.4,-244.4),(-249.2,-246)]),Point(-237.,-234.3).buffer(14.8,24)]).buffer(1.2).buffer(-1.2).intersection(box(-250.2,-270,-214.4,-218.5)).difference(unary_union(PRACA_CANT).buffer(.45))
PRACA_ARV=[(-247.9,-261.4,1),(-248.,-258.6,1),(-242.7,-250.2,0),(-246.6,-246.2,0),(-231.8,-243.9,1),(-242.,-238.,0),(-237.,-229.5,0),(-230.2,-233.,0),(-236.,-237.,0),(-243.,-230.4,1),(-217.6,-243.,0),(-218.,-236.5,0),(-218.2,-230.,0),(-217.8,-224.,0),(-221,-264.8,1)]
PRACA_BANCO=[(-229.2,-264.4,1.57),(-243.,-256.2,.45),(-226.,-243.2,-.6),(-224.2,-236.,1.4),(-250.6,-251.,1.57),(-216.,-251.2,.9)]
if __name__=='__main__':
    sys.path.insert(0,AQUI); import cedro
    from cedro import Malha,abre,parede
    import terreno_jogo as tj; T=tj.y
    cedro.O=np.array([XC,0.,ZF]); m=Malha(); g=Malha(); S=Malha(); E=np.array([1.,0,0]); N=np.array([0,0,-1.]); UP=np.array([0,1.,0])
    BR,LA,MO='igreja','laranja','moldura'
    W=lambda u,y,d:np.array([XC+u,Y0+y,ZF-d])
    class Plano:   # parede entre dois pontos (u,d) com normal para fora; p corre de a para b
        def __init__(s,a,b,fora):
            s.a=W(a[0],0,a[1]); b=W(b[0],0,b[1]); s.L=np.linalg.norm(b-s.a); s.t=(b-s.a)/s.L; n=np.array([-s.t[2],0,s.t[0]]); f=W(fora[0],0,fora[1])-s.a; s.n=n if n@f>0 else -n; s.b=b
        def P(s,p,q,z=0.): return s.a+s.t*p+UP*q+s.n*z
        def muro(s,ct,vaos=(),sup=BR,mold=MO,esp=.3): parede(m,sup,s.a,s.b,s.n,ct,[('vazio',v) for v in vaos],None,mold=mold,esp=esp)
        def poli(s,sup,pg,z,C=(1,1,1),malha=None): (malha or m).poli(sup,pg,lambda p,q:s.P(p,q,z),s.n,C)
        def cx(s,sup,p0,p1,q0,q1,z0,z1,C=(1,1,1)): m.caixa(sup,s.P((p0+p1)/2,q0,(z0+z1)/2),s.t*abs(p1-p0)/2,s.n*abs(z1-z0)/2,q1-q0,C,'xXzZYy')
        def barra(s,sup,A,B,esp,z0,z1):   # regua inclinada (cornijas de frontao)
            A,B=np.array(A,float),np.array(B,float); d=(B-A)/np.linalg.norm(B-A); h=np.array([-d[1],d[0]])*esp; h=h if h[1]>0 else -h
            c=[A,B,B+h,A+h]; s.poli(sup,Polygon(c),z1); cen=np.mean(c,0)
            for k in range(4): p,q=c[k],c[(k+1)%4]; e=np.array([-(q-p)[1],(q-p)[0]]); e=e if e@((p+q)/2-cen)>0 else -e; m.quad(sup,s.P(*p,z0),s.P(*q,z0),s.P(*q,z1),s.P(*p,z1),s.t*e[0]+UP*e[1])
        def rosacea(s,p,q,r):
            c=Point(p,q); s.poli(MO,c.buffer(r+.16,16).difference(c.buffer(r,16)),.10); s.poli('escuro',c.buffer(r,16),-.10); s.poli(LA,c.buffer(r,16).difference(c.buffer(r*.82,16)),.03); s.anel(MO,c.buffer(r,16),-.10,.10); s.anel(MO,c.buffer(r+.16,16),0,.10,True)
            for k in range(8):
                a=k*math.tau/8+.2; e=np.array([math.cos(a),math.sin(a)]); f=np.array([-e[1],e[0]]); o=np.array([p,q]); s.poli(LA,Polygon([o+e*r*.18,o+e*r*.5+f*r*.10,o+e*r*.86+f*r*.045,o+e*r*.86-f*r*.045,o+e*r*.5-f*r*.10]),.0)
            s.poli(LA,c.buffer(r*.22,8),.02)
        def anel(s,sup,pg,z0,z1,fora=False):   # faixa na espessura de um contorno
            c=np.array(pg.exterior.coords); cen=np.array(pg.centroid.coords[0])
            for p,q in zip(c,c[1:]):
                e=np.array([-(q-p)[1],(q-p)[0]]); e=e if (e@((p+q)/2-cen)>0)==fora else -e; m.quad(sup,s.P(*p,z0),s.P(*q,z0),s.P(*q,z1),s.P(*p,z1),s.t*e[0]+UP*e[1])
        def fecha(s,sup,v,z=-.24): s.poli(sup,v,z)
        def frontao(s,p,q0,meia,sobe,z=.22): [s.barra(LA,(p-sg*meia,q0),(p,q0+sobe),.20,0,z) for sg in(-1,1)]
        def porta(s,p,w,topo,base,passos=((.0,.0),)):   # porta em arco pleno com arquivoltas recuadas e bandeira em leque
            r=w/2; esc=topo-r; arco=lambda R:Polygon([(p-R,base),(p+R,base)]+[(p+R*math.cos(a),esc+R*math.sin(a)) for a in np.linspace(0,math.pi,17)]); k=[]
            R=r; z=0.
            for i,(dr,dz) in enumerate(passos): R0=R; R-=dr; s.anel(MO if i%2 else LA,arco(R0),z-dz,z); z-=dz; s.poli(LA if i%2 else MO,arco(R0).difference(arco(R)),z) if dr else None
            z1=z-.16; s.anel(LA,arco(R),z1,z); fol=arco(R).intersection(box(p-9,base,p+9,esc-.1)); ban=arco(R).intersection(box(p-9,esc,p+9,99)); x0,y0_,x1,y1=fol.bounds
            m.poli('porta_ocre',fol,lambda a,b:s.P(a,b,z1),s.n,uv=lambda a,b:((a-x0)/(x1-x0),(b-y0_)/(y1-y0_))); s.poli('escuro',ban,z1); s.cx(LA,p-R,p+R,esc-.12,esc+.04,z1,z1+.12)
            for a in np.linspace(0,math.pi,8)[1:-1]: e=np.array([math.cos(a),math.sin(a)]); f=np.array([-e[1],e[0]])*.035; o=np.array([p,esc]); s.poli('caiado',Polygon([o+e*.25-f,o+e*(R-.1)-f,o+e*(R-.1)+f,o+e*.25+f]),z1+.03)
            s.poli('caiado',Point(p,esc).buffer(.28,8).intersection(box(p-9,esc,p+9,99)),z1+.035)
            return arco(r)
    arcoJ=lambda p,w,topo,base:Polygon([(p-w/2,base),(p+w/2,base)]+[(p+w/2*math.cos(a),topo-w/2+w/2*math.sin(a)) for a in np.linspace(0,math.pi,15)])
    fres=lambda p,w,q0,q1:arcoJ(p,w,q1,q0)
    # ---------------- torre
    TW,TD,REC=3.4,6.8,.28; faces=[((-TW,0),(TW,0),(0,-9)),((-TW,TD),(-TW,0),(-19,3)),((TW,0),(TW,TD),(19,3)),((TW,TD),(-TW,TD),(0,19))]
    for k,(a,b,f) in enumerate(faces):
        pl=Plano(a,b,f); c=pl.L/2; vs=[fres(c+x,.74,17.55,24.9) for x in(-1.2,0,1.2)]; 
        if k==0: vs+=[fres(c+x,.72,7.45,12.35) for x in(-.60,.60)]
        q=Plano(a,b,f); q.a=q.a-q.n*REC; q.b=q.b-q.n*REC
        q.muro(Polygon([(0,6.8),(pl.L,6.8),(pl.L,28.),(c+2.4,28.),(c,29.05),(c-2.4,28.),(0,28.)]),vs,esp=.22)
        for v in vs: q.fecha('veneziana',v,-.20)
        q.rosacea(c,26.75,.72)
        for sg in(-1,1): q.barra(LA,(c-sg*2.45,27.93),(c,29.0),.22,-.1,REC+.12)
        if k==0:
            q.rosacea(c,13.45,.80); ar=Point(c,13.45).buffer(1.42,16).difference(Point(c,13.45).buffer(1.2,16)).intersection(box(-9,13.45,99,99)); q.poli(LA,ar,.12); q.anel(LA,Point(c,13.45).buffer(1.42,16).intersection(box(-9,13.45,99,99)),0,.12,True)
            for sg in(-1,1): q.cx(LA,c+sg*1.2,c+sg*2.4,13.30,13.47,0,.12)
    for su in(-1,1):
        for d in(.5,TD-.5): m.caixa(LA,W(su*(TW-.5),6.9,d),E*.5,N*.5,20.9)
    anel=lambda sup,u,d0,d1,y0,y1:m.caixa(sup,W(0,y0,(d0+d1)/2),E*u,N*(d1-d0)/2,y1-y0,(1,1,1),'xXzZYy')
    anel(LA,TW+.12,-.12,TD+.12,16.62,16.9); anel(LA,TW+.26,-.26,TD+.26,16.9,17.12); anel(LA,TW+.10,-.10,TD+.10,27.66,27.8); 
    for su in(-1,1):
        for d in(.5,TD-.5): m.caixa(MO,W(su*(TW-.5),27.8,d),E*.64,N*.64,.2,(1,1,1),'xXzZYy')
    # bloco da portada, mais largo
    PB=3.62; bl=[((-PB,-.2),(PB,-.2),(0,-9)),((-PB,1.2),(-PB,-.2),(-19,1)),((PB,-.2),(PB,1.2),(19,1))]
    pl=Plano(*bl[0]); c=pl.L/2; po=pl.porta(c,3.5,5.85,.35,((0,0),(.22,.14),(.22,.14),(.22,.14))); pl.muro(box(0,-1.4,pl.L,7.),[],BR) if 0 else m.poli(BR,box(0,-1.4,pl.L,7.).difference(po),lambda p,q:pl.P(p,q),pl.n)
    pl.poli(MO,po.buffer(.13,join_style=2).difference(po).intersection(box(-9,.35,99,99)),.05); pl.frontao(c,5.25,2.5,1.35); 
    for sg in(-1,1): pl.cx(LA,c+sg*1.9,c+sg*2.45,4.0,4.12,0,.07); pl.cx(BR,c+sg*2.45,c+sg*2.75,.9,5.2,0,.07)
    for a in bl[1:]: q=Plano(*a); q.muro(box(0,-1.4,q.L,7.))
    anel(LA,PB+.12,-.32,1.3,6.86,7.24)
    pl.cx('caiado',c-.05,c+.05,6.8,8.3,.05,.15); pl.cx('caiado',c-.33,c+.33,7.72,7.82,.05,.15)   # cruzinha sobre a portada
    # agulha de oito lados
    m.quad(MO,W(-3.2,27.95,.2),W(3.2,27.95,.2),W(3.2,27.95,TD-.2),W(-3.2,27.95,TD-.2),UP)
    cc=W(0,0,TD/2)
    for i in range(8):
        a,b=[(k-.5)*math.tau/8 for k in(i,i+1)]; p=lambda an,r,y:cc+np.array([math.cos(an)*r,y,math.sin(an)*r]); n=np.array([math.cos((a+b)/2),.33,math.sin((a+b)/2)]); m.quad('agulha',p(a,3.2,27.95),p(b,3.2,27.95),p(b,.42,36.5),p(a,.42,36.5),n)
    m.torno(MO,cc,[(.42,36.5),(.5,36.55),(.5,37.05),(.34,37.1),(.34,37.35),(0,37.4)],8)
    for v0,v1,hz in((37.3,39.75,None),): m.caixa(MO,cc+[0,v0,0],E*.13,N*.11,v1-v0)
    m.caixa(MO,cc+[0,38.75,0],E*.85,N*.11,.26,(1,1,1),'xXzZYy')
    for du,dy in((-.95,38.88),(.95,38.88),(0,39.85)):
        for ex,ey in((0,0),(.2,.14),(.2,-.14)) if du else ((0,0),(.15,.12),(-.15,.12)): o=cc+[du+math.copysign(ex,du) if du else ex,dy+ey,0]; pt=[(o+[math.cos(a)*.19,math.sin(a)*.19,0]) for a in np.linspace(0,math.tau,9)]; [m.tri(MO,[o+[0,0,z],pt[k]+[0,0,z],pt[k+1]+[0,0,z]],(0,0,np.sign(z)),[(0,0)]*3) for k in range(8) for z in(-.11,.11)]; [m.quad(MO,pt[k]-[0,0,.11],pt[k+1]-[0,0,.11],pt[k+1]+[0,0,.11],pt[k]+[0,0,.11],(pt[k]+pt[k+1])/2-o) for k in range(8)]
    # ---------------- naves
    NW,ND,AW,AD,JD=4.85,1.2,10.35,7.0,26.8; HN,HA,HP,HC=12.75,8.1,10.95,16.5
    OCT=[(NW,JD),(13.2,JD),(16.6,30.2),(16.6,36.),(13.2,39.4),(9.9,39.4)]; ABS=[(9.9,39.4),(9.9,46.),(3.6,48.2),(0,48.2)]
    for s in(-1,1):
        fa=Plano((s*3.3,ND),(s*NW,ND),(0,-20)); fa.muro(Polygon([(0,-1.4),(fa.L,-1.4),(fa.L,HN),(0,HN+1.2)])); fa.cx(LA,.12,fa.L+.1,-1.4,HN-.35,0,.16); fa.cx(MO,.02,fa.L+.28,HN-.35,HN+.02,0,.34)
        la=Plano((s*NW,ND),(s*NW,JD),(s*30,10)); la.muro(box(0,-1.4,la.L,HN)); la.cx(LA,-.1,1.15,-1.4,HN-.35,0,.14); la.cx(MO,-.28,la.L,HN-.26,HN+.02,0,.26); la.cx(LA,AD-ND,la.L,HP-.02,HP+.16,0,.10)
        for k in range(5): x=AD-ND+.45+k*4.62; la.cx(LA,x-.38,x+.38,HP,HN-.26,0,.12)
        # nave lateral: frente com porta, rosacea e meia empena
        fr=Plano((s*NW,AD),(s*AW,AD),(s*8,-20)); c=2.3; ct=Polygon([(0,-1.4),(fr.L,-1.4),(fr.L,HA),(fr.L-1.,HA+.12),(0,HP+.1)]); po=fr.porta(c,1.95,5.25,.6,((0,0),(.14,.12))); m.poli(BR,ct.difference(po),lambda p,q:fr.P(p,q),fr.n)
        fr.barra(LA,(-.02,HP+.05),(fr.L-1.,HA+.08),.26,-.2,.22); fr.cx(LA,fr.L-1.02,fr.L+.14,-1.4,HA-.2,0,.16); fr.cx(MO,fr.L-1.12,fr.L+.26,HA-.2,HA+.14,-.1,.28); fr.frontao(c,5.2,1.75,.85,.16); fr.rosacea(c,7.2,.58)
        for sg in(-1,1): fr.cx(LA,c+sg*1.05,c+sg*1.5,4.22,4.32,0,.06); fr.cx(BR,c+sg*1.5,c+sg*1.72,.9,5.1,0,.06)
        fr.cx('caiado',c-.03,c+.03,6.0,7.1,.1,.17); fr.cx('caiado',c-.22,c+.22,6.7,6.77,.1,.17)
        ll=Plano((s*AW,AD),(s*AW,JD),(s*30,10)); vs=[arcoJ(x,1.85,6.85,2.25) for x in(3.55,6.25,8.95,13.75,16.0,18.25)]; ll.muro(box(0,-1.4,ll.L,HA),vs,mold=MO,esp=.42); [ll.fecha('vitral',v,-.40) for v in vs]
        ll.cx(LA,-.14,1.1,-1.4,HA-.2,0,.16); ll.cx(LA,11.0,12.0,-1.4,HA-.2,0,.16); ll.cx(MO,-.26,ll.L,HA-.2,HA+.12,0,.34)
        k=(HP-HA)/(AW-NW); f=AW+.38; tl=lambda u,d,o=0.:W(s*u,HP-(u-NW)*k+.06+o,d); m.quad('zinco',tl(f,AD-.05),tl(f,JD+3),tl(NW-.05,JD),tl(NW-.05,AD-.05),np.array([s*k,1,0]),((0,6.4),(23,6.4),(20,0),(0,0))); m.quad(MO,tl(f,AD-.05,-.14),tl(f,JD,-.14),tl(NW,JD,-.14),tl(NW,AD-.05,-.14),np.array([-s*k,-1,0]))
        for d in(12.4,18.6): m.quad(MO,tl(f,d,.05),tl(f,d+.16,.05),tl(NW,d+.16,.05),tl(NW,d,.05),np.array([s*k,1,0]))
        for d in(8.4,12.8,18.2,23.6): m.caixa('escuro',tl(f-.25,d,.05),E*.1,N*.13,.24)   # refletores no beiral
        # transepto de cantos chanfrados
        P_=[(s*a,b) for a,b in OCT]
        for i,(a,b) in enumerate(zip(P_,P_[1:])):
            q=Plano(a,b,(s*(60 if i in(1,2,3) else a[0]),-60 if i==0 else 33 if i==2 else (0 if i==1 else 80)) if i!=0 else (a[0],-60)); vs=[arcoJ(q.L/2,1.9,5.6,2.2)] if i==2 else []; po=q.porta(q.L/2,1.9,4.1,.5,((0,0),(.14,.12))) if i==1 else None
            if i==1: m.poli(BR,box(0,-1.4,q.L,HN).difference(po),lambda p,r,q=q:q.P(p,r),q.n)
            else: q.muro(box(0,-1.4,q.L,HN),vs,mold=MO,esp=.35); [q.fecha('vitral',v,-.33) for v in vs]
            q.cx(LA,-.04,q.L+.04,HA-.16,HA+.06,0,.10); q.cx(MO,-.12,q.L+.12,HN-.26,HN+.04,0,.28)
            if i>0: q.cx(LA,-.03,.48,-1.4,HN-.26,0,.13)
            if i<4: q.cx(LA,q.L-.48,q.L+.03,-1.4,HN-.26,0,.13)
        # abside, mais baixa (a foto so mostra a ponta dela)
        P_=[(s*a,b) for a,b in ABS]
        for i,(a,b) in enumerate(zip(P_,P_[1:])): q=Plano(a,b,(s*60,43) if i==0 else (s*20,80)); q.muro(box(0,-1.4,q.L,HA)); q.cx(MO,-.1,q.L+.1,HA-.2,HA+.12,0,.3); q.cx(LA,-.03,.5,-1.4,HA-.2,0,.13)
        tp=lambda u,y,d:W(s*u,y,d); m.tri('zinco',[tp(10.2,HA+.1,39.2),tp(10.2,HA+.1,46.2),tp(0,10.6,39.2), tp(10.2,HA+.1,46.2),tp(3.7,HA+.1,48.5),tp(0,10.6,43), tp(10.2,HA+.1,46.2),tp(0,10.6,43),tp(0,10.6,39.2), tp(3.7,HA+.1,48.5),tp(0,HA+.1,48.5),tp(0,10.6,43)],UP,[(0,0),(7,0),(0,10)]*4)
        # telhados altos: nave em duas aguas e transepto em quatro, chapa clara
        k=(HC-HN)/NW; f=NW+.35; m.quad('zinco',tp(f,HN-.35*k+.1,ND+.02),tp(f,HN-.35*k+.1,JD+.4),tp(0,HC+.1,33.1),tp(0,HC+.1,ND+.02),(s*k,1,0),((0,6.2),(26,6.2),(32,0),(0,0)))
        m.quad('zinco',tp(5.0,HN+.1,JD-.3),tp(13.3,HN+.05,JD-.3),tp(10.4,HC+.1,33.1),tp(0,HC+.1,33.1),(0,1,.6),((5,7.4),(13.3,7.4),(10.4,0),(0,0))); m.quad('zinco',tp(0,HN+.05,39.7),tp(13.3,HN+.05,39.7),tp(10.4,HC+.1,33.1),tp(0,HC+.1,33.1),(0,1,-.6),((0,7.4),(13.3,7.4),(10.4,0),(0,0)))
        m.tri('zinco',[tp(13.3,HN+.05,JD-.3),tp(16.9,HN+.05,30.1),tp(10.4,HC+.1,33.1),tp(16.9,HN+.05,30.1),tp(16.9,HN+.05,36.1),tp(10.4,HC+.1,33.1),tp(16.9,HN+.05,36.1),tp(13.3,HN+.05,39.7),tp(10.4,HC+.1,33.1)],(s*.5,1,0),[(0,7),(5,7),(2.5,0),(0,7),(6,7),(3,0),(0,7),(5,7),(2.5,0)])
        q=Plano((s*9.9,39.4),(0,39.4),(0,90)); q.muro(box(0,HA,q.L,HN)); q.cx(MO,0,q.L,HN-.26,HN+.04,0,.28)
    # base cinza-esverdeada em volta de tudo
    BAS=unary_union([box(-PB,-.2,PB,3),box(-NW,ND,NW,30),box(-AW,AD,AW,30)]+[Polygon([(s*a,b) for a,b in OCT]+[(0,39.4),(0,JD)]) for s in(-1,1)]+[Polygon([(s*a,b) for a,b in ABS]+[(0,39)]) for s in(-1,1)]).buffer(0)
    bf=BAS.buffer(.19,join_style=2); C=np.array(bf.exterior.coords); PRT=[(0,-.2,2.0)]+[(s*(NW+2.3),AD,1.1) for s in(-1,1)]+[(s*14.9,28.5,1.2) for s in(-1,1)]
    for a,b in zip(C,C[1:]):
        L=np.linalg.norm(b-a); q=Plano(a,b,(a+b)/2+(lambda e:e if not bf.contains(Point((a+b)/2+e*.05)) else -e)(np.array([-(b-a)[1],(b-a)[0]])/L)*5); fx=box(0,-1.5,L,1.0)
        for u,d,r in PRT:
            w=W(u,0,d)-q.a
            if abs(w@q.n)<.8: fx=fx.difference(box(w@q.t-r,.3 if u==0 else .45,w@q.t+r,9)) 
        q.poli('barrado',fx,0.); [m.quad('barrado',q.P(x0,1.,0),q.P(x1,1.,0),q.P(x1,1.,-.2),q.P(x0,1.,-.2),UP) for x0,y0_,x1,y1 in [g_.bounds for g_ in shapely.get_parts(fx.intersection(box(-9,.9,999,1.1)))] if x1>x0]
    # ---------------- adro: escadas, rampas, vasos
    P=lambda x,z:float(T(x,z))
    for k in range(6): h=(6-k)*.16; yk=Y0+.35-k*.17; m.caixa('degrau',np.array([XC,yk-1.6,ZF+.2]),E*(3.6+k*.32),np.array([0,0,1.])*(.75+k*.3),1.6)
    for s in(-1,1): a=W(s*(NW+2.3),.58,AD-.1); b=a+np.array([0,-1.25,4.4]); l=E*1.35; m.quad('degrau',a-l,a+l,b+l,b-l,UP); [m.quad('degrau',a+l*k,b+l*k,b+l*k-[0,1.5,0],a+l*k-[0,1.5,0],E*k) for k in(-1,1)]
    for x in(-3.1,-2.5,2.5,3.1): o=np.array([XC+x,Y0+.35,ZF+.75]); m.torno('escuro',o,[(.17,0),(.24,.45),(.2,.47)],8); [m.tri('folha',[o+[0,.45,0],o+[math.cos(a)*.42,.85+.2*(k%2),math.sin(a)*.42],o+[math.cos(a+.4)*.36,.6,math.sin(a+.4)*.36]],UP,[(0,0)]*3) for k,a in enumerate(np.linspace(0,math.tau,11)[:-1])]
    # patio: piso acompanha o terreno, meio metro acima da calcada, contido por mureta de pedra
    alto=lambda x,z:P(x,z)+.42*min(1.,max(0.,(-290.6-z)/3.)) 
    igr=shapely.affinity.affine_transform(BAS,[1,0,0,-1,XC,ZF]) if hasattr(shapely,'affinity') else BAS
    GR=[box(-247.6,-339.5,-226.4,-305),box(-233,-303.5,-223.4,-296)]
    piso=PATIO.difference(igr.buffer(-.4))
    def manta(sup,pg,dy,passo=4.):
        x0,z0,x1,z1=pg.bounds
        for i in range(math.floor(x0/passo),math.ceil(x1/passo)):
            for j in range(math.floor(z0/passo),math.ceil(z1/passo)):
                c_=pg.intersection(box(i*passo,j*passo,(i+1)*passo,(j+1)*passo)); m.poli(sup,c_,lambda x,z:np.array([x,alto(x,z)+dy,z]),UP) if c_.area>.01 else None
    verde=unary_union(GR); frente=box(-222,-292.5,-190.6,-289.7).union(box(-221.5,-299.5,-191,-292)); manta('adro',piso.difference(verde).difference(frente),.04); manta('tijolao',piso.intersection(frente).difference(verde),.045); manta('relva',verde,.03)
    def fileira(A,B,fn,passo): A,B=np.array(A,float),np.array(B,float); L=np.linalg.norm(B-A); n=max(1,int(round(L/passo))); [fn(A+(B-A)*k/n,A+(B-A)*(k+1)/n) for k in range(n)]
    def mureta(a,b):
        for q0 in(0,1):
            t=(b-a)/np.linalg.norm(b-a); n=np.array([t[1],-t[0]])*(.2 if q0 else -.2); y=lambda p:alto(*p)+.30; m.quad('galpao',*[np.array([p[0]+n[0],y_,p[1]+n[1]]) for p,y_ in((a,P(*a)-.8),(b,P(*b)-.8),(b,y(b)),(a,y(a)))],np.array([n[0],0,n[1]]),((0,0),(3,0),(3,1.6),(0,1.6)))
        n=np.array([t[1],-t[0]])*.26; m.quad('degrau',*[np.array([p[0]+s*n[0],y(p),p[1]+s*n[1]]) for p,s in((a,1),(b,1),(b,-1),(a,-1))],UP)
    def grade(h0,dens=.135):
        def f(a,b):
            L=np.linalg.norm(b-a); n=int(L/dens); t=(b-a)/L; T3=np.array([t[0],0,t[1]]); Q=np.array([-t[1],0,t[0]]); y=lambda p:(alto(*p)+h0)
            g.caixa('ferro',np.array([a[0],y(a)-.1,a[1]]),T3*.035,Q*.035,2.35,(.5,.5,.5))
            for k in range(1,n): p=a+t*dens*k; o=np.array([p[0],y(p)+.06,p[1]]); g.quad('ferro',o-T3*.009,o+T3*.009,o+T3*.009+[0,1.95,0],o-T3*.009+[0,1.95,0],Q,None,(.5,.5,.5))
            for h in(.16,1.75): A=np.array([a[0],y(a)+h,a[1]]); B=np.array([b[0],y(b)+h,b[1]]); g.quad('ferro',A,B,B+[0,.045,0],A+[0,.045,0],Q,None,(.5,.5,.5))
            S.quad('colisao',np.array([a[0],P(*a)-1,a[1]]),np.array([b[0],P(*b)-1,b[1]]),np.array([b[0],y(b)+2,b[1]]),np.array([a[0],y(a)+2,a[1]]),Q)
        return f
    x0,z0,x1,z1=PATIO.bounds
    for A,B,mu in(((x0,z0),(x0,z1),1),((x0,z1),(-221.5,z1),1),((-221.5,z1),(x1,z1),0),((x1,z1),(x1,-300.),1),((x1,-300.),(x1,z0),1),((x1,z0),(x0,z0),1)): fileira(A,B,mureta,3.) if mu else None; fileira(A,B,grade(.30 if mu else .02),3.2)
    # meio-fio pintado de branco e laranja (foto do lado oeste)
    def fio(a,b,cor): t=(b-a)/np.linalg.norm(b-a); o=(a+b)/2; m.caixa(cor,np.array([o[0],P(*o)-.2,o[1]]),np.array([t[0],0,t[1]])*np.linalg.norm(b-a)/2,np.array([-t[1],0,t[0]])*.09,.38)
    k_=[0]
    def alt_(a,b): k_[0]+=1; fio(a,b,('caiado','laranja','caiado')[k_[0]%3])
    fileira((-246.,-287.75),(-193.,-287.75),alt_,1.9)
    # ---------------- capelinha e CEP, ao lado
    y=max(P(-182.4,-291.4),P(-186,-299))+.1; cx,cz=CAPELA.centroid.x,CAPELA.centroid.y; cw,cd=7.4,8.; Yb=Y0; Y0=y; ZFb=ZF; W=lambda u,y_,d:np.array([cx+u,Y0+y_,cz+cd/2-d])
    q=Plano((-cw/2,0),(cw/2,0),(0,-9)); c=cw/2; po=q.porta(c,1.5,3.6,.15,((0,0),(.12,.1))); v2=[arcoJ(c+s*2.35,.62,4.3,1.6) for s in(-1,1)]; m.poli(BR,Polygon([(0,-1.5),(cw,-1.5),(cw,5.4),(c,8.3),(0,5.4)]).difference(unary_union([po]+v2)),lambda p,r:q.P(p,r),q.n); [q.poli('escuro',v,-.12) for v in v2]; [q.anel(MO,v,-.12,0) for v in v2]; q.rosacea(c,5.6,.5); [q.barra(LA,(c-s*(c+.25),5.2),(c,8.2),.24,-.2,.2) for s in(-1,1)]; [q.cx(LA,a,a+.5,-1.5,5.3,0,.14) for a in(0,cw-.5)]; q.cx(LA,0,cw,4.55,4.7,0,.08)
    q.cx('caiado',c-.05,c+.05,8.3,9.3,-.05,.05); q.cx('caiado',c-.28,c+.28,8.85,8.95,-.05,.05)
    for s in(-1,1):
        q=Plano((s*cw/2,0),(s*cw/2,cd),(s*20,4)); vs=[arcoJ(x,.8,4.2,1.7) for x in(2.2,5.8)]; q.muro(box(0,-1.5,cd,5.4),vs); [q.fecha('vitral',v) for v in vs]; m.quad('telha',W(s*(cw/2+.35),5.15,-.05),W(s*(cw/2+.35),5.15,cd+.2),W(0,8.25,cd+.2),W(0,8.25,-.05),np.array([s*.8,1,0]))
    q=Plano((-cw/2,cd),(cw/2,cd),(0,50)); q.muro(Polygon([(0,-1.5),(cw,-1.5),(cw,5.4),(c,8.2),(0,5.4)]))
    b=CEP.bounds; y=max(P(*p) for p in((b[0],b[1]),(b[0],b[3]),(b[2],b[1]),(b[2],b[3])))+.1; L_,D_=b[2]-b[0],b[3]-b[1]; Lx=lambda n,w,h,s0:[('janela',(k+.5)*L_/n,w,h,s0,False) for k in range(n)]
    ja=Lx(9,1.9,1.15,4.0)+[('porta',L_/2,2.6,2.6,0.,False)]+[v for v in Lx(9,1.9,1.2,1.) if abs(v[1]-L_/2)>2.6]; lt=[('janela',(k+.5)*D_/5,1.6,1.15,h,False) for k in range(5) for h in(1.,4.)]
    cedro.predio(m,((b[0]+b[2])/2,(b[1]+b[3])/2),L_,D_,0.,y,5.9,2.1,'cinza','vidro',[Lx(9,1.9,1.15,4.),ja],[lt,lt],'quatro',mold='caiado')
    o=np.array([b[0]+3.6,y+3.75,b[3]+.12]); m.caixa('escuro',o,E*1.55,np.array([0,0,.06]),2.0,(1,1,1),'xXzZYy')
    # palmeira imperial entre a igreja e a capela
    px,pz=-191.9+.0,-296.5; px=-192.6; py=P(px,pz); m.torno('tronco',np.array([px,py-.3,pz]),[(.42,0),(.40,1.2),(.30,3.),(.27,9.),(.25,14.),(.20,14.6)],10); m.torno('folha',np.array([px,py+14.2,pz]),[(.21,0),(.24,.5),(.16,2.)],8); tp_=np.array([px,py+15.9,pz]); rg=np.random.default_rng(3)
    for k in range(17):
        a=k*2.399; el=rg.uniform(-.25,1.05); h=np.array([math.cos(a),0,math.sin(a)]); l=np.array([-h[2],0,h[0]]); R=3.9; pts=[tp_+h*R*t*math.cos(el*.8)+UP*(R*t*math.sin(el)-2.6*t*t) for t in np.linspace(0,1,11)]
        for i in range(10):
            A,B=pts[i],pts[i+1]
            for s in(-1,1): w=.95*math.sin(math.pi*min(.97,(i+1.2)/11.5))**.6; q=l*s*w-UP*w*.45+(B-A)*.7; m.tri('folha',[A,(A+B)/2,A+q],UP+l*s*.3,[(0,0)]*3,(.8+.3*rg.random(),)*3); m.tri('folha',[(A+B)/2,B,(A+B)/2+q],UP+l*s*.3,[(0,0)]*3,(.8+.3*rg.random(),)*3)
    # postes de duas asas da praca e do canteiro central
    LUZ=[]
    for x,z,a in((-221.2,-280.,0.),(-198.6,-280.,0.),(-184.8,-280.,0.),(-213.,-256.5,1.57),(-251.,-233.5,1.57),(-250.9,-289.2,.8)):
        o=np.array([x,P(x,z)-.2,z]); m.torno('poste',o,[(.10,0),(.09,1.),(.06,8.9),(0,8.95)],8); h=np.array([math.cos(a),0,math.sin(a)]); l=np.array([-h[2],0,h[0]])
        for s in(-1,1):
            p=o+[0,8.7,0]; q=p+h*s*1.35+[0,.55,0]; m.quad('poste',p-l*.05,p+l*.05,q+l*.22,q-l*.22,UP); m.quad('poste',p-l*.05-[0,.1,0],p+l*.05-[0,.1,0],q+l*.22-[0,.06,0],q-l*.22-[0,.06,0],-UP); r=p+h*s*.75+[0,.17,0]; m.quad('lampada',r-l*.13,r+l*.13,q+l*.18-[0,.09,0],q-l*.18-[0,.09,0],-UP)
        LUZ.append([x-XC,float(o[1]+8.8),z-ZF])
    ARV=[(-226.,-300.5,.8),(-228.6,-306.5,1.),(-228.2,-312.,1.05),(-228.8,-318.,1.1),(-230.6,-324.5,1.2),(-229.4,-331.,1.2),(-236.5,-309.,1.),(-237.4,-317.,1.15),(-236.8,-325.5,1.2),(-237.,-334.,1.1),(-244.,-313.,1.),(-243.6,-322.,1.1),(-244.2,-331.5,1.05),(-194.6,-322.,.9),(-259.8,-262.5,.7),(-259.8,-256.,.75),(-259.8,-248.,.7),(-259.8,-240.5,.75)]
    # sobrado de onde a foto da praca foi tirada: balaustrada de arcos ocre e pinaculos
    zs=(-249.4,-224.6); xs=-271.2; yb=P(-268,-237)+6.4; V=np.array([1.,0,0]); L=zs[1]-zs[0]; ct=box(0,0,L,1.02).difference(unary_union([arcoJ(k*.62+.5,.36,.86,.12) for k in range(int((L-.6)/.62))]))
    for z,n in((.0,1),(-.26,-1)): m.poli('ocre_velho',ct,lambda p,q,z=z:np.array([xs+z,yb+q,zs[0]+p]),V*n)
    m.caixa('galpao',np.array([xs-.13,yb+1.0,(zs[0]+zs[1])/2]),V*.22,np.array([0,0,1.])*L/2,.16,(1.3,1.2,1.05),'xXzZYy')
    for z in(zs[0],-239.4,-229.5,zs[1]): m.caixa('ocre_velho',np.array([xs-.13,yb,z]),V*.2,np.array([0,0,.2]),1.2); m.torno('ocre_velho',np.array([xs-.13,yb+1.2,z]),[(.15,0),(.12,.14),(.2,.22),(.2,.42),(.13,.49),(.2,.55),(.165,.60),(.03,1.05),(0,1.06)],8)
    M=os.path.join(AQUI,'../game/models/'); cedro.grava(M+'catedral.glb',{'igreja':m,'grade':g,'colisao':S})
    json.dump({'origem':[XC,ZF],'luzes':[[round(float(v),2) for v in q] for q in LUZ],'arvores':[[round(x-XC,2),round((alto(x,z) if PATIO.contains(Point(x,z)) else P(x,z))-.05,2),round(z-ZF,2),e] for x,z,e in ARV],'letreiros':[['CEP',float(b[0]+3.6-XC),float(y+4.75),float(b[3]+.2-ZF),0.,1.15],['Α',-2.05,Yb+4.9,.27,0.,.5],['Ω',2.05,Yb+4.9,.27,0.,.5]]},open(os.path.join(AQUI,'../game/data/catedral.json'),'w'))
