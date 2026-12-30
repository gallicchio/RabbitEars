# exact.py: the receiver's early/late reading against the path, computed apart from the simulator: exact spectrum of the pattern, exact delay, filter, one-bit samples, whole code periods
import sys,os,json; sys.path.insert(0,"gateware/sw"); import numpy as np, patterns as P
R=float(sys.argv[1]); mode=sys.argv[2]; snr=float(sys.argv[3]) if len(sys.argv)>3 else None
d="gateware/patterns/%g/"%(R/1e9); W=20; rd=lambda n:[int(x,16) for x in open(d+n).read().split()]
bits=np.array([(x>>k)&1 for x in rd("code.mem") for k in range(W)])*2.-1; N=bits.size; fs=R; F0=R/N
chips=rd("chips.mem"); wpc=int(round(R/P.CHIP/W)); nw=N//W; s=np.arange(nw); c=np.array(chips)[s//wpc]; ref=np.exp(1j*np.pi/2*((c>>1)+np.where(c&1,1,-1)*((s%wpc)+.5)/wpc))
# lines of the held pattern near the carrier, as an envelope about 5625 MHz: k*F0, up to +-600 MHz
B=np.fft.fft(bits)/N; k=np.arange(int(round(5025e6/F0)),int(round(6225e6/F0))); f=k*F0; X=2*B[k%N]*np.sinc(f/R)*np.exp(-1j*np.pi*f/R)*10**(-3*P.loss(f)/20)
if mode=="ideal":                                              # a clean MSK carrier in place of the pattern
    M=N; t=np.arange(M)/R; ck=np.array(chips); ph=np.concatenate([[0],np.cumsum(np.where(ck&1,1,-1))])[:-1]; n=np.arange(M); ci=(n/(R/P.CHIP)).astype(int); fr=n/(R/P.CHIP)-ci; env=np.exp(1j*np.pi/2*(ph[ci]+np.where(ck[ci]&1,1,-1)*fr))
    E=np.fft.fft(env)/M; kk=np.fft.fftfreq(M,1/M).astype(int); k0=int(round(P.FC/F0)); sel=np.abs(kk*F0)<100e6; k=(k0+kk[sel]); f=k*F0; X=E[sel]*10**(-3*P.loss(f)/20)
g=np.where((np.abs(np.abs(f-P.FLO)-190e6)<70e6),1.0,0.0)        # the IF filter: 120 to 260 MHz on either side of the oscillator (the lower side is folded on by the mixer)
if mode=="upper": g*=(f>P.FLO)
rng=np.random.default_rng(1); m=np.arange(N)+.5
ddc=lambda b:(b*np.exp(-2j*np.pi*((187.5e6/R*m)%1))).reshape(nw,W).sum(1)
def d_of(tau,th=0.0,reps=1):
    z=np.zeros(N,complex); np.add.at(z,((k-int(round(P.FLO/F0)))%N),X*g*np.exp(-2j*np.pi*f*tau)); y=(np.fft.ifft(z)*N*np.exp(1j*np.pi*(np.fft.fftfreq(N)*0))) ; y=(y*np.exp(1j*th)).real
    o=[]
    for _ in range(reps):
        v=y if snr is None else y+rng.normal(size=N)*y.std()*10**(-snr/20)
        b=np.where(v>0,1.,-1.); q=ddc(b); C=np.fft.ifft(np.fft.fft(q)*np.conj(np.fft.fft(ref)))
        p=int(np.argmax(np.abs(C))) if d_of.p is None else d_of.p; d_of.p=p; e,l=abs(C[(p-wpc//2)%nw]),abs(C[(p+wpc//2)%nw]); o.append((l-e)/(l+e))
    return np.mean(o)
d_of.p=None
S={5e9:.98,2.5e9:.76}[R]*wpc*W/R*1e12
taus=np.arange(0,90,2.5)*1e-12; a=np.array([d_of(t) for t in taus])*S; print(mode,"%g Gb/s"%(R/1e9),"snr",snr,"| reading less path, ps, path 0 ... 87.5 by 2.5:"," ".join("%+.0f"%v for v in a-taus*1e12-np.mean(a-taus*1e12)),"| sd %.0f"%(a-taus*1e12).std())
if snr is None:
    th=np.arange(0,360,5); b=np.array([d_of(0,np.radians(x)) for x in th])*S; h=np.abs(np.fft.fft(b-b.mean()))/len(b)*2; print("    against the oscillator's phase: sd %.0f ps, strongest harmonics"%b.std(),[(int(i),int(round(h[i]))) for i in np.argsort(-h[1:36])[:6]+1])
