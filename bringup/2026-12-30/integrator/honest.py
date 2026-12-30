# Needs a trial bitstream: brain1/build.tcl with the receiver's inputs named in BIT tied, in gtp_core_gt.v, to these bits of the GT register (4 through eyescantrigger, 5 to 9 through txpostcursor, 10 to 14 through txprecursor)
# honest.py Z1 Z2 A B: with RXLPMOSINTNTRLEN (GT bit 11) on and off: is the share of ones of uneven patterns still told truly, at falling swings, and does it stay?
import sys,time; sys.path.insert(0,"gateware/sw"); import numpy as np, rabbit, rabbitears as R
sp=sys.argv[1:5]; b=R.Boards([s+"/%d"%l for s in sp for l in (0,1)],{},"cable"); L=b.lanes; hs=list(b.host.values()); br=hs[2:]; W=20
SW=[({2.5e9:8,5e9:20},"743/765"),({2.5e9:0,5e9:4},"253/265"),({2.5e9:0,5e9:0},"253/134")]; up={id(ln):0x30000 for ln in L}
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
try:
    for ln in L: ln.slots("-"); ln.squared=True
    for name,m in (("off",0),("on",1<<11)):
        for ln in L: ln.hold([0x3FF,0x3FF])
        gt(0x30000|m,SW[0][0]); reset()
        for pat,want in (([0x3FF,0x3FF],50),([0x1F,0x1F],25),([0x7FFF,0x7FFF],75),([0x3,0x3],10),([0x3FFFF,0x3FFFF],90),([0x3FF,0x3FF],50)):
            for ln in L: ln.hold(pat)
            print("integrator %-3s pattern %5x, %2d %% ones sent; read A0 A1 B0 B1:"%(name,pat[0],want),"  ".join("%s mV: %s"%(t," ".join("%5.1f"%v for v in (gt(None,s),time.sleep(.05),ones())[2])) for s,t in SW),flush=True)
        for ln in L: ln.hold([0x3FF,0x3FF])
finally:
    for ln in L: ln.squared=False; ln.wr(rabbit.GT,0x30000|{2.5e9:8,5e9:20}[ln.h.rate]); ln.release()
    b.close()
