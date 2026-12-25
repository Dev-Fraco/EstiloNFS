"""Converte os modelos reais (Objaverse/Sketchfab, CC-BY; creditos no README) para o jogo: escala real, roda separada, mascara de pintura e escada do Uno.
Uso: python carros_reais.py PASTA_GLB [nome...]     (bpy 5)"""
import bpy,sys,os,json,math,numpy as np
from mathutils import Vector,Matrix
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import colorsys
D=sys.argv[1]; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/models')
# eixo: para que lado o modelo original aponta a frente; L/W/A = medidas reais (m); pint: tom da pintura original (mascara)
CFG={
 'uno':dict(f='cf685e42',frente='-y',L=3.692,W=1.548,A=1.445,mat={'Material.004':'claro','Material.002':'claro'},vidro=['Material.006'],int=[],tam=1024),
 'chevette':dict(f='23221398',frente='-y',L=4.124,W=1.570,A=1.324,mat={'ChevetteMaterialLataria':'azul'},vidro=['Vidros'],int=['CarpetEAssoalho','Bancos','PainelEacessorios','PecasInternas111','PonteirosAmarelo','PonteiroVelocimetro'],tam=1024),
 'skyline':dict(f='ff8fb225',frente='-y',L=4.600,W=1.785,A=1.36,mat={'Material.001':'tudo'},vidro=['Material.006'],int=[],tam=512),
 'fusca':dict(f='cb6e82e7',frente='+y',L=4.030,W=1.540,A=1.50,mat={'material':'azul+','material_1':'azul','material_2':'azul'},vidro=[],int=[],tam=1024),
 'kombi':dict(f='d34fd744',frente='-y',L=4.290,W=1.720,A=1.94,mat={'Car_Paint_MAT':'azul'},vidro=['glass'],int=['PBR_MAT'],tam=1024),
 'gol':dict(f='031c8996',frente='-y',L=3.810,W=1.600,A=1.375,mat={'Lataria':'tudo'},vidro=['Vidro_gol'],int=[],tam=512),
 'hilux':dict(f='417915f4',frente='+x',L=4.85,W=1.690,A=1.80,mat={'material_5_16':'tudo'},vidro=['material_6_16'],int=[],tam=512),
 'onibus':dict(f='14fe03d7',frente='+x',L=11.4,W=2.50,A=3.1,mat={},vidro=['glass'],int=['seat'],tam=512,fixa=1),
 'caminhao':dict(f='663a0953',frente='+x',L=6.6,W=2.2,A=2.9,mat={},vidro=['UCB_GLASS_CLEAN'],int=[],tam=512,fixa=1)}
def ler(n):
    c=CFG[n]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{D}/{c['f']}.glb"); obs=[o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.polygons)]
    R=Matrix.Rotation({'-y':math.pi,'+y':0,'+x':math.pi/2,'-x':-math.pi/2}[c['frente']],4,'Z')
    for o in obs: M=R@o.matrix_world; o.parent=None; o.animation_data_clear(); o.data=o.data.copy(); o.data.transform(M); o.matrix_world=Matrix.Identity(4); o.data.shape_keys and o.shape_key_clear()
    for o in list(bpy.context.scene.objects):
        if o not in obs: bpy.data.objects.remove(o)
    P=np.vstack([np.array([v.co for v in o.data.vertices]) for o in obs if len(o.data.vertices)]); a,b=P.min(0),P.max(0); k=c['L']/(b[1]-a[1]); w=(b[0]-a[0])*k; print(n,'medida com espelhos',round(w,3),'altura',round((b[2]-a[2])*k,3))
    T=Matrix.Diagonal((k,k,k,1))@Matrix.Translation((-(a[0]+b[0])/2,-(a[1]+b[1])/2,-a[2]))
    for o in obs: o.data.transform(T)
    return c,obs
def partes(o):
    me=o.data; nv=len(me.vertices); X=np.empty(nv*3,'f4'); me.vertices.foreach_get('co',X); X=X.reshape(-1,3); _,w=np.unique(np.round(X*1500).astype(int),axis=0,return_inverse=True); w=w.ravel()
    E=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',E); E=w[E.reshape(-1,2)]; n=w.max()+1; _,l=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(n,n)),directed=False); l=l[w]; u,l=np.unique(l,return_inverse=True); lo=np.full((len(u),3),1e9);hi=-lo
    for a in range(3): np.minimum.at(lo[:,a],l,X[:,a]); np.maximum.at(hi[:,a],l,X[:,a])
    return l,lo,hi
def achar_rodas(info,L):
    c=[]
    for o,(l,lo,hi) in info.items():
        d=hi-lo
        for i in np.flatnonzero((d[:,1]>L*.115)&(d[:,1]<L*.21)&(abs(d[:,1]-d[:,2])<d[:,1]*.09)&(d[:,0]<L*.09)&(lo[:,2]<L*.02)): c.append([*((lo[i]+hi[i])/2),d[i,1]/2,d[i,0]])
    return np.array(c)
def recorte(o,face):   # copia so as faces marcadas
    import bmesh
    n=o.copy(); n.data=o.data.copy(); bpy.context.scene.collection.objects.link(n); b=bmesh.new(); b.from_mesh(n.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b,geom=[f for f in b.faces if not face[f.index]],context='FACES'); b.to_mesh(n.data); b.free(); return n
def juntar(obs,nome):
    obs=[o for o in obs if len(o.data.polygons)]
    if not obs: return None
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active=obs[0]
    if len(obs)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active; o.name=nome; o.data.name=nome; return o
def textura(m,modo,tam):   # alfa da textura = 0 onde e pintura do carro (o jogo troca a cor ali)
    nt=m.node_tree; b=next((x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'),None)
    for x in nt.nodes:
        if x.type=='TEX_IMAGE' and x.image and max(x.image.size)>tam: x.image.scale(tam,tam)
    if not modo or modo=='tudo': m['pint']=1. if modo else 0.; return
    lk=b.inputs['Base Color'].links; no=lk[0].from_node
    while no.type!='TEX_IMAGE': no=[i.links[0].from_node for i in no.inputs if i.links][0]
    im=no.image.copy(); no.image=im; w,h=im.size; A=np.empty(w*h*4,'f4'); im.pixels.foreach_get(A); A=A.reshape(-1,4); mx,mn=A[:,:3].max(1),A[:,:3].min(1); s=(mx-mn)/np.maximum(mx,1e-3)
    if modo=='claro': k=(mx>.62)&(s<.10)
    else: k=(s>.35)&(A[:,2]>A[:,0]*1.25)&(A[:,1]>A[:,0])&(mx>.22)
    if modo=='azul+': k|=(s<.16)&(mx>.45)
    vd=(A[:,2]>.85)&(s>.12)&(s<.42)&(A[:,0]>.5)&(A[:,2]>A[:,0]*1.12) if modo.startswith('azul') else np.zeros(len(k),bool); k&=~vd
    ref=np.median(mx[k]); L=np.clip(mx/ref,0,1.25)*.8; A[k,:3]=L[k,None]; A[vd,:3]=(.02,.025,.03); A[:,3]=np.where(k,0.,np.where(vd,.5,1.)); N=bpy.data.images.new(im.name+'_p',w,h,alpha=True); N.alpha_mode='CHANNEL_PACKED'; N.pixels.foreach_set(A.ravel()); N.pack(); no.image=N; m['pint']=float(k.mean()); print('  pintura em',m.name,round(float(k.mean()),2))
    if not b.inputs['Alpha'].links: nt.links.new(no.outputs['Alpha'],b.inputs['Alpha'])
def escada(zt,y0,y1,W):
    import bmesh
    b=bmesh.new()
    def viga(a,c,la,al):
        a,c=Vector(a),Vector(c); d=(c-a); L=d.length; d.normalize(); up=Vector((0,0,1)) if abs(d.z)<.9 else Vector((1,0,0)); s=d.cross(up).normalized(); u=s.cross(d); V=[b.verts.new(p+s*x*la/2+u*z*al/2) for p in(a,c) for x,z in((-1,-1),(1,-1),(1,1),(-1,1))]
        for f in((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)): b.faces.new([V[i] for i in f])
    def tubo(a,c,r,n=8):
        a,c=Vector(a),Vector(c); d=(c-a).normalized(); up=Vector((0,0,1)) if abs(d.z)<.9 else Vector((1,0,0)); s=d.cross(up).normalized();u=s.cross(d); V=[[b.verts.new(p+(s*math.cos(t)+u*math.sin(t))*r) for t in[2*math.pi*i/n for i in range(n)]] for p in(a,c)]
        for i in range(n): b.faces.new([V[0][i],V[0][(i+1)%n],V[1][(i+1)%n],V[1][i]])
        b.faces.new(V[0]);b.faces.new(V[1][::-1])
    z=zt+.16
    for y in(y0+.32,y1-.30):   # rack: travessa e quatro pes
        viga((-W*.40,y,z-.045),(W*.40,y,z-.045),.05,.03)
        for s in(-1,1): viga((s*W*.385,y,z-.05),(s*W*.415,y,zt-.10),.05,.03)
    m0=len(b.faces); n_=[]
    for s in(-1,1):   # duas folhas de escada de aluminio, com degraus
        for lv,(xa,xb) in enumerate(((.21,.21),(.17,.17))):
            zz=z+.005+lv*.062; viga((s*xa,y0-.45-lv*.1,zz),(s*xb,y1+.55-lv*.1,zz),.028,.058)
    for lv,xa in((0,.21),(1,.17)):
        zz=z+.005+lv*.062; y=y0-.32-lv*.1
        while y<y1+.45-lv*.1: tubo((-xa,y,zz),(xa,y,zz),.016); y+=.28
    for y in(y0+.32,y1-.30): 
        for s in(-1,1): viga((s*.235,y+.05,z-.05),(s*.235,y+.05,z+.105),.03,.006)
        viga((-.235,y+.05,z+.105),(.235,y+.05,z+.105),.03,.006)
    me=bpy.data.meshes.new('Escada'); b.to_mesh(me); b.free(); o=bpy.data.objects.new('Escada',me); bpy.context.scene.collection.objects.link(o)
    for nm,c in(('Rack',(.03,.03,.035,1)),('Aluminio',(.62,.64,.66,1))): m=bpy.data.materials.new(nm); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=c; p.inputs['Metallic'].default_value=.9 if nm=='Aluminio' else .2; p.inputs['Roughness'].default_value=.32; me.materials.append(m)
    for f in me.polygons: f.material_index=1 if f.index>=m0 else 0
    return o
def novo_mat(nm,cor,rg=.5,mt=0.):
    m=bpy.data.materials.new(nm); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*cor,1); p.inputs['Roughness'].default_value=rg; p.inputs['Metallic'].default_value=mt; return m
def pintar_gol(o):   # o modelo do Gol vem sem cor, mas com 77 pecas soltas: cada uma recebe o material certo
    l,lo,hi=partes(o); d=hi-lo; m_=(lo+hi)/2; nv=np.bincount(l); me=o.data; me.materials.clear()
    M=[novo_mat('Lataria',(.8,.8,.8),.3),novo_mat('Vidro_gol',(.02,.025,.03),.05),novo_mat('Plastico',(.022,.022,.024),.62),novo_mat('PneuGol',(.018,.018,.018),.85),novo_mat('Aro',(.55,.56,.58),.35,.85),novo_mat('Farol_v',(.75,.77,.8),.08,.6),novo_mat('Lanterna_v',(.45,.012,.01),.12),novo_mat('Cromo',(.75,.75,.77),.15,1.),novo_mat('Placa',(.62,.62,.60),.5),novo_mat('Pisca',(.8,.25,.02),.12)]
    for m in M: me.materials.append(m)
    k=np.full(len(lo),2)
    for i in range(len(lo)):
        x,y,z=abs(m_[i])
        if d[i,1]>3 or (d[i,1]>1.1 and d[i,2]>.9): k[i]=0
        elif hi[i,2]<.64 and abs(d[i,1]-d[i,2])<.08 and .5<d[i,1]<.7 and lo[i,2]<.03: k[i]=3
        elif hi[i,2]<.60 and x>.45 and d[i,0]<.3: k[i]=4
        elif lo[i,2]>.80 and nv[i]!=130 and nv[i]!=126: k[i]=1
        elif lo[i,1]>1.7 and x>.45: k[i]=5
        elif hi[i,1]<-1.7 and x>.4: k[i]=6
        elif nv[i]==460: k[i]=7
        elif d[i,0]<.5 and hi[i,2]<.5 and d[i,2]>.08: k[i]=8
    f=np.array([p.vertices[0] for p in me.polygons]); me.polygons.foreach_set('material_index',k[l[f]].astype('i4')); me.update(); print('  pecas do Gol por material',np.bincount(k))
def fixo(n,c,obs):   # onibus e caminhao do trafego: rodas presas
    ob=[o for o in obs if not any(m and m.name in c['int']+['1616862037160'] for m in o.data.materials)]; A=juntar(ob,'Carroceria')
    for m in A.data.materials:
        if m and 'pint' not in m: textura(m,None,c['tam'])
        if m and m.name in c['vidro']: m.name='Vidro_'+m.name
    for o in list(bpy.context.scene.objects):
        if o!=A: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='SELECT'); f=f'{OUT}/{n}.glb'; bpy.ops.export_scene.gltf(filepath=f,export_format='GLB',export_yup=True,export_animations=False); X=np.array([v.co for v in A.data.vertices]); J=dict(L=c['L'],W=c['W'],A=round(float(X[:,2].max()),2)); print('  OK',J,len(A.data.polygons),[m.name for m in A.data.materials]); return J
def faz(n):
    c,obs=ler(n)
    if n=='gol': pintar_gol(obs[0])
    info={o:partes(o) for o in obs if len(o.data.vertices)}; W=achar_rodas(info,c['L']); assert len(W)>=4 or c.get('fixa'),f'{n}: rodas {W}'
    if c.get('fixa'): return fixo(n,c,obs)
    # quatro centros: agrupa por lado e eixo, fica com o maior de cada
    cs=[]
    for sx in(-1,1):
        w=W[W[:,0]*sx>0]; ys=[]
        for r in w[np.argsort(-w[:,3])]:
            if all(abs(r[1]-q[1])>r[3]*1.5 for q in ys): ys.append(r)
        cs+=sorted(ys,key=lambda r:-r[1])
    cs=np.array(cs); print('  rodas',np.round(cs,3).tolist()); fr=[r for r in cs if r[0]<0]; R=fr[0][3]
    corpo=[];inte=[];roda=[]
    for o,(l,lo,hi) in info.items():
        me=o.data; ql=np.full(len(lo),-1)
        for k,r in enumerate(cs):
            d=np.maximum(np.abs(lo[:,1:]-r[[1,2]]),np.abs(hi[:,1:]-r[[1,2]])); ins=(d<r[3]*1.04).all(1)&(np.maximum(abs(lo[:,0]-r[0]),abs(hi[:,0]-r[0]))<max(r[4],.12)*1.25); ql[ins]=k
        fv=np.array([p.vertices[0] for p in me.polygons]); fl=ql[l[fv]]; mi=np.array([min(p.material_index,max(len(me.materials)-1,0)) for p in me.polygons]); ehint=np.isin([m.name if m else '' for m in me.materials],c['int'] or ['-']).astype(bool)[mi] if len(me.materials) else np.zeros(len(mi),bool)
        if (fl==0).any(): roda.append(recorte(o,fl==0))
        b=(fl<0)&~ehint
        if b.any(): corpo.append(recorte(o,b))
        if ((fl<0)&ehint).any(): inte.append(recorte(o,(fl<0)&ehint))
    for o in info: bpy.data.objects.remove(o)
    A,B,Rd=juntar(corpo,'Carroceria'),juntar(inte,'Interior'),juntar(roda,'Roda'); Rd.data.transform(Matrix.Translation((-cs[0][0],-cs[0][1],-cs[0][2])))
    for o in(A,B,Rd):
        if not o: continue
        bpy.context.view_layer.objects.active=o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.material_slot_remove_unused()
        for m in o.data.materials:
            if m and 'pint' not in m: textura(m,c['mat'].get(m.name),c['tam'] if o is A else min(c['tam'],512)); 
            if m and m.name in c['vidro'] and not m.name.startswith('Vidro'): m.name='Vidro_'+m.name
            elif m and m.get('pint',0)>0 and not m.name.startswith('Pintura'): m.name='Pintura_'+m.name
    X=np.array([v.co for v in A.data.vertices]); lat=np.abs(X[:,0][(X[:,2]<c['A']*.5)]).max()*2; J=dict(L=c['L'],W=round(float(min(c['W'],lat)),3),A=round(float(X[:,2].max()),3),wr=round(float(R),3),eixos=[round(float(fr[0][1]),3),round(float(fr[-1][1]),3)],bitola=round(float(abs(cs[0][0])*2),3))
    if len(fr)>2: J['eixos_t']=[round(float(r[1]),3) for r in fr]
    if n=='uno':
        t=X[X[:,2]>X[:,2].max()-.05]; escada(float(X[:,2].max()),float(t[:,1].min()),float(t[:,1].max()),c['W'])
    f=f'{OUT}/{n}.glb'; bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=f,export_format='GLB',export_image_format='WEBP' if 0 else 'AUTO',export_yup=True,export_apply=False,export_animations=False,export_cameras=False,export_lights=False)
    print('  OK',J,'faces',[(o.name,len(o.data.polygons),[m.name for m in o.data.materials]) for o in(A,B,Rd) if o],os.path.getsize(f)//1024,'KB'); return J
if __name__=='__main__':
    for n in sys.argv[2:] or CFG:
        J=faz(n); json.dump(J,open(f'{D}/{n}.json','w'))
