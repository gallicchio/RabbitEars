# run from the project folder: trace.py BOARD. Each lane hears its own two-word pattern, so all pieces' sums should be alike: which are not, and how many words apart? (The copy of the code crept.)
import sys; sys.path.insert(0,"gateware/sw"); import numpy as np, collections, rabbit, rabbitears as R, memories as M
from rabbit import *
b=R.Boards([sys.argv[1]+"/0",sys.argv[1]+"/1"],{},"bits"); h=b.lanes[0].h; GTV=[ln.rd(GT) for ln in h.lane]
try:
    for ln in h.lane: M.ready(ln); ln.wr(GT,ln.rd(GT)&~(7<<20)|2<<20)
    h.link.wait(1e-3)
    for ln in h.lane:
        print("== lane",ln.n,"period of slots",ln.L,"words; registers"," ".join("%02x:%08x"%(a,ln.rd(a)) for a in range(0,0x40,4)))
        ln.wr(CTRL,PLAY); ln.wr(CTRL,PLAY|RUN); h.link.cmd("d %d 0"%ln.n); h.link.cmd("s 6000" if h.rate==2.5e9 else "s 1900"); a=np.array([int(x,16) for x in h.link.cmd("d %d 1024"%ln.n).split()[1:]],dtype=np.int64).reshape(-1,14)
        full=(a[:,0]&0xFFFF)==1024; u=collections.Counter(tuple(x[5:11]) for x in a[full]).most_common(1)[0][0]; f0=int(a[0][1])
        ug=[int(M.sg(int(v),32)) for v in u]; print("usual sums",ug)
        print("lengths of pieces",collections.Counter((a[:,0]&0xFFFF).tolist()).most_common(4)); last=None
        for i,x in enumerate(a):
            if full[i] and tuple(x[5:11])!=u:
                w=int(x[1])-f0; g=[int(M.sg(int(v),32))-q for v,q in zip(x[5:11],ug)]; print("  record %3d word %7d (+%s) slot %d piece %2d nco %08x place %08x | %s"%(i,w,"" if last is None else w-last,x[0]>>28,(x[0]>>24)&15,x[2],x[3],g)); last=w
        ln.wr(CTRL,0)
finally:
    for ln,v in zip(h.lane,GTV): ln.set_ctrl(off=RUN); ln.wr(GT,v)
    h.load(True); b.close()
