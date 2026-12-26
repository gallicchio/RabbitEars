# run from this folder: do the odd and even places of the receivers' loopback reading belong to the senders? If a sender moved by the bit, the ring's sum would move by that bit
import csv, numpy as np
S=[]
for f in ("ring_receivers_reset","ring_everything_reset","ring_receivers_reset_2","ring_load_1","ring_load_2","ring_load_3"):
    d={}
    for r in csv.DictReader(open(f+".csv")): d.setdefault(r["start"],[]).append((float(r["closure_ps"]),r["places"]))
    for s,v in d.items():
        c=np.median([x[0] for x in v]); p=[tuple(map(int,q.split("/"))) for q in v[0][1].split()]; odd=lambda n:n%2
        (z10,b0),(z11,z21),(z20,a0),(a1,b1)=p
        P=200*(odd(z10)-odd(z11))+200*(odd(z21)-odd(z20))+400*(odd(a0)-odd(a1))+400*(odd(b1)-odd(b0)); S.append((f,c,P,len(v))); print("%-24s %s  sum %6.1f ps of %2d rounds, a sender's bit would add %5d"%(f,s,c,len(v),P))
a=np.array([(x[1],x[2]) for x in S if "receivers" not in x[0]]); k,o=np.polyfit(a[:,1],a[:,0],1); c=np.array([x[1] for x in S])
res=a[:,0]-k*a[:,1]-o; err=res.std(ddof=2)/a[:,1].std()/len(a)**.5
print("after resets of everything and loads, %d starts: slope %.3f +- %.3f (1 if the bits were the senders')"%(len(a),k,err)); print("all %d starts: %.1f ... %.1f ps, mean %.1f, sd %.1f"%(len(c),c.min(),c.max(),c.mean(),c.std(ddof=1)))
