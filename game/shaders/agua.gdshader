shader_type spatial;
render_mode specular_schlick_ggx;
// Espelho do Acude do Cedro: ondinha de vento, reflexo do ceu e brilho do sol. COLOR.r: 0 na margem, 1 no fundo
#include "res://shaders/ruido.gdshaderinc"
global uniform float noite;
uniform sampler2D ondas : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 p; varying float f;
void vertex(){ p=VERTEX; f=COLOR.r; }
void fragment(){
	vec2 a=p.xz; float d=-VERTEX.z; float t=TIME; float lg=vn(a*.012+t*.01)*.6+vn(a*.045-t*.02)*.4;
	vec2 n=(texture(ondas,a/8.+vec2(t*.05,t*.028)).rg-.5)*.9+(texture(ondas,a.yx/23.-vec2(t*.030,t*.041)).rg-.5)*1.1+(texture(ondas,a/90.+vec2(-t*.012,t*.016)).rg-.5)*.9; n*=mix(.20,.44,lg)*mix(1.,.45,smoothstep(60.,900.,d));
	NORMAL=normalize((VIEW_MATRIX*vec4(normalize(vec3(n.x,1.,n.y)),0.)).xyz);
	ALBEDO=mix(vec3(.075,.075,.045),mix(vec3(.008,.028,.042),vec3(.012,.038,.048),lg),smoothstep(0.,.8,f)); ROUGHNESS=mix(.07,.20,smoothstep(80.,1500.,d)); SPECULAR=mix(.5,.10,noite); ALBEDO*=mix(1.,.35,noite); METALLIC=.0;
}
