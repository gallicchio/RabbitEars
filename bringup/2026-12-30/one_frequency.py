# run from the project folder: one_frequency.py OUT.json. In the simulator: how far apart must two clocks run for the code to choose the right one of the carrier's steps? constant offset, several distances
import sys, os, subprocess, json, concurrent.futures as cf
sys.path[:0]=["gateware/sw","gateware/tb"]; C=299792458.0
if sys.argv[1]=="-1":
    os.environ["OPENBLAS_NUM_THREADS"]="1"; import numpy as np, bench
    k=json.loads(sys.argv[2]); tag=k.pop("tag"); s,H,out,err,code=bench.run(n=12,log=lambda *z:None,**k); s.close()
    print(json.dumps(dict(tag=tag,**k,err=err.mean()*1e12,rms=err.std()*1e12,each=((code-err)*1e12).round(1).tolist(),row=float((code-err).mean()*1e12))))
else:
    J=[dict(tag="%s-%s %5.2f ppm"%(a,b,p),a=a,b=b,ppmB=p,offB=3.21e-6+((i*5)%12)*17e-12,prx=-60,distance=50+i*17e-12*C) for a,b in (("5","5"),("2.5","2.5")) for p in (0,.05,.1,.2,.5,1,2,5) for i in range(8)]
    def go(j):
        r=subprocess.run(["nice","-n","10",sys.executable,__file__,"-1",json.dumps(j)],capture_output=True,text=True); return r.stdout.strip() or json.dumps(dict(tag=j["tag"],failed=r.stderr.strip().split("\n")[-1][:200]))
    with cf.ThreadPoolExecutor(12) as p: L=[json.loads(x) for x in p.map(go,J)]
    json.dump(L,open(sys.argv[1],"w")); import numpy as np
    for t in dict.fromkeys(x["tag"] for x in L):
        g=[x for x in L if x["tag"]==t and "err" in x]; bad=[x for x in L if x["tag"]==t and "failed" in x]; e=np.array([x["err"] for x in g]); w=np.round(e/86.02).astype(int); c=np.concatenate([x["each"] for x in g]); r=np.array([x["row"] for x in g])
        print("%s: %d of 8 ran; steps wrong %s; code less carrier: single 4 ms measurements sd %.0f ps, largest %.0f; rows of 12 largest %.0f ps %s"%(t,len(g),w.tolist(),c.std(),abs(c).max(),abs(r).max(),bad[0]["failed"][:90] if bad else ""))
