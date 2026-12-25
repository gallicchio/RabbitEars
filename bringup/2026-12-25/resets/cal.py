# run from the project folder: cal.py BOARD/LANE BOARD/LANE N. Resets both receivers N times, reads each one's bit position in its own loopback, then the flight time of the cable
import sys,time; sys.path.insert(0,"gateware/sw")
import numpy as np, rabbit, rabbitears as R
b=R.Boards(sys.argv[1:3],{},"cable"); a,y=b.lanes; n=int(sys.argv[3]); rows=[]
def slip(x):
    h=x.h; w=h.link.wait; loop=lambda on: (x.wr(rabbit.GT, x.rd(rabbit.GT) & ~(7<<20) | (2<<20 if on else 0)), w(5e-3))
    x.set_ctrl(off=rabbit.SEND|rabbit.RUN); loop(True); h.wr(8,2); w(.01); h.wr(8,0); w(.25); h.wait_clock()
    x.slots("T"); rabbit.allow(x); x.set_ctrl(rabbit.PLAY|rabbit.RUN|rabbit.SEND); w(1e-3); v=None
    for _ in range(12):
        m=x.compare()
        if m: v=m["delay"]; break
        w(47e-6)
    x.set_ctrl(off=rabbit.SEND|rabbit.RUN); loop(False); return v
try:
    for k in range(n):
        try:
            la,lb=slip(a),slip(y)
            a.slope,y.slope=rabbit.SLOPE_CABLE[y.h.rate],rabbit.SLOPE_CABLE[a.h.rate]
            for ln in (a,y): ln.slots("-"); rabbit.allow(ln); ln.nudge,ln.centred,ln.full=0.0,False,0.0
            q=rabbit.join; rabbit.join(a,y,log=lambda *x:None) if "log" in q.__code__.co_varnames else rabbit.join(a,y)
            o=rabbit.follow(a,y,12,rabbit.mark(a,y)); p=np.array([m["path"] for m in o])*1e9
            s=(la/a.h.rate+lb/y.h.rate)/2*1e9; rows.append((la,lb,p.mean(),p.std(),p.mean()-s)); print("a %d, b %d bits: flight time %.3f ns (scatter %.3f), less the two positions %.3f"%rows[-1],flush=True)
        except rabbit.Fault as e: print("fault:",e,flush=True)
finally:
    for ln in (a,y): ln.set_ctrl(off=rabbit.SEND)
    b.close()
r=np.array(rows); print("flight time as measured: spread %.3f ns; less the positions: spread %.3f ns, sd %.1f ps"%(np.ptp(r[:,2]),np.ptp(r[:,4]),r[:,4].std()*1e3))
