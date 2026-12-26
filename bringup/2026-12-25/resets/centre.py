# run from the project folder: centre.py BOARD N. N resets of the receivers; after each, both lanes' place read in the loopback with the mark: as the reset left it, then after the clock recovery was
# let go for 2 ms (register GT bit 16) and held again, then twice more after 20 ms. "mixed": the share of the bits beside an edge that are wrong, up to 0.5 when the sampling stands on an edge
import sys; sys.path.insert(0,"gateware/sw")
import numpy as np, rabbit, rabbitears as R
b=R.Boards([sys.argv[1]+"/0",sys.argv[1]+"/1"],{},"bits"); h=b.lanes[0].h; w=h.link.wait; n=int(sys.argv[2])
M=np.array([(m>>k)&1 for m in rabbit.MARK for k in range(20)])*2-1; lo=[int(x,16) for x in h._mem("lo.mem")]
def put(x,v):
    x.wr(rabbit.MEM,1<<16)
    for q in v: x.wr(rabbit.MEMDATA,q)
def read(x):
    at,c=x.capture(now=True,words=1024); bits=((c[:,None]>>np.arange(20))&1).ravel()*2-1; f=bits[:20480].reshape(-1,40)
    s=np.array([(f.mean(0)*np.roll(M,k)).mean() for k in range(40)]); k=int(np.argmax(s)); want=np.roll(M,k); e=(want!=np.roll(want,1))|(want!=np.roll(want,-1))
    return int((k+at*20-rabbit.OWN[h.rate]+20)%40-20),float((f!=want)[:,e].mean()),float((f!=want)[:,~e].mean())
out=[[],[]]; keep=[x.rd(rabbit.GT) for x in b.lanes]
try:
    for x,g in zip(b.lanes,keep): x.set_ctrl(0x51); put(x,rabbit.MARK); x.wr(rabbit.GT,g&~(7<<20)|2<<20)
    for k in range(n):
        h.wr(8,2); w(2e-3); h.wr(8,0); w(.03)
        for _ in range(20):
            if not h.transceivers(): break
            w(.02)
        r=[[read(x)] for x in b.lanes]
        for x in b.lanes: x.wr(rabbit.GT,x.rd(rabbit.GT)&~(1<<16))
        w(2e-3)
        for x in b.lanes: x.wr(rabbit.GT,x.rd(rabbit.GT)|1<<16)
        for t in (1e-3,2e-2,2e-2):
            w(t)
            for i,x in enumerate(b.lanes): r[i].append(read(x))
        for i in (0,1): out[i].append(r[i])
finally:
    for x,g in zip(b.lanes,keep): put(x,lo); x.wr(rabbit.GT,g); x.set_ctrl(off=0x70)
    b.close()
for i,o in enumerate(out):
    o=np.array(o); L=o[:,:,0].astype(int); odd=lambda c: "%d odd of %d"%((L[:,c]%2).sum(),len(L))
    print("%s lane %d: hold bit was %d; as reset: %s, mixed %.3f on average, %.3f at most | after centring: %s, mixed %.3f at most, wrong elsewhere %.4f, moved by %s bits, the same 41 ms later in %d of %d"%(sys.argv[1].split(":")[0],i,keep[i]>>16&1,odd(0),o[:,0,1].mean(),o[:,0,1].max(),odd(1),o[:,1:,1].max(),o[:,1:,2].max(),sorted(set(L[:,1]-L[:,0])),(L[:,1]==L[:,3]).sum(),len(L)))
