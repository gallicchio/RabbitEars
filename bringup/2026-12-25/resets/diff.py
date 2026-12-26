# run from the project folder: diff.py BOARD/LANE BOARD/LANE N OUT.csv. Joins once, then N times: resets the receiver of one side (by turns), has rabbit.py read its place (lateness) and goes on measuring.
# A receiver's reset leaves both clocks and counts alone, so the clocks' difference must not jump; without the correction it does, by half the change of place. No new joining: the pause must be short, the clocks wander
import csv, sys; sys.path.insert(0,"gateware/sw")
import rabbit, rabbitears as R
b=R.Boards(sys.argv[1:3],{},"cable"); a,y=b.lanes; n=int(sys.argv[3]); rows=[]
def place(x): x.lateness(True); return round(x.late*x.h.rate)
def reset(h):
    h.wr(8,2); h.link.wait(1e-3); h.wr(8,0); h.link.wait(.01)
    for _ in range(40):
        if not h.transceivers(): return
        h.link.wait(3e-3)
try:
    a.slope,y.slope=rabbit.SLOPE_CABLE[y.h.rate],rabbit.SLOPE_CABLE[a.h.rate]
    for ln in (a,y): R.no_module(ln); ln.slots("-"); rabbit.allow(ln)
    rabbit.join(a,y); pair=rabbit.mark(a,y); L=[round(z.late*z.h.rate) for z in (a,y)]
    for k in range(n):
        if k: i=k%2; x=(a,y)[i]; reset(x.h); L[i]=place(x)
        try: o=rabbit.follow(a,y,6,pair)
        except rabbit.Fault as e: print("fault",k,e); break
        rows+=[(k,L[0],L[1],m["t"],m["diff"],m["code"],m["rate"],m["path"]) for m in o]; pair=(o[-1]["ta"],o[-1]["t"])
finally:
    for ln in (a,y): ln.set_ctrl(off=rabbit.SEND)
    b.close()
w=csv.writer(open(sys.argv[4],"w")); w.writerow("run,a_bits,b_bits,t_s,a_minus_b_s,code_s,rate,path_s".split(",")); w.writerows(rows); print(len(rows),"measurements")
