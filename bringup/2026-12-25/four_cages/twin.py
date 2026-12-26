# run from the project folder: twin.py OUT.csv STARTS ROUNDS WHAT Z1 Z2 (LOGIN@ADDRESS of the two ZCU102s, both with the four-cage bitstream)
# The two clocks compared over the copper cable (SFP2 to SFP2) and over the fibre (SFP3 to SFP3) at the same time. Both links see the same two clocks at the same moments, so in their
# difference the clocks fall out, noise and all. What stays is ours: a constant (half of what each path delays more in one direction than in the other) and the noise of two links.
# WHAT: 0 nothing between starts, 2 the receivers' reset, 4 everything. Method as in ../ring/closure.py
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import csv, sys, threading, time; sys.path.insert(0,"gateware/sw")
import numpy as np, rabbit, rabbitears as R
name,starts,rounds,what=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); Z1,Z2=sys.argv[5:7]
LINKS=[("zcu102:%s/1"%Z1,"zcu102:%s/1"%Z2),("zcu102lower:%s/1"%Z1,"zcu102lower:%s/1"%Z2)]
open_=[R.Boards(l,{},"cable") for l in LINKS]
def reset(h,v):
    h.wr(8,v); h.link.wait(2e-3); h.wr(8,0); h.link.wait(.25 if v==4 else .02)
    if v==4: h.wr(8,2); h.link.wait(2e-3); h.wr(8,0); h.link.wait(.02)
    h.wait_clock()
def work(i,out,ready,together,bad,here):
    x,y=open_[i].lanes
    try:
        for ln in (x,y): ln.slots("-"); rabbit.allow(ln)
        for again in range(3):
            try: rabbit.join(x,y,log=lambda *z:None); break
            except rabbit.Fault:
                if again==2: raise
        pair=rabbit.mark(x,y); ready[i].set()
        while not all(r.is_set() for r in ready) and not bad: o=rabbit.follow(x,y,1,pair)[0]; pair=o["ta"],o["t"]
        for k in range(rounds):
            for ln in (x,y): ln.run_for(1.2)
            here[i]=k
            while min(here)<k and not bad:
                for ln in (x,y): ln.track()
            together.wait(20); ra,rb=rabbit.gather(x,y,4,1.5*y.L/y.h.fw)
            ra,rb=ra[ra["words"]==x.piece],rb[rb["words"]==y.piece]
            try: m=rabbit.two_way(x,y,ra,rb,pair); pair=m["ta"],m["t"]; out[i].append((x,y,ra,rb,pair,m["diff"],m["path"],round(x.late*x.h.rate),round(y.late*y.h.rate)))
            except rabbit.Missed: out[i].append(None)
            x.track(ra); y.track(rb); y.keep(rb)
    except Exception as e: bad.append("%s: %r"%(LINKS[i][0].split(":")[0],e)); ready[i].set(); together.abort()
def twin(o):
    "copper less fibre, s, over the stretch that all four receivers recorded; and copper's own answer"
    lo,hi=-1e99,1e99
    for x,y,ra,rb,_,d,*_ in o:
        ta,tb=rabbit.phases(x,ra)[0],rabbit.phases(y,rb)[0]+d; lo,hi=max(lo,ta[0],tb[0]),min(hi,ta[-1],tb[-1])
    if hi-lo<1.5e-3: return None
    v=[]; T=(lo+hi)/2
    for x,y,ra,rb,p,d,*_ in o:
        ta,tb=rabbit.phases(x,ra)[0],rabbit.phases(y,rb)[0]+d
        m=rabbit.two_way(x,y,ra[(ta>=lo)&(ta<=hi)],rb[(tb>=lo)&(tb<=hi)],p,order=2); v.append(m["diff"]+m["rate"]*(T-m["ta"]))
    return v[0]-v[1],v[0],T
f=open(name,"w"); w=csv.writer(f); w.writerow("start,round,t_s,copper_less_fibre_ps,z1_less_z2_s,copper_path_ps,fibre_path_ps,copper_places,fibre_places".split(",")); rows=[]
try:
    s=lost=0
    while s<starts and lost<=starts:
        for b in open_:
            for ln in b.lanes: ln.set_ctrl(off=rabbit.SEND|rabbit.RUN)
        if what:
            for ln in open_[1].lanes: ln.asked=False
            for ln in open_[0].lanes: reset(ln.h,what)                                                      # reaches all four cages of the board
        out=[[],[]]; ready=[threading.Event() for _ in LINKS]; together=threading.Barrier(2); bad=[]; here=[-1]*2
        th=[threading.Thread(target=work,args=(i,out,ready,together,bad,here)) for i in range(2)]; [t.start() for t in th]; [t.join() for t in th]
        if bad: lost+=1; print("   a start that failed, repeated:",[q for q in bad if "Barrier" not in q],flush=True); continue
        c=[]
        for k,o in enumerate(zip(*out)):
            if None in [q if q is None else 0 for q in o]: continue
            try: z=twin(o)
            except rabbit.Fault: continue
            if z: c.append(z[0]*1e12); w.writerow((s,k,"%.6f"%z[2],"%.3f"%c[-1],"%.15e"%z[1],*["%.2f"%(q[6]*1e12) for q in o],*["%d/%d"%q[7:9] for q in o]))
        f.flush(); c=np.array(c); rows.append(np.median(c) if len(c) else np.nan)
        print("start %d: copper less fibre %.1f ps (median of %d), scatter %.1f ps rms; flight %.3f and %.3f ns"%(s,rows[-1],len(c),c.std() if len(c) else 0,*[np.median([q[6] for q in o if q])*1e9 for o in out]),flush=True); s+=1
finally:
    for b in open_:
        for ln in b.lanes:
            try: ln.set_ctrl(off=rabbit.SEND)
            except Exception: pass
        b.close()
r=np.array(rows); print("reset %d before each of %d starts, %d more failed: copper less fibre spreads %.1f ps, sd %.1f ps"%(what,len(r),lost,np.nanmax(r)-np.nanmin(r),np.nanstd(r)))
