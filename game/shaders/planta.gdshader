shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_disabled;
global uniform float noite;
uniform sampler2D folhas : source_color, repeat_disable, filter_linear_mipmap;
uniform float vento=0.; uniform float bicho=0.; uniform float copa=3.; uniform vec3 ombro=vec3(1.,.7,1.);
varying float folha; varying vec3 inst;
void vertex(){
	folha=bicho>.5?0.:step(0.,UV.x); inst=INSTANCE_CUSTOM.rgb; float f=INSTANCE_CUSTOM.a*6.283; 
	float t=TIME*1.3+f*3.; VERTEX.x+=sin(t+VERTEX.y)*vento*VERTEX.y*.012; VERTEX.z+=cos(t*.8)*vento*VERTEX.y*.009;
	if(bicho>.5&&VERTEX.y>ombro.x-.45*ombro.x){ // pasta: gira pescoco e cabeca em volta do ombro
		float k=smoothstep(ombro.y,ombro.y+.35*ombro.x,-VERTEX.z), a=-k*smoothstep(-.2,.5,sin(TIME*.3+f*7.))*ombro.z; vec2 d=vec2(VERTEX.y-ombro.x,VERTEX.z+ombro.y);
		float c=cos(a),s=sin(a); VERTEX.y=ombro.x+d.x*c-d.y*s; VERTEX.z=-ombro.y+d.x*s+d.y*c; NORMAL.yz=vec2(NORMAL.y*c-NORMAL.z*s,NORMAL.y*s+NORMAL.z*c); }
	if(folha>.5) NORMAL=normalize(VERTEX-vec3(0,copa-1.2,0));
}
void fragment(){
	vec3 c=COLOR.rgb; 
	if(folha>.5){ vec4 t=texture(folhas,UV); c*=t.rgb*1.7; ALPHA=t.a; ALPHA_SCISSOR_THRESHOLD=.42; }
	if(c.r>.95&&c.b>.95&&c.g<.05){ c=vec3(.8,.75,.6); EMISSION=vec3(1.,.72,.36)*noite*5.; }
	if(!FRONT_FACING&&folha>.5) NORMAL=-NORMAL;
	ALBEDO=c*inst; ROUGHNESS=1.;
}
