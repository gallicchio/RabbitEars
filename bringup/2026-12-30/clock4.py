# clock4.py MINUTES BOARD: resets of everything on one Brain-1, 0.35 s each. How often does the word clock not come up, does it come by itself, and what brings it back?
import sys,time; sys.path.insert(0,"gateware/sw"); import rabbit, rabbitears as R
end=time.time()+60*float(sys.argv[1]); spec=sys.argv[2]; b=R.Boards([spec+"/0",spec+"/1"],{},"cable"); h=b.lanes[0].h; n=bad=0; nm=spec[-3:]
st=lambda:["%08x"%ln.rd(rabbit.STATUS) for ln in h.lane]; good=lambda:all((ln.rd(rabbit.STATUS)&0x14)==0x14 for ln in h.lane)
def reset(v):
    h.wr(8,v); h.link.wait(2e-3); h.wr(8,0); h.link.wait(.25)
    if v==4: h.wr(8,2); h.link.wait(2e-3); h.wr(8,0); h.link.wait(.02)
regs=lambda:" ".join("%02x:%08x"%(a,h.rd(a)) for a in (0x08,0x0C,0x10,0x1C,0x20,0x24))
print(nm,"well:",st(),regs(),flush=True)
try:
    while time.time()<end:
        reset(4); n+=1
        if good(): continue
        bad+=1; t=time.time(); s0=st(); r0=regs(); came=None
        while time.time()<t+3:
            if good(): came=time.time()-t; break
            time.sleep(.05)
        print(nm,"reset",n,time.strftime("%T"),s0,r0,"came by itself after %.2f s"%came if came is not None else "stayed away for 3 s: "+str(st()),flush=True)
        for v in (2,1,1,4,4,4):
            if good(): break
            reset(v); print(nm,"     after reset",v,st(),"good" if good() else "bad",flush=True)
    print(nm,"resets",n,"without a clock",bad)
finally: b.close()
