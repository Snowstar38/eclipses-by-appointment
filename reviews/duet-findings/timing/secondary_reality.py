"""Is each pipeline secondary a real eclipse? For systems whose secondaries were timed with timing/ruwe_all_sectors.py
at sec_min 8 (triples/orbital_timing.py, the two-eclipse tests), rerun the pipeline, fold every light curve it uses at
its own ephemeris and measure the secondary's depth: the median of the central half of the box at the secondary phase
against a ring 1.5-4 box half-widths away, with an error from the ring's scatter.
Needs numpy, pandas, astropy. Run from the repository root (network: stpubdata):
  python3 reviews/duet-findings/timing/secondary_reality.py > reviews/duet-findings/timing/secondary-reality-output.txt"""
import os, sys, io, contextlib, numpy as np
sys.path.insert(0, 'reviews/duet-findings/timing'); import ruwe_all_sectors as R

SYS = [('R1253', 197366139, 2.354596), ('R1257', 198590539, 8.933), ('R1549', 256514937, 5.3288728), ('R1271', 242946328, 6.072678),
       ('R1646', 79317673, 12.3384248), ('R1678', 297650480, 9.338235), ('R1066', 82169845, 2.031913), ('R952', 143021460, 6.359076)]
print("system  P (d)       secondary phase  pipeline SNR  secondary depth (ppt)      primary (ppt)  secondary events")
for rid, tic, P0 in SYS:
    R.CACHE = os.path.expanduser(f'~/.cache/eba-tess/sec-{rid}')
    with contextlib.redirect_stdout(io.StringIO()):
        ev, eph = R.run(rid, tic, P0, sec_min=8, durs=(0.02, 0.03, 0.04, 0.06, 0.1, 0.15) if P0 < 1 else (0.06, 0.1, 0.15, 0.22, 0.3))
    P, t0, D, g2 = eph['P'], eph['t0'], eph['D'], eph['sec_phase']
    Y, PH = [], []
    for k in R.keys(tic):
        if R.product(k) == 'qlp' and (R.sector(k) in (14, 15) or R.sector(k) >= 100): continue
        try: tt, ff = R.load(k)[:2]
        except Exception: continue
        Y.append(R.flatten(tt, ff, P, t0, 2.2 * D)); PH.append(((tt - t0) / P) % 1)
    y, ph = np.concatenate(Y), np.concatenate(PH); w = 0.5 * D / P
    dphi = np.abs(((ph - g2) + 0.5) % 1 - 0.5); inn = dphi < 0.5 * w; ring = (dphi > 1.5 * w) & (dphi < 4 * w)
    d = np.median(y[ring]) - np.median(y[inn]); e = 1.2533 * 1.4826 * np.median(np.abs(y[ring] - np.median(y[ring]))) / np.sqrt(inn.sum())
    pdep = -np.median(y[np.abs((ph + 0.5) % 1 - 0.5) < 0.5 * w])
    print(f"{rid:6s}  {P:10.6f}  {g2:.4f}           {eph['sec_snr']:9.1f}     {d * 1000:8.2f} +- {e * 1000:.2f} ({d / e:6.1f} sigma)  {pdep * 1000:7.1f}        {(ev.kind == 'sec').sum()}")
