# hear.py Z1 Z2 A B: every lane plays ten ones and ten zeros at full and at small swing; what share of ones does the other end read, as things stand and after square()?
import sys; sys.path.insert(0,"gateware/sw"); import numpy as np, rabbit, rabbitears as R
b=R.Boards([s+"/%d"%l for s in sys.argv[1:] for l in (0,1)],{},"cable"); L=b.lanes; hs=list(b.host.values()); nm=["Z1","Z2","A","B"]; old={id(ln):0x30000|{2.5e9:8,5e9:20}[ln.h.rate] for ln in L}; import time
def look(t):
    o=[]
    for full in (1,0):
        for ln in L: ln.wr(rabbit.GT,ln.rd(rabbit.GT)&~0x7FFF|({2.5e9:8,5e9:20} if full else {2.5e9:0,5e9:4})[ln.h.rate])
        for h in hs: h.link.wait(2.2*2**20/h.fw)
        o.append(" ".join("%s %s"%(m,"/".join("%.1f"%(ln.rd(rabbit.ONES)/2**20/ln.h.rxw*100) for ln in h.lane)) for m,h in zip(nm,hs)))
    print(t,"| full swing:",o[0],"| small:",o[1])
try:
    print("GT"," ".join("%08x"%old[id(ln)] for ln in L),"status"," ".join("%08x"%ln.rd(rabbit.STATUS) for ln in L))
    for ln in L: ln.slots("-"); ln.squared=True; ln.hold([0x3FF,0x3FF])
    look("as found")
    for ln in L: ln.squared=False; ln.wr(rabbit.GT,old[id(ln)]); ln.release()
    rabbit.square(L)
    for ln in L: ln.squared=True; ln.hold([0x3FF,0x3FF])
    look("after square()")
    for k in range(4): time.sleep(15); look("%d s later"%(15*(k+1)))
    for ln in L: ln.release()
    time.sleep(5)
    for ln in L: ln.hold([0x3FF,0x3FF])
    look("after 5 s without the square")
finally:
    for ln in L: ln.squared=False; ln.wr(rabbit.GT,old[id(ln)]); ln.release()
    b.close()
