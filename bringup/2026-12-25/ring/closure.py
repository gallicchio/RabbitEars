# run from the project folder: closure.py OUT.csv STARTS ROUNDS WHAT Z1 Z2 A B (the four boards as BOARD:LOGIN@ADDRESS). All four copper links at once, each in a thread with its own connections.
# The clocks' differences round the ring, brought to one moment: (Z1 - B) - (Z1 - Z2) - (Z2 - A) - (A - B). The clocks fall out; what stays is what the two lanes of each board delay differently, half of
# (sender less receiver) of one lane less that of the other. A sender or receiver that comes out of a reset at another place moves it. WHAT: 2 resets the receivers before each start, 4 everything, 0 nothing
import os; os.environ.setdefault("OPENBLAS_NUM_THREADS","1")                                                # four links in threads: numpy's own threads only delay them
import csv, sys, threading, time; sys.path.insert(0,"gateware/sw")
import numpy as np, rabbit, rabbitears as R
# CURE=1 in the environment (2026-12-29): after each reset the receivers' thresholds are set too, rabbit.square().
# With a ninth argument, seconds to wait after each start, the file gets one line a start instead of one a round: for runs over hours
name,starts,rounds,what=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); Z1,Z2,A,B=sys.argv[5:9]; PAUSE=float(sys.argv[9]) if len(sys.argv)>9 else None
LINKS=[(Z1+"/0",B+"/0"),(Z1+"/1",Z2+"/1"),(Z2+"/0",A+"/0"),(A+"/1",B+"/1")]
open_=[R.Boards(l,{},"cable") for l in LINKS]
every=R.Boards([s for l in LINKS for s in l],{},"cable") if os.environ.get("CURE")=="1" else None
def reset(h,v):
    h.wr(8,v); h.link.wait(2e-3); h.wr(8,0); h.link.wait(.25 if v==4 else .02)
    if v==4: h.wr(8,2); h.link.wait(2e-3); h.wr(8,0); h.link.wait(.02)
    h.wait_clock()
    for _ in range(40):
        if not h.transceivers(): return
        h.link.wait(5e-3)
def where(ln):
    "a lane that hears nothing: where the other one's code really is, against the lane's own copy of it"
    try:
        r=ln.records(16384,again=True); h=ln.h; np.savez("%s_loss_%s_%d.npz"%(name[:-4],time.strftime("%H%M%S"),ln.n),r=r,fw=h.fw,fc=h.fc,N=h.N,wpc=h.wpc,piece=ln.piece,full=ln.full,slope=ln.slope); copy=(r["place"][-1]-r["count"][-1])%h.N; f=float(r["turn"][-1])*h.fw; done=ln.take_back(); m=ln.search(span=16e3,centre=f); copy+=f/h.fc*(m["at"]-r["count"][-1])
        return "%s lane %d: its copy at %+.2f kHz, the code %+.1f kHz from there and %+.0f words of %d off it (%.0f dB); board's loop: %s steps, %s without code"%(
            "ZCU102" if h.rate==5e9 else "Brain-1",ln.n,f/1e3,(m["f"]-f)/1e3,(m["phi"]-copy+h.N/2)%h.N-h.N/2,h.N,m["snr"],*(done or ("-","-")))
    except Exception as e: return "lane %d: not found out: %r"%(ln.n,e)
def work(i,out,ready,together,bad,here):
    x,y=open_[i].lanes
    try:
        for ln in (x,y): ln.slots("-"); rabbit.allow(ln)
        for again in range(3):
            try: rabbit.join(x,y,log=lambda *z:None); break
            except rabbit.Fault as e:
                print("   joining %s to %s failed: %s"%(*[q.split(":")[0]+q[-2:] for q in LINKS[i]],e),flush=True)
                if again==2: raise
        pair=rabbit.mark(x,y); ready[i].set()
        while not all(r.is_set() for r in ready) and not bad: o=rabbit.follow(x,y,1,pair)[0]; pair=o["ta"],o["t"]      # the others are still joining: this link must not be left alone
        for k in range(rounds):
            for ln in (x,y): ln.run_for(1.2)
            here[i]=k
            while min(here)<k and not bad:
                for ln in (x,y): ln.track()                                                                 # left alone for 50 ms, a Brain-1's link loses the code
            together.wait(20); ra,rb=rabbit.gather(x,y,4,1.5*y.L/y.h.fw)                                    # all four links record from here on: a ZCU102 keeps 8 ms, and the Brain-1s' clocks wander 1 ns in 10 ms
            ra,rb=ra[ra["words"]==x.piece],rb[rb["words"]==y.piece]
            try: m=rabbit.two_way(x,y,ra,rb,pair); pair=m["ta"],m["t"]; out[i].append((x,y,ra,rb,pair,m["diff"],m["path"],round(x.late*x.h.rate),round(y.late*y.h.rate)))
            except rabbit.Unheard as e:                                                                      # the start is repeated, as before a fade was let pass
                raise rabbit.Fault("round %d: %s; levels %.2f %.2f; %s"%(k,e,rabbit.level(x,ra),rabbit.level(y,rb),"; ".join(where(ln) for ln in (x,y))))
            except rabbit.Missed: out[i].append(None)
            x.track(ra); y.track(rb); y.keep(rb)
    except Exception as e: bad.append("%s to %s: %r"%(*[s.split(":")[0]+s[-2:] for s in LINKS[i]],e)); ready[i].set(); together.abort()
def ring(o):
    "the ring's sum over the stretch that all eight receivers recorded: the same moments of the same clocks in every link, so that their noise falls out. o: one round of each link"
    late=[0,0,o[1][5],o[1][5]+o[2][5]]                                                                     # the first board's clock of each link behind that of ZCU102 1: Z1 - Z2, Z1 - A
    lo,hi=-1e99,1e99
    for (x,y,ra,rb,_,d,*_),l in zip(o,late):
        ta,tb=rabbit.phases(x,ra)[0]+l,rabbit.phases(y,rb)[0]+d+l; lo,hi=max(lo,ta[0],tb[0]),min(hi,ta[-1],tb[-1])
    if hi-lo<1.5e-3: return None,hi-lo
    v=[]; T=(lo+hi)/2
    for (x,y,ra,rb,p,d,*_),l in zip(o,late):
        ta,tb=rabbit.phases(x,ra)[0]+l,rabbit.phases(y,rb)[0]+d+l
        m=rabbit.two_way(x,y,ra[(ta>=lo)&(ta<=hi)],rb[(tb>=lo)&(tb<=hi)],p,order=ORDER); v.append(m["diff"]+m["rate"]*(T-l-m["ta"]))
    return (v[0]-v[1]-v[2]-v[3])*1e12,hi-lo
ORDER=2
rows=[]; file=open(name,"w"); w=csv.writer(file); w.writerow(("start,round," if PAUSE is None else "unix_s,start,failed_before,rounds,error_ps,").split(",")[:-1]+"closure_ps,Z1_B_ps_path,Z1_Z2_ps_path,Z2_A_ps_path,A_B_ps_path,places".split(","))
try:
    s=lost=0
    while s<starts and lost<=starts:
        if what:
            for h in (open_[0].host[Z1],open_[1].host[Z2],open_[2].host[A],open_[0].host[B]):
                for b in open_:
                    for ln in b.lanes: ln.set_ctrl(off=rabbit.SEND|rabbit.RUN)
                reset(h,what)
            if every: rabbit.square(every.lanes)
            for b in open_:
                for ln in b.lanes: ln.asked=False                                                           # each link has its own Host for a board: the others do not know of the reset
        out=[[] for _ in LINKS]; ready=[threading.Event() for _ in LINKS]; together=threading.Barrier(4); bad=[]; here=[-1]*4
        th=[threading.Thread(target=work,args=(i,out,ready,together,bad,here)) for i in range(4)]; [t.start() for t in th]; [t.join() for t in th]
        if bad:
            lost+=1; print("   a start that failed, repeated:",[q for q in bad if "Barrier" not in q],flush=True); continue
        c=[]; common=[]
        for k in range(min(map(len,out))):
            o=[q[k] for q in out]
            if None in [q if q is None else 0 for q in o]: continue
            try: z,h=ring(o)
            except rabbit.Fault: continue                                                                   # too few records of one link in the common stretch
            common.append(h*1e3)
            if z is not None: c.append(z)
            if z is not None and PAUSE is None: w.writerow((s,k,"%.2f"%z,*["%.1f"%(q[6]*1e12) for q in o]," ".join("%d/%d"%q[7:9] for q in o)))
        if common: print("   in common %.1f ... %.1f ms, %d of %d rounds used"%(min(common),max(common),len(c),rounds))
        c=np.array(c); med=np.median(c) if len(c) else np.nan; good=c[np.abs(c-med)<100]; rows.append(med) if len(c) else None
        print("start %d: closure %.1f ps (median of %d), scatter %.1f ps, %d far off, mean's error %.1f ps %s"%(s,med,len(c),good.std() if len(good) else 0,len(c)-len(good),good.std()/max(1,len(good))**.5 if len(good) else 0," ".join(bad)),flush=True); s+=1
        if PAUSE is not None:
            w.writerow(("%.0f"%time.time(),s,lost,len(c),"%.2f"%(good.std()/max(1,len(good))**.5 if len(good) else np.nan),"%.2f"%med,*["%.1f"%(np.median([q[6] for q in l if q])*1e12) for l in out]," ".join("%d/%d"%l[0][7:9] if l[0] else "-" for l in out))); file.flush(); time.sleep(PAUSE)
finally:
    for b in open_:
        for ln in b.lanes:
            try: ln.set_ctrl(off=rabbit.SEND)
            except Exception: pass
        b.close()
    if every: every.close()
r=np.array(rows); print("reset %d before each of %d starts, %d more failed: the ring's sum spreads %.1f ps, sd %.1f ps"%(what,len(r),lost,np.nanmax(r)-np.nanmin(r),np.nanstd(r)))
