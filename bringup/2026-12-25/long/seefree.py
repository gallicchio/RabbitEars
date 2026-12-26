import pickle, sys, numpy as np
o = pickle.load(open(sys.argv[1], "rb"))
for t in "xy":
    print("lane", t, "| chips ahead of the copy (from early-late) and level, at ms after the last correction; carrier's frequency change in ppb")
    G = [5, 50, 100, 150, 200, 250, 300, 400, 500, 590]; D = []
    for d in o:
        v = d[t]; r = np.concatenate(v["r"]); r = r[r["words"] == v["piece"]]
        T = (r["count"] - r["count"][0]) / v["fw"] * 1e3; A = np.abs(r["P"]) / v["piece"] / v["full"]
        e, l = np.abs(r["E"]), np.abs(r["L"]); off = (e - l) / (e + l + 1) * v["slope"]
        row = []
        for g in G:
            k = np.abs(T - g) < 5; q = k & (A > 0.5 * A[k].max()) if k.any() else k
            row.append((off[q].mean(), np.median(A[q])) if q.sum() > 3 else (np.nan, np.nan))
        D.append(row)
    D = np.array(D); print("  ms   " + " ".join("%6d" % g for g in G))
    for i in range(0, len(D), max(1, len(D) // 12)): print("  chips" + " ".join("%+6.2f" % z for z in D[i, :, 0]) + "   level " + " ".join("%4.2f" % z for z in D[i, :, 1]))
    print("  sd   " + " ".join("%6.2f" % z for z in np.nanstd(D[:, :, 0], axis=0)), "| share with level < 0.3:", " ".join("%4.2f" % z for z in np.nanmean(D[:, :, 1] < 0.3, axis=0)))
