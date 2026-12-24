shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, fog_disabled;
global uniform float noite;
void vertex(){ vec3 v=(MODELVIEW_MATRIX*vec4(VERTEX,1.)).xyz; float d=length(v); v*=1.-min((.5+d*.012)/max(d,.5),.3); POSITION=PROJECTION_MATRIX*vec4(v,1.); }
void fragment(){ float d=length(UV-.5)*2.; float a=pow(max(0.,1.-d),1.7); ALBEDO=vec3(1.,.62,.26)*a*.30*noite; }
