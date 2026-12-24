shader_type spatial;
global uniform vec4 perto_ret; global uniform float noite;
uniform sampler2D t_rocha : source_color, repeat_enable, filter_linear_mipmap;
varying vec3 w;
void vertex(){ w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz; vec2 c=(perto_ret.xy+perto_ret.zw)*.5; vec2 d=max(perto_ret.xy-w.xz,w.xz-perto_ret.zw); float k=max(d.x,d.y); VERTEX.y-=mix(9.,0.,smoothstep(0.,700.,k)); }
void fragment(){
	if(w.x>perto_ret.x&&w.z>perto_ret.y&&w.x<perto_ret.z&&w.z<perto_ret.w) discard;
	float rk=COLOR.g; vec3 c=mix(vec3(.25,.21,.12),vec3(.17,.19,.09),COLOR.r);
	vec3 t=texture(t_rocha,vec2(w.x+w.z,w.y)/128.).rgb; c=mix(c,vec3(dot(t,vec3(.33)))*1.35*vec3(1.,.96,.9),rk);
	if(COLOR.b>.5){ c=vec3(.03,.10,.14); ROUGHNESS=.15; } else ROUGHNESS=1.;
	ALBEDO=c;
}
