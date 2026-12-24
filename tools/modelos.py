"""Modela carros, animais, arvores e a Galinha Choca (Blender/bpy + numpy). Uso: python modelos.py [carros|bichos|galinha]"""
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
def car(name,C):
    reset()
    paint=mat('Pintura',(.7,.02,.02),.28,.35); glass=mat('Vidro',(.02,.03,.04),.06,.3); black=mat('Preto',(.02,.02,.02),.6); chrome=mat('Cromado',(.7,.7,.72),.2,1)
    head=mat('Farol',(.9,.9,.85),.15,0,(1,.95,.8)); tail=mat('Lanterna',(.5,.01,.01),.2,0,(1,.03,.02)); plate=mat('Placa',(.75,.75,.75),.5); seta=mat('Pisca',(.9,.35,.02),.3)
    Lh=C['L']/2; W=C['W']/2; wr=C['wr']; yf,yr=C['axles']
    # casco: secoes ao longo de y, meio perfil em anel
    ys=sorted(set([round(y,3) for y in np.linspace(-Lh,Lh,34)]+[round(p[0],3) for p in C['deck']]+[Lh-.05,-Lh+.05]))
    ring=[];V=[]
    for y in ys:
        t=abs(y)/Lh; w=W*(1-C.get('tap',.10)*t**3.2-(.045 if t>.985 else 0)); top=interp(C['deck'],y); bot=C['clear']+(.10*max(0,(t-.72)/.28)**1.5); belt=min(top-.03,C['belt']); 
        f=C.get('flare',.03)*max(math.exp(-((y-yf)/.42)**2),math.exp(-((y-yr)/.42)**2)); sh=C.get('tumble',.05)
        prof=[(0,bot),(w*.86,bot),(w*.975,bot+.06),(w+f*.7,bot+.20),(w+f,(bot+belt)/2+.03),(w+f*.5,belt-.05),(w-.012,belt),(w-sh-.02,top-.012),(w*.72,top+.012),(w*.36,top+.022),(0,top+.026)]
        ring.append([(x,y,z) for x,z in prof])
    n=len(ring[0])
    for r in ring: V+=r
    F=[]; 
    for i in range(len(ys)-1):
        for j in range(n-1): a=i*n+j; F.append((a,a+1,a+n+1,a+n))
    F.append(tuple(range(n))[::-1]); F.append(tuple((len(ys)-1)*n+j for j in range(n)))
    b=obj('Casco',V,F,[paint]); m=b.modifiers.new('m','MIRROR'); m.use_clip=True; m.merge_threshold=.002; apply(b)
    bm=bmesh.new(); bm.from_mesh(b.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(b.data); bm.free()
    for y in(yf,yr):
        c=cyl('cut',(0,y,wr+.01),wr+.055,W*2+1,'X',black,28); b.data.materials.append(black) if len(b.data.materials)<2 else None
        # caixa de roda: corta so as laterais
        core=boxo('core',(0,y,wr),(W*2-.52,2,2),black); mm=c.modifiers.new('d','BOOLEAN'); mm.object=core; mm.operation='DIFFERENCE'; mm.solver='EXACT'; apply(c); bpy.data.objects.remove(core)
        mm=b.modifiers.new('b','BOOLEAN'); mm.object=c; mm.operation='DIFFERENCE'; mm.solver='EXACT'; apply(b); bpy.data.objects.remove(c)
    b.modifiers.new('w','WEIGHTED_NORMAL'); 
    # faixa preta embaixo (saia) via material
    parts=[b]
    # cabine: vidro + colunas + teto
    G=C['cab']  # base tras, topo tras, topo frente, base frente (y,z)
    (y0,z0),(y1,z1),(y2,z2),(y3,z3)=G; wb=W-.075; wt=W*C.get('roofw',.74)
    def quadgrid(): pass
    def P(y,z,wd): return [(-wd,y,z),(wd,y,z)]
    vb,vt=wb-.03,wt-.03; v=[(-vb,y0,z0),(vb,y0,z0),(-vt,y1,z1),(vt,y1,z1),(-vt,y2,z2),(vt,y2,z2),(-vb,y3,z3),(vb,y3,z3)]
    cab=obj('Cab',v,[(2,3,5,4),(0,2,4,6),(1,7,5,3)],[glass],smooth=False); parts.append(cab)
    for (ya,za,wa),(yb,zb,wb2),dr in(((y0,z0,wb-.045),(y1,z1,wt-.045),-1),((y3,z3,wb-.045),(y2,z2,wt-.045),1)): # para-brisa e vigia curvos
        gv=[];nu,nv=11,6
        for i in range(nv):
            for j in range(nu): t=i/(nv-1);x=j/(nu-1)*2-1; bw=(1-x*x); gv.append((x*(wa+(wb2-wa)*t),ya+(yb-ya)*t+dr*(.10*bw*(1-t*.6)+.03*math.sin(math.pi*t)),za+(zb-za)*t+.02*bw*t+.02*math.sin(math.pi*t)))
        parts.append(obj('vd',gv,[((i*nu+j,i*nu+j+1,(i+1)*nu+j+1,(i+1)*nu+j) if dr<0 else (i*nu+j+1,i*nu+j,(i+1)*nu+j,(i+1)*nu+j+1)) for i in range(nv-1) for j in range(nu-1)],[glass]))
    def bar(a,b_,wa,ta,m,off=.006):  # viga chata entre dois pontos
        a,b_=Vector(a),Vector(b_); d=(b_-a); L=d.length; d.normalize(); o=boxo('bar',(0,0,0),(wa,ta,L),m,.008); q=d.to_track_quat('Z','X'); o.data.transform(Matrix.Translation((a+b_)/2)@q.to_matrix().to_4x4()); return o
    for s in(-1,1):
        k=C.get('pil',(.09,.07,.12))
        parts+=[bar((s*wb,y3,z3),(s*wt,y2,z2),k[1],.05,paint),bar((s*wb,y0,z0),(s*wt,y1,z1),k[2],.07,paint),bar((s*(wt+.0),y1,z1),(s*(wt+.0),y2,z2),.06,.05,paint)]
        for by in C['bpil']: 
            tt=(z1+z2)/2; parts.append(bar((s*(wb+.004),by,z0),(s*(wt+.006),by-.06*0+C.get('bl',0),tt-.01),k[0],.035,paint if C.get('bpaint',0) else black))
        if 'cq' in C: # coluna traseira larga
            a,bq=C['cq']; vq=[(s*(wb+.006),y0,z0),(s*(wb+.006),a,z0),(s*(wt+.008),bq,z1+.0),(s*(wt+.008),y1,z1)]
            parts.append(obj('cq',vq,[(0,1,2,3) if s<0 else (3,2,1,0)],[paint],smooth=False))
        parts.append(boxo('esp',(s*(W+.05),y3-.32,C['belt']+.10),(.17,.09,.11),C.get('mirror') and black or paint,.02))
        parts.append(boxo('friso',(s*(W+.012),(yf+yr)/2,(C['clear']+C['belt'])/2+.02),(.02,(yf-yr)-2*wr-.16,.05),black,.005))
        parts.append(boxo('saia',(s*(W-.02),(yf+yr)/2,C['clear']+.05),(.05,(yf-yr)-2*wr-.12,.11),black,.01))
        for dy in C['doors']: parts.append(boxo('porta',(s*(W+.0035),dy,(C['clear']+C['belt'])/2+.08),(.012,.010,C['belt']-C['clear']-.2),black)); 
        parts.append(boxo('maca',(s*(W+.012),C['doors'][-1]+.16,C['belt']-.12),(.02,.15,.035),black,.005))
    ro=C.get('rake',.03); rv=[];ny=7;nx=9
    for i in range(ny):
        for j in range(nx):
            u,w_=i/(ny-1),j/(nx-1)*2-1; rv.append((w_*(wt+.015),y1-.03+(y2-y1+.06)*u,z1+(z2-z1)*u+.022+.045*(1-abs(w_)**3)*math.sin(math.pi*min(max(u,.08),.92))))
    parts.append(obj('Teto',rv,[(i*nx+j,i*nx+j+1,(i+1)*nx+j+1,(i+1)*nx+j) for i in range(ny-1) for j in range(nx-1)],[paint]))
    # frente e traseira
    zf=interp(C['deck'],Lh-.02); zr=interp(C['deck'],-Lh+.02); wf=W*(1-C.get('tap',.10))-.02; hl=C['head']; tl=C['tail']
    parts.append(boxo('pcF',(0,Lh-.03,C['clear']+.17),(wf*2+.05,.17,.17),C.get('bump')=='paint' and paint or black,.035)); parts.append(boxo('pcT',(0,-Lh+.03,C['clear']+.18),(wf*2+.05,.17,.17),C.get('bump')=='paint' and paint or black,.035))
    parts.append(boxo('grade',(0,Lh+.0,zf-.11),(wf*2-.1 if hl[0]!='round' else wf*2-.06,.05,C.get('gh',.13)),black,.01))
    parts.append(boxo('entrada',(0,Lh+.045,C['clear']+.10),(wf*1.1,.05,.08),black,.01))
    for s in(-1,1):
        if hl[0]=='round':
            for q in range(hl[1]): parts.append(cyl('f',(s*(wf-.13-q*.19),Lh+.015,zf-.11),.075,.05,'Y',head,20)); parts.append(cyl('fa',(s*(wf-.13-q*.19),Lh+.008,zf-.11),.088,.05,'Y',chrome,20))
        else: parts.append(boxo('f',(s*(wf-hl[1]/2-.02),Lh+.012,zf-.11),(hl[1],.06,hl[2]),head,.015)); parts.append(boxo('p',(s*(wf+.0),Lh-.03,zf-.11),(.05,.1,hl[2]),seta,.01))
        if tl[0]=='round':
            for q in range(tl[1]): parts.append(cyl('t',(s*(wf-.13-q*.2),-Lh-.008,zr-.15),.085-.014*q,.05,'Y',tail,20))
        else: parts.append(boxo('t',(s*(wf-tl[1]/2-.02),-Lh-.006,zr-.05-tl[2]/2-.03),(tl[1],.06,tl[2]),tail,.012))
        parts.append(cyl('esc',(s*.42,-Lh+.05,C['clear']+.045),.028,.20,'Y',black,12)) if s>0 or C.get('dual') else None
    parts.append(boxo('placaF',(0,Lh+.118,C['clear']+.18),(.40,.012,.12),plate)); parts.append(boxo('placaT',(0,-Lh-.03 if tl[0]!='round' else -Lh-.02,zr-.30),(.40,.02,.12),plate))
    # traseira e capo: vincos, moldura dos vidros, gomos das lanternas, friso, emblema
    zb=C['clear']+.27; zt=zr-.035; yy=-Lh-.012
    if tl[0]!='round':
        parts.append(boxo('painel',(0,yy+.004,zr-.08-tl[2]/2),(2*(wf-tl[1]-.05),.016,tl[2]),black,.004))
        for s in(-1,1):
            x=s*(wf-tl[1]/2-.02); z=zr-.08-tl[2]/2
            parts.append(boxo('mold',(x,-Lh+.004,z),(tl[1]+.025,.06,tl[2]+.025),black,.008))
            for k in range(1,3): parts.append(boxo('gomo',(x,-Lh-.037,z-tl[2]/2+tl[2]*k/3),(tl[1]-.01,.006,.008),black))
            parts.append(boxo('re',(x-s*tl[1]*.36,-Lh-.036,z),(tl[1]*.2,.008,tl[2]*.28),plate,.002)); parts.append(boxo('pis',(x+s*tl[1]*.37,-Lh-.036,z+tl[2]*.34),(tl[1]*.2,.008,tl[2]*.26),seta,.002))
    else: parts.append(boxo('painel',(0,yy+.004,zr-.15),(2*wf-.12,.014,.22),black,.02))
    parts.append(boxo('emb',(0,-Lh-.022,zr-.10),(.16,.01,.022),chrome,.003)); parts.append(boxo('fr',(0,-Lh-.058,C['clear']+.20),(wf*2-.02,.012,.022),chrome,.004)); parts.append(boxo('ff',(0,Lh+.058,C['clear']+.20),(wf*2-.02,.012,.022),chrome,.004))
    for x in(-.16,-.10,-.05,.02,.07,.12,.17): parts.append(boxo('letra',(x,-Lh-.045,zr-.30),(.026,.012,.062),black))
    for (ya,za,wa),(yb,zb2,wb2),dr in(((y0,z0,wb),(y1,z1,wt),-1),((y3,z3,wb),(y2,z2,wt),1)):   # borracha preta seguindo a curva do vidro
        def pt(x,t): bw=1-x*x; w_=wa+(wb2-wa)*t-.045; return Vector((x*w_,ya+(yb-ya)*t+dr*(.10*bw*(1-t*.6)+.03*math.sin(math.pi*t)+.006),za+(zb2-za)*t+.02*bw*t+.02*math.sin(math.pi*t)+.004))
        vs=[];fs=[]
        for t0,t1 in((0.,.07),(.93,1.)):
            for k in range(12): x=k/11*2-1; i=len(vs); vs+=[pt(x,t0),pt(x,t1)]; fs+=[(i,i+2,i+3,i+1) if dr<0 else (i+1,i+3,i+2,i)] if k<11 else []
        for x0,x1 in((-1,-.95),(.95,1)):
            for k in range(7): i=len(vs); vs+=[pt(x0,k/6),pt(x1,k/6)]; fs+=[(i,i+1,i+3,i+2) if dr<0 else (i+2,i+3,i+1,i)] if k<6 else []
        parts.append(obj('borr',vs,fs,[black]))
    def vinco(pts,e=.007):
        for a_,b_ in zip(pts,pts[1:]): parts.append(bar(a_,b_,e,e,black))
    dk=lambda y: interp(C['deck'],y)+.010
    if y0-(-Lh)>.35: vinco([(-wf*.80,y0-.12,dk(y0-.12)),(-wf*.80,-Lh+.06,dk(-Lh+.06))]); vinco([(wf*.80,y0-.12,dk(y0-.12)),(wf*.80,-Lh+.06,dk(-Lh+.06))])
    for s in(-1,1): vinco([(s*wf*.86,y,dk(y)) for y in np.linspace(y3+.14,Lh-.10,6)])
    if C.get('wing'):
        zz=zr+C['wing']; parts.append(boxo('asa',(0,-Lh+.16,zz),(wf*2-.02,.26,.03),paint,.012,)); 
        for s in(-1,1): parts.append(boxo('asaL',(s*(wf-.12),-Lh+.18,zz-C['wing']/2),(.03,.18,C['wing']),paint,.005))
    o=join([p for p in parts if p],'Carroceria')
    # roda
    tire=mat('Pneu',(.025,.025,.025),.9); rim=mat('Roda',(.62,.63,.66),.25,.9)
    tw=C.get('tw',.19); w=[cyl('pn',(0,0,0),wr,tw,'X',tire,28)]
    bm=bmesh.new(); bm.from_mesh(w[0].data); bmesh.ops.bevel(bm,geom=[e for e in bm.edges if len(e.link_faces)==2 and any(len(f.verts)>4 for f in e.link_faces)],offset=.025,segments=2,affect='EDGES'); bm.to_mesh(w[0].data); bm.free()
    rr=wr*C.get('rim',.66)
    for s in(-1,1): w.append(cyl('aro',(s*(tw/2+.001),0,0),rr,.008,'X',black,28)); w.append(cyl('cubo',(s*(tw/2+.008),0,0),rr*.24,.03,'X',rim,14))
    ns=C.get('spokes',5)
    for s in(-1,1):
        for k in range(ns):
            a=2*math.pi*k/ns; r_=boxo('raio',(s*(tw/2+.006),0,rr*.55),(.02,rr*C.get('sw',.24),rr*.86),rim,.004); r_.data.transform(Matrix.Rotation(a,4,'X')); w.append(r_)
        tb=[];tf=[];M=28
        for k in range(M):
            a=2*math.pi*k/M
            for r_ in(rr,rr*.88): tb.append((s*(tw/2+.012),r_*math.cos(a),r_*math.sin(a)))
        for k in range(M): a=2*k;b2=2*((k+1)%M); tf.append((a,a+1,b2+1,b2)[::s])
        w.append(obj('borda',tb,tf,[rim],smooth=False))
    join(w,'Roda')
    export(name)
    return {'L':C['L'],'W':C['W'],'wr':wr,'eixos':[yf,yr],'bitola':C['W']-tw-.06}
CARS={
 'gorila':dict(L=3.82,W=1.60,wr=.29,axles=(1.17,-1.19),clear=.20,belt=.80,deck=[(-1.91,.80),(-1.75,.84),(-1.0,.86),(.72,.86),(1.0,.84),(1.8,.74),(1.91,.68)],cab=[(-1.86,.80),(-1.42,1.33),(.02,1.35),(.80,.84)],bpil=[-.42],doors=[.62,-.52],pil=(.08,.06,.14),cq=(-1.28,-1.12),head=('sq',.30,.14),tail=('sq',.26,.20),spokes=8,sw=.16,roofw=.76),
 'chevara':dict(L=4.15,W=1.58,wr=.29,axles=(1.22,-1.18),clear=.20,belt=.80,deck=[(-2.07,.80),(-1.95,.84),(-1.15,.86),(.62,.86),(.95,.85),(1.95,.76),(2.07,.70)],cab=[(-1.35,.84),(-.86,1.31),(.0,1.33),(.70,.85)],bpil=[-.38],doors=[.55,-.52],pil=(.07,.055,.12),cq=(-.98,-.70),head=('round',1),tail=('sq',.34,.13),spokes=5,sw=.3),
 'opalina':dict(L=4.66,W=1.78,wr=.32,axles=(1.36,-1.32),clear=.20,belt=.82,deck=[(-2.33,.80),(-2.2,.86),(-1.25,.89),(.55,.88),(.95,.88),(2.2,.80),(2.33,.72)],cab=[(-1.62,.87),(-.80,1.33),(-.05,1.35),(.66,.88)],bpil=[],doors=[.55,-.72],pil=(.07,.055,.13),cq=(-1.05,-.62),head=('round',2),tail=('round',2),spokes=5,sw=.34,rim=.64,gh=.16,tw=.22),
 'uninho':dict(L=3.66,W=1.55,wr=.28,axles=(1.14,-1.14),clear=.20,belt=.80,deck=[(-1.83,.80),(-1.75,.84),(-1.0,.86),(.86,.86),(1.05,.85),(1.72,.74),(1.83,.68)],cab=[(-1.79,.82),(-1.60,1.38),(-.04,1.41),(.92,.86)],bpil=[-.30,-1.05],doors=[.72,-.36,-1.1],pil=(.08,.06,.12),head=('sq',.26,.14),tail=('sq',.15,.30),spokes=6,sw=.22,roofw=.78),
 'skaia':dict(L=4.60,W=1.80,wr=.335,axles=(1.36,-1.30),clear=.15,belt=.80,deck=[(-2.30,.86),(-2.18,.92),(-1.35,.90),(.55,.86),(.95,.85),(2.05,.72),(2.30,.60)],cab=[(-1.62,.89),(-.72,1.27),(-.05,1.30),(.86,.85)],bpil=[],doors=[.62,-.66],pil=(.07,.06,.11),cq=(-1.02,-.62),head=('sq',.42,.13),tail=('round',2),spokes=6,sw=.22,rim=.76,bump='paint',wing=.24,flare=.055,tw=.25,dual=1,mirror=0),
}
def heavy():
    # onibus e caminhao do trafego
    for name,L,W,Hh,cor in(('onibus',11.5,2.5,3.1,(.9,.9,.88)),('caminhao',8.6,2.4,2.9,(.75,.12,.08))):
        reset(); paint=mat('Pintura',cor,.35,.1); glass=mat('Vidro',(.02,.03,.04),.08,.3); black=mat('Preto',(.03,.03,.03),.7); head=mat('Farol',(.9,.9,.85),.2,0,(1,.95,.8)); tail=mat('Lanterna',(.5,.01,.01),.3,0,(1,.03,.02)); tire=mat('Pneu',(.025,.025,.025),.9); rim=mat('Roda',(.6,.6,.6),.4,.7); wood=mat('Madeira',(.32,.17,.07),.8)
        p=[]
        if name=='onibus':
            p+=[boxo('c',(0,0,.42+(Hh-.42)/2),(W,L,Hh-.42),paint,.12),boxo('v',(0,-.1,2.05),(W+.03,L-1.3,.85),glass,.03),boxo('pb',(0,L/2-.03,1.95),(W-.24,.12,1.25),glass,.04),boxo('let',(0,L/2-.01,2.82),(W-.6,.1,.24),mat('Letreiro',(.9,.5,.05),.4,0,(1,.5,.05)),.01),boxo('fx',(0,0,1.15),(W+.02,L-.3,.32),mat('Faixa',(.02,.2,.55),.4),.01)]
            ax=[3.6,-3.2]
        else:
            p+=[boxo('cab',(0,L/2-1.05,1.75),(W,2.0,2.3),paint,.14),boxo('pb',(0,L/2-.04,2.2),(W-.3,.12,.85),glass,.04),boxo('vl',(0,L/2-.95,2.2),(W+.03,1.0,.65),glass,.03),boxo('ch',(0,-.5,.78),(1.0,L-1.2,.25),black),boxo('gr',(0,L/2-.01,1.25),(W-.7,.1,.5),black,.02),boxo('as',(0,-1.1,1.05),(W+.05,L-2.6,.12),wood),boxo('pc',(0,L/2+.0,.68),(W,.2,.3),black,.03)]
            for s in(-1,1):
                for k in range(4): p.append(boxo('gd',(s*W/2,-1.1,1.28+k*.33),(.05,L-2.6,.24),wood))
                for k in range(6): p.append(boxo('gv',(s*(W/2+.03),-1.1-(L-2.7)/2+k*(L-2.7)/5,1.75),(.06,.1,1.4),wood))
            for k in range(4): p.append(boxo('gt',(0,-L/2+.2,1.28+k*.33),(W,.05,.24),wood)); p.append(boxo('gf',(0,L/2-2.3,1.28+k*.33),(W,.05,.24),wood))
            ax=[2.9,-2.0,-3.2]
        for s in(-1,1): p+=[boxo('f',(s*(W/2-.28),L/2+.02,.95),(.3,.1,.2),head,.02),boxo('t',(s*(W/2-.25),-L/2+(.02 if name=='onibus' else .16),1.0),(.25,.1,.2),tail,.02)]
        for a in ax:
            for s in(-1,1): p+=[cyl('r',(s*(W/2-.16),a,.5),.5,.32,'X',tire,18),cyl('ri',(s*(W/2+.005),a,.5),.27,.03,'X',rim,12)]
        join(p,'Carroceria'); export(name)
# ------------------------------------------------------------------ animais, plantas, cercas (cor por vertice)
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
def plantas():
    rg=np.random.default_rng(5)
    def save(n,P,F,C,U={}):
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
    f=su(f,ell(-72,0,72*k,46,20,17*k,-.95),9)       # rabo erguido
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
    w=sys.argv[1:] or ['carros','bichos','galinha']; os.makedirs(OUT,exist_ok=True)
    if 'carros' in w: json.dump({k:car(k,C) for k,C in CARS.items()},open(OUT+'carros.json','w')); heavy()
    if 'bichos' in w: bichos(); plantas()
    if 'galinha' in w: galinha()
