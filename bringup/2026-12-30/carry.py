# run from the project folder: carry.py x. In the simulator: is the carrier's step carried over the gaps between rows of measurements, while B's clock is pulled to A's rate, and only when it is right?
# rows: [turns of the carrier in the row, enough by itself, called sure]
import sys, os, json, subprocess, concurrent.futures as cf
sys.path[:0]=["gateware/sw","gateware/tb"]; C=299792458.0
if sys.argv[1]=="-1":
    os.environ["OPENBLAS_NUM_THREADS"]="1"; import numpy as np, bench, rabbit
    k=json.loads(sys.argv[2]); T=[]; o=rabbit.steps
    def st(row,step,cal=0.0,last=None):
        own=int(sum(m["turns"] for m in row)>=rabbit.TURNS); r=o(row,step,cal,last); T.append((round(sum(m["turns"] for m in row)),own,int(row[0]["sure"]) if row else None)); return r
    rabbit.steps=st
    try: s,H,out,err,code=bench.run(log=lambda *z:None,**k); s.close(); e=err*1e12; print(json.dumps(dict(n="%s-%s %.2f ppm tau %.2f wander %d"%(k["a"],k["b"],k["ppmB"],k["tauB"],k.get("wanderB",0)),worst=round(float(abs(e).max()),2),steps_wrong=int((np.round(e/86)!=0).sum()),rows=T)))
    except AssertionError as x: print(json.dumps(dict(n="%s-%s %.2f ppm tau %.2f wander %d"%(k["a"],k["b"],k["ppmB"],k["tauB"],k.get("wanderB",0)),stopped=str(x)[:30],rows=T)))
else:
    J=[dict(a=a,b=a,ppmB=p,lock=60,tauB=tau,row=12,n=60,offB=3.21e-6+i*37e-12,prx=-60,distance=50+i*31e-12*C,seed=i+1,**({"wanderA":w,"wanderB":w} if w else {})) for a in ("5","2.5") for p,tau,w in ((.3,.1,0),(.3,.03,0),(.5,.05,0),(.3,.1,1)) for i in range(2)]
    def go(j):
        r=subprocess.run(["nice","-n","10",sys.executable,__file__,"-1",json.dumps(j)],capture_output=True,text=True); return r.stdout.strip() or "FAILED %s: %s"%(j,r.stderr.strip().split("\n")[-1][:300])
    with cf.ThreadPoolExecutor(12) as p:
        for l in p.map(go,J): print(l,flush=True)
