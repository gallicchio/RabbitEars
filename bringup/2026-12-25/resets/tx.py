# run from the project folder: tx.py BOARD VALUE TIMES EACH. A reset with VALUE (1 the transmitters, 4 everything; "load": the bitstream anew), then EACH resets of the receivers alone. Their random
# places fill one window of 20 bits; the window's place is the sending side's (and the fixed rest). Prints, for both lanes, where it lies after each such event. (Value 1 without a receiver's reset
# after it tells nothing: it stops the clock that the receivers' buffers run on.)
import subprocess, sys, time; sys.path.insert(0,"gateware/sw")
import rabbit, rabbitears as R
T,what,n,each=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
loop=lambda x,on: x.wr(rabbit.GT, x.rd(rabbit.GT) & ~(7<<20) | (2<<20 if on else 0))
def reset(h,v,t):
    h.wr(8,v); h.link.wait(.002); h.wr(8,0); h.link.wait(t)
    for _ in range(20):
        if not h.transceivers(): return
        h.link.wait(.02)
def look(x):
    x.set_ctrl(rabbit.PLAY|rabbit.RUN|rabbit.SEND); x.h.link.wait(3e-4); v=None
    for _ in range(12):
        m=x.compare()
        if m: v=m["delay"]; break
        x.h.link.wait(47e-6)
    x.set_ctrl(off=rabbit.SEND|rabbit.RUN); return v
def start():
    b=R.Boards([T+"/0",T+"/1"],{},"bits")
    for x in b.lanes: x.set_ctrl(off=rabbit.SEND|rabbit.RUN); loop(x,True)
    reset(b.lanes[0].h,2,.05)
    for x in b.lanes: x.slots("T"); rabbit.allow(x)
    return b
b=start()
try:
    for k in range(n+1):
        if k and what=="load":
            b.close(); subprocess.run([sys.executable,"gateware/sw/rabbitears.py","load",T],stdout=subprocess.DEVNULL); b=start()
        elif k: reset(b.lanes[0].h,int(what),.25)
        v=[[],[]]
        for _ in range(each):
            reset(b.lanes[0].h,2,.03)
            for i,x in enumerate(b.lanes): v[i].append(look(x))
        print("%-5s"%("start" if not k else what)," | ".join("lane %d: %d..%d, %d places, %d odd, %d unread"%(i,min(g),max(g),len(set(g)),sum(x&1 for x in g),len(u)-len(g)) for i,u in enumerate(v) for g in [[x for x in u if x is not None] or [0]]),flush=True)
finally:
    for x in b.lanes: x.set_ctrl(off=rabbit.SEND); loop(x,False)
    b.close()
