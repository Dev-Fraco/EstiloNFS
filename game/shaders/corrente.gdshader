shader_type spatial;
render_mode cull_disabled;
void fragment(){ vec2 q=vec2(fract(UV.x*13.)-.5,UV.y-.5); float d=length(q*vec2(1.6,2.)); float px=fwidth(UV.x*13.); ALPHA=px>.6?1.:step(abs(d-.72),.30); ALPHA_SCISSOR_THRESHOLD=.5; ALBEDO=vec3(.10,.095,.09); METALLIC=.5; ROUGHNESS=.6; }
