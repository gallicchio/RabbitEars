#!/usr/bin/env python3
"""Re-evaluate the laid balun/mixer network with LTC5510 Table 1, page 18."""
import os, sys
import numpy as np
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(D, "project", "sim", "field"))
import chain as C
n = C.Net("w3")
ix = n.names.index

def evaluate(f, mix, L=0.0, Csh=0.0):
    Y = n.Y(f).copy()
    for p, z in (("mc", C.cap(Csh, f) if Csh else 1e9), ("lp", C.ind(L, f) if L else 0.05), ("ln", C.ind(L, f) if L else 0.05), ("tu", 50.0), ("a4o", 50.0)):
        if p in n.names:
            Y[ix(p), ix(p)] += 1/z
    a,b = ix("mp"),ix("mn")
    for p,q,s in ((a,a,1),(b,b,1),(a,b,-1),(b,a,-1)):
        Y[p,q] += s/mix
    Z = np.linalg.inv(Y)
    drive = np.zeros(len(Y), complex)
    drive[ix("tp")],drive[ix("tn")] = 1,-1
    v = Z @ drive
    vd = v[ix("tp")] - v[ix("tn")]
    im = (v[a]-v[b])/mix
    ig = 1/(200+vd)
    pm = 10*np.log10(abs(im*ig)**2 * mix.real * 4*200)
    ret = C.dB((vd-200)/(vd+200))
    return vd,ret,pm

print("LTC5510 p18 Table 1: 5000 MHz 42.7+j155; 6000 MHz 55.9+j89 ohm differential parallel-equivalent")
for f,parallel in [(5e9,42.7+155j),(5.8e9,42.7+155j+0.8*((55.9+89j)-(42.7+155j))),(5.8125e9,42.7+155j+0.8125*((55.9+89j)-(42.7+155j))),(6e9,55.9+89j)]:
    mix = 1/(1/parallel.real + 1/(1j*parallel.imag))  # Table 1 is parallel-equivalent; the nodal model needs series.
    z,r,p = evaluate(f,mix)
    print(f"{f/1e9:.4f} GHz mixer parallel={parallel.real:.2f}{parallel.imag:+.2f}j series={mix.real:.2f}{mix.imag:+.2f}j: balun sees {z.real:.1f}{z.imag:+.1f}j ohm, return {r:.1f} dB, mixer power {p:.2f} dB")
z,r,p=evaluate(5.8125e9,C.MIX)
print(f"Design constant {C.MIX}: balun sees {z.real:.1f}{z.imag:+.1f}j, return {r:.1f} dB, power {p:.2f} dB")
parallel = 42.7+155j+0.8125*((55.9+89j)-(42.7+155j))
actual = 1/(1/parallel.real + 1/(1j*parallel.imag))
best=[]
for L in (0.2,0.4,0.6,0.8,1.0,1.2,1.5):
    for cs in (0,0.1,0.2,0.3,0.4,0.5):
        z,r,p=evaluate(5.8125e9,actual,L*1e-9,cs*1e-12)
        best.append((p,L,cs,z,r))
for p,L,cs,z,r in sorted(best,reverse=True)[:5]:
    print(f"Candidate L={L:.1f} nH each, C={cs:.1f} pF: {z.real:.1f}{z.imag:+.1f}j ohm, return {r:.1f} dB, power {p:.2f} dB")
