#include "res://shaders/ruido.gdshaderinc"
uniform sampler2D g_cor : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D g_nor : repeat_enable, filter_linear_mipmap;
uniform sampler2D g_mac : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D g_rui : repeat_enable, filter_linear_mipmap; // ruido pronto (tools/ruido_tex.py): uma leitura no lugar de 4 oitavas de conta
float nf(vec2 z_){ return texture(g_rui,z_/32.).r; }
float nv(vec2 z_){ return texture(g_rui,z_/32.).g; }
// Granito dos monolitos: cinza-bege, placas de esfoliacao, escorridos pretos de agua e liquen
vec3 granito(vec3 p, vec3 n, out vec3 nn){
	float up=smoothstep(.45,.85,n.y); bool ex=abs(n.x)>abs(n.z);
	vec2 us=(ex?p.zy:p.xy), ut=p.xz; vec2 w=vec2(nf(p.xz*.05),nf(p.zx*.05+9.))*3.; us+=w*.5; ut+=w*.5;
	vec3 a=mix(texture(g_cor,us/5.).rgb,texture(g_cor,ut/5.).rgb,up), b=mix(texture(g_cor,us/31.).rgb,texture(g_cor,ut/31.).rgb,up), m=mix(texture(g_mac,us/90.).rgb,texture(g_mac,ut/90.).rgb,up);
	vec2 n1=mix(texture(g_nor,us/5.).rg,texture(g_nor,ut/5.).rg,up)*2.-1., n2=mix(texture(g_nor,us/31.).rg,texture(g_nor,ut/31.).rg,up)*2.-1.;
	vec2 d=n1*.75+n2*1.35; vec3 ts=ex?vec3(0,0,1):vec3(1,0,0); vec3 t=mix(ts,vec3(1,0,0),up), bt=mix(vec3(0,1,0),vec3(0,0,-1),up); nn=normalize(n+t*d.x+bt*d.y);
	float la=dot(a,vec3(.35)), lb=dot(b,vec3(.35)), lm=dot(m,vec3(.35)); float l=pow(clamp(la*2.0,0.,1.7),.95)*mix(.78,1.28,smoothstep(.15,.65,lb))*mix(.75,1.2,smoothstep(.2,.55,lm));
	vec3 c=mix(vec3(.60,.565,.515),vec3(.68,.575,.46),smoothstep(.4,.7,nf(p.xz*.021+p.y*.01)))*l;
	float ang=(p.x+p.z*.73); float esc=smoothstep(.52,.78,nv(vec2(ang*.21+w.x*.2,p.y*.012)))*(.35+.65*nv(vec2(ang*1.7,p.y*.05))); c*=1.-.62*esc*(1.-up*.75); // agua escorrida
	float pl=smoothstep(.035,.0,abs(fract(p.y*.045+nf(p.xz*.03)*1.2)-.5))*(1.-up); c*=1.-.5*pl*smoothstep(.38,.62,nv(p.xz*.09+p.y*.05)); // fendas horizontais
	float li=smoothstep(.56,.72,nf(p.xz*.32+p.y*.21)); c=mix(c,vec3(.43,.42,.30)*l,li*.45); c=mix(c,vec3(.56,.30,.13)*l,smoothstep(.62,.75,nf(p.zx*.11+p.y*.07+31.))*.5);
	c=mix(c,vec3(.20,.20,.085)*(.5+la),smoothstep(.55,.68,nf(p.xz*.14+3.))*up*.65); // capim nas dobras
	return c;
}
