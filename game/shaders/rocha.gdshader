shader_type spatial;
uniform sampler2D tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D nor : hint_normal, repeat_enable, filter_linear_mipmap;
varying vec3 p; varying vec3 n;
void vertex(){ p=VERTEX; n=NORMAL; }
float h2(vec2 q){ return fract(sin(dot(q,vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 q){ vec2 i=floor(q),f=fract(q); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
void fragment(){
	vec3 w=pow(abs(normalize(n)),vec3(4.)); w/=w.x+w.y+w.z;
	vec3 c=vec3(0.); for(int i=0;i<2;i++){ float s=i==0?14.:55.; c+=(texture(tex,p.zy/s).rgb*w.x+texture(tex,p.xz/s).rgb*w.y+texture(tex,p.xy/s).rgb*w.z)*.5; }
	float g=dot(c,vec3(.33)); c=mix(c,vec3(g)*vec3(1.02,.98,.93),.75)*1.6;
	float a=atan(p.z,p.x)*38.; c*=mix(1.,.45,smoothstep(.5,.82,vn(vec2(a,p.y/55.)))*(1.-w.y)); c=mix(c,vec3(.23,.24,.12),smoothstep(.62,.8,vn(p.xz/9.))*w.y*step(.3,n.y)*.7);
	ALBEDO=c; ROUGHNESS=.95;
}
