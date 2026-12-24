# One-bit pattern spectrum near 5.79 GHz: carrier BPSK-coded, at each host line rate. How far down are the copies and the one-bit noise?
import numpy as np
fc=5787.5e6; chip=62.5e6
rng=np.random.default_rng(1)
def pattern(R,f,chips,rate=chip):
    n=np.arange(int(round(chips.size*R/rate)))
    t=(n+0.5)/R
    c=chips[np.minimum((t*rate).astype(int),chips.size-1)]
    s=c*np.cos(2*np.pi*f*t+0.3)
    return np.where(s>=0,1.0,-1.0)
def psd(x,R,fmax=8e9):
    N=x.size; X=np.fft.fft(x)/N
    k=np.arange(int(fmax/R*N)); f=k*R/N
    return f, np.abs(X[k%N]*np.sinc(f/R))**2*2
def filt(f): # stand-in for the ceramic band-pass (data sheet points): 5150-5925 pass, 27 dB at 4500, 28 at 6600, 31 at 3850
    pts=[(0,40),(2700,43),(3850,31),(4500,27),(4900,8),(5150,1.2),(5925,1.2),(6200,8),(6600,28),(8000,27)]
    p=np.array(pts); return -np.interp(f/1e6,p[:,0],p[:,1])
chips=rng.choice([-1.,1.],size=2048)
for R in (3.75e9,4e9,5e9,10e9,11.575e9):
    f,P=psd(pattern(R,fc,chips),R)
    band=lambda a,b: 10*np.log10(P[(f>=a*1e6)&(f<b*1e6)].sum()+1e-15)
    main=band(5725,5850)
    fl=10**(filt(f)/10)
    def after(n,a,b):
        m=(f>=a*1e6)&(f<b*1e6); return 10*np.log10((P[m]*fl[m]**n).sum()+1e-20)
    ref=after(3,5725,5850)
    print("R %.3f Gb/s: in-band %.1f dB of full swing; after 3 filters, below the carrier band: 5150-5350 %.0f, 5350-5460 %.0f, 5460-5725 %.0f, 5850-6000 %.0f, 6000-7000 %.0f, <5150 %.0f dB"%(
        R/1e9,main,*[after(3,a,b)-ref for a,b in((5150,5350),(5350,5460),(5460,5725),(5850,6000),(6000,7000),(0,5150))]))
