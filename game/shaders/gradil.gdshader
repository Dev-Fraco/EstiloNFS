shader_type spatial;
render_mode cull_disabled;
uniform sampler2D tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic; uniform vec3 cor : source_color=vec3(.74,.75,.77);
void fragment(){ vec4 t=texture(tex,UV); ALBEDO=cor*t.r*1.15; ALPHA=t.a; ALPHA_SCISSOR_THRESHOLD=.33; METALLIC=.35; ROUGHNESS=.42; if(!FRONT_FACING) NORMAL=-NORMAL; }
