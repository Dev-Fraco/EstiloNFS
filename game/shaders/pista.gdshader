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
		if(COLOR.a>.5&&COLOR.b>.2){ // secao real da BR: 2 = pista dupla, 3 = simples com acostamento, 4 = BR-122 estreita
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
	} else if(tipo==1){ c=texture(tex,p/2.).rgb; c=mix(vec3(dot(c,vec3(.33))),c,.45)*vec3(.98,.90,.82)*mix(.75,1.05,fbm(p/9.)); c=mix(c,vec3(.36,.25,.16),smoothstep(.5,.9,vn(p/2.3))*.4+smoothstep(.6,.0,e)*.5); r=.88; }
	else if(tipo==2){ if(e<n*.9+.05) discard; c=texture(tex,p/8.).rgb; c=mix(vec3(dot(c,vec3(.33))),c,.74)*vec3(1.75,1.55,1.35); float t=smoothstep(.55,.15,abs(abs(a)-.85)); c=mix(c*mix(.85,1.12,n),c*1.25+vec3(.04,.03,.01),t); c=mix(c,vec3(.30,.26,.12),smoothstep(.4,.0,abs(a))*n*.5); r=1.; }
	else { c=texture(tex,p/2.).rgb; c=mix(vec3(dot(c,vec3(.33))),c,.25)*vec3(1.55,1.48,1.38)*mix(.75,1.1,fbm(p/5.)); float k=abs(a)-hw+2.4; c=mix(c,vec3(.60,.58,.54)*mix(.7,1.05,vn(p*2.)),smoothstep(.20,.17,abs(k-.08))); c*=1.-.6*smoothstep(.10,.0,abs(k+.14)); r=.95; }
	NORMAL_MAP=texture(nor,p/(tipo==2?8.:(tipo==1||tipo==3)?2.:4.)).rgb; NORMAL_MAP_DEPTH=tipo==1?1.3:(tipo==3?.8:.7);
	ALBEDO=c; ROUGHNESS=tipo==0?mix(.62,.85,n):r; SPECULAR=.35;
}
