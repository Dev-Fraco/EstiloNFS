shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_disabled, shadows_disabled;
uniform sampler2D folhas : source_color, repeat_disable, filter_linear_mipmap; uniform float alcance=80.;
varying vec3 tom; varying float al;
void vertex(){ vec3 b=(MODEL_MATRIX*vec4(0,0,0,1)).xyz; float d=distance(b,CAMERA_POSITION_WORLD); float k=1.-smoothstep(alcance*.6,alcance,d); al=UV.y; VERTEX.y*=k; float t=TIME*1.7+b.x*.35+b.z*.27; float h=1.-UV.y; VERTEX.x+=(sin(t)+.5*sin(t*2.7))*.07*h*h; VERTEX.z+=cos(t*.83)*.05*h*h; tom=INSTANCE_CUSTOM.rgb; UV=vec2(UV.x*.5+(INSTANCE_CUSTOM.a>.5?.5:0.),UV.y*.5+.5); NORMAL=vec3(0,1,0); }
void fragment(){ vec4 t=texture(folhas,UV); if(t.a<.35) discard; ALBEDO=t.rgb*tom*mix(1.05,.45,al*al); BACKLIGHT=t.rgb*.25; NORMAL=normalize((VIEW_MATRIX*vec4(0,1,0,0)).xyz); ROUGHNESS=1.; }
