shader_type spatial;
#include "res://shaders/granito.gdshaderinc"
global uniform vec4 perto_ret;
uniform sampler2D t_chao : source_color, repeat_disable, filter_linear_mipmap; uniform vec4 area; uniform vec2 centro;
varying vec3 w; varying vec3 on; varying vec3 lp;
void vertex(){ lp=VERTEX; on=NORMAL; w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz; vec2 d=max(perto_ret.xy-w.xz,w.xz-perto_ret.zw); VERTEX.y-=mix(9.,0.,smoothstep(0.,700.,max(d.x,d.y))); }
void fragment(){
	if(w.x>perto_ret.x&&w.z>perto_ret.y&&w.x<perto_ret.z&&w.z<perto_ret.w) discard;
	float n=fbm(lp.xz/170.), m=fbm(lp.xz/38.); vec3 c=mix(vec3(.31,.235,.135),vec3(.17,.185,.075),smoothstep(.35,.62,n))*mix(.75,1.15,m); c=mix(c,vec3(.10,.13,.05),smoothstep(.55,.62,m)*.6);
	c=texture(t_chao,(lp.xz+centro-area.xy)/area.zw).rgb*mix(.72,1.22,m)*mix(.85,1.12,n)*1.42;
	float vd=1.-smoothstep(1300.,2200.,distance(lp.xz+centro,vec2(-5600.,1250.))); // morros verdes do Cedro
	float ro=COLOR.g*(1.-.9*vd); vec3 N=on; if(ro>.03){ vec3 rn; vec3 k=granito(lp,normalize(on),rn); float a=smoothstep(.15,.6,ro+(m-.5)*.5); c=mix(c,k,a); N=mix(on,rn,a); }
	ROUGHNESS=1.; if(COLOR.b>.5){ c=vec3(.03,.10,.14); ROUGHNESS=.12; }
	NORMAL=normalize((VIEW_MATRIX*vec4(N,0.)).xyz); ALBEDO=c; SPECULAR=.2;
}
