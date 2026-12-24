shader_type spatial;
// Malha unitaria; medidas reais em INSTANCE_CUSTOM = largura, fundo, altura, semente+tipo
global uniform float noite;
uniform sampler2D reboco : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D telha : source_color, repeat_enable, filter_linear_mipmap;
uniform int tipo=0;
varying vec3 q; varying flat vec3 dim; varying flat float sem; varying flat vec3 no; varying float parte;
void vertex(){
	dim=INSTANCE_CUSTOM.xyz; sem=INSTANCE_CUSTOM.w;
	VERTEX=vec3(VERTEX.x*dim.x,VERTEX.y*dim.z,VERTEX.z*dim.y)+CUSTOM0.xyz+vec3(0,CUSTOM0.w*dim.y,0);
	q=VERTEX; no=NORMAL; parte=UV2.x;
	if(CUSTOM0.w>0.01&&abs(NORMAL.y)>.1){ } 
}
float h1(float x){ return fract(sin(x*91.17)*4375.85); }
float ret(vec2 p,vec2 a,vec2 b,vec2 w){ vec2 s=smoothstep(a-w,a+w,p)*(1.-smoothstep(b-w,b+w,p)); return s.x*s.y; }
vec3 cor(float s){ float k=floor(h1(s)*9.); if(k<1.)return vec3(.80,.72,.55); if(k<2.)return vec3(.78,.55,.22); if(k<3.)return vec3(.35,.55,.62); if(k<4.)return vec3(.45,.62,.42); if(k<5.)return vec3(.78,.77,.73); if(k<6.)return vec3(.72,.42,.34); if(k<7.)return vec3(.80,.78,.74); if(k<8.)return vec3(.62,.36,.44); return vec3(.75,.66,.48); }
void fragment(){
	vec3 c,em=vec3(0.); float r=.92; int pt=int(parte+.5);
	if(pt==1){ vec2 u=abs(no.x)>abs(no.z)?q.zx:q.xz; c=texture(telha,u/3.).rgb*vec3(.72,.62,.58)*mix(.65,1.05,h1(sem*3.1)); }
	else if(pt==5){ c=vec3(.50,.51,.52)*(.85+.15*sin(q.x*18.)); r=.6; }
	else if(pt==2){ c=mix(cor(sem),vec3(.85),.6); }
	else if(pt==6){ c=vec3(.33,.25,.18); }
	else if(pt==4){ float k=floor(h1(sem+4.)*6.); c=k<1.?vec3(.65,.05,.04):k<2.?vec3(.04,.15,.5):k<3.?vec3(.75,.5,.03):k<4.?vec3(.03,.38,.13):k<5.?vec3(.7,.7,.7):vec3(.55,.18,.02);
		float l=step(.42,h1(floor((q.x+99.)*3.2)+sem*50.))*ret(vec2(fract((q.x+99.)*3.2),q.y-3.15),vec2(.12,.22),vec2(.85,.72),vec2(.04)); if(abs(q.x)<dim.x*.36) c=mix(c,k>3.5&&k<4.5?vec3(.1):vec3(.92),l); em=c*noite*1.4*step(.35,h1(sem+8.)); }
	else {
		vec3 base=tipo==5?mix(cor(sem),vec3(.75),.6):tipo==4?vec3(.62,.62,.60):cor(sem); if(tipo==2) base=mix(base,vec3(.85,.83,.78),.5);
		c=base*(texture(reboco,vec2(q.x+q.z,q.y)/4.).rgb*1.45);
		bool frente=no.z>.5; float u=frente?q.x+dim.x*.5:(no.z<-.5?q.x+dim.x*.5:q.z+dim.y*.5), W=abs(no.z)>.5?dim.x:dim.y; vec2 fw=vec2(fwidth(u),fwidth(q.y))*.7+.004;
		vec3 vidro=vec3(.05,.07,.09), mad=mix(vec3(.28,.14,.06),vec3(.75,.74,.7),step(.55,h1(sem+2.))); 
		c*=mix(.72,1.,smoothstep(.0,1.1,q.y)); if(q.y<.75&&tipo<3) c=mix(c,base*.55,.75);
		float fl=floor(q.y/3.), v=q.y-fl*3., nf=max(1.,floor(dim.z/2.9));
		if(tipo==5){ float n=max(1.,floor(W/3.4)), cw=W/n, i=floor(u/cw); vec2 pq=vec2(u-i*cw,v); float j=ret(pq,vec2(cw*.5-1.1,.95),vec2(cw*.5+1.1,2.45),fw); if(frente&&mod(i+floor(h1(sem)*3.),2.)<.5) j=ret(pq,vec2(cw*.5-1.4,.15),vec2(cw*.5+1.4,2.5),fw);
			c=mix(c,vec3(.8),.5*(1.-smoothstep(.10,.16+fw.y,v))); c=mix(c,vidro,j); r=mix(r,.12,j); em+=vec3(1.,.72,.38)*j*noite*step(.58,h1(i*7.+fl*13.+sem*91.+no.x*3.+no.z))*.9; }
		else if(tipo==4){ if(frente){ float n=max(1.,floor(W/7.)),cw=W/n,i=floor(u/cw); float g=ret(vec2(u-i*cw,q.y),vec2(cw*.5-2.2,0.),vec2(cw*.5+2.2,min(4.2,dim.z-.6)),fw); c=mix(c,vec3(.28,.36,.45)*(.8+.2*step(.5,fract(q.y*5.))),g);} c=mix(c,vec3(.1,.25,.5),ret(vec2(.5,q.y),vec2(0.,dim.z-.9),vec2(1.,dim.z-.5),fw)); }
		else if(frente&&fl<nf){ float n=max(2.,floor(W/2.3)),cw=W/n,i=floor(u/cw); vec2 pq=vec2(u-i*cw,v);
			if(tipo==3&&fl<.5){ float g=ret(pq,vec2(.18,0.),vec2(cw-.18,2.65),fw); float ab=step(.45,h1(i+sem*17.)); vec3 pc=mix(mix(vec3(.45,.47,.5),vec3(.15,.3,.5),step(.6,h1(sem+6.)))*(.8+.2*step(.5,fract(q.y*7.))),vidro+.05,ab*(1.-noite*.6)); c=mix(c,pc,g); em+=vec3(1.,.85,.6)*g*ab*noite*.8*step(.5,h1(i*3.+sem)); }
			else { float pi=floor(h1(sem+1.)*n); bool gar=dim.x>6.5&&i==mod(pi+1.,n)&&fl<.5&&tipo!=2; 
				if(gar){ float g=ret(pq,vec2(.08,0.),vec2(cw-.08,2.3),fw); c=mix(c,mad*(.7+.3*step(.3,fract(u*5.))),g); }
				else if(i==pi&&fl<.5){ float g=ret(pq,vec2(cw*.5-.45,0.),vec2(cw*.5+.45,2.12),fw); float m=ret(pq,vec2(cw*.5-.55,0.),vec2(cw*.5+.55,2.22),fw); c=mix(c,vec3(.85),m); c=mix(c,mad*(.75+.25*step(.12,fract(u*6.))),g); }
				else { float m=ret(pq,vec2(cw*.5-.68,.92),vec2(cw*.5+.68,2.13),fw),g=ret(pq,vec2(cw*.5-.58,1.),vec2(cw*.5+.58,2.05),fw); float x=ret(pq,vec2(cw*.5-.03,1.),vec2(cw*.5+.03,2.05),fw); c=mix(c,vec3(.82),m); c=mix(c,mix(mad*(.75+.25*step(.3,fract(q.y*11.))),vidro,step(.4,h1(sem+11.))),g*(1.-x)); em+=vec3(1.,.68,.32)*g*(1.-x)*noite*step(.5,h1(i*5.+fl*3.+sem*37.))*.8; } } }
		else if(!frente&&tipo<3){ float t=step(.62,h1(sem+no.x*2.+no.z*5.)); vec2 b=vec2(u*5.+.5*mod(floor(q.y*11.),2.),q.y*11.); float bl=1.-ret(fract(b),vec2(.04,.1),vec2(.96,.9),fw*vec2(5.,11.)); float lg=smoothstep(.25,.05,max(fw.x*5.,fw.y*5.)); c=mix(c,mix(vec3(.50,.24,.14),vec3(.5,.46,.42),bl*lg),t); }
	}
	ALBEDO=c; ROUGHNESS=r; EMISSION=em; SPECULAR=.3;
}
