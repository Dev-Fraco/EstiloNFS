shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D t_sertao : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D t_urbano : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D t_rocha : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D t_lama : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D t_areia : source_color, repeat_enable, filter_linear_mipmap;
varying vec3 lp; varying float agua;
void vertex(){ lp=VERTEX; agua=UV2.x; }
float h2(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
void fragment(){
	vec2 p=lp.xz; vec3 c;
	float n=vn(p/32.)*.6+vn(p/8.)*.4;
	vec3 s=texture(t_sertao,p/8.).rgb;
	// capim seco e verde ralo da caatinga por cima do barro
	vec3 capim=mix(vec3(.30,.245,.125),vec3(.16,.19,.08),smoothstep(.4,.75,vn(p/64.+7.)));
	c=mix(mix(s,vec3(dot(s,vec3(.33))),.18)*vec3(.86,.72,.60),capim*(.55+s.g*1.3),smoothstep(.25,.7,n)*.75);
	float r=.95;
	if(COLOR.r>.01) c=mix(c,mix(texture(t_urbano,p/4.).rgb*vec3(1.05,1.02,1.),mix(s,vec3(dot(s,vec3(.33))),.35)*.95,smoothstep(.45,.8,n)*.6),COLOR.r);
	if(COLOR.a>.01) c=mix(c,texture(t_areia,p/8.).rgb*1.25,COLOR.a);
	if(COLOR.b>.01){ vec3 l=mix(texture(t_lama,p/4.).rgb,texture(t_lama,p/32.).rgb,.4)*mix(.72,1.08,vn(p/32.+3.)); l=mix(l,vec3(dot(l,vec3(.33))),.35)*.82; c=mix(c,l*vec3(1.08,1.02,.95),COLOR.b); }
	if(COLOR.g>.02){
		vec3 a=texture(t_rocha,p/16.).rgb, b=texture(t_rocha,vec2(p.x+p.y,lp.y)/16.).rgb;
		vec3 q=mix(a,b,.5); float g=dot(q,vec3(.33)); q=mix(q,vec3(g),.72)*1.45;
		q*=mix(1.,.55,smoothstep(.55,.85,vn(vec2((p.x+p.y)/5.,lp.y/60.)))); c=mix(c,q,smoothstep(.1,.6,COLOR.g+n*.25-.1)); }
	if(agua>.3){ float a=smoothstep(.3,.7,agua); vec2 w=p*.35+TIME*.4; NORMAL=normalize(NORMAL+(VIEW_MATRIX*vec4((vn(w)-.5)*.12,0.,(vn(w.yx+9.)-.5)*.12,0.)).xyz*a); c=mix(c,vec3(.03,.11,.14),a); r=mix(r,.08,a); SPECULAR=.6; }
	ALBEDO=c; ROUGHNESS=r;
}
