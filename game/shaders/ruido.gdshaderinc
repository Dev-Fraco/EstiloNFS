float h2(vec2 z_){ z_=fract(z_*vec2(.1031,.1130)); z_+=dot(z_,z_.yx+33.33); return fract((z_.x+z_.y)*z_.x*37.); }
float vn(vec2 z_){ vec2 i_=floor(z_),f_=fract(z_); f_=f_*f_*(3.-2.*f_); return mix(mix(h2(i_),h2(i_+vec2(1,0)),f_.x),mix(h2(i_+vec2(0,1)),h2(i_+vec2(1,1)),f_.x),f_.y); }
float fbm(vec2 z_){ return vn(z_)*.5+vn(z_*2.03+11.)*.27+vn(z_*4.1+5.)*.15+vn(z_*8.3)*.08; }
