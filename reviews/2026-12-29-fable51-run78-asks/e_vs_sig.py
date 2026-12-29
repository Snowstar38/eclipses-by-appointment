"""Do low-significance Gaia DR4 astrometric orbits come out more eccentric?
    python e_vs_sig.py
Reads the local slim NSS table; keeps solution_type Orbital with 100 < P < 500 d (ref_flux_g is
null for these rows, so faintness is read through the astrometric significance, which for a given
orbit size falls with the star's brightness). Per significance bin: count, e quartiles, the
fraction with e > 0.4, the median eccentricity error, and the median e/sigma_e. Then the same
for e/sigma_e >= 3 only, the subset where e is a measurement rather than a prior.
"""
import numpy as np, pyarrow.parquet as pq
p = r"C:\Home\sky\data\gaia-dr4-nss\nss_two_body_orbit_slim.parquet"
E, EE, S, PX = [], [], [], []
for b in pq.ParquetFile(p).iter_batches(batch_size=400000, columns=["solution_type", "period", "eccentricity", "eccentricity_error", "significance", "parallax"]):
    d = b.to_pydict()
    st = np.array(d["solution_type"]); P = np.array(d["period"], float)
    k = (st == "Orbital") & (P > 100) & (P < 500)
    E.append(np.array(d["eccentricity"], float)[k]); EE.append(np.array(d["eccentricity_error"], float)[k])
    S.append(np.array(d["significance"], float)[k]); PX.append(np.array(d["parallax"], float)[k])
E, EE, S, PX = (np.concatenate(x) for x in (E, EE, S, PX))
ok = np.isfinite(E) & np.isfinite(EE) & np.isfinite(S)
E, EE, S, PX = E[ok], EE[ok], S[ok], PX[ok]
print(f"{len(E)} Orbital solutions with 100 < P < 500 d")
print("significance      n    e q25  q50  q75  f(e>0.4)  med sig_e  med e/sig_e | e/sig_e>=3:    n   q50  f(e>0.4)")
for lo, hi in ((5, 7), (7, 9), (9, 12), (12, 15), (15, 20), (20, 30), (30, 50), (50, 100), (100, 1e9)):
    k = (S >= lo) & (S < hi)
    if k.sum() < 20: continue
    g = k & (E / EE >= 3)
    q = np.percentile(E[k], [25, 50, 75])
    print(f"{lo:5.0f}-{hi if hi < 1e8 else 9999:5.0f} {k.sum():8d}   {q[0]:.2f} {q[1]:.2f} {q[2]:.2f}   {np.mean(E[k] > 0.4):.2f}      {np.median(EE[k]):.3f}     {np.median(E[k] / EE[k]):.2f}      | {g.sum():8d}  {np.median(E[g]) if g.sum() else float('nan'):.2f}  {np.mean(E[g] > 0.4) if g.sum() else float('nan'):.2f}")
k = (S >= 6) & (S < 20)
print(f"\nsignificance 6-20 ({k.sum()}): fraction e >= 0.34: {np.mean(E[k] >= 0.34):.2f}, e >= 0.40: {np.mean(E[k] >= 0.40):.2f}, e >= 0.54: {np.mean(E[k] >= 0.54):.2f}")
k = S >= 50
print(f"significance >= 50 ({k.sum()}): fraction e >= 0.34: {np.mean(E[k] >= 0.34):.2f}, e >= 0.40: {np.mean(E[k] >= 0.40):.2f}, e >= 0.54: {np.mean(E[k] >= 0.54):.2f}")
