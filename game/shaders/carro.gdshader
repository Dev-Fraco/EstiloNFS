shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// Pintura automotiva: cor trocavel so na lataria (alfa da textura = 0), vidro (alfa .5), verniz, poeira na saia e lampadas por posicao.
#include "res://shaders/ruido.gdshaderinc"
uniform sampler2D t_cor : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D t_nor : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D t_mr : repeat_enable, filter_linear_mipmap;
uniform bool tem_cor=false; uniform bool tem_nor=false; uniform bool tem_mr=false; uniform bool toda=false; uniform bool mascara=false; uniform bool vidro=false;
uniform vec4 base : source_color = vec4(1.); uniform float rug=.5; uniform float met=0.;
instance uniform vec4 pintura : source_color = vec4(.8,.8,.8,.0);   // a = metalizada
instance uniform vec2 luzes = vec2(.0,.0);                           // farol, lanterna
uniform vec4 farol=vec4(0.); uniform vec4 lant=vec4(0.); uniform float meio=1.8; uniform float sujo=.2; uniform float raio_roda=0.; uniform bool lente=false; uniform sampler2D t_placa : source_color, repeat_disable, filter_linear_mipmap; uniform vec2 placa=vec2(0.); // altura da placa: frente, tras
 uniform float escuro=1.;
global uniform float noite;
varying vec3 p;
void vertex(){
	if(PROJECTION_MATRIX[3][3]<.5){ vec3 vq=(MODELVIEW_MATRIX*vec4(VERTEX,1.)).xyz; float dq=length(vq); float ry=abs((INV_VIEW_MATRIX*vec4(vq/max(dq,.01),0.)).y); POSITION=PROJECTION_MATRIX*vec4(vq*(1.-min((.10+.102/max(ry,.10)+dq*.0066)/max(dq,.5),.2)),1.); } else POSITION=PROJECTION_MATRIX*(MODELVIEW_MATRIX*vec4(VERTEX,1.)); // acompanha o deslocamento da pista: roda nunca some no asfalto
 p=VERTEX; }
void fragment(){
	vec4 c=base; if(tem_cor) c*=texture(t_cor,UV); float r=rug,m=met; if(tem_mr){ vec3 k=texture(t_mr,UV).rgb; r=k.g; m=k.b; }
	float pt=toda?1.:mascara?1.-smoothstep(.02,.35,c.a):0.; float vd=vidro?1.:mascara?smoothstep(.12,.0,abs(c.a-.5)):0.;
	vec3 a=c.rgb; float ver=0.; float ax=abs(p.x);
	if(escuro<1.&&pt<.5){ float mx=max(a.r,max(a.g,a.b)),mn=min(a.r,min(a.g,a.b)); if(mx-mn<.25*mx) a*=mix(escuro,1.,smoothstep(.25,.6,mx)); }
	if(raio_roda>0.){ float rr=length(p.yz)/raio_roda; a*=mix(1.,.30,smoothstep(.66,.72,rr)); r=mix(r,.88,smoothstep(.66,.72,rr)); }
	if(lente&&p.z<-meio*.80){ vec2 d=abs(vec2(ax,p.y)-farol.xy)/farol.zw; float k=step(max(d.x,d.y),1.); if(k>.5){ pt=0.; float li=.5+.5*sin(p.x*260.); vec2 q=(vec2(ax,p.y)-farol.xy)/farol.zw; a=mix(vec3(.30,.32,.35),vec3(.75,.77,.80),smoothstep(1.1,.0,length(q*vec2(.8,1.)))*(.75+.25*li)); r=.08; m=.55; } }
	if(pt>.0){ float l=toda?1.:clamp(c.r/.604,.0,1.3); a=mix(a,pintura.rgb*l,pt); r=mix(r,mix(.42,.30,pintura.a),pt); m=mix(m,pintura.a*.55,pt); ver=pt; }
	if(vd>.0){ a=mix(a,vec3(.012,.015,.018),vd); r=mix(r,.04,vd); m=mix(m,0.,vd); }
	float s=smoothstep(.62,.12,p.y)*sujo*(.35+.65*fbm(p.zy*3.+p.x)); a=mix(a,vec3(.26,.17,.10),s*(1.-vd)); r=mix(r,.9,s); ver*=1.-s;
	{ float py=p.z<0.?placa.x:placa.y; vec2 q=vec2(p.x*(p.z<0.?-1.:1.)/.40+.5,.5-(p.y-py)/.13); if(py>0.&&abs(p.z)>meio*.86&&q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.){ a=texture(t_placa,q).rgb; r=.45; m=0.; ver=0.; vd=0.; } }
	vec3 em=vec3(0.);
	if(p.z<-meio*.55&&farol.z>0.){ vec2 d=abs(vec2(ax,p.y)-farol.xy)/farol.zw; float f=smoothstep(1.05,.75,max(d.x,d.y)); float nu=smoothstep(1.,.1,length(d)); em+=vec3(1.,.93,.80)*f*(.25+nu*1.6)*luzes.x*(.25+dot(a,vec3(.33))); }
	if(p.z>meio*.55&&lant.z>0.){ vec2 d=abs(vec2(ax,p.y)-lant.xy)/lant.zw; float f=smoothstep(1.1,.9,max(d.x,d.y))*smoothstep(.10,.30,a.r-max(a.g*.8,a.b)); em+=vec3(1.,.035,.02)*f*luzes.y; }
	if(tem_nor) NORMAL_MAP=texture(t_nor,UV).rgb;
	// reflexo de rua: chao escuro embaixo, faixa clara do horizonte, ceu e nuvens em cima
	vec3 nw=normalize(NORMAL); vec3 rv=normalize((INV_VIEW_MATRIX*vec4(reflect(-VIEW,nw),0.)).xyz); float nv=clamp(dot(nw,VIEW),0.,1.); float up=rv.y; vec3 e=mix(vec3(.10,.085,.07),vec3(.95,.97,1.),smoothstep(-.05,.02,up)); e=mix(e,vec3(.20,.38,.75),smoothstep(.02,.45,up)); e=mix(e,vec3(1.),smoothstep(.52,.72,fbm(rv.xz/max(up+.25,.1)*1.6))*smoothstep(.05,.25,up)*.7); e*=mix(1.,.03,noite);
	float bril=max(ver*.9,vd); em+=e*min(.045+.95*pow(1.-nv,5.),.38)*bril*(vd>.5?1.3:1.1);
	if(!FRONT_FACING){ a*=.35; em*=0.; }
	ALBEDO=a; ROUGHNESS=r; METALLIC=m; EMISSION=em; SPECULAR=mix(.5,.65,vd); CLEARCOAT=ver*.55; CLEARCOAT_ROUGHNESS=.04; AO=mix(.35,1.,smoothstep(.10,.45,p.y)); AO_LIGHT_AFFECT=.6;
}
