shader_type spatial;
render_mode specular_schlick_ggx;
#include "res://shaders/granito.gdshaderinc"
uniform sampler2D t_sertao : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D n_sertao : repeat_enable, filter_linear_mipmap;
uniform sampler2D t_pedrisco : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D t_urbano : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D t_lama : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D n_lama : repeat_enable, filter_linear_mipmap;
uniform sampler2D t_areia : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D t_chao : source_color, repeat_disable, filter_linear_mipmap_anisotropic; // foto de satelite, 4 m por ponto
varying vec3 lp; varying vec3 on; varying float agua;
void vertex(){ lp=VERTEX; on=NORMAL; agua=UV2.x; }
void fragment(){
	vec2 p=lp.xz; vec3 c; vec2 d=vec2(0.); float r=.95; float n=fbm(p/13.), g=vn(p/64.)*.6+vn(p/24.+7.)*.4;
	vec2 q=vec2(p.x*.8-p.y*.6,p.x*.6+p.y*.8);
	vec3 s1=texture(t_sertao,p/4.).rgb, s2=texture(t_sertao,q/11.).rgb, pd=texture(t_pedrisco,p/4.).rgb*mix(.8,1.2,texture(t_pedrisco,q/19.).g*2.);
	vec3 s=mix(s1,s2,.42); s*=mix(.8,1.15,n); s=mix(s*vec3(.86,.74,.58),s*vec3(.66,.70,.40),smoothstep(.42,.68,g)); // capim seco -> verde ralo
	c=mix(s,pd*vec3(1.30,1.10,.92)*1.15,smoothstep(.50,.80,n*.6+vn(p/3.)*.4)*.75); d=(texture(n_sertao,p/4.).rg*2.-1.)*.7;
	if(COLOR.r>.01){ vec3 u=mix(pd*vec3(1.25,1.08,.95),texture(t_areia,p/4.).rgb*.75,.45)*mix(.8,1.1,n); c=mix(c,u,COLOR.r*.9); }
	{ vec3 st=texture(t_chao,(p/4.+1.)/130.).rgb; { float ls=dot(st,vec3(.33)); st=mix(vec3(ls),st,mix(1.,.42,smoothstep(.95,1.25,st.g/max(st.r,.01))*smoothstep(.36,.55,st.b/max(st.g,.01)))); st.b=min(st.b,st.g*.80); } float vd=smoothstep(.95,1.18,st.g/max(st.r,.01)); // cor real; as texturas so dao o relevo fino
		float f1=dot(mix(s1,s2,.42),vec3(.35,.45,.2))/max(dot(textureLod(t_sertao,p,9.).rgb,vec3(.35,.45,.2)),.01), f2=dot(pd,vec3(.35,.45,.2))/max(dot(textureLod(t_pedrisco,p,9.).rgb,vec3(.35,.45,.2)),.01); float f=mix(f2,f1,clamp(vd+smoothstep(.40,.60,n),0.,1.)); c=st*mix(1.,clamp(f,.35,1.9),.85)*1.5; }
	if(COLOR.a>.01) c=mix(c,texture(t_areia,p/8.).rgb*1.15,COLOR.a);
	if(COLOR.b>.01){ // leito seco: placas rachadas em duas escalas, mais claro na borda, capim no meio
		vec3 l=texture(t_lama,p/3.).rgb; vec3 l2=texture(t_lama,q/14.).rgb; float lu=dot(l,vec3(.33))*mix(.55,1.3,smoothstep(.25,.75,dot(l2,vec3(.33))));
		vec3 m=mix(vec3(.68,.57,.45),vec3(.58,.50,.41),smoothstep(.35,.65,fbm(p/90.)))*lu*1.75; float v=smoothstep(.52,.66,fbm(p/46.+4.))*.75; m=mix(m,s*vec3(.70,.86,.52),v); c=mix(c,m,COLOR.b); d=mix(d,(texture(n_lama,p/3.).rg*2.-1.)*1.3*(1.-v),COLOR.b); }
	vec3 N=normalize(on+vec3(d.x,0.,-d.y));
	if(COLOR.g>.02){ vec3 rn; vec3 k=granito(lp,normalize(on),rn); float a=smoothstep(.12,.42,COLOR.g+(n-.5)*.5); c=mix(c,k,a); N=normalize(mix(N,rn,a)); r=.9; }
	if(agua>.3){ float a=smoothstep(.3,.7,agua); vec2 w=p*.35+TIME*.4; N=normalize(mix(N,vec3((vn(w)-.5)*.10,1.,(vn(w.yx+9.)-.5)*.10),a)); c=mix(c,vec3(.03,.09,.10),a); r=mix(r,.05,a); }
	NORMAL=normalize((VIEW_MATRIX*vec4(N,0.)).xyz); ALBEDO=c; ROUGHNESS=r; SPECULAR=mix(.2,.6,step(.5,agua));
}
