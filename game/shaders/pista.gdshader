shader_type spatial;
uniform sampler2D tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D nor : hint_normal, repeat_enable, filter_linear_mipmap;
uniform int tipo=0;      // 0 asfalto 1 calcamento 2 terra 3 calcada
uniform float camada=1.; // ordem de sobreposicao
varying vec2 p;
#include "res://shaders/ruido.gdshaderinc"
void vertex(){
	p=VERTEX.xz; NORMAL=vec3(0,1,0); TANGENT=vec3(1,0,0); BINORMAL=vec3(0,0,1);
	vec3 v=(MODELVIEW_MATRIX*vec4(VERTEX,1.)).xyz; float d=length(v); float ry=abs((INV_VIEW_MATRIX*vec4(v/max(d,.01),0.)).y); v*=1.-min((.03+.034*camada/max(ry,.10)+d*.0032*(1.+camada*.35))/max(d,.5),.2);
	POSITION=PROJECTION_MATRIX*vec4(v,1.); 
}
void fragment(){
	// UV=(distancia ao eixo em m, metros ao longo) COLOR: r=meia largura/20 g=classe/8 b=mao unica a=marcacao
	float hw=COLOR.r*20., a=UV.x, s=UV.y; float n=vn(p/3.), e=hw-abs(a); vec3 c; float r=.9;
	if(tipo==0){
		c=texture(tex,p/4.).rgb*mix(1.05,1.45,fbm(p/7.))+.012; c*=1.-.35*smoothstep(.60,.66,fbm(p/11.+40.))*step(.3,vn(p/40.)); { float tr=abs(vn(p*.9)-.5)+abs(vn(p*.37+5.)-.5)*.7; c*=1.-.45*smoothstep(.018,.0,tr-.012); } float w=abs(abs(a)-hw*.5); c*=1.-.14*smoothstep(.9,.2,abs(w-.75)); r=.82;
		c=mix(c,vec3(.30,.23,.16),smoothstep(.55,.0,e-n*.35)*.55);
		int via=int(COLOR.b*8.+.5);
		if(via==5){ // estrada do Cedro: bloquete de concreto espinhado, com meio-fio
			vec2 g=vec2(a/.20,s/.10); g.x+=.5*mod(floor(g.y),2.); vec2 f=fract(g), id=floor(g); float px=max(fwidth(a),fwidth(s)); float nt=1.-smoothstep(.02,.10,px); vec2 b=min(f,1.-f)*vec2(.20,.10); float h=fract(sin(dot(id,vec2(12.98,78.23)))*4375.85); c=vec3(.33,.315,.295)*mix(1.,mix(.82,1.14,h),nt)*mix(.80,1.10,fbm(p/5.)); c*=1.-.55*nt*(1.-smoothstep(.004,.014,min(b.x,b.y))); c=mix(c,vec3(.33,.25,.17),smoothstep(.62,.8,fbm(p/3.+8.))*.35); r=.9; }
		else if(via==7){ // asfalto velho da subida da barragem: cinza claro, trincado e remendado
			c=mix(c,vec3(.175,.168,.157)*mix(.70,1.25,fbm(p/2.5))*mix(.8,1.2,dot(c,vec3(4.))),.8); float t1=abs(vn(p*1.3)-.5)+abs(vn(p*.6+9.)-.5)*.6; c*=1.-.6*smoothstep(.022,.0,t1-.012); c=mix(c,vec3(.40,.29,.19),smoothstep(.60,.72,fbm(p/2.+3.))*.6); r=.95; }
		if(via==5||via==6){ if(COLOR.a>.5){ float aa=fwidth(a)+.001, l=.06, gs=mix(.7,1.,vn(p*1.7)); c=mix(c,vec3(.80,.50,.05),gs*smoothstep(l+aa,l,abs(abs(a)-.13))); c=mix(c,vec3(.80),gs*smoothstep(l+aa,l,abs(e-.30))*step(hw,3.55)); } if(via==5) c=mix(c,vec3(.62,.60,.56)*mix(.8,1.05,vn(p*2.)),smoothstep(.17,.14,e)); }
		else if(via==7){}
		else if(COLOR.a>.5&&COLOR.b>.2){ // secao real da BR: 2 = pista dupla, 3 = simples com acostamento, 4 = BR-122 estreita
			int pf=int(COLOR.b*8.+.5); float aa=fwidth(a)+.001, l=.065, g_=mix(.55,1.,vn(p*1.7)); vec3 br=vec3(.78), am=vec3(.80,.55,.05); float tr=step(fract(s/12.),.333);
			if(pf==2){ float le=-hw+.55, ld=le+7.1; if(hw<4.3) ld=hw-.35; float mid=(le+ld)*.5; float ac=smoothstep(ld,ld+.15,a); c=mix(c,c*vec3(.86,.84,.80)+.015,ac); c=mix(c,br,g_*max(max(smoothstep(l+aa,l,abs(a-le)),smoothstep(l+aa,l,abs(a-ld))),smoothstep(l+aa,l,abs(a-mid))*tr)); float tx=step(abs(fract(s/12.)-.66),.006); c=mix(c,vec3(.95),tx*max(step(abs(a-mid),.06),step(abs(a-ld-.16),.06))); }
			else { float fb=pf==3?3.6:hw-.28; float ac=pf==3?smoothstep(fb,fb+.15,abs(a)):0.; c=mix(c,c*vec3(.86,.84,.80)+.015,ac); if(pf==4){ c*=1.-.30*smoothstep(.54,.60,fbm(p/6.+9.)); g_*=smoothstep(.20,.45,vn(p*.8+3.)); }
				c=mix(c,br,g_*smoothstep(l+aa,l,abs(abs(a)-fb))); float sol=step(COLOR.a,.9); float ce=mix(smoothstep(l+aa,l,abs(a))*tr,smoothstep(l+aa,l,abs(abs(a)-.13)),sol); c=mix(c,am,ce*g_); c=mix(c,vec3(1.,.75,.1),step(abs(fract(s/12.)-.66),.006)*step(abs(a),.06)); }
		}
		else if(COLOR.a>.5){
			float aa=fwidth(a)+.001, cl=COLOR.g*8.; float dash=step(fract(s/12.),.36), gasto=mix(.45,1.,vn(p*1.7));
			if(cl<4.6){ if(COLOR.b<.1){ float l=cl<3.6?dash:step(fract(s/8.),.3); c=mix(c,vec3(.75,.52,.06),smoothstep(.075+aa,.075,abs(a))*l*gasto); }
				else if(hw>3.4) c=mix(c,vec3(.75),smoothstep(.07+aa,.07,abs(a))*dash*gasto); }
			if(cl<2.6) c=mix(c,vec3(.75),smoothstep(.07+aa,.07,abs(e-.45))*gasto);
		}
	} else if(tipo==1){ c=texture(tex,p/2.).rgb; c=mix(vec3(dot(c,vec3(.33))),c,.25)*vec3(.62,.60,.575)*mix(.72,1.06,fbm(p/9.)); c=mix(c,vec3(.30,.235,.17),smoothstep(.55,.95,vn(p/2.3))*.30+smoothstep(.6,.0,e)*.45); r=.88; }
	else if(tipo==2){ if(e<n*.9+.05) discard; c=texture(tex,p/8.).rgb; c=mix(vec3(dot(c,vec3(.33))),c,.74)*vec3(1.75,1.55,1.35); float t=smoothstep(.55,.15,abs(abs(a)-.85)); c=mix(c*mix(.85,1.12,n),c*1.25+vec3(.04,.03,.01),t); c=mix(c,vec3(.30,.26,.12),smoothstep(.4,.0,abs(a))*n*.5); r=1.; }
	else { c=texture(tex,p/3.).rgb; float lc=clamp(dot(c,vec3(.33))/.42,.6,1.3); c=vec3(.40,.375,.335)*lc*mix(.72,1.12,fbm(p/4.)); float lote=floor(s/7.3); c*=mix(.80,1.12,fract(sin(lote*12.98+sign(a)*3.1)*4375.85)); float jn=abs(fract(s/1.46)-.5)*1.46; c*=1.-.35*smoothstep(.70,.725,jn)*(1.-smoothstep(.02,.09,fwidth(s))); c=mix(c,vec3(.36,.27,.18),smoothstep(.58,.80,fbm(p/2.2+4.))*.5); float k=abs(a)-hw+2.4; c=mix(c,vec3(.50,.48,.44)*mix(.6,1.05,vn(p*2.)),smoothstep(.16,.13,abs(k-.08))); c*=1.-.6*smoothstep(.10,.0,abs(k+.14)); r=.95; }
	NORMAL_MAP=texture(nor,p/(tipo==2?8.:(tipo==1||tipo==3)?2.:4.)).rgb; NORMAL_MAP_DEPTH=tipo==1?1.3:(tipo==3?.8:.7);
	ALBEDO=c; ROUGHNESS=tipo==0?mix(.62,.85,n):r; SPECULAR=.35;
}
