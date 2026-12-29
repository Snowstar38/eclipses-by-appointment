"""Do Gaia DR4 astrometric orbits of faint stars come out more eccentric?
    python e_vs_g.py
Reads the local slim NSS table; keeps solution_type Orbital with 100 < P < 500 d; bins by
G (from ref_flux_g, zeropoint 25.6874) and prints per bin the count, median e, the fraction with
e > 0.4, the median eccentricity error, the median e/sigma_e, and the same for the rows with
e/sigma_e >= 3 only. Also the same table for the seven run 78 stars' G bin at their e values.
"""
import numpy as np, pyarrow.parquet as pq
p = r"C:\Home\sky\data\gaia-dr4-nss\nss_two_body_orbit_slim.parquet"
G, E, EE, S = [], [], [], []
for b in pq.ParquetFile(p).iter_batches(batch_size=400000, columns=["solution_type", "period", "eccentricity", "eccentricity_error", "ref_flux_g", "significance"]):
    d = b.to_pydict()
    st = np.array(d["solution_type"]); P = np.array(d["period"], float)
    k = (st == "Orbital") & (P > 100) & (P < 500)
    G.append(-2.5 * np.log10(np.array(d["ref_flux_g"], float)[k]) + 25.6874)
    E.append(np.array(d["eccentricity"], float)[k]); EE.append(np.array(d["eccentricity_error"], float)[k]); S.append(np.array(d["significance"], float)[k])
G, E, EE, S = (np.concatenate(x) for x in (G, E, EE, S))
ok = np.isfinite(G) & np.isfinite(E) & np.isfinite(EE)
G, E, EE, S = G[ok], E[ok], EE[ok], S[ok]
print(f"{len(E)} Orbital solutions with 100 < P < 500 d")
print("G bin        n      med e   f(e>0.4)  med sig_e  med e/sig_e | e/sig_e>=3: n   med e  f(e>0.4) | sig>=20: n  med e")
for lo, hi in ((5, 11), (11, 12), (12, 13), (13, 13.5), (13.5, 14), (14, 14.5), (14.5, 15), (15, 16), (16, 21)):
    k = (G >= lo) & (G < hi)
    if k.sum() < 20: continue
    r = E[k] / EE[k]; g = k & (E / EE >= 3); h = k & (S >= 20)
    print(f"{lo:4.1f}-{hi:4.1f} {k.sum():7d}   {np.median(E[k]):.3f}   {np.mean(E[k] > 0.4):.2f}      {np.median(EE[k]):.3f}     {np.median(r):.2f}      | {g.sum():7d}  {np.median(E[g]) if g.sum() else float('nan'):.3f}  {np.mean(E[g] > 0.4) if g.sum() else float('nan'):.2f}   | {h.sum():6d}  {np.median(E[h]) if h.sum() else float('nan'):.3f}")
# where the run 78 stars sit: G ~ 13.9-14.4, e 0.34-0.54, sig_e 0.09-0.22
k = (G >= 13.5) & (G < 14.5)
print(f"\nG 13.5-14.5, {k.sum()} orbits: e quartiles {np.percentile(E[k], [25, 50, 75]).round(3)}, fraction e >= 0.34: {np.mean(E[k] >= 0.34):.2f}, e >= 0.40: {np.mean(E[k] >= 0.40):.2f}")
k2 = k & (S > 6) & (S < 20)
print(f"  of those with significance 6-20 ({k2.sum()}): e quartiles {np.percentile(E[k2], [25, 50, 75]).round(3)}, fraction e >= 0.40: {np.mean(E[k2] >= 0.40):.2f}")
