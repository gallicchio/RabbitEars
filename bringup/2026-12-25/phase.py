import sys, time; sys.path.insert(0,"gateware/sw")   # run from the project folder: phase.py BOARD/LANE BOARD/LANE OUT.npz. One sends without a pause, the other records 65 ms of phase, 12 times
import numpy as np, rabbit, rabbitears as R
from rabbit import *
A,B,out=sys.argv[1:4]
bo=R.Boards([A,B],{}, "cable"); a,y=bo.lanes; runs=[]
try:
    for ln in (a,y): ln.slots("-"); rabbit.allow(ln)
    code=a.h.N/a.h.fw*1e6; a.slope,y.slope=SLOPE_CABLE[y.h.rate],SLOPE_CABLE[a.h.rate]
    a.slots("T",piece_us=code/4); a.run(); a.set_ctrl(SEND)
    for n in range(12):
        y.nudge=0; y.slots("R",piece_us=code*4,listen=True); y.run(); a.h.link.wait(1e-3)
        m=acquire(y,600e3*a.h.fc/FC,now=True)
        y.tune(m["f"]); y.place(m["phi"],m["at"]); y.records(); y.h.link.wait(55e-3); r=y.records(4096); r=r[r["words"]==y.piece]
        t,ph,c,amp=rabbit.phases(y,r); runs.append((t,ph,amp,m["f"]))
finally:
    for ln in (a,y): ln.set_ctrl(off=rabbit.SEND)
    bo.close()
fc=a.h.fc
np.savez(out,fc=fc,**{"t%d"%k:x[0] for k,x in enumerate(runs)},**{"p%d"%k:x[1] for k,x in enumerate(runs)})
for k,(t,ph,amp,f) in enumerate(runs):
    x=ph/fc; tau=np.median(np.diff(t)); gaps=(np.diff(t)>1.5*tau).sum()
    ad=[]
    for m in (1,2,4,8,16,32,64,128):
        if len(x)>3*m: d=x[2*m:]-2*x[m:-m]+x[:-2*m]; ad.append("%.3g"%(np.sqrt((d**2).mean()/2)/(m*tau)*1e9))
    fr=np.gradient(np.convolve(ph,np.ones(8)/8,"valid"),tau)/fc*1e6
    print("run %2d: %4d pieces of %.0f us, %d gaps, level %.0f..%.0fM, ppm %.3f..%.3f, ADEV ppb at 1,2,4..x: %s"%(k,len(t),tau*1e6,gaps,amp.min()/1e6,amp.max()/1e6,fr.min(),fr.max()," ".join(ad)))
