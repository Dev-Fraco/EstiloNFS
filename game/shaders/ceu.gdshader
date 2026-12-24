shader_type sky;
#include "res://shaders/ruido.gdshaderinc"
uniform vec3 alto : source_color=vec3(.1,.3,.7); uniform vec3 baixo : source_color=vec3(.6,.7,.85); uniform vec3 sol_cor : source_color=vec3(1.); uniform vec3 sol_dir=vec3(0,1,0); uniform float noite=0.; uniform float nuvem=.5; uniform float tempo=0.;
void sky(){
	float h=max(EYEDIR.y,0.); vec3 c=mix(baixo,alto,pow(1.-exp(-h*3.2),.75)); float s=max(dot(EYEDIR,sol_dir),0.);
	c+=sol_cor*(pow(s,6.)*.10+pow(s,60.)*.22)*(1.-noite); if(!AT_CUBEMAP_PASS) c+=sol_cor*smoothstep(.99955,.9997,s)*9.*(1.-noite);
	if(!AT_CUBEMAP_PASS&&noite>.3&&EYEDIR.y>0.){ vec2 g=EYEDIR.xz/(EYEDIR.y+.35)*150.; vec2 i=floor(g); float r=h2(i); float d=length(fract(g)-.5); c+=vec3(.9,.95,1.)*step(.985,r)*smoothstep(.22,.0,d)*noite*(r-.98)*45.; }
	if(EYEDIR.y>.015){ vec2 p=EYEDIR.xz/(EYEDIR.y+.38)*2.3+tempo*.004; float w=fbm(p*.6+3.); float d=fbm(p*1.6+w*.7)*.86+vn(p*21.)*.09+vn(p*43.)*.05; float k=smoothstep(.60-nuvem*.22,.92-nuvem*.12,d)*smoothstep(.015,.22,EYEDIR.y); float d2=fbm(p*1.6+w*.7+normalize(sol_dir.xz+.001)*.16); float lz=clamp(.55+(d-d2*.86-.07)*2.6,0.,1.);
		vec3 nc=mix(mix(alto,baixo,.75)*.72,vec3(1.)*mix(sol_cor,vec3(1.),.35)*1.12,lz); nc=mix(nc,baixo*.6,noite); nc+=sol_cor*pow(s,12.)*.35*(1.-k)*(1.-noite); c=mix(c,nc,k*.92); }
	if(EYEDIR.y<0.) c=mix(baixo,baixo*vec3(.42,.36,.28),smoothstep(0.,-.18,EYEDIR.y)); COLOR=c;
}
