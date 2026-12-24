shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/ruido.gdshaderinc"
uniform sampler2D cor : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D nor : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D piso : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D piso_n : hint_normal, repeat_enable, filter_linear_mipmap;
varying vec3 p; varying vec3 n;
void vertex(){ p=VERTEX; n=NORMAL; }
void fragment(){
	vec2 u=UV/2.6; vec3 c; float topo=smoothstep(.6,.9,abs(n.y));
	vec3 a=texture(cor,u).rgb; float l=dot(a,vec3(.33)); c=mix(vec3(l),a,.55)*vec3(1.02,.97,.90)*1.25;
	c*=mix(.70,1.12,fbm(vec2(UV.x*.13,p.y*.35))); // cada trecho com um tom
	float cair=smoothstep(-19.,0.,p.y); float e=smoothstep(.52,.80,vn(vec2(UV.x*.9,p.y*.05)))*(.4+.6*vn(vec2(UV.x*3.3,p.y*.2))); c*=1.-.62*e*cair; // escorrido escuro
	c=mix(c,vec3(.80,.77,.70)*(.5+l),smoothstep(.66,.80,vn(vec2(UV.x*1.3+40.,p.y*.07)))*.45*cair); // cal branca
	c=mix(c,c*vec3(1.22,1.10,.92),smoothstep(-7.,-12.,p.y)*.6); // marca antiga da agua
	c*=smoothstep(-.02,-.9,p.y)*.35+.65; c=mix(c,vec3(.16,.18,.08)*(.6+l),smoothstep(.62,.72,fbm(UV*.8+p.y*.1))*.5*smoothstep(-6.,-18.,p.y));
	vec3 k=texture(piso,p.xz/2.).rgb*vec3(1.35,1.18,1.02)*mix(.75,1.1,fbm(p.xz*.7)); c=mix(c,k,topo);
	NORMAL_MAP=mix(texture(nor,u).rgb,texture(piso_n,p.xz/2.).rgb,topo); NORMAL_MAP_DEPTH=1.6; if(!FRONT_FACING) NORMAL=-NORMAL;
	ALBEDO=c; ROUGHNESS=.92; SPECULAR=.25;
}
