shader_type spatial;
render_mode specular_schlick_ggx;
#include "res://shaders/granito.gdshaderinc"
uniform float pedrao=0.;
varying vec3 p; varying vec3 n; varying float ao;
void vertex(){ p=VERTEX; n=NORMAL; ao=COLOR.r; }
void fragment(){ vec3 nn; vec3 c=granito(p,normalize(n),nn);
	if(pedrao>.5){ // monolitos do Cedro: listras verticais escuras e manchas ocre dos liquens
		float v=1.-smoothstep(.55,.85,n.y); float a=p.x+p.z*.6; float s=smoothstep(.45,.75,nv(vec2(a*.30,p.y*.010))*.55+nv(vec2(a*1.1+7.,p.y*.03))*.45); float l=clamp(dot(c,vec3(.4))/.55,.3,1.6);
		c=mix(c*1.32*vec3(1.03,1.,.93),vec3(.105,.10,.095)*(.5+l),s*.58*v); float o=smoothstep(.50,.72,nf(vec2(a*.035,p.y*.030)+3.)); c=mix(c,vec3(.60,.38,.17)*l,o*.55*v*(1.-s*.7)); c=mix(c,vec3(.66,.60,.50)*l,smoothstep(.6,.8,nv(vec2(a*.5+20.,p.y*.02)))*.35*v); } ALBEDO=c*mix(.55,1.,ao); AO=mix(.6,1.,ao); NORMAL=normalize((VIEW_MATRIX*vec4(nn,0.)).xyz); ROUGHNESS=.9; SPECULAR=.25; }
