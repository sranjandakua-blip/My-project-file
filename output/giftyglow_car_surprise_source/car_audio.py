import numpy as np, wave
SR=48000; DUR=30.0; N=int(SR*DUR); B=60/70.6; rng=np.random.default_rng(5)
def hz(m): return 440*2**((m-69)/12)
def add(buf,sig,at):
    i=int(at*SR)
    if i>=N: return
    j=min(N,i+len(sig)); buf[i:j]+=sig[:j-i]
def piano(m,dur=3.0,v=0.3):
    n=int(SR*dur); x=np.arange(n)/SR; f=hz(m); s=np.zeros(n)
    for k,a in enumerate([1,.55,.28,.14,.07],1): s+=a*np.sin(2*np.pi*f*k*x)*np.exp(-x*(0.9+0.8*k*f/400))
    return v*s*np.minimum(x/0.006,1)
def pad(ms,dur,v=0.05):
    n=int(SR*dur); x=np.arange(n)/SR; s=sum(np.sin(2*np.pi*hz(m)*2**(d/12)*x) for m in ms for d in (-.08,.08))
    return v*s*np.minimum(x/0.6,1)*np.clip((dur-x)/0.8,0,1)/len(ms)
mus=np.zeros(N); sfx=np.zeros(N)
prog=[[57,60,64,71],[53,57,60,64],[48,55,60,62],[55,59,62,64]]; roots=[45,41,36,43]
t=0.0;k=0
while t<DUR-0.5:
    ch=prog[k%4]
    for i,m in enumerate(ch): add(mus,piano(m,3,0.13),t+i*0.025)
    for j,m in enumerate([ch[1]+12,ch[2]+12,ch[3]+12,ch[2]+12]): add(mus,piano(m,1.6,0.06),t+j*B/2)
    add(mus,pad(ch,2*B+0.9,0.06),t)
    nn=int(SR*2*B); xx=np.arange(nn)/SR; add(mus,0.2*np.sin(2*np.pi*hz(roots[k%4]-12)*xx)*np.exp(-xx/1.2),t)
    t+=2*B;k+=1
ir_n=int(SR*1.6); ir=rng.standard_normal(ir_n)*np.exp(-np.arange(ir_n)/SR/0.4); ir/=np.abs(ir).sum()/6
mus=mus+0.35*np.fft.irfft(np.fft.rfft(mus,N+ir_n)*np.fft.rfft(ir,N+ir_n))[:N]
tt=np.arange(N)/SR; mus*=np.minimum(tt/0.4,1)*np.clip((DUR-tt)/1.2,0,1)
def whoosh(d=0.6,v=0.3):
    n=int(SR*d); s=rng.standard_normal(n); y=np.zeros(n); a=0; c=0.02+0.22*np.sin(np.pi*np.arange(n)/n)
    for i in range(n): a+=c[i]*(s[i]-a); y[i]=a
    return v*y*np.sin(np.pi*np.arange(n)/n)**2/np.abs(y).max()
def click(v=0.5,f=2400):
    n=int(SR*.05); x=np.arange(n)/SR; s=np.diff(rng.standard_normal(n+1))*np.exp(-x/0.0025)+0.6*np.sin(2*np.pi*f*x)*np.exp(-x/0.004)
    return v*(s+0.5*np.sin(2*np.pi*90*x)*np.exp(-x/0.02))
def pop(v=0.25,f0=900):
    n=int(SR*0.12); x=np.arange(n)/SR; f=f0*np.exp(-x/0.05)+300; return v*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-x/0.035)
add(sfx,pop(0.22),0.02)                          # hook box pop
add(sfx,whoosh(0.5),2.45-0.25)                  # speed-ramp entry
add(sfx,whoosh(0.45,0.22),6.20-0.2)
# riser into the reveal
n=int(SR*0.9); r=rng.standard_normal(n); y=np.zeros(n); a=0; c=np.linspace(0.01,0.3,n)
for i in range(n): a+=c[i]*(r[i]-a); y[i]=a
add(sfx,0.22*y*np.linspace(0,1,n)**2.5/np.abs(y).max(),25.5-0.85)
add(sfx,click(0.5),25.775); add(sfx,click(0.25,2000),25.87)
x=np.arange(int(SR*0.3))/SR; add(sfx,0.03*np.sign(np.sin(2*np.pi*100*x))*np.exp(-x/0.12),25.78)
for i,m in enumerate([88,93,95,100]): add(sfx,piano(m,1.5,0.06),25.86+i*0.05)
add(sfx,pop(0.22,1100),27.9)
def wr(fn,x,ch=2):
    x=np.clip(x,-1,1); w=wave.open(fn,'wb'); w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([x]*ch,1)*32767).astype(np.int16).tobytes()); w.close()
wr('car_music.wav',mus/np.abs(mus).max()*0.8); wr('car_sfx.wav',sfx)
