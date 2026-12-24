"""Sons sinteticos em loop (WAV 22 kHz mono)."""
import numpy as np,wave,os
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/audio/');SR=22050;rg=np.random.default_rng(1)
def save(n,x,g=.8):
    x=x/np.abs(x).max()*g
    with wave.open(O+n+'.wav','wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes())
def noise(sec,lo,hi):   # ruido em faixa, perfeito para loop (feito no dominio da frequencia)
    n=int(SR*sec);f=np.fft.rfftfreq(n,1/SR);S=np.exp(2j*np.pi*rg.random(len(f)))*np.exp(-((np.log(np.maximum(f,1))-np.log((lo*hi)**.5))/(np.log(hi/lo)/2))**2);return np.fft.irfft(S,n)
n=SR; t=np.arange(n)/SR
def eng(f0,rough,bright):   # 4 cilindros: ordem 2 forte, 1 s = numero inteiro de ciclos
    x=np.zeros(n)
    for k in range(1,26): x+=np.sin(2*np.pi*f0*k*t/2+rg.random()*6.28)*(1. if k%2==0 else rough)/k**bright*(1+.25*np.sin(2*np.pi*(f0/4//1)*t+k))
    y=np.tanh(x*1.3); m=noise(1,200,2500); return y+.10*m/m.std()*(.5+.5*np.sign(np.sin(2*np.pi*f0*t)))
save('motor_baixo',eng(60,.55,.95)); save('motor_alto',eng(120,.35,.75))
save('asfalto',noise(2,250,1800)); save('terra',noise(2,120,900)+.6*noise(2,1500,5000)*(rg.random(SR*2)>.93)*5)
c=noise(1,70,420); k=np.zeros(n); 
for i in range(22): k[int(i*n/22):int(i*n/22)+320]+=np.hanning(320)
save('calcamento',c*(.35+k)); save('pneu',noise(1,700,1500)+.5*np.sin(2*np.pi*(940*t))*noise(1,2,9)*.2); save('vento',noise(2,150,700)); save('nitro',noise(1,900,6000))
b=noise(.5,60,1500)*np.exp(-np.arange(int(SR*.5))/SR*11); save('batida',b)
