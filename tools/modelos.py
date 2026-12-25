"""Modela animais, arvores e a Galinha Choca (Blender/bpy + numpy). Uso: python modelos.py [bichos|galinha]"""
import bpy,bmesh,math,sys,os,json
import numpy as np
from mathutils import Vector,Matrix
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/models/')
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n,c,r=.5,m=0.,e=None,a=1.):
    M=bpy.data.materials.get(n)
    if M: return M
    M=bpy.data.materials.new(n); M.use_nodes=True; b=M.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=m
    if e: b.inputs['Emission Color'].default_value=(*e,1); b.inputs['Emission Strength'].default_value=1
    if a<1: b.inputs['Alpha'].default_value=a
    return M
def obj(name,v,f,mats,mi=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v],[],f); me.validate(); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    for i,p in enumerate(me.polygons):
        p.use_smooth=smooth
        if mi is not None and i<len(mi): p.material_index=mi[i]
    return o
def apply(o,*mods):
    bpy.context.view_layer.objects.active=o; o.select_set(True)
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
def boxo(n,c,s,m,bev=.0,rot=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=Vector((v.co.x*s[0],v.co.y*s[1],v.co.z*s[2]))
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=2,affect='EDGES')
    me=bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o); me.materials.append(m)
    if rot: me.transform(Matrix.Rotation(rot[1],4,rot[0]))
    me.transform(Matrix.Translation(c)); return o
def cyl(n,c,r,d,axis,m,seg=20,r2=None):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r if r2 is None else r2,depth=d); me=bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
    if axis=='X': me.transform(Matrix.Rotation(math.pi/2,4,'Y'))
    if axis=='Y': me.transform(Matrix.Rotation(math.pi/2,4,'X'))
    me.transform(Matrix.Translation(c)); o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth=len(p.vertices)==4
    return o
def join(os_,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in os_: o.select_set(True)
    bpy.context.view_layer.objects.active=os_[0]; bpy.ops.object.join(); o=bpy.context.object; o.name=name; return o
def export(name):
    bpy.ops.export_scene.gltf(filepath=OUT+name+'.glb',export_format='GLB',export_apply=True,export_yup=True,export_vertex_color='ACTIVE')
    print(name,sum(len(o.data.loop_triangles) or len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
# ------------------------------------------------------------------ carros
# Blender: y = frente (vira -Z no Godot), z = cima. Perfis: (y, z)
def interp(P,y): P=sorted(P); return float(np.interp(y,[p[0] for p in P],[p[1] for p in P]))
def paintv(o,fn):
    me=o.data; ca=me.color_attributes.new('Col','FLOAT_COLOR','POINT')
    for i,v in enumerate(me.vertices): ca.data[i].color=(*fn(v.co),1)
    me.color_attributes.active_color=ca
VM=lambda: mat('Vert',(1,1,1),.9)
def skin(nodes,edges,sub=1,dec=None):
    me=bpy.data.meshes.new('s'); me.from_pydata([n[0] for n in nodes],edges,[]); o=bpy.data.objects.new('s',me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active=o; o.select_set(True)
    o.modifiers.new('k','SKIN'); 
    for i,n in enumerate(nodes): me.skin_vertices[0].data[i].radius=n[1] if isinstance(n[1],tuple) else (n[1],n[1])
    me.skin_vertices[0].data[0].use_root=True
    s=o.modifiers.new('u','SUBSURF'); s.levels=sub; apply(o)
    for p in o.data.polygons: p.use_smooth=True
    return o
def quad_animal(name,s,body,neck,headz,legs,horn,ear,pal,tail=.5):
    nk={'boi':1.3,'bode':1.25,'cavalo':1.6}[name]
    reset(); VM(); L,Wd,Ht=body  # comprimento, largura, altura do dorso; y = frente
    lz=Ht-Wd*.9
    n=[((0,-L*.42,lz),(Wd*.40,Wd*.44)),((0,-L*.15,lz-.02),(Wd*.5,Wd*.52)),((0,L*.18,lz),(Wd*.47,Wd*.55)),((0,L*.40,lz+.06),(Wd*.34,Wd*.42)),((0,L*.40+neck[0]*.6,lz+neck[1]*.6),(Wd*.2*nk,Wd*.30*nk)),((0,L*.40+neck[0],lz+neck[1]),(Wd*.19*nk,Wd*.23*nk)),((0,L*.40+neck[0]+headz[0],lz+neck[1]+headz[1]),(Wd*.13*nk,Wd*.14*nk))]
    e=[(0,1),(1,2),(2,3),(3,4),(4,5),(5,6)]
    for sx in(-1,1):
        for par,y in((0,-L*.40),(3,L*.36)):
            i=len(n); n+=[((sx*Wd*.27,y,lz*.72),(legs*1.7,legs*2)),((sx*Wd*.27,y+(.05 if par else -.05),lz*.38),(legs,legs)),((sx*Wd*.27,y,.03),(legs*.95,legs*1.05))]; e+=[(par,i),(i,i+1),(i+1,i+2)]
    o=skin(n,e,1); bz=o.data
    P=[o]; H=Vector(n[5][0])
    for sx in(-1,1):
        if horn: P.append(cyl('h',(0,0,0),.022,horn,'Z',VM(),6,.004)); P[-1].data.transform(Matrix.Translation(H+Vector((sx*Wd*.22,-.02,Wd*.22)))@Matrix.Rotation(sx*.7,4,'Y'))
        b=boxo('o',(0,0,0),(ear,.03,ear*.45),VM(),.008); b.data.transform(Matrix.Translation(H+Vector((sx*(Wd*.2+ear*.4),-.05,Wd*.08)))@Matrix.Rotation(sx*.3,4,'Y')); P.append(b)
    P.append(cyl('r',(0,-L*.5-.03,lz+.05-tail/2),.022,tail,'Z',VM(),6))
    o=join(P,name); bpy.context.view_layer.objects.active=o; o.data.materials.clear(); o.data.materials.append(VM())
    d=o.modifiers.new('d','DECIMATE'); d.ratio=.8; apply(o)
    paintv(o,lambda c:pal(c,H,lz)); export(name)
def bichos():
    import random
    def cow(c,H,lz):
        k=math.sin(c.x*5+c.y*3.1)+math.sin(c.y*4.3-c.z*3.7+1); base=(1,1,1) if k>-.2 else (.42,.30,.22)
        if c.z<.12 or (c.y>H.y+.22): return (.16,.12,.10)
        return base
    quad_animal('boi',1,(1.75,.72,1.42),(.42,.18),(.36,-.24),.052,.26,.19,cow,.8)
    quad_animal('bode',1,(.92,.36,.80),(.20,.24),(.19,-.12),.030,.16,.14,lambda c,H,lz:(.2,.15,.12) if c.z<.1 or c.y>H.y+.1 else ((1,1,1) if math.sin(c.y*7+c.x*4)>-.3 else (.35,.22,.14)),.14)
    quad_animal('cavalo',1,(1.72,.56,1.55),(.42,.55),(.40,-.24),.050,0,.12,lambda c,H,lz:(.12,.08,.06) if c.z<.35 or (c.y<-.86) or (c.z>lz+.25 and abs(c.x)<.05 and c.y<H.y) else (1,1,1),.75)
def leafcard(P,F,C,base,tip,w,col,droop=0,seg=3):
    base,tip=np.array(base,float),np.array(tip,float); d=tip-base; s=np.cross(d,[0,0,1]); 
    if np.linalg.norm(s)<1e-6: s=np.array([1.,0,0])
    s/=np.linalg.norm(s); i0=len(P)
    for k in range(seg+1):
        t=k/seg; c=base+d*t+np.array([0,0,-droop*t*t]); ww=w*math.sin(math.pi*min(.12+t*.88,.97)); P.append(tuple(c-s*ww)); P.append(tuple(c+s*ww)); C.append(col);C.append(col)
        if k: a=i0+2*(k-1); F.append((a,a+1,a+3,a+2))
def tube(P,F,C,pts,rad,col,n=5):
    i0=len(P)
    for (x,y,z),r in zip(pts,rad):
        for k in range(n): a=2*math.pi*k/n; P.append((x+r*math.cos(a),y+r*math.sin(a),z)); C.append(col)
    for i in range(len(pts)-1):
        for k in range(n): a=i0+i*n+k;b=i0+i*n+(k+1)%n; F.append((a,b,b+n,a+n))
def blob(P,F,C,c,r,col,rg,sq=.7):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1); i0=len(P)
    for v in bm.verts: k=rg.uniform(.8,1.2); P.append((c[0]+v.co.x*r*k,c[1]+v.co.y*r*k,c[2]+v.co.z*r*k*sq)); s=.65+.35*(v.co.z*.5+.5); C.append(tuple(x*s for x in col))
    for f in bm.faces: F.append(tuple(i0+v.index for v in f.verts))
    bm.free()
def folhas(P,F,C,rg,n,c,r,sz,col,qd=(0,.5)):
    """cartoes quadrados com UV; devolve {indice_vertice:(u,v)}"""
    U={}
    for k in range(n):
        d=rg.normal(0,1,3); d/=np.linalg.norm(d); p=np.array(c)+d*np.array(r)*rg.uniform(.55,1.); a=rg.normal(0,1,3); a/=np.linalg.norm(a); b=np.cross(a,d); b/=np.linalg.norm(b)+1e-9; a=np.cross(d,b); a=a+d*rg.normal(0,.4); s=sz*rg.uniform(.75,1.2); i=len(P); g=rg.uniform(.75,1.15)*(.7+.3*(d[2]*.5+.5))
        for q,(u,v) in enumerate(((0,0),(1,0),(1,1),(0,1))): P.append(tuple(p+a*s*(u*2-1)+b*s*(v*2-1))); C.append(tuple(x*g for x in col)); U[i+q]=(qd[0]+u*.5,qd[1]+v*.5)
        F.append((i,i+1,i+2,i+3))
    return U
def plantas(so=None):
    rg=np.random.default_rng(5)
    def save(n,P,F,C,U={}):
        if so and not n.startswith(so): return
        reset(); o=obj(n,P,F,[VM()],smooth=n in('juazeiro','mandacaru')); cols=np.array(C); ca=o.data.color_attributes.new('Col','FLOAT_COLOR','POINT')
        for i in range(len(o.data.vertices)): ca.data[i].color=(*cols[i],1)
        uv=o.data.uv_layers.new(name='UV')
        for l in o.data.loops: uv.data[l.index].uv=U.get(l.vertex_index,(-1,-1))
        export(n)
    for n,h,leaf in(('carnauba',9.,0),('coqueiro',8.,1)):
        P,F,C=[],[],[]; b=.0 if not leaf else 1.; tr=[(b*(t**2),0,h*t) for t in np.linspace(0,1,5)]; tube(P,F,C,tr,[.17,.14,.12,.11,.12],(.36,.31,.25),6); top=tr[-1]
        for k in range(20 if not leaf else 15):
            a=k*2.399; el=rg.uniform(-.5,1.2); L=1.5 if not leaf else 3.2
            tip=(top[0]+L*math.cos(a)*math.cos(el),top[1]+L*math.sin(a)*math.cos(el),top[2]+L*math.sin(el)*(.9 if not leaf else .55)+.1)
            if leaf: leafcard(P,F,C,top,tip,.32,(.20*rg.uniform(.8,1.2),.36,.11),1.3,4)
            else:   # leque
                st=np.array(top)+(np.array(tip)-top)*.45; g=rg.uniform(.85,1.15); col=(.30*g,.42*g,.22*g) if el>-.2 else (.45,.36,.2); leafcard(P,F,C,top,st,.03,col,0,1); d=np.array(tip)-top; d/=np.linalg.norm(d); s=np.cross(d,[0,0,1]);s/=np.linalg.norm(s)+1e-9
                for q in(-.9,-.45,0,.45,.9): leafcard(P,F,C,st,st+(d*math.cos(q)+s*math.sin(q))*.95,.10,col,.1,1)
        save(n,P,F,C)
    P,F,C=[],[],[]  # catingueira: galhos finos, pouca folha
    tube(P,F,C,[(0,0,0),(.1,0,.7),(.0,.1,1.2)],[.10,.08,.06],(.40,.36,.32))
    for k in range(9):
        a=k*2.4; r=rg.uniform(1.0,1.8); t=(r*math.cos(a),r*math.sin(a),rg.uniform(2.0,3.3)); m_=(t[0]*.5,t[1]*.5,1.9); tube(P,F,C,[(0,.05,1.0),m_,t],[.05,.03,.01],(.44,.40,.36),3)
    U=folhas(P,F,C,rg,40,(0,0,2.55),(1.6,1.6,.9),.80,(1,1,1),(.5,.5)); save('catingueira',P,F,C,U)
    P,F,C=[],[],[]  # mandacaru
    G_=(.20,.36,.18); tube(P,F,C,[(0,0,0),(0,0,1.2),(0,0,3.6),(0,0,3.75)],[.13,.14,.12,.03],G_,7)
    for k in range(5):
        a=k*1.3; r=.55+.12*(k%3); z=1.0+.28*k; tube(P,F,C,[(0,0,z),(r*.6*math.cos(a),r*.6*math.sin(a),z+.12)],[.08,.09],G_,6); tube(P,F,C,[(r*math.cos(a),r*math.sin(a),z+.02),(r*math.cos(a),r*math.sin(a),z+.6),(r*math.cos(a),r*math.sin(a),z+1.7),(r*math.cos(a),r*math.sin(a),z+1.8)],[.09,.10,.09,.02],G_,6)
    save('mandacaru',P,F,C)
    P,F,C=[],[],[]  # juazeiro: tronco + cartoes com textura de folhas
    tube(P,F,C,[(0,0,0),(.05,0,1.2),(0,.1,2.6)],[.22,.17,.13],(.33,.27,.22),6)
    for k in range(4): a=k*1.7; tube(P,F,C,[(0,0,1.9),(.8*math.cos(a),.8*math.sin(a),2.9)],[.10,.05],(.33,.27,.22),4)
    U=folhas(P,F,C,rg,85,(0,0,3.45),(2.0,2.0,1.25),1.0,(1,1,1)); save('juazeiro',P,F,C,U)
    P,F,C=[],[],[]  # moita: ramos secos e capim alto cruzados
    U=folhas(P,F,C,rg,9,(0,0,.38),(.45,.45,.3),.55,(.9,.9,.85),(.5,.5))
    for k in range(4):
        a=k*math.pi/4; i=len(P); w_=.62; F.append((i,i+1,i+2,i+3))
        for q,(u,v) in enumerate(((0,0),(1,0),(1,1),(0,1))): P.append(((u*2-1)*w_*math.cos(a),(u*2-1)*w_*math.sin(a),v*1.15-.03)); C.append((.9,.9,.9)); U[i+q]=(u*.5,v*.5)
    save('moita',P,F,C,U)
    P,F,C=[],[],[]  # cerca 4 m ao longo de y, estacas tortas + 3 arames
    for y in(-2,-.7,.7): tube(P,F,C,[(0,y,-.3),(rg.normal(0,.04),y+rg.normal(0,.04),1.35)],[.055,.045],(.34,.29,.24),5)
    for z in(.4,.75,1.1): 
        i=len(P); P+=[(0,-2,z-.012),(0,2,z-.012),(0,2,z+.012),(0,-2,z+.012)]; C+=[(.45,.43,.42)]*4; F.append((i,i+1,i+2,i+3))
    save('cerca',P,F,C)
    P,F,C=[],[],[]  # poste de concreto com luminaria; braco para +y
    g=(.56,.55,.52); tube(P,F,C,[(0,0,0),(0,0,8.5)],[.15,.10],g,6); tube(P,F,C,[(0,-.9,7.9),(0,.9,7.901)],[.05,.05],g,4)
    for a,b_ in(((0,0,7.0),(0,1.7,7.5)),): i=len(P); P+=[(-.04,0,7.0),(.04,0,7.0),(.04,1.7,7.5),(-.04,1.7,7.5)];C+=[g]*4;F+=[(i,i+1,i+2,i+3)]
    i=len(P)
    for x,y,z in((-.14,1.3,7.42),(.14,1.3,7.42),(.14,2.0,7.5),(-.14,2.0,7.5),(-.14,1.3,7.54),(.14,1.3,7.54),(.14,2.0,7.6),(-.14,2.0,7.6)): P.append((x,y,z)); C.append((1,.0,1))   # magenta = lampada
    F+=[(i,i+3,i+2,i+1),(i+4,i+5,i+6,i+7),(i,i+1,i+5,i+4),(i+1,i+2,i+6,i+5),(i+2,i+3,i+7,i+6),(i+3,i,i+4,i+7)]
    save('poste',P,F,C)
    P,F,C=[],[],[]  # arvore de mata fechada: copa larga e cheia, miolo escuro
    rg=np.random.default_rng(9); tube(P,F,C,[(0,0,-.6),(.1,0,2.2),(0,.15,4.2)],[.24,.18,.12],(.30,.25,.20),5)
    import mathutils; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1.); i=len(P)
    for v in bm.verts: P.append((v.co.x*2.2,v.co.y*2.2,4.4+v.co.z*1.5)); C.append((.045,.085,.022))
    F+=[tuple(i+v.index for v in f.verts) for f in bm.faces]; bm.free()
    U=folhas(P,F,C,rg,60,(0,0,4.6),(3.35,3.35,2.5),1.6,(1.02,1.05,.80)); save('mata',P,F,C,U)
    P,F,C=[],[],[]  # a mesma arvore vista de longe
    tube(P,F,C,[(0,0,-.6),(0,0,3.)],[.24,.18],(.30,.25,.20),3); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1.); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median().z<-.75],context='FACES'); i=len(P)
    for v in bm.verts: P.append((v.co.x*2.9,v.co.y*2.9,4.4+v.co.z*2.1)); C.append((.045,.085,.022))
    F+=[tuple(i+v.index for v in f.verts) for f in bm.faces]; bm.free()
    U=folhas(P,F,C,rg,17,(0,0,4.8),(3.0,3.0,2.3),2.3,(1.02,1.05,.80)); save('mata_longe',P,F,C,U)
def galinha():
    """Escultura da Pedra da Galinha Choca, escala 1:1. Eixo cabeca-rabo pelas posicoes do OSM."""
    from skimage import measure
    from scipy import ndimage as ndi
    J=json.load(open(OUT+'../data/mapa.json'))['galinha']; c=np.array(J['pos']); hd=np.array(J['cabeca'])-c; rb=np.array(J['rabo'])-c
    ax=hd-rb; ax=ax/np.linalg.norm(ax); s=np.array([-ax[1],ax[0]]); print('cabeca a',np.linalg.norm(hd),'m, rabo a',np.linalg.norm(rb),'m')
    st=2.; X,Y,Z=np.mgrid[-200:200:st,-150:150:st,-70:125:st]   # X = ao longo da galinha (cabeca +), Z sobre a cota base
    def ell(cx,cy,cz,rx,ry,rz,rot=0):
        x=X-cx;z=Z-cz; x,z=x*math.cos(rot)+z*math.sin(rot),-x*math.sin(rot)+z*math.cos(rot); q=np.sqrt((x/rx)**2+((Y-cy)/ry)**2+(z/rz)**2); return (q-1)*min(rx,ry,rz)
    def su(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
    topo=J['topo']-J['base']; k=topo/108.   # SRTM: cume ~409 m
    f=ell(0,0,-62,185,140,88)                       # ninho: macico da base
    f=su(f,ell(-8,0,26*k,80,56,52*k),22)            # corpo
    f=su(f,ell(-26,0,46*k,48,40,36*k,.20),16)       # dorso
    f=su(f,ell(48,0,34*k,34,34,40*k,-.35),14)       # peito
    f=su(f,ell(74,0,68*k,14,15,36*k,-.18),8)        # pescoco
    f=su(f,ell(86,0,97*k,21,13,13*k,.10),5)         # cabeca
    f=su(f,ell(106,0,90*k,14,7.5,7*k,-.35),4)        # bico
    f=su(f,ell(80,0,112*k,13,4.5,8*k),3)            # crista
    f=su(f,ell(-72,0,72*k,46,22,17*k,-.95),9)       # rabo erguido: paredao alto e largo, o ponto mais alto da pedra
    f=su(f,ell(-84,0,66*k,30,27,50*k,-.10),8); f=su(f,ell(-68,-4,92*k,13,14,24*k,.12),5)
    f=su(f,ell(-96,0,102*k,20,11,10*k,-1.05),6)
    rg=np.random.default_rng(3); n=sum(a*(lambda q:q/q.std())(ndi.gaussian_filter(rg.standard_normal(X.shape),(s1,s1,s2))) for a,s1,s2 in((2.4,12,12),(1.5,5,5),(1.0,2.2,2.2),(1.3,2.2,11),(1.0,9,1.1)))
    F=f+n*np.clip((Z+75)/60,.3,1); v,fa,_,_=measure.marching_cubes(F,0.); FS=ndi.gaussian_filter(np.minimum(F,14),4); v=v*st+[-200,-150,-70]
    reset(); W=np.column_stack([v[:,0]*ax[0]+v[:,1]*s[0],-(v[:,0]*ax[1]+v[:,1]*s[1]),v[:,2]])   # blender y = -z do jogo
    o=obj('Galinha',W,[tuple(int(i) for i in t) for t in fa],[mat('Rocha',(.5,.45,.4),.95)]); d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,46000/len(fa)); apply(o)
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); ca=o.data.color_attributes.new('Col','FLOAT_COLOR','POINT')
    for v in o.data.vertices: # oclusao: distancia media ate a rocha em volta
        g=(v.co.x*ax[0]-v.co.y*ax[1],v.co.x*s[0]-v.co.y*s[1],v.co.z); q=[int(np.clip((g[i]+(200,150,70)[i])/st,0,X.shape[i]-1)) for i in range(3)]; a=float(np.clip(.55+FS[tuple(q)]*.16,0,1)); ca.data[v.index].color=(a,a,a,1)
    o.data.color_attributes.active_color=ca; z=[v.co.z for v in o.data.vertices]; print('altura malha',min(z),max(z)); export('galinha')
if __name__=='__main__':
    w=sys.argv[1:] or ['bichos','galinha']; os.makedirs(OUT,exist_ok=True)
    if 'bichos' in w: bichos(); plantas()
    if 'galinha' in w: galinha()
    if 'mata' in w: plantas('mata')
