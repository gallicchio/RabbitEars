# run from the project folder: slip.py BOARD/LANE. Does the bit position that a reset leaves survive switching the loopback off and on?
import sys; sys.path.insert(0,"gateware/sw")
import rabbit, rabbitears as R
b=R.Boards([sys.argv[1]],{},"bits"); x=b.lanes[0]; h=x.h; w=h.link.wait
def loop(on): x.wr(rabbit.GT, x.rd(rabbit.GT) & ~(7<<20) | (2<<20 if on else 0)); w(5e-3)
def look():
    for _ in range(12):
        m=x.compare()
        if m: return m["delay"]
        w(47e-6)
    return None
out=[]
try:
    x.slots("T"); rabbit.allow(x)
    for k in range(12):
        x.set_ctrl(off=rabbit.SEND|rabbit.RUN); loop(True)
        h.wr(8,2); w(.01); h.wr(8,0); w(.25); h.wait_clock()
        x.set_ctrl(rabbit.PLAY|rabbit.RUN|rabbit.SEND); w(1e-3)
        v=[look()]
        for j in range(4): loop(False); w(20e-3); loop(True); v.append(look())
        out.append(v)
finally:
    x.set_ctrl(off=rabbit.SEND); x.wr(rabbit.GT, x.rd(rabbit.GT) & ~(7<<20)); b.close()
print("stays through 4 switchings in %d of %d resets:"%(sum(len(set(v))==1 and v[0] is not None for v in out),len(out))," ".join(str(v[0]) if len(set(v))==1 else str(v) for v in out))
