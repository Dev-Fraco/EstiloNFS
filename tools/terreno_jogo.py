"""Altura do terreno do centro de Quixada, lida do mundo.bin com a mesma interpolacao do jogo"""
import struct,zlib,numpy as np,math
_b=open(''+__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'../game/data/mundo.bin')+'','rb').read(); _n=struct.unpack('<I',_b[4:8])[0]; _B=8+16*_n; _H={}
for i in range(_n):
    cx,cz,o,l,u=struct.unpack('<hhIII',_b[8+i*16:24+i*16])
    if -3<=cx<=2 and -3<=cz<=2: _H[cx,cz]=np.frombuffer(zlib.decompress(_b[_B+o:_B+o+l])[12:12+33*33*2],'<u2').reshape(33,33)/50.-20.
def y(x,z):
    k=(math.floor(x/512),math.floor(z/512)); H=_H[k]; fx=(x-k[0]*512)/16; fz=(z-k[1]*512)/16; i=min(int(fx),31); j=min(int(fz),31); fx-=i; fz-=j; a,b,c,d=H[j,i],H[j,i+1],H[j+1,i],H[j+1,i+1]
    return a+(b-a)*fx+(c-a)*fz if fx+fz<=1 else d+(c-d)*(1-fx)+(b-d)*(1-fz)
