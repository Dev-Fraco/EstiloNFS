"""Modela portas, janelas, portoes, folhagem e capim em 3D e renderiza para textura (cor+alfa, normal+vidro). Uso: atlas.py fachada|folhas"""
import bpy,math,sys,os,random
import numpy as np
from mathutils import Vector,Matrix
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import modelos as M
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/textures/'); random.seed(7); C=2.4
def cena(w,h,px):
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=48; s.cycles.use_denoising=False; s.render.film_transparent=True; s.view_settings.view_transform='Standard'; s.render.resolution_x=int(w*px); s.render.resolution_y=int(h*px)
    wd=bpy.data.worlds.new('w'); wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); wd.node_tree.nodes['Background'].inputs[1].default_value=1.0; s.world=wd
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=max(w,h); o=bpy.data.objects.new('c',c); o.location=(w/2,-20,h/2); o.rotation_euler=(math.pi/2,0,0); bpy.context.collection.objects.link(o); s.camera=o; return s
def render(s,arq): s.render.filepath=arq; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'; s.render.image_settings.color_depth='8'; bpy.ops.render.render(write_still=True)
def normais(s,vidro=None):   # troca materiais por emissao da normal (tangente ao plano xz)
    s.view_settings.view_transform='Raw'; s.cycles.samples=16
    for m in bpy.data.materials:
        nt=m.node_tree; out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]; g=nt.nodes.new('ShaderNodeNewGeometry'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); cb=nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(g.outputs['Normal'],sp.inputs[0]); E=nt.nodes.new('ShaderNodeEmission')
        for src,dst in(('X','X'),('Z','Y')):
            ma=nt.nodes.new('ShaderNodeMath'); ma.operation='MULTIPLY_ADD'; ma.inputs[1].default_value=.5; ma.inputs[2].default_value=.5; nt.links.new(sp.outputs[src],ma.inputs[0]); nt.links.new(ma.outputs[0],cb.inputs[dst])
        cb.inputs['Z'].default_value=1.0 if m.name.startswith('Vidro') else 0.0; nt.links.new(cb.outputs[0],E.inputs[0]); nt.links.new(E.outputs[0],out.inputs['Surface'])
def fachada():
    M.reset(); s=cena(8*C,4*C,256/C)
    m=lambda n,c,r=.6,k=0.: M.mat(n,c,r,k)
    vid=m('Vidro',(.035,.05,.06),.1); br=m('Branco',(.74,.73,.69)); al=m('Aluminio',(.55,.56,.57),.3,.6); fe=m('Ferro',(.045,.045,.05),.5); mad=m('Madeira',(.27,.115,.045)); mad2=m('MadeiraC',(.40,.20,.085)); vd=m('Verde',(.05,.19,.13)); az=m('Azul',(.05,.16,.32)); cz=m('Chapa',(.42,.43,.43),.4,.5); pt=m('Peitoril',(.52,.50,.46)); esc=m('Escuro',(.02,.018,.016)); ama=m('Mostarda',(.5,.27,.05)); cort=m('Cortina',(.55,.47,.36))
    B=lambda x,z,w,h,y,d,mt,b=.006: M.boxo('b',(x,-y-d/2,z),(w,d,h),mt,min(b,w*.3,h*.3,d*.3) if b else 0)   # y = quanto sai da parede
    def moldura(x,z,w,h,mt,e=.09,d=.05,base=True):
        for sx in(-1,1): B(x+sx*(w/2+e/2),z+h/2,e,h+2*e,0,d,mt)
        B(x,z+h+e/2,w+2*e,e,0,d+.01,mt)
        if base: B(x,z-.035,w+.34,.07,0,.13,pt)
    def fundo(x,z,w,h,mt,y=-.14): B(x,z+h/2,w,h,y,.01,mt,0); [B(x+sx*w/2,z+h/2,.012,h,-.13,.13,br,0) for sx in(-1,1)]; B(x,z+h,w,.012,-.13,.13,br,0)
    def venez(x,z,w,h,mt,y=-.03):
        e=.055
        for sx in(-1,1): B(x+sx*(w/2-e/2),z+h/2,e,h,y,.04,mt)
        for zz in(z+e/2,z+h/2,z+h-e/2): B(x,zz,w-2*e,e,y,.04,mt)
        n=int(h/.055)
        for k in range(n):
            zz=z+e+(k+.5)*(h-2*e)/n; 
            if abs(zz-z-h/2)>e*.5: M.boxo('l',(x,-y-.012,zz),(w-2*e,.045,.010),mt,0,('X',.65))
    def grade(x,z,w,h,y=.05,n=9,arte=False):
        for k in range(n+1): B(x-w/2+w*k/n,z+h/2,.016,h,y,.016,fe,0)
        for zz in([.02,.33,.66,.98] if h>1.5 else [.02,.5,.98]): B(x,z+h*zz,w,.022,y-.004,.02,fe,0)
        if arte:
            for k in range(n): 
                bpy.ops.mesh.primitive_torus_add(location=(x-w/2+w*(k+.5)/n,-y,z+h*.5+.08),rotation=(math.pi/2,0,0),major_radius=w/n*.36,minor_radius=.008,major_segments=20,minor_segments=5); bpy.context.object.data.materials.append(fe)
    def pos(i,j): return (i+.5)*C,(3-j)*C   # centro x, base z (linha 0 no topo)
    # linha 0: janelas (peitoril a .55 da base da celula)
    x,z=pos(0,0);z+=.6; fundo(x,z,1.2,1.1,esc); moldura(x,z,1.2,1.1,br); venez(x-.3,z,.59,1.1,mad); venez(x+.3,z,.59,1.1,mad)
    x,z=pos(1,0);z+=.6; fundo(x,z,1.3,1.1,vid); moldura(x,z,1.3,1.1,br,.07); [B(x+q*.325,z+.55,.045,1.1,-.10,.03,al) for q in(-1.93,-.05,.05,1.93)]; [B(x,zz,1.3,.045,-.10,.03,al) for zz in(z+.02,z+1.08)]; grade(x,z,1.3,1.1,arte=True)
    x,z=pos(2,0);z+=.6; fundo(x,z,1.2,1.1,esc); moldura(x,z,1.2,1.1,br,.12,.07); venez(x-.3,z,.59,1.1,vd); venez(x+.3,z,.59,1.1,vd)
    x,z=pos(3,0);z+=.6; fundo(x,z,1.2,1.1,vid); moldura(x,z,1.2,1.1,pt,.06); B(x-.36,z+.55,.40,1.08,-.12,.01,cort,0); [B(x+q,z+.55,.04,1.1,-.09,.04,mad2) for q in(-.58,-.2,.2,.58)]; [B(x,zz,1.2,.04,-.09,.04,mad2) for zz in(z+.02,z+.55,z+1.08)]
    x,z=pos(4,0);z+=.15; fundo(x,z,2.0,2.05,vid); moldura(x,z,2.0,2.05,br,.05,.03,False); [B(x+q,z+1.02,.05,2.05,-.09,.04,al) for q in(-.97,-.33,.33,.97)]; B(x+.62,z+1.02,.62,2.0,-.13,.01,cort,0); B(x,z+.98,2.25,.05,.28,.05,al); B(x,z+.02,2.3,.10,0,.36,br); [B(x-1.1+k*.157,z+.5,.018,.95,.30,.018,al,0) for k in range(15)]
    x,z=pos(5,0);z+=.5; fundo(x-.4,z+.2,1.05,1.0,vid); moldura(x-.4,z+.2,1.05,1.0,br,.05); [B(x-.4+q,z+.7,.04,1.0,-.1,.03,al) for q in(-.5,0,.5)]; B(x+.68,z+.25,.72,.52,.02,.26,br,.02); bpy.ops.mesh.primitive_torus_add(location=(x+.58,-.285,z+.25),rotation=(math.pi/2,0,0),major_radius=.18,minor_radius=.012); bpy.context.object.data.materials.append(fe); [B(x+.58,z+.10+k*.05,.34,.008,.285,.008,fe,0) for k in range(7)]
    x,z=pos(6,0);z+=1.1; fundo(x,z,.7,.6,vid); moldura(x,z,.7,.6,br,.05); [M.boxo('b',(x,.06,z+.1+k*.14),(.68,.13,.012),al,0,('X',.7)) for k in range(4)]
    x,z=pos(7,0);z+=.6; fundo(x,z,1.2,1.1,esc); moldura(x,z,1.2,1.1,br,.10,.06); venez(x-.3,z,.59,1.1,az); venez(x+.3,z,.59,1.1,az)
    # linha 1: portas
    def tabuas(x,z,w,h,mt,n=6,y=-.05): [B(x-w/2+w*(k+.5)/n,z+h/2,w/n-.008,h,y,.04,mt,.008) for k in range(n)]
    def almof(x,z,w,h,mt,y=-.05):
        B(x,z+h/2,w,h,y,.03,mt)
        for a,b in((.08,.36),(.44,.62),(.70,.94)):
            for sx in(-1,1): B(x+sx*w*.235,z+h*(a+b)/2,w*.36,h*(b-a),y+.03,.018,mt,.014)
    x,z=pos(0,1); fundo(x,z,.9,2.1,esc); moldura(x,z,.9,2.1,br,.1,.05,False); almof(x,z,.9,2.1,mad); B(x+.36,z+1.02,.03,.12,0,.05,al)
    x,z=pos(1,1); fundo(x,z,.9,2.1,esc); moldura(x,z,.9,2.1,br,.07,.04,False); tabuas(x,z,.9,2.1,mad2); grade(x,z,.9,2.1,.03,6)
    x,z=pos(2,1); fundo(x,z,1.2,2.2,esc); moldura(x,z,1.2,2.2,br,.12,.07,False); tabuas(x-.3,z,.59,2.2,vd,4); tabuas(x+.3,z,.59,2.2,vd,4); B(x,z+1.1,1.18,.03,-.01,.02,vd)
    x,z=pos(3,1); fundo(x,z,1.2,2.2,esc); moldura(x,z,1.2,2.2,br,.12,.07,False); tabuas(x-.3,z,.59,2.2,az,4); tabuas(x+.3,z,.59,2.2,az,4); B(x,z+1.1,1.18,.03,-.01,.02,az)
    x,z=pos(4,1); fundo(x,z,.95,2.1,vid); moldura(x,z,.95,2.1,al,.05,.03,False); [B(x+q,z+1.05,.06,2.1,-.08,.04,al) for q in(-.44,.44)]; [B(x,zz,.95,.08,-.08,.04,al) for zz in(z+.05,z+.9,z+2.05)]; B(x,z+.47,.8,.78,-.09,.02,al)
    x,z=pos(5,1); [B(x-1.15+(k+.5)*.1,z+1.1,.085,2.2,-.02,.03+.018*(k%2),cz,.004) for k in range(23)]; [B(x,zz,2.32,.07,0,.05,cz) for zz in(z+.06,z+1.1,z+2.18)]; [B(x+q,z+1.1,.08,2.2,0,.06,cz) for q in(-1.14,0,1.14)]
    x,z=pos(6,1); fundo(x,z,2.3,2.2,esc,-.6); [B(x-1.14+k*.12,z+1.1,.026,2.2,0,.026,br,0) for k in range(20)]; [B(x,zz,2.32,.06,-.01,.05,br) for zz in(z+.05,z+.75,z+2.17)]; B(x,z+.4,2.3,.66,-.02,.02,br)
    x,z=pos(7,1); fundo(x,z,.9,2.1,esc); moldura(x,z,.9,2.1,br,.1,.05,False); almof(x,z,.9,2.1,ama)
    # linha 2: comercio (largura toda da celula)
    def enrola(x,z,h0,h,mt): [M.boxo('b',(x,-.0,z+h0+(k+.5)*.075),(2.16,.03,.062),mt,.012) for k in range(int((h-h0)/.075))]; [B(x+q*1.12,z+h/2,.09,h,0,.06,al) for q in(-1,1)]; B(x,z+h+.03,2.3,.12,0,.07,al)
    x,z=pos(0,2); enrola(x,z,0,2.2,cz)
    x,z=pos(1,2); enrola(x,z,0,2.2,az)
    def loja(x,z,h0):
        fundo(x,z,2.2,2.2,vid,-.5)
        for pr in(.45,.95,1.45): 
            B(x,z+pr,2.0,.03,-.4,.25,br,0)
            for k in range(13): 
                w=random.uniform(.07,.13);h=random.uniform(.12,.34); B(x-.93+k*.155,z+pr+.015+h/2,w,h,-.3,.1,m('P%d'%random.randrange(9),[(.6,.05,.04),(.7,.4,.04),(.05,.25,.5),(.08,.4,.12),(.65,.62,.55),(.4,.05,.25),(.1,.1,.12),(.7,.6,.1),(.2,.45,.5)][random.randrange(9)]),.01)
        enrola(x,z,h0,2.2,cz)
    x,z=pos(2,2); loja(x,z,1.85)
    x,z=pos(3,2); fundo(x,z,2.2,2.2,vid); [B(x+q,z+1.1,.06,2.2,-.05,.06,al) for q in(-1.1,-.4,.4,1.1)]; [B(x,zz,2.2,.07,-.05,.06,al) for zz in(z+.05,z+2.15)]; B(x+.75,z+.8,.5,.6,-.12,.01,m('Cartaz',(.75,.1,.05)),0); B(x-.75,z+1.3,.5,.5,-.12,.01,m('Cartaz2',(.8,.6,.05)),0)
    x,z=pos(4,2); enrola(x,z,0,2.2,m('EnrolaV',(.38,.05,.04),.4,.3))
    x,z=pos(5,2); loja(x,z,1.3)
    x,z=pos(6,2); [B(x-1.15+(k+.5)*.0766,z+1.15,.06,2.3,-.02,.03+.02*(k%2),az,.004) for k in range(30)]; [B(x,zz,2.36,.08,0,.05,az) for zz in(z+.05,z+1.15,z+2.28)]     # galpao
    x,z=pos(7,2); fundo(x,z,1.9,1.2,vid); moldura(x,z,1.9,1.2,br,.05,.04); [B(x+q,z+.6,.045,1.2,-.09,.04,al) for q in(-.93,-.31,.31,.93)]; [B(x,z+q,1.9,.045,-.09,.04,al) for q in(.02,.8,1.18)]
    # linha 3: detalhes: cobogo, medidor, ar, placa
    x,z=pos(0,3)
    for i in range(8):
        for j in range(8):
            cx,cz_=x-1.05+i*.3,z+.15+j*.3; [B(cx+q*.135,cz_,.03,.3,-.05,.09,pt,.004) for q in(-1,1)]; [B(cx,cz_+q*.135,.3,.03,-.05,.09,pt,.004) for q in(-1,1)]; bpy.ops.mesh.primitive_torus_add(location=(cx,-.0,cz_),rotation=(math.pi/2,0,0),major_radius=.085,minor_radius=.018,major_segments=14,minor_segments=5); bpy.context.object.data.materials.append(pt)
    B(x,z+1.2,2.4,2.4,-.2,.01,esc,0)
    render(s,OUT+'fachada_cor.png'); normais(s); render(s,'/tmp/nor.png' if 0 else OUT+'fachada_nor.png')
    from PIL import Image,ImageFilter
    a=np.asarray(Image.open(OUT+'fachada_cor.png').convert('RGBA'),float); n=np.asarray(Image.open(OUT+'fachada_nor.png').convert('RGBA'),float); al_=a[...,3:]/255
    # cor vaza para fora da borda (evita halo) ; normal neutra fora
    from scipy import ndimage as ndi
    ix=ndi.distance_transform_edt(a[...,3]<250,return_distances=False,return_indices=True); Image.fromarray(np.dstack([a[ix[0],ix[1],:3],a[...,3]]).astype('u1')).save(OUT+'fachada_cor.png')
    nn=n[...,:3]*al_+np.array([127.5,127.5,0])*(1-al_); Image.fromarray(nn.astype('u1')).save(OUT+'fachada_nor.png')
def folhas():
    """2x2: ramo de folhas miudas, ramo seco, capim alto, capim baixo"""
    from PIL import Image
    M.reset(); s=cena(4,4,256); rg=random.Random(3)
    def folha(p,d,up,L,w,mt):
        d=d.normalized(); sd=d.cross(up).normalized(); n=sd.cross(d); vs=[];fs=[]
        for k in range(6): t=k/5; ww=w*math.sin(math.pi*min(.06+t*.94,1))**.8; c=p+d*L*t-n*.12*L*t*t; vs+=[c-sd*ww+n*.18*ww,c,c+sd*ww+n*.18*ww]
        for k in range(5): a=3*k; fs+=[(a,a+1,a+4,a+3),(a+1,a+2,a+5,a+4)]
        M.obj('f',vs,fs,[mt])
    def galho(a,b,r,mt): d=Vector(b)-Vector(a); o=M.cyl('g',(0,0,0),r,d.length,'Z',mt,6,r*.5); o.data.transform(Matrix.Translation((Vector(a)+Vector(b))/2)@d.to_track_quat('Z','X').to_matrix().to_4x4())
    vs_=[M.mat('F%d'%i,c,.6) for i,c in enumerate([(.10,.20,.04),(.14,.26,.05),(.07,.15,.03),(.20,.29,.07)])]; sc=[M.mat('S%d'%i,c,.8) for i,c in enumerate([(.30,.27,.09),(.24,.26,.08),(.38,.29,.12)])]; gm=M.mat('Galho',(.16,.11,.07),.9); cp=[M.mat('C%d'%i,c,.8) for i,c in enumerate([(.46,.36,.15),(.38,.32,.12),(.55,.45,.22),(.27,.28,.09)])]
    for cx,cz_,mts,n,L,w in((1,3,vs_,46,.21,.055),(3,3,sc,22,.15,.035)):
        for r in range(9 if mts is vs_ else 8):
            a=r*math.tau/8+rg.uniform(-.3,.3); R=rg.uniform(.5,.8); e=Vector((cx+R*math.cos(a),rg.uniform(-.2,.2),cz_+R*math.sin(a))); o=Vector((cx,0,cz_)); galho(o,e,.012,gm)
            for k in range(n//3+4):
                t=rg.uniform(.12,1.); p=o.lerp(e,t); d=Vector((math.cos(a+rg.uniform(-1.3,1.3)),rg.uniform(-.6,.6),math.sin(a+rg.uniform(-1.3,1.3)))); folha(p+Vector((0,-rg.uniform(0,.15),0)),d,Vector((rg.uniform(-.4,.4),-1,rg.uniform(-.4,.6))),L*rg.uniform(.7,1.2),w,rg.choice(mts))
    for cx,z0,h,n in((1,0,1.75,85),(3,0,1.0,120)):
        for k in range(n):
            x=cx+rg.gauss(0,.24); lean=(x-cx)*1.1+rg.gauss(0,.22); H=h*rg.uniform(.45,1.05); mt=rg.choice(cp); vs=[];fs=[];w=rg.uniform(.010,.020); y=-rg.uniform(0,.5)
            for q in range(7): t=q/6; c=Vector((min(max(x+lean*t*t*.8,cx-.95),cx+.95),y,z0+H*(t-.12*t*t*abs(lean)))); ww=w*(1-t)**.6; vs+=[c-Vector((ww,0,0)),c+Vector((ww,0,0))]
            for q in range(6): a=2*q; fs.append((a,a+1,a+3,a+2))
            M.obj('c',vs,fs,[mt])
    render(s,OUT+'folhas.png'); im=np.asarray(Image.open(OUT+'folhas.png'),float).copy(); a=im[...,3]; 
    from scipy import ndimage as ndi
    idx=ndi.distance_transform_edt(a<60,return_distances=False,return_indices=True); im[...,:3]=im[idx[0],idx[1],:3]; Image.fromarray(im.astype('u1')).save(OUT+'folhas.png')
globals()[sys.argv[1]]()
