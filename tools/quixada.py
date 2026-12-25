"""Quixada: comercios, postos, pracas e trilhos reais (Overture/OSM). Roda por exec dentro de gerar_mundo.py, em duas partes."""
import re
POI=q(f"select geometry,names.primary nm,basic_category bc,confidence cf from '{D}/places.parquet' where names.primary is not null and confidence>.35")
_n=[k for k in range(len(POI['g'])) if QX.contains(POI['g'][k])]; POI={c_:[POI[c_][k] for k in _n] for c_ in POI}
_x=q(f"select geometry,names.primary nm,class cl from '{D}/bld2.parquet' where names.primary is not null")
PRED=[(g.centroid,n_,c_) for g,n_,c_ in zip(_x['g'],_x['nm'],_x['cl']) if QX.intersects(g)]
POSTO=('gas_station','fueling_station')
# natureza, lugares sem predio e negocios de casa sem letreiro na rua
SEM={'park','plaza','historic_site','farm','nature_reserve','lake','mountain','river','real_estate_service','event_or_party_service','home_service','topic_concert_venue','stadium_arena','transportation_location'}
GRUPO={'verde':('pharmacy','clinic','hospital','medicine','health','dental','lab_service','wellness'),'azul':('government','school','education','college','learning','university','bank','financial','police','post','social'),'verm':('restaurant','eatery','bar','food','beverage','bakery','cafe','grocery','supermarket'),'amar':('hardware','automotive','vehicle','auto_','home_and_garden','motorcycle','electronics','industrial'),'rosa':('fashion','apparel','beauty','personal_care','jewelry','gift'),'branco':('worship','religious','attorney','professional','corporate','hotel','gym')}
MARCA=[('itaú','itau'),('itau','itau'),('bradesco','verm'),('banco do brasil','bb'),('caixa econ','caixa'),('pague menos','azul'),('americanas','verm'),('correios','bb'),('ipiranga','caixa'),('zenir','verm')]
def cor_de(nm,bc):
    n_=(nm or '').lower()
    for a,b in MARCA:
        if a in n_: return b
    for g_,ks in GRUPO.items():
        if any(k in (bc or '') for k in ks): return g_
    return ('azul','verm','verde','amar','branco')[sum(map(ord,n_))%5]
def limpa(nm):
    n_=re.split(r'\s[-–|/]\s|\(|,',nm.strip())[0].strip(); n_=re.sub(r'(?i)\s+matriz\b.*','',n_); n_=re.sub(r'(?i)\s*(em\s+)?quixad[aá](\s*[-/]?\s*ce(ará)?)?$','',n_).strip() or nm.strip(); n_=''.join(c_ for c_ in n_ if ord(c_)<0x2000); return n_[:30].strip()
def letreiros():
    """cada comercio na fachada mais proxima do seu ponto real; ate duas placas por fachada larga"""
    global bl
    F_=np.flatnonzero(bl[:,6]<8); fr=np.column_stack([np.sin(bl[F_,2]),np.cos(bl[F_,2])]); pf=bl[F_,:2]+fr*bl[F_,4:5]/2; tf=cKDTree(pf); uso=collections.defaultdict(list); out=[]; vistos=[]
    itens=[(g.centroid,n_,b,c_+.0) for g,n_,b,c_ in zip(POI['g'],POI['nm'],POI['bc'],POI['cf']) if b not in SEM and b not in POSTO]+[(p,n_,c_ or '',1.5) for p,n_,c_ in PRED if not re.match(r'(?i)posto|bloco|galp|barragem|vertedouro|residencial|área de|casa grande|aeroporto',n_)]
    itens=[v for v in itens if v[2]!='public_plaza' and not v[1].startswith('Praça ') and not catedral.LOTE.buffer(2).contains(v[0])]
    for p,nm,bc,cf in sorted(itens,key=lambda v:-v[3]):
        n_=limpa(nm)
        if len(n_)<3 or any(n_.lower()==a and math.hypot(p.x-x,p.y-z)<120 for a,x,z in vistos): continue
        ds_,ks=tf.query([p.x,p.y],k=14)
        L=[]
        for d_,k in zip(ds_,ks):
            if d_>32: break
            b=bl[F_[k]]; nv=1+(b[3]>9)+(b[3]>16)
            if len(uso[k])>=nv or b[3]<2.8: continue
            v=np.array([p.x,p.y])-pf[k]; lat=abs(v@[fr[k][1],-fr[k][0]]); prof=v@fr[k]; dentro=max(lat-b[3]/2,0)+max(prof-7,0)+max(-prof-b[4],0); L.append((dentro+len(uso[k])*3+d_*.08,k,nv))
        if not L: continue
        s_,k,nv=min(L); b=bl[F_[k]]; vaga=[u for u in range(nv) if u not in uso[k]][0]; uso[k].append(vaga); vistos.append((n_.lower(),p.x,p.y)); lar=b[3]/nv
        t_=np.array([fr[k][1],-fr[k][0]]); c_=pf[k]+t_*((vaga+.5)*lar-b[3]/2)
        igreja='worship' in (bc or '') or re.match(r'(?i)igreja|capela|catedral|paróquia',n_)
        if b[6] in(0,1) and b[5]<7.6 and not igreja: bl[F_[k],6]=3
        out.append(dict(t='loja',x=round(float(c_[0]),2),z=round(float(c_[1]),2),a=round(float(b[2]),3),n=n_,w=round(float(lar),1),h=round(float(b[5]),1),c=cor_de(nm,bc),m=int(bl[F_[k],6]==3),g=int(bool(igreja))))
    log('letreiros reais',len(out),'de',len(itens)); return out
def postos_reais():
    L=[(g,limpa(n_),c_) for g,n_,b,c_ in zip(POI['g'],POI['nm'],POI['bc'],POI['cf']) if b in POSTO]+[(p,limpa(n_),2.) for p,n_,_c in PRED if n_.lower().startswith('posto ')]
    ruas_=np.array([k for k in range(len(pieces)) if pr[k][0]<=6 and pieces[k].length>12]); tr_p=shapely.STRtree(pieces[ruas_]); feito=[]
    for g,n_,cf in sorted(L,key=lambda v:-(v[2]-(.9 if v[1].lower() in('shell','posto','loja shell select') else 0))):
        if any(g.distance(o)<48 for o,_ in feito): continue
        feito.append((g,n_)); k=ruas_[tr_p.query_nearest(g)[0]]; abre(g,'posto',n_,30,22,pieces[k])
    log('postos reais',len(feito),'colocados',len(postos),[p['n'] for p in postos])
# ---- pracas e jardins com o contorno do mapa
U=q(f"select geometry,subtype st,class cl,names.primary nm from '{D}/uso.parquet'")
_u=[(g.buffer(0),s_,c_,n_) for g,s_,c_,n_ in zip(U['g'],U['st'],U['cl'],U['nm']) if g.geom_type in('Polygon','MultiPolygon') and QX.intersects(g)]
def tri_solo(pol,passo=5.):
    """triangulos pequenos o bastante para acompanhar o terreno"""
    x0_,z0_,x1_,z1_=pol.bounds; T=[]
    for i in range(math.floor(x0_/passo),math.ceil(x1_/passo)):
        for j in range(math.floor(z0_/passo),math.ceil(z1_/passo)):
            for p_ in shapely.get_parts(pol.intersection(shapely.box(i*passo,j*passo,(i+1)*passo,(j+1)*passo))):
                if p_.geom_type=='Polygon' and p_.area>.02:
                    for t_ in shapely.get_parts(shapely.constrained_delaunay_triangles(p_)):
                        c_=shapely.get_coordinates(t_)[:3]
                        if t_.area>.005: b1,b2=c_[1]-c_[0],c_[2]-c_[0]; T.append(c_ if b1[0]*b2[1]-b1[1]*b2[0]>0 else c_[::-1])
    return np.array(T)
_vias=shapely.union_all([g.buffer(phw[k]+1.) for k,g in enumerate(pieces) if pr[k][0]<=6 and shapely.dwithin(g,QX,0) and abs(g.centroid.x)<4000 and abs(g.centroid.y)<4000]); 
PRACAS=[]
for g,s_,c_,n_ in _u:
    if c_=='park' and 120<g.area<16000 and math.hypot(g.centroid.x,g.centroid.y)<6000:
        a_=max(shapely.get_parts(g.difference(_vias)),key=lambda v:v.area,default=None)
        if a_ is None or a_.area<90 or a_.geom_type!='Polygon': continue
        a_=a_.simplify(.4); jd=[h_ for q_,_s,k_,_n2 in _u if k_ in('garden','grass') for h_ in shapely.get_parts(q_.intersection(a_.buffer(-.6))) if h_.geom_type=='Polygon' and h_.area>4]
        if sum(h_.area for h_ in jd)<a_.area*.12:   # sem canteiro no cadastro: canteiros recuados, com passeios em cruz
            c0=a_.centroid; m_=a_.minimum_rotated_rectangle; k_=shapely.get_coordinates(m_); e1=(k_[1]-k_[0]); e1=e1/max(np.linalg.norm(e1),.1); e2=np.array([-e1[1],e1[0]]); o_=np.array([c0.x,c0.y]); X_c=shapely.union_all([shapely.LineString([o_-e1*300,o_+e1*300]).buffer(1.7),shapely.LineString([o_-e2*300,o_+e2*300]).buffer(1.7),c0.buffer(min(6.,math.sqrt(a_.area)*.16))]); x0_,z0_,x1_,z1_=a_.bounds; Xg,Zg=np.meshgrid(np.arange(x0_,x1_,4)+2,np.arange(z0_,z1_,4)+2); vd_=satelite.ndvi(SAT.cor(Xg.ravel(),Zg.ravel())); cel_=[shapely.box(x-2.6,z-2.6,x+2.6,z+2.6) for x,z,v in zip(Xg.ravel(),Zg.ravel(),vd_) if v>.17]
            jd=[h_ for h_ in shapely.get_parts(shapely.union_all(cel_).buffer(2).buffer(-3.2).buffer(1.6).simplify(.5).intersection(a_.buffer(-2.2)).difference(X_c)) if h_.geom_type=='Polygon' and h_.area>8]   # verde so onde o satelite mostra verde
        if n_ and 'Pascoa' in n_:   # Praca da Catedral: metade norte desenhada a partir da foto
            _nb=catedral.PRACA_NORTE; jd=[h_ for g_ in jd for h_ in shapely.get_parts(g_.difference(_nb.buffer(1.2))) if h_.area>8]+[h_ for g_ in catedral.PRACA_CANT for h_ in shapely.get_parts(g_.intersection(a_.buffer(-.7))) if h_.geom_type=='Polygon' and h_.area>4]
        if catedral.LOTE.contains(g.representative_point()): continue
        PRACAS.append((a_,jd,n_))
PRU=shapely.union_all([p_[0] for p_ in PRACAS]); log('pracas',len(PRACAS),[p_[2] for p_ in PRACAS if p_[2]])
_m=~shapely.intersects(shapely.points(bl[:,:2]),PRU)|(bl[:,3]*bl[:,4]<60); bl=bl[_m]
PRU=shapely.union_all([PRU,catedral.LOTE]); _m=~shapely.intersects(shapely.points(bl[:,:2]),catedral.LOTE); log('lote da catedral: blocos retirados',int((~_m).sum())); bl=bl[_m]
_s=np.flatnonzero((bl[:,0]<-268)&(bl[:,0]>-284)&(np.abs(bl[:,1]+237.5)<13)); bl[_s[bl[_s,6]<8],5:8]=[6.4,0,8]   # sobrado da balaustrada: dois pisos, laje, ocre
postos_reais(); LOJAS=letreiros()
PEG=shapely.union_all([PEG,PRU])   # sem capim, arvore sorteada ou poste dentro da praca
def pracas():
    out=[]; rp_=np.random.default_rng(8)
    for a_,jd,n_ in PRACAS:
        cat_=bool(n_) and 'Pascoa' in n_
        c_=a_.centroid; o_=np.array([c_.x,c_.y]); V=lambda T:np.round((T.reshape(-1,2)-o_),2).ravel().tolist() if len(T) else []
        ju=shapely.union_all(jd) if jd else shapely.Point(0,0); arv=[]; bc_=[]; lz_p=[]
        for h_ in jd:
            if cat_ and catedral.PRACA_NORTE.contains(h_.centroid): continue
            for _ in range(max(1,int(h_.area/55))):
                x0_,z0_,x1_,z1_=h_.bounds
                for _t in range(12):
                    p_=np.array([rp_.uniform(x0_,x1_),rp_.uniform(z0_,z1_)])
                    if h_.buffer(-.7).contains(shapely.Point(p_)) and all(np.hypot(*(p_-w_[:2]))>5 for w_ in arv): arv.append([*p_,int(rp_.random()<.22)]); break
            b_=h_.buffer(.75).exterior; 
            for s_ in np.arange(3,b_.length-2,9.):
                p_=b_.interpolate(s_); w_=b_.interpolate(s_+.4)
                if a_.buffer(-.8).contains(p_) and not ju.buffer(.35).contains(p_): (bc_ if len(bc_)<=len(lz_p)*2 else lz_p).append([p_.x,p_.y,math.atan2(-(w_.y-p_.y),w_.x-p_.x)])
        if cat_: arv+=[[*v[:2],0] for v in catedral.PRACA_ARV]; bc_+=[list(v) for v in catedral.PRACA_BANCO]
        R_=lambda A:[[round(a[0]-o_[0],2),round(a[1]-o_[1],2),round(float(a[2]),2)] for a in A]
        out.append(dict(t='praca',x=round(c_.x,2),z=round(c_.y,2),n=n_ or '',p=V(tri_solo(a_)),j=V(tri_solo(ju,5.)) if jd else [],b=[np.round(shapely.get_coordinates(h_.exterior)-o_,2).ravel().tolist() for h_ in jd],bo=np.round(shapely.get_coordinates(a_.exterior)-o_,2).ravel().tolist(),av=R_(arv),bc=R_(bc_),lz=R_(lz_p)))
        if cat_: out[-1]['tj']=V(tri_solo(catedral.PRACA_TIJ.intersection(a_.buffer(-.3))))
    return out
def trilhos():
    T=q(f"select geometry,class cl from '{D}/seg2.parquet' where subtype='rail'"); out=[]
    for g in shapely.get_parts(shapely.line_merge(shapely.union_all([x for x in T['g']]).intersection(QX.buffer(-600)))):
        if g.length<20: continue
        n_=max(1,round(g.length/90))
        for k in range(n_):
            s_=substring(g,k/n_,(k+1)/n_,normalized=True); C_=shapely.get_coordinates(shapely.segmentize(s_,8)); m_=C_[len(C_)//2]; out.append(dict(t='trilho',x=round(m_[0],1),z=round(m_[1],1),p=np.round(C_,2).tolist()))
    log('trilhos',len(out)); return out
