# run from the project folder: mark.py BOARD N MARK0 MARK1. N resets of the receivers; after each, both lanes' bit position read twice in the loopback: with the code (TX_DISABLE falls), and with a mark of
# two words in the oscillator's memory (held pattern, SEND off: TX_DISABLE stays high). Do they agree, and does the pin stay high?
import sys; sys.path.insert(0,"gateware/sw")
import numpy as np, rabbit, rabbitears as R
b=R.Boards([sys.argv[1]+"/0",sys.argv[1]+"/1"],{},"bits"); h=b.lanes[0].h; w=h.link.wait; n=int(sys.argv[2]); mark=[int(x,16) for x in sys.argv[3:5]]
M=np.array([(m>>k)&1 for m in mark for k in range(20)])*2-1; lo=[int(x,16) for x in h._mem("lo.mem")]
def put(x,v):
    x.wr(rabbit.MEM,1<<16)
    for q in v: x.wr(rabbit.MEMDATA,q)
def by_code(x):
    x.slots("T"); rabbit.allow(x); x.set_ctrl(rabbit.PLAY|rabbit.RUN|rabbit.SEND); w(1e-3); v=None
    for _ in range(12):
        m=x.compare()
        if m: v=m["delay"]; break
        w(47e-6)
    x.set_ctrl(off=rabbit.SEND|rabbit.RUN); return v
def by_mark(x):
    x.set_ctrl(rabbit.PLAY|0x50); put(x,mark); w(1e-3); at,c=x.capture(now=True); high=x.guard()["TX_DISABLE high"]; put(x,lo); x.set_ctrl(off=0x70)
    bits=((c[:,None]>>np.arange(20))&1).ravel()*2-1; f=bits[:bits.size//40*40].reshape(-1,40).mean(0)
    s=np.array([(f*np.roll(M,k)).mean() for k in range(40)]); k=int(np.argmax(s)); return int((k+at*20)%40),float(s[k]),float(np.sort(s)[-2]),high
out=[[],[]]
try:
    for x in b.lanes: x.wr(rabbit.GT, x.rd(rabbit.GT)&~(7<<20)|2<<20)
    for k in range(n):
        h.wr(8,2); w(2e-3); h.wr(8,0); w(.03)
        for _ in range(20):
            if not h.transceivers(): break
            w(.02)
        for i,x in enumerate(b.lanes): out[i].append((by_code(x),)+by_mark(x))
finally:
    for x in b.lanes: x.set_ctrl(off=rabbit.SEND|0x70); put(x,lo); x.wr(rabbit.GT, x.rd(rabbit.GT)&~(7<<20))
    b.close()
for i,o in enumerate(out):
    d=[(m-c)%40 for c,m,*_ in o if c is not None]
    print("%s lane %d: %d resets, %d places by the code (%d unread); mark less code, mod 40: %s; match %.2f at worst, next best %.2f at most; TX_DISABLE high in %d of %d"%(sys.argv[1].split(":")[0],i,len(o),len({c for c,*_ in o}),sum(c is None for c,*_ in o),sorted(set(d)),min(x[2] for x in o),max(x[3] for x in o),sum(x[4] for x in o),len(o)))
