shader_type spatial;
// Malha unitaria; medidas em INSTANCE_CUSTOM = largura, fundo, altura, semente. Portas e janelas vem do atlas modelado em 3D.
global uniform float noite;
#include "res://shaders/ruido.gdshaderinc"
uniform sampler2D reboco : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D reboco_n : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D descasca : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D tijolo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D tijolo_n : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D telha : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D telha_n : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D fach : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D fach_n : repeat_disable, filter_linear_mipmap;
uniform int tipo=0;
varying vec3 q; varying flat vec3 dim; varying flat float sem; varying flat vec3 no; varying flat float parte; varying flat vec4 tl;
void vertex(){
	dim=INSTANCE_CUSTOM.xyz; sem=INSTANCE_CUSTOM.w; VERTEX=vec3(VERTEX.x*dim.x,VERTEX.y*dim.z,VERTEX.z*dim.y)+CUSTOM0.xyz+vec3(0,CUSTOM0.w*dim.y,0);
	q=VERTEX; no=NORMAL; tl=COLOR; parte=UV2.x;
	vec3 t=abs(no.x)>.7?vec3(0,0,-sign(no.x)):vec3(no.z<-.5?-1.:1.,0,0); TANGENT=t; BINORMAL=cross(no,t);
}
float h1(float x){ return fract(sin(x*91.17)*4375.85); }
// 16 tintas na proporcao vista nas fotos das ruas (quase tudo branco e creme); a semente escolhe: resto 16 = tinta, resto 4 do quociente = barra
const vec3 TINTA[16]={vec3(.86,.84,.79),vec3(.88,.86,.82),vec3(.82,.80,.74),vec3(.84,.81,.72),vec3(.78,.76,.71),vec3(.86,.78,.58),vec3(.82,.72,.52),vec3(.88,.76,.42),vec3(.74,.53,.29),vec3(.52,.50,.46),vec3(.63,.60,.55),vec3(.80,.53,.44),vec3(.84,.60,.56),vec3(.62,.74,.79),vec3(.66,.76,.66),vec3(.60,.31,.22)};
vec3 cor(float s){ return TINTA[int(mod(floor(s+.01),16.))]; }
void fragment(){
	vec3 c,em=vec3(0.); float r=.92,met=0.,esp=.25; int pt=int(parte+.5); vec3 nm=vec3(.5,.5,1.); float s0=sem*7.31;
	float u=abs(no.x)>.7?q.z:q.x; vec2 uv=vec2(u,q.y);
	if(pt==1){ vec2 t=vec2(q.x,q.z*1.12); vec3 a=texture(telha,t/2.6).rgb; float l=dot(a,vec3(.4,.4,.2)); float idade=h1(sem*3.1); bool cer=tl.r>tl.g*1.32; if(cer) c=tl.rgb*l*3.1; else { float o=sin(q.x*35.); c=tl.rgb*(.86+.14*o); } c*=mix(.62,1.12,fbm(t*.55+s0)); c=mix(c,vec3(.10,.09,.075)*(.6+l),smoothstep(.55,.75,fbm(t*vec2(.9,.35)+s0+7.))*(.12+.3*idade)); nm=cer?texture(telha_n,t/2.6).rgb:vec3(.5+.2*cos(q.x*35.),.5,1.); }
	else if(pt==5){ float o=sin(q.x*22.); c=tl.rgb*(.86+.14*o)*mix(.7,1.05,fbm(q.xz*.3+s0)); c=mix(c,vec3(.34,.17,.08),smoothstep(.6,.78,fbm(q.xz*.5+s0+3.))*.7); nm.x=.5+.25*cos(q.x*22.); r=.5; met=.3; }
	else if(pt==6){ c=texture(tijolo,uv/2.).rgb*vec3(.55,.5,.5)+.1; c=mix(cor(sem+3.),vec3(.8),.4)*mix(.8,1.,vn(uv*3.)); }
	else if(pt==4){ float k=floor(h1(sem+4.)*7.); c=k<1.?vec3(.62,.04,.03):k<2.?vec3(.03,.13,.45):k<3.?vec3(.78,.50,.02):k<4.?vec3(.02,.33,.11):k<5.?vec3(.72,.72,.70):k<6.?vec3(.60,.17,.02):vec3(.30,.03,.24); float y=(q.y-2.95)/.95, x=q.x/(dim.x*.92);
		vec3 tx=k>3.5&&k<4.5?vec3(.55,.03,.03):vec3(.93); vec2 b=abs(vec2(x*2.,y*2.-1.)); if(b.x<1.&&max((b.x-1.)*dim.x*.46+.08,(b.y-1.)*.48+.05)>0.) c=mix(c,tx,.8);
		float cw=.34, i=floor(q.x/cw+80.); vec2 g=vec2(fract(q.x/cw+80.),(y-.30)/.42); if(abs(x)<.36&&g.y>0.&&g.y<1.&&h1(i+s0)>.14){ float h=h1(i*1.7+s0); float t=step(.16,g.x)*step(g.x,.36); t=max(t,step(.16,g.x)*step(g.x,.84)*(step(.8,g.y)*step(.3,h)+step(g.y,.2)*step(h,.7)+step(abs(g.y-.5),.1)*step(.2,h))); t=max(t,step(.66,g.x)*step(g.x,.84)*step(.45,h)); c=mix(c,tx,min(t,1.)); }
		c*=mix(.8,1.,vn(uv*4.)); em=c*noite*1.5*step(.3,h1(sem+8.)); r=.45; }
	else if(no.y>.7&&pt!=2){ // laje ou telhado baixo atras da platibanda: cor real vista do satelite
		vec3 a=texture(telha,q.xz/2.6).rgb; float l=dot(a,vec3(.4,.4,.2)); c=tl.rgb*(tl.r>tl.g*1.32?l*3.1:mix(.78,1.12,fbm(q.xz*.6+s0))); }
	else {
		vec3 base=tipo==5?mix(cor(sem),vec3(.78,.76,.72),.55):tipo==4?mix(vec3(.66,.65,.62),cor(sem),.3):cor(sem); if(pt==2) base=mix(base,vec3(.90,.88,.84),.75); if(tipo==2) base=mix(base,vec3(.88,.86,.80),.55);
		vec3 rb=texture(reboco,uv/3.+h1(sem)).rgb; c=base*(.45+rb.g*.85); nm=texture(reboco_n,uv/3.+h1(sem)).rgb; float velho=h1(sem+21.);
		c*=mix(.80,1.08,fbm(uv*.45+s0));
		if(pt==0&&tipo<4){ // barra pintada + reboco descascado
			float bh=.72+.25*h1(sem+5.); if(tipo!=3||q.y<bh){ int bt=int(mod(floor(sem/16.),4.)); float b=smoothstep(.012,-.012,q.y-bh)*(bt==0?0.:1.); c=mix(c,(bt==1?base*.5:bt==2?mix(base,vec3(.62,.27,.12),.8):vec3(.42,.58,.68))*(.5+rb.g*.7),b); }
			float ds=texture(descasca,uv/4.5+h1(sem+2.)).g; float dm=smoothstep(.34,.22,ds)*smoothstep(.45,.75,velho)*smoothstep(3.,.2,q.y+vn(uv*2.)); c=mix(c,vec3(.44,.40,.35)*(.6+rb.g*.6),dm); }
		bool fundo=tl.a<.5; bool lado=abs(no.z)<.5||no.z<-.5||fundo; bool cru=lado&&tipo<4&&pt==0&&h1(sem+no.x*2.+no.z*5.)>.60; // oitao no tijolo
		if(cru){ vec3 tj=texture(tijolo,uv/1.5).rgb; float cz=dot(tj,vec3(.33)); c=mix(vec3(cz),tj,.35)*vec3(3.6,2.05,1.45)*mix(.8,1.1,fbm(uv*.6+s0)); if(h1(sem+30.)>.45) c=mix(vec3(.60,.57,.52),base,.35)*(.45+rb.g*.8)*mix(.8,1.05,cz*2.); nm=texture(tijolo_n,uv/1.5).rgb; }
		// sujeira: escorrido do topo, poeira vermelha na base, sombra do beiral
		float tp=dim.z-q.y; float es=smoothstep(.50,.80,vn(vec2(u*2.1+s0,q.y*.16)))*smoothstep(min(3.5,dim.z*.8),0.,tp); c*=1.-.45*es*(.4+.6*velho);
		c=mix(c,vec3(.40,.24,.14)*(.5+rb.g*.6),smoothstep(.75,.0,q.y-vn(vec2(u*1.7,s0))*.45)*.55); c*=mix(.55,1.,smoothstep(0.,.35,q.y)); if(tipo==1||tipo==2) c*=mix(.50,1.,smoothstep(.0,.75,tp+.15));
		// aberturas
		if(pt==0&&!cru){
			bool fr=no.z>.5&&!fundo; float W=abs(no.z)>.5?dim.x:dim.y, x=(fr?q.x:(no.z<-.5?-q.x:(no.x>0.?-q.z:q.z)))+W*.5; vec2 dx=dFdx(vec2(x,-q.y)),dy=dFdy(vec2(x,-q.y)); float fh=tipo==5?3.:3.05, fl=floor(q.y/fh), v=q.y-fl*fh, nf=max(1.,floor((dim.z+.35)/fh)); vec2 cel=vec2(-1.); float cx=0.,by=0.,cw=2.4,ac=0.;
			if(fl<nf&&q.y>0.){
				if(tipo==5){ float n=max(1.,floor(W/3.3)); cw=W/n; float i=floor(x/cw); cx=x-(i+.5)*cw; float a=h1(i*3.+sem); cel=fr&&mod(i+floor(h1(sem)*2.),2.)<.5?vec2(4.,0.):(h1(i+fl*5.+sem)>.45?vec2(5.,0.):vec2(7.,2.)); by=cel.y>1.?.95:(cel.x>4.5?.45:.12); if(fl<.5&&fr){ cel=vec2(3.,2.); by=0.; } ac=h1(i*7.+fl*13.+sem*9.+no.x*3.+no.z); }
				else if(tipo==4){ if(fr){ float n=max(1.,floor(W/6.5)); cw=W/n; float i=floor(x/cw); cx=(x-(i+.5)*cw)/1.75; v/=1.75; dx/=1.75; dy/=1.75; if(q.y<4.2&&dim.z>4.3){ v=q.y/1.75; cel=vec2(6.,2.); } } }
				else if(fr){ float n=max(tipo==3?1.:2.,floor(W/3.15)); cw=W/n; float i=floor(x/cw); cx=x-(i+.5)*cw; float e=h1(i*5.+fl*3.+sem*37.); ac=e;
					if(tipo==3&&fl<.5){ float f=min(cw/2.4,1.25); cx/=f; float k=floor(h1(i*3.3+sem*5.)*6.); cel=vec2(k,2.); }
					else { float pi=floor(h1(sem+1.)*n); float jw=floor(h1(sem+12.)*5.); if(i==pi&&fl<.5){ float d=floor(h1(sem+13.)*6.); cel=vec2(d<5.?d:7.,1.); } else if(fl<.5&&dim.x>6.8&&i==mod(pi+1.,n)&&tipo!=2) cel=vec2(h1(sem+14.)>.5?5.:6.,1.); else if(e>.24){ cel=vec2(jw<4.?jw:7.,0.); by=.38; } } }
				else if(tipo<4&&W>4.){ float n=max(1.,floor(W/4.2)); cw=W/n; float i=floor(x/cw); if(h1(i+sem*3.+no.x)>.45){ cx=x-(i+.5)*cw; cel=vec2(6.,0.); by=.45; ac=h1(i+sem*8.); } }
			}
			if(cel.x>=0.){ vec2 k=vec2(cx/2.4+.5,1.-(v-by)/2.4);
				vec2 sh=k+vec2(-.022,-.030); if(sh.x>.004&&sh.x<.996&&sh.y>.004&&sh.y<.996) c*=1.-.45*textureGrad(fach,(cel+sh)/vec2(8.,4.),dx/19.2,dy/9.6).a; // sombra projetada
				if(k.x>.004&&k.x<.996&&k.y>.004&&k.y<.996){ vec2 uvf=(cel+k)/vec2(8.,4.); vec4 f=textureGrad(fach,uvf,dx/vec2(19.2,9.6)/1.,dy/vec2(19.2,9.6)); vec3 fn=textureGrad(fach_n,uvf,dx/vec2(19.2,9.6),dy/vec2(19.2,9.6)).rgb; float vd=fn.b*f.a;
					vec3 fc=f.rgb*mix(.72,1.05,vn(uv*5.+s0)); c=mix(c,fc,f.a); nm=mix(nm,vec3(fn.rg,1.),f.a); r=mix(r,mix(.7,.06,vd),f.a); esp=mix(esp,.7,vd); em+=mix(vec3(1.,.70,.36),vec3(.85,.92,1.),step(.8,h1(ac*9.)))*(.35+f.rgb*1.4)*f.a*max(vd,cel.y>1.5?.45:0.)*noite*step(.45,ac+(cel.y>1.5?.25:0.))*1.3; } }
			if(tipo==5){ float lj=smoothstep(.16,.13,v)*.8; c=mix(c,vec3(.70,.68,.64)*(.5+rb.g*.6),lj); }
		}
	}
	ALBEDO=c; ROUGHNESS=r; METALLIC=met; EMISSION=em; SPECULAR=esp; NORMAL_MAP=nm; NORMAL_MAP_DEPTH=1.;
}
