"""Table A1b's ephemerides against the first eclipses TESS took after the paper's next-eclipse lists: the primaries
that fall in sector 111's full-frame images public so far (cameras 3 and 4 BTJD 4370.88-4377.69, 2026 November 26 to
December 3; camera 2 to 4374.86, November 30; single calibrated frames on MAST's public bucket, which carry no WCS yet).
Table A1b's P, T0 and their errors are read from paper.html as in next_eclipses.py. For every A system that
tess-point puts on a CCD with frames, each predicted primary T0 + nP inside the frames is timed with
timing/ffi_times.py's photometry (tess-point position refined by a centroid, 1.5-px aperture, times at the star's
barycentre, BJD TDB) and its symmetric profile, in a window of +-max(0.35 d, 0.9 T14) around the prediction, clipped to the frames (at least 10 frames on each side)
(T14 from CHECKCARD.csv or the release table). Printed: measured minus predicted, and that over the prediction's
own error sqrt(sT0^2 + (n sP)^2).
Run from the repository root (network; numpy, scipy, pandas, astropy, tess-point). Writes s111-table-a1b.csv."""
import re, sys, html, numpy as np, pandas as pd
sys.argv = sys.argv[:1]
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
OUT = 'reviews/duet-findings/paper-text/'
t = open('paper.html').read()
i = t.find('Appendix A. Ephemerides'); j = t.find('Appendix B.', i)
tab = re.findall(r'<table.*?</table>', t[i:j], flags=re.S)[1]
num = lambda s, k: float(re.findall(r'[\d.]+', s)[k]) if len(re.findall(r'[\d.]+', s)) > k else np.nan
rows = []
for r in re.findall(r'<tr.*?</tr>', tab, flags=re.S):
    c = [html.unescape(re.sub('<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, flags=re.S)]
    if len(c) == 4:
        rows.append(dict(label=c[0], P=num(c[1], 0), sP=num(c[1], 1) if '±' in c[1] else np.nan,
                         T0=num(c[2], 0) - 2457000 if c[2] else np.nan, sT0=num(c[2], 1) if '±' in c[2] else np.nan))
a = pd.DataFrame(rows).dropna(subset=['P', 'T0'])
card = pd.read_csv('CHECKCARD.csv').drop_duplicates('label').set_index('label')
sysc = pd.read_csv('overview/systems.csv').drop_duplicates('review_id').set_index('review_id')
rel = pd.read_csv('catalogue/systems-table.csv').drop_duplicates('row_id').set_index('row_id')
a['ra'] = a.label.map(card.RA_deg).fillna(a.label.map(sysc.ra_deg)); a['dec'] = a.label.map(card.Dec_deg).fillna(a.label.map(sysc.dec_deg))
dur = pd.to_numeric(a.label.map(card.duration_h), errors='coerce').fillna(pd.to_numeric(a.label.map(rel.primary_duration_h), errors='coerce'))
a['T14_h'] = dur
a = a.dropna(subset=['ra'])
tp = F.t2p(np.arange(len(a)), a.ra.values, a.dec.values, trySector=111)
out = []
for k, cam, ccd, col, row in zip(tp[0], tp[4], tp[5], tp[6], tp[7]):
    r = a.iloc[k]
    L = F.listing(111, int(cam), int(ccd))
    if not L: continue
    lo, hi = F.ftime(L[0]), F.ftime(L[-1])
    hw = max(0.35, 0.9 * r.T14_h / 24) if r.T14_h == r.T14_h else 0.35
    n = np.arange(np.ceil((lo + 0.1 - r.T0) / r.P), np.floor((hi - 0.1 - r.T0) / r.P) + 1)
    if not len(n): continue
    pred = r.T0 + n * r.P
    d = F.cutout(r.label, 111, int(cam), int(ccd), col, row, [(max(lo, x - hw) - 0.05, min(hi, x + hw) + 0.05) for x in pred], ra=r.ra, dec=r.dec)
    tt, bc, fl = F.photometry(d); tsc = tt - bc; tb = tsc + F.bary(tsc, r.ra, r.dec)
    ev = [(tb[np.abs(tb - x) < hw], fl[np.abs(tb - x) < hw]) for x in pred]
    keep = [m for m, (u, _) in enumerate(ev) if np.sum(u < pred[m] - 0.05) >= 10 and np.sum(u > pred[m] + 0.05) >= 10]
    if not keep:
        print(f'{r.label}: cam {cam} ccd {ccd}, predicted BTJD {", ".join(f"{x:.3f}" for x in pred)}: no frames on both sides'); continue
    ev = [ev[m] for m in keep]; pred = pred[keep]; n = n[keep]
    p, pe, rms = F.fit_events(ev)
    for m in range(len(ev)):
        t0, e0, D = p[2 + 4 * m], pe[2 + 4 * m], p[5 + 4 * m]
        sig = np.hypot(r.sT0 if r.sT0 == r.sT0 else 0, n[m] * (r.sP if r.sP == r.sP else 0))
        both = np.sum((ev[m][0] > t0 - 2 * p[0]) & (ev[m][0] < t0)) >= 4 and np.sum((ev[m][0] < t0 + 2 * p[0]) & (ev[m][0] > t0)) >= 4
        out.append(dict(label=r.label, cam=int(cam), ccd=int(ccd), cycle=int(n[m]), pred_btjd=round(pred[m], 5), t_btjd=round(t0, 5),
                        err_min=round(e0 * 1440, 2), diff_min=round((t0 - pred[m]) * 1440, 2), sigma_pred_min=round(sig * 1440, 2),
                        z=round((t0 - pred[m]) / np.hypot(sig, e0), 2) if sig > 0 else np.nan, depth=round(D, 4), rms=round(rms, 4),
                        both_sides=both, T14_card_h=r.T14_h))
o = pd.DataFrame(out); o.to_csv(OUT + 's111-table-a1b.csv', index=False)
print(o.to_string(index=False))
print(f'{len(o)} primaries of {o.label.nunique()} systems; sum z^2 = {np.nansum(o.z**2):.1f} for {o.z.notna().sum()}; largest |z| {np.nanmax(np.abs(o.z)):.2f}')
