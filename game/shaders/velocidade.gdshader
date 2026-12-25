shader_type canvas_item;
// Borrao radial nas bordas + riscos de vento. O centro da estrada fica sempre nitido.
uniform sampler2D tela : hint_screen_texture, repeat_disable, filter_linear;
uniform float forca=0.; uniform float risco=0.; uniform vec2 foco=vec2(.5,.46); uniform float t=0.;
float h(float x){ return fract(sin(x*91.7)*4375.5); }
void fragment(){
	vec2 d=SCREEN_UV-foco; vec2 a=d*vec2(SCREEN_PIXEL_SIZE.y/SCREEN_PIXEL_SIZE.x,1.); float r=length(a); float k=smoothstep(.16,.95,r)*forca;
	vec3 c=vec3(0.); for(int i=0;i<7;i++) c+=textureLod(tela,SCREEN_UV-d*k*(float(i)+h(UV.x*913.+UV.y*517.)*.8)/7.,0.).rgb; c/=7.;
	if(risco>0.){ float an=atan(a.y,a.x)*36.; float id=floor(an); float s=h(id+floor(t*9.+h(id)*9.)*17.); float l=step(.80,s)*smoothstep(.5,.0,abs(fract(an)-.5)*(1.2+3.*h(id*3.)))*smoothstep(.42,1.05,r+.1*h(id*7.)); c+=l*risco*vec3(.75,.85,1.)*.30; c*=1.-.35*risco*smoothstep(.65,1.15,r); }
	COLOR=vec4(c,1.);
}
