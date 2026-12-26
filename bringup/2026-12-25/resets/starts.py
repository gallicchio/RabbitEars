# run from the project folder: starts.py BOARD/LANE BOARD/LANE N OUT.csv. N starts, each with a reset of both boards' receivers and a new joining by rabbit.py, which reads both receivers' places itself.
# Prints the flight time as rabbit.py gives it (places taken off) and as it was before
import csv, sys; sys.path.insert(0,"gateware/sw")
import numpy as np, rabbit, rabbitears as R
b=R.Boards(sys.argv[1:3],{},"cable"); a,y=b.lanes; rows=[]
def reset(h):
    h.wr(8,2); h.link.wait(1e-3); h.wr(8,0); h.link.wait(.02)
    for _ in range(30):
        if not h.transceivers(): return
        h.link.wait(5e-3)
try:
    for ln in (a,y): R.no_module(ln)
    for k in range(int(sys.argv[3])):
        for ln in (a,y): ln.set_ctrl(off=rabbit.SEND|rabbit.RUN); reset(ln.h)
        for ln in (a,y): ln.slots("-"); rabbit.allow(ln)
        try:
            rabbit.join(a,y,log=lambda *x:None); o=rabbit.follow(a,y,12,rabbit.mark(a,y))
        except rabbit.Fault as e: print("start",k,"fault:",e,flush=True); continue
        p=np.array([m["path"] for m in o])*1e9; s=(a.late+y.late)/2*1e9; c=np.array([m["code"]-m["diff"] for m in o])*1e12
        rows.append((round(a.late*a.h.rate),round(y.late*y.h.rate),p.mean(),p.std()*1e3,p.mean()+s,c.mean(),max(max(m["noise_a"],m["noise_b"]) for m in o)*1e12))
finally:
    for ln in (a,y): ln.set_ctrl(off=rabbit.SEND)
    b.close()
w=csv.writer(open(sys.argv[4],"w")); w.writerow("a_bits_late,b_bits_late,path_ns,scatter_ps,path_before_ns,code_minus_carrier_ps,noise_ps".split(",")); w.writerows(rows); r=np.array(rows)
print("%s to %s, %d starts: flight time %.3f ns, spread %.1f ps, sd %.1f ps; before the correction spread %.0f ps; code less carrier %.0f ... %.0f ps"%(sys.argv[1].split("@")[-1][:0]+a.name.split(":")[0],y.name.split(":")[0],len(r),r[:,2].mean(),np.ptp(r[:,2])*1e3,r[:,2].std()*1e3,np.ptp(r[:,4])*1e3,r[:,5].min(),r[:,5].max()))
