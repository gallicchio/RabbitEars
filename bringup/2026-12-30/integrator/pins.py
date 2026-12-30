# Needs a trial bitstream: brain1/build.tcl with the receiver's inputs named in BIT tied, in gtp_core_gt.v, to these bits of the GT register (4 through eyescantrigger, 5 to 9 through txpostcursor, 10 to 14 through txprecursor)
# pins.py Z1 Z2 A B RESETS (trial bitstream 2): one of the receiver's offset inputs at a time, set during the reset and after / only after. Ten and ten arrives at full swing meanwhile.
import sys; sys.path.insert(0,"gateware/sw"); import numpy as np, rabbit, rabbitears as R
sp=sys.argv[1:5]; N=int(sys.argv[5]); b=R.Boards([s+"/%d"%l for s in sp for l in (0,1)],{},"cable"); L=b.lanes; hs=list(b.host.values()); br=hs[2:]; W=20
FULL={2.5e9:8,5e9:20}; SMALL={2.5e9:0,5e9:4}; up={id(ln):0x30000 for ln in L}
BIT={"OSOVRDEN":4,"OSINTHOLD":5,"OSINTOVRDEN":6,"OSINTPD":7,"OSINTEN off":8,"OSINTNTRLEN":9,"OSCALRESET":10,"LPMOSINTNTRLEN":11,"LPMHFOVRDEN":12,"LPMLFOVRDEN":13,"OSHOLD":14}
def gt(bits=None,swing=None):
    for ln in L:
        if bits is not None and ln.h in br: up[id(ln)]=bits
        ln.wr(rabbit.GT,up[id(ln)]|swing[ln.h.rate])
def ones():
    for h in hs: h.link.wait(2.2*2**20/h.fw)
    return [ln.rd(rabbit.ONES)/2**20/W*100 for h in br for ln in h.lane]
def reset():
    for h in br: h.wr(8,2); h.link.wait(2e-3); h.wr(8,0)
    for h in br: h.link.wait(.15)
S0=[(n,(1<<k)) for n,k in BIT.items()]+[("OSOVRDEN+OSINTOVRDEN",1<<4|1<<6),("OSINTPD+OSOVRDEN",1<<7|1<<4),("OSINTEN off+OSOVRDEN",1<<8|1<<4),("LPM both+OSOVRDEN",1<<12|1<<13|1<<4)]
try:
    for ln in L: ln.slots("-"); ln.squared=True; ln.hold([0x3FF,0x3FF])
    for rnd in range(int(sys.argv[6]) if len(sys.argv)>6 else 1):
      for name,m in [("nothing (as ordered)",0)]+S0:
        for when in ("during and after","after only"):
            if m==0 and when!="after only": continue
            out=[]
            for k in range(N):
                gt(0x30000|(m if when[0]=="d" else 0),FULL); reset(); gt(0x30000|m,FULL); hs[2].link.wait(20e-3); q=[]
                for sw in (FULL,SMALL,FULL,SMALL): gt(None,sw); q.append(ones())
                out.append(q)
            o=np.array(out); s=o[:,(1,3)]; f=o[:,(0,2)]
            print("%-24s %-17s small swing: %3d of %3d within 48..52 %%, hops %2d, A0 A1 B0 B1 %s | full %s"%(name,when,(abs(s-50)<2).sum(),s.size,(abs(s[:,0]-s[:,1])>1).sum()," ".join("%.0f..%.0f"%(s[:,:,i].min(),s[:,:,i].max()) for i in range(4))," ".join("%.1f..%.1f"%(f[:,:,i].min(),f[:,:,i].max()) for i in range(4))),flush=True)
finally:
    for ln in L: ln.squared=False; ln.wr(rabbit.GT,0x30000|FULL[ln.h.rate]); ln.release()
    b.close()
