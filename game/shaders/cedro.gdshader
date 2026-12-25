shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// Obras do Acude do Cedro. tipo: 0 parede do acude, 1 parede seca, 2 cantaria, 3 ceramica, 4 pedra dos galpoes, 5 telha, 6 reboco, 7 esquadria, 8 metal, 9 luminaria, 10 pedra do chale, 11 cobogo, 12 vitral, 13 chapa, 14 textura no chao, 15 bloquete vermelho
#include "res://shaders/ruido.gdshaderinc"
global uniform float noite;
uniform float sujo=1.; uniform int tipo=0; uniform vec3 cor : source_color=vec3(1.);
uniform sampler2D tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D nor : hint_normal, repeat_enable, filter_linear_mipmap;
varying vec3 p; varying vec3 no;
void vertex(){ p=VERTEX; no=NORMAL; }
float hb(vec2 a){ return fract(sin(dot(a,vec2(127.1,311.7)))*43758.5453); }
// fiadas de blocos com larguras variadas: devolve tom, distancia da junta e inclinacao da face
vec4 blocos(vec2 u, float alt, float larg, float irr){
	u.y+=irr*(vn(u*vec2(.55,.9))-.5)*alt*.9; float f=floor(u.y/alt); float x=u.x/larg+hb(vec2(f,3.))*9.; x+=irr*(vn(vec2(x*.8,f*7.3))-.5)*1.1; float c=floor(x); vec2 q=vec2(fract(x),fract(u.y/alt));
	vec2 e=min(q,1.-q)*vec2(larg,alt); float d=min(e.x,e.y); vec2 s=vec2(q.x<.5?-1.:1.,q.y<.5?-1.:1.)*(1.-smoothstep(vec2(0.),vec2(.09),e)); return vec4(hb(vec2(c,f)),d,s);
}
void fragment(){
	vec3 c=cor*COLOR.rgb; vec3 nm=vec3(.5,.5,1.); float r=.92, m=0., px=length(fwidth(UV)); float perto=1.-smoothstep(.05,.28,px);
	if(tipo<=2||tipo==4||tipo==10){
		vec2 u=UV; if(tipo<=1) u.y=-p.y;
		vec4 b=tipo==0?blocos(u,.47,.86,1.15):tipo==1?blocos(u,.417,.70,.5):tipo==2?blocos(vec2(u.x,u.y+.001),2.6,1.15,0.):blocos(u,.40,.68,.9);
		vec3 a=texture(tex,u/1.7).rgb; float l=dot(a,vec3(.33)); l=clamp(l/.33,.35,1.9); float t=mix(.62,1.32,b.x);
		vec3 k=tipo==0?mix(vec3(.20,.195,.19),vec3(.30,.275,.24),hb(vec2(b.x,2.))):tipo==1?vec3(.085,.085,.087):tipo==2?vec3(.44,.40,.33):tipo==4?mix(vec3(.40,.34,.27),vec3(.50,.40,.28),hb(vec2(b.x,2.))):mix(vec3(.55,.48,.35),vec3(.46,.42,.35),hb(vec2(b.x,2.)));
		c=k*COLOR.rgb*mix(1.,l,.75)*mix(1.,t,tipo==2?.35:.8); 
		float j=1.-smoothstep(.012,.034,b.y+(vn(u*9.)-.5)*.02); vec3 jc=tipo==0?vec3(.50,.43,.33):tipo==1?vec3(.11,.11,.108):tipo==2?vec3(.16,.14,.11):vec3(.56,.50,.40); c=mix(c,jc*mix(.7,1.1,l*.5),j*perto*(tipo==1?.5:.8)); if(tipo!=2) c=mix(c,c*.94+jc*.05,1.-perto);
		nm.xy=vec2(.5)+vec2(b.z,-b.w)*.24*perto*(1.-j); nm.xy+=(texture(nor,u/1.7).rg-.5)*.7;
		if(tipo<=1){ // escorridos: preto de agua e branco de cal, em linhas verticais finas
			float y=-p.y; float s1=vn(vec2(UV.x*1.7,p.y*.10)), s2=vn(vec2(UV.x*5.3+9.,p.y*.35)), s3=vn(vec2(UV.x*14.,p.y*.8+4.)); c*=1.-.55*smoothstep(.55,.85,s1*.6+s2*.4)*(tipo==0?1.:.4);
			float g=smoothstep(.60,.78,vn(vec2(UV.x*.11,3.+p.y*.02))*.34+s2*.42+s3*.30); c=mix(c,vec3(.72,.71,.68)*mix(.7,1.1,l*.6),g*(tipo==0?.50:.30)*smoothstep(1.,.3,abs(s3-.6)*2.));
			if(tipo==0){ float ag=smoothstep(193.2,194.0,p.y+vn(UV*.4)*.5); c=mix(c*vec3(.62,.60,.52)+vec3(.02,.03,.012),c,ag); c=mix(c,vec3(.50,.47,.40)*l,smoothstep(.45,.0,abs(p.y-194.2))*.45); r=mix(.75,.92,ag); c*=mix(.86,1.12,vn(vec2(UV.x*.06,p.y*.16))); }
		} else { float s=smoothstep(.50,.85,vn(vec2((p.x+p.z)*2.1,p.y*.22))*.6+vn(vec2((p.x-p.z)*5.,p.y*.5))*.4); c*=1.-.45*s*(1.-abs(no.y)); c=mix(c,vec3(.20,.21,.10)*l,smoothstep(.62,.8,fbm(p.xz*.9+p.y*.7))*.35); }
	} else if(tipo==3){ // ladrilho ceramico amarelo-alaranjado, assentado em fiadas atravessadas
		vec4 b=blocos(UV,.215,.30,0.); vec3 a=texture(tex,p.xz/1.8).rgb; float l=clamp(dot(a,vec3(.33))/.33,.5,1.6), h=hb(vec2(b.x,7.)); c=h<.38?vec3(.47,.33,.19):h<.68?vec3(.60,.47,.32):h<.88?vec3(.36,.27,.18):vec3(.52,.45,.37); c*=mix(.80,1.10,fbm(p.xz*.55))*mix(1.,l,.4)*mix(.9,1.08,b.x); float jt=1.-smoothstep(.01,.05,px); c=mix(c,vec3(.17,.13,.09),(1.-smoothstep(.002,.012,b.y))*perto*jt*.85); c*=1.-.10*step(.5,fract(UV.x*22.))*step(.55,h)*(1.-smoothstep(.004,.016,px)); c=mix(c,vec3(.25,.24,.12),smoothstep(.55,.75,fbm(p.xz*1.3+5.))*.35*smoothstep(1.2,1.75,abs(UV.y-1.86))); nm.xy+=vec2(b.z,-b.w)*.05*jt; r=.8;
	} else if(tipo==5){ vec2 t=vec2(UV.x,UV.y); vec3 a=texture(tex,t/2.6).rgb; float l=dot(a,vec3(.4,.4,.2)); c=vec3(.62,.255,.125)*COLOR.rgb*l*3.0*mix(.70,1.15,fbm(t*.55+p.xz*.03)); c=mix(c,vec3(.10,.09,.075)*(.6+l),smoothstep(.55,.78,fbm(t*vec2(.9,.35)+p.xz*.05))*.35); nm=texture(nor,t/2.6).rgb;
	} else if(tipo==6){ vec3 a=texture(tex,vec2(UV.x,-p.y)/2.4).rgb; float l=clamp(dot(a,vec3(.33))/.5,.6,1.25); c*=mix(1.,l,.6)*mix(.84,1.06,fbm(vec2(p.x+p.z,p.y)*.35)); float s=smoothstep(.55,.9,vn(vec2((p.x+p.z)*3.,p.y*.3))); c*=1.-.28*sujo*s*(1.-abs(no.y)); c=mix(c,vec3(.36,.30,.23),smoothstep(.55,.72,fbm(vec2(p.x+p.z,p.y)*.8+3.))*.28*sujo); nm=mix(nm,texture(nor,vec2(UV.x,-p.y)/2.4).rgb,.6);
	} else if(tipo==7){ // folhas de madeira com almofadas e venezianas
		vec2 q=UV; float me=abs(q.x-.5); float ta=smoothstep(.0,.035,abs(fract(q.x*8.)-.5)*2.); float ve=.72+.28*step(.35,fract(q.y*14.)); float mo=step(.07,q.x)*step(q.x,.93)*step(.05,q.y)*step(q.y,.95)*step(.03,me)*step(.03,abs(q.y-.52)); c*=mix(.72,ve*mix(.85,1.,ta),mo)*mix(.8,1.1,vn(p.xy*3.+p.z)); if(me<.012) c*=.25; r=.7;
	} else if(tipo==11){ // cobogo de ripas inclinadas (UV em metros)
		float k=fract(UV.y/.165); float rp=smoothstep(.0,.10,k)*(1.-smoothstep(.50,.62,k)); float per2=1.-smoothstep(.09,.30,px); c=mix(vec3(.035,.025,.02),cor*mix(.55,1.1,k*1.7),mix(.48,rp,per2)); r=.85;
	} else if(tipo==12){ // vitral de losangos com chumbo claro
		vec2 q=UV/.34; q=vec2(q.x+q.y,q.x-q.y); vec2 fq=abs(fract(q)-.5); float ch=smoothstep(.40,.45,max(fq.x,fq.y)); vec2 cr=abs(fract(UV/vec2(.92,.8))-.5); ch=max(ch,smoothstep(.44,.47,max(cr.x,cr.y))); float perto2=1.-smoothstep(.06,.22,px); float hq=hb(floor(q)); vec3 v=mix(vec3(.07,.09,.10),vec3(.16,.19,.18),hq); c=mix(v,vec3(.62,.60,.55),mix(.30,ch,perto2)); r=mix(.22,.8,ch); EMISSION=vec3(1.,.72,.38)*noite*.55*(1.-ch)*(.5+hq);
	} else if(tipo==13){ // chapa trapezoidal clara
		float k=UV.x/.30*6.2832; float per3=1.-smoothstep(.05,.2,px); c*=mix(1.,.86+.14*sin(k),per3)*mix(.80,1.06,fbm(vec2(UV.x*.35,UV.y*.12)+p.xz*.03)); nm.x=.5+.22*cos(k)*per3; c=mix(c,vec3(.36,.24,.15),smoothstep(.66,.86,vn(vec2(UV.x*2.3,UV.y*.5)+p.xz*.21))*.22); r=.55; m=.15;
	} else if(tipo==14){ vec3 a=texture(tex,p.xz/2.1).rgb; c*=a*mix(.82,1.12,fbm(p.xz*.33)); nm=texture(nor,p.xz/2.1).rgb;
	} else if(tipo==15){ // bloquete vermelho
		vec4 b=blocos(p.xz,.11,.22,0.); float pe=1.-smoothstep(.02,.09,length(fwidth(p.xz))); c*=mix(1.,mix(.70,1.25,b.x),mix(.25,1.,pe))*mix(.78,1.12,fbm(p.xz*.3)); c=mix(c,vec3(.30,.26,.23),(1.-smoothstep(.004,.012,b.y))*pe*.8); nm.xy+=vec2(b.z,-b.w)*.12*pe;
	} else if(tipo==8){ m=.35; r=.42; c*=mix(.82,1.05,vn(p.xz*7.+p.y*5.)); c=mix(c,vec3(.34,.24,.15),smoothstep(.70,.86,vn(p.zx*11.+p.y*9.))*.4); }
	else { EMISSION=vec3(1.,.95,.85)*noite*7.; c=vec3(.85); }
	if(tipo!=8&&tipo!=9){ NORMAL_MAP=nm; NORMAL_MAP_DEPTH=1.2; } if(!FRONT_FACING) NORMAL=-NORMAL;
	ALBEDO=c; ROUGHNESS=r; METALLIC=m; SPECULAR=.3;
}
