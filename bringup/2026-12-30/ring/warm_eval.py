import numpy as np,sys
S=sys.argv[1]  # run from the project folder: warm_eval.py bringup/2026-12-30/ring/   ps per degree C of each board, from warm.csv and heat.csv
r=[l.strip().split(",") for l in open(S+"warm.csv")][1:]; h=[l.strip().split(",") for l in open(S+"heat.csv")]
t=np.array([float(x[0]) for x in r]); c=np.array([[float(v) for v in x[4:10]] for x in r]); H=np.array([[float(v) for v in x] for x in h if x[0][0].isdigit()])
print(len(r),"starts over %.2f h; failed %s"%((t[-1]-t[0])/3600,r[-1][2]),"| ring sum mean %.1f sd %.1f min %.1f max %.1f"%(c[:,1].mean(),c[:,1].std(),c[:,1].min(),c[:,1].max()),"| places",set(x[10] for x in r))
T=np.array([np.interp(t,H[np.isfinite(H[:,k]),0],H[np.isfinite(H[:,k]),k]) for k in (2,4,6,8)]).T; print("temps",T.min(0).round(1),T.max(0).round(1),"correlation of the temperatures",np.corrcoef(T.T).round(2)[np.triu_indices(4,1)])
hr=(t-t.mean())/3600; X=np.c_[T-T.mean(0),hr,np.ones(len(t))]
for k,n in ((1,"ring sum"),(2,"Z1-B"),(3,"Z1-Z2"),(4,"Z2-A"),(5,"A-B")):
    y=c[:,k]; g=abs(y-np.median(y))<60; q=np.linalg.lstsq(X[g],y[g],rcond=None)[0]; e=y[g]-X[g]@q
    # errors from blocks of 60 starts: the rest is not white
    ph=max(1,len(e)//60); eb=np.array([b.mean() for b in np.array_split(e,ph)]); f=max(1,eb.std()*np.sqrt(60)/e.std()); s=np.sqrt(np.diag(np.linalg.inv(X[g].T@X[g]))*e.var())*f
    print("%-9s ps/degC Z1 %+.2f(%.2f) Z2 %+.2f(%.2f) A %+.2f(%.2f) B %+.2f(%.2f), per hour %+.2f(%.2f), rest %.2f ps, far off %d"%((n,)+tuple(v for p in zip(q[:5],s[:5]) for v in p)+(e.std(),(~g).sum())))
