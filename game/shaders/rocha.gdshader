shader_type spatial;
render_mode specular_schlick_ggx;
#include "res://shaders/granito.gdshaderinc"
varying vec3 p; varying vec3 n; varying float ao;
void vertex(){ p=VERTEX; n=NORMAL; ao=COLOR.r; }
void fragment(){ vec3 nn; vec3 c=granito(p,normalize(n),nn); ALBEDO=c*mix(.55,1.,ao); AO=mix(.6,1.,ao); NORMAL=normalize((VIEW_MATRIX*vec4(nn,0.)).xyz); ROUGHNESS=.9; SPECULAR=.25; }
