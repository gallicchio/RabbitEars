import numpy as np
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'pattern_rates.py')).read().split("chips=rng")[0])
fc=5787.5e6
def ph_msk(chips,rate,R,n):
    t=(np.arange(n)+0.5)/R; k=np.minimum((t*rate).astype(int),chips.size-1)
    acc=np.concatenate([[0],np.cumsum(chips)])[:-1]*np.pi/2
    return acc[k]+chips[k]*np.pi/2*(t*rate-k)
def onebit(R,ph,n,sd=0):
    t=(np.arange(n)+0.5)/R; s=np.cos(2*np.pi*((fc*t)%1)+ph+0.3)
    return np.where(s>=0,1.0,-1.0)
rng=np.random.default_rng(2); chips=rng.choice([-1.,1.],size=8192)
RBW=100e3
print("worst 100 kHz outside 5725-5850, dB below the best 100 kHz inside (limit -20 peak, -30 average); 15.205 band 5350-5460 separately")
for rate in (31.25e6,50e6,62.5e6):
  for R in (3.75e9,4e9,5e9,10e9):
    n=int(chips.size*R/rate); n=min(n,2**20)
    for name in("BPSK","MSK"):
        if name=="MSK": x=onebit(R,ph_msk(chips,rate,R,n),n)
        else:
            t=(np.arange(n)+.5)/R; x=onebit(R,np.pi*(chips[(t*rate).astype(int)]>0),n)
        f,P=psd(x,R,9e9)
        P=P*10**(3*filt(f)/10)
        b=(f//RBW).astype(int); B=np.bincount(b,P); fb=(np.arange(B.size)+.5)*RBW
        B=np.convolve(B,np.ones(5)/5,'same') # smooth random-code speckle over 0.5 MHz
        inb=(fb>5725e6)&(fb<5850e6); ref=B[inb].max(); d=10*np.log10(B/ref+1e-20)
        out=~inb; res=(fb>5350e6)&(fb<5460e6)
        w=np.argmax(np.where(out,d,-999))
        eff=B[inb].sum()/B.sum()
        print("chip %.2f MHz  R %.2f  %-4s worst %.1f dB at %.0f MHz;  5350-5460: %.1f;  6000-7000: %.1f;  power in band %.0f%%"%(rate/1e6,R/1e9,name,d[w],fb[w]/1e6,d[res].max(),d[(fb>6e9)&(fb<7e9)].max(),100*eff))
