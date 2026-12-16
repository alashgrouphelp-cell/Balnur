import numpy as np, wave
SR=48000; DUR=38.65; N=int(SR*DUR)
rng=np.random.default_rng(7)
t=np.arange(N)/SR
bpm=104; beat=60/bpm; bar=4*beat
def n2f(n): return 440*2**((n-69)/12)
out=np.zeros(N); 
def add(sig,start,gain):
    i=int(start*SR); j=min(N,i+len(sig))
    if i<N: out[i:j]+=sig[:j-i]*gain
def env(L,a,d):
    n=int(L*SR); e=np.ones(n); na=max(1,int(a*SR)); e[:na]=np.linspace(0,1,na)
    nd=int(d*SR); e[-nd:]*=np.linspace(1,0,nd); return e
def bell(f,L=1.6):
    n=int(L*SR); tt=np.arange(n)/SR
    s=(np.sin(2*np.pi*f*tt)*np.exp(-tt*3.2)+0.45*np.sin(2*np.pi*f*2.76*tt)*np.exp(-tt*6)+0.25*np.sin(2*np.pi*f*5.4*tt)*np.exp(-tt*10)+0.15*np.sin(2*np.pi*f*4*tt)*np.exp(-tt*8))
    s*=np.minimum(1,tt/0.003); return s
def pad(freqs,L):
    n=int(L*SR); tt=np.arange(n)/SR; s=np.zeros(n)
    for f in freqs:
        for dt in (-0.12,0.12):
            ff=f*2**(dt/12); s+=np.sin(2*np.pi*ff*tt)+0.3*np.sin(2*np.pi*2*ff*tt)+0.12*np.sin(2*np.pi*3*ff*tt)
    return s*env(L,0.5,0.6)/len(freqs)/2
def pluck(f,L=0.5):
    n=int(L*SR); tt=np.arange(n)/SR
    return (np.sin(2*np.pi*f*tt)+0.3*np.sin(2*np.pi*2*f*tt))*np.exp(-tt*7)*np.minimum(1,tt/0.004)
def kick():
    n=int(0.35*SR); tt=np.arange(n)/SR; f=50+90*np.exp(-tt*30)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*9)
def shaker():
    n=int(0.09*SR); s=rng.standard_normal(n); s=np.diff(np.concatenate([[0],s]))  # crude highpass
    s=np.diff(np.concatenate([[0],s])); tt=np.arange(n)/SR
    return s*np.exp(-tt*55)*0.25
# progression: Cmaj7 - Am7 - Fmaj7 - G6 (festive, warm), in F major-ish voicing
prog=[[60,64,67,71],[57,60,64,67],[53,57,60,64],[55,59,62,64]]
bass=[36,33,29,31]
mel=[ [79,76,79,83, 81,79,76,74], [76,72,76,79, 77,76,72,69], [72,69,72,76, 77,76,72,74], [74,71,74,79, 76,74,71,67]]
nbars=int(DUR/bar)+2
for b in range(nbars):
    st=b*bar; ch=prog[b%4]
    add(pad([n2f(x) for x in ch],bar+0.6),st,0.16)
    for k in range(2): add(pluck(n2f(bass[b%4]),beat*1.9),st+k*2*beat,0.35)
    if b>=1:
        for k in range(8):
            if (b%2==1 and k in (5,7)): continue
            add(bell(n2f(mel[b%4][k])), st+k*beat/2, 0.13 if k%2==0 else 0.09)
    if b>=1:
        for k in range(4): add(kick(),st+k*beat,0.33 if k in (0,2) else 0.18)
    for k in range(8): add(shaker(),st+k*beat/2+ (0.012 if k%2 else 0),0.5 if k%2 else 0.3)
# sleigh-bell sparkle at start and end
for k in range(10): add(bell(n2f(96+[0,4,7,12][k%4]),0.8),0.05+k*0.06,0.05)
# soft low-pass smoothing
from scipy.signal import butter,sosfilt
out=sosfilt(butter(4,9000,fs=SR,output='sos'),out)
fade=np.ones(N); fade[:int(0.4*SR)]=np.linspace(0,1,int(0.4*SR)); fo=int(1.6*SR); fade[-fo:]=np.linspace(1,0,fo)
out*=fade; out/=np.abs(out).max(); out*=0.8
st=np.stack([out,np.roll(out,int(0.012*SR))*0.96],1)
w=wave.open('music.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes()); w.close()

# SFX
fx=np.zeros(N)
def addfx(sig,start,g):
    i=int(start*SR); j=min(N,i+len(sig)); fx[i:j]+=sig[:j-i]*g
def whoosh(L=0.45):
    n=int(L*SR); s=rng.standard_normal(n); tt=np.arange(n)/SR
    from scipy.signal import sosfilt as sf
    out=np.zeros(n); seg=1024
    for i in range(0,n,seg):
        fc=400+3600*np.sin(np.pi*min(1,i/n))**2
        sos=butter(2,[fc*0.6,fc*1.4],btype='band',fs=SR,output='sos'); out[i:i+seg]=sf(sos,s[i:i+seg])
    e=np.sin(np.pi*tt/L)**2; return out*e/np.abs(out).max()
def pop():
    n=int(0.12*SR); tt=np.arange(n)/SR; f=900*np.exp(-tt*25)+350
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*40)
for ts in [0.05,5.30,9.25,15.78,23.33,25.42,34.55]: addfx(whoosh(),ts,0.30)
for ts in [0.22,7.42,16.69,24.21,27.35,33.23,34.95]: addfx(pop(),ts,0.35)
addfx(whoosh(0.25),6.80,0.18)
w=wave.open('sfx.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(fx,-1,1)*32767).astype(np.int16).tobytes()); w.close()
