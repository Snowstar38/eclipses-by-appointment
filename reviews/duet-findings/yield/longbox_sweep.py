"""Every long-box candidate star (giant-long-box.csv, column cand) not already in the table or read on its own:
each conjunction and each control window a quarter period on, fitted as one event, then scored.

Fitting as longbox_candidates_events.py (QLP SAP, 30-min bins, P/2 harmonic at Gaia's period out against a cubic,
trapezoid with T14 0.4-4.5 d and centre within +-1.5 d on a quadratic baseline). A conjunction kind (A or B) passes
when two or more of its events have Delta chi2 >= 100 and contacts 1-4 covered, their depths agree within a factor
of 1.6, and every control fit with Delta chi2 >= 100 is shallower than half their median depth; its period check
is the cycle count of the two best events against Gaia's P (within 3 sigma_P). Stars whose kind passes are leads
to read by hand; the rest are not counted.
Run from the repository root (network; numpy, scipy, pandas, astropy): python3 reviews/duet-findings/yield/longbox_sweep.py [rest]
Writes longbox-sweep.csv (one row per fitted window) and longbox-sweep-output.txt; with 'rest', the same for
giant_long_box_rest.py's candidates (longbox-sweep-rest.csv, longbox-sweep-rest-output.txt)."""
import importlib.util, os, sys
import numpy as np, pandas as pd

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('ev', HERE + 'tic331825104_events.py'); ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
ev.TMAX = 4.5
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

TAG = '-rest' if sys.argv[1:] == ['rest'] else ''   # 'rest': giant_long_box_rest.py's candidates
GB = pd.read_csv(HERE + f'giant-long-box{TAG}.csv').drop_duplicates('tic').set_index('tic')
EV = pd.read_csv(HERE + f'giant-long-box{TAG}-events.csv').drop_duplicates()
DONE = {443394909, 405869365, 399188408, 126448292, 331825104, 196915110}   # read on their own (README, Search yield)
stars = [t for t in GB.index[GB.cand.notna() & (GB.cand.astype(str) != '')] if t not in DONE and (pd.isna(GB.loc[t, 'table']) or GB.loc[t, 'table'] == '')]
rows = []
for tic in stars:
    P = float(GB.loc[tic, 'P']); ev.TIC = tic; ev.P_G = P
    ev.CACHE = os.path.expanduser(f'~/.cache/eba-tess/tic{tic}'); os.makedirs(ev.CACHE, exist_ok=True)
    e = EV[(EV.tic == tic) & EV.kind.isin(['A', 'B'])][['sector', 'kind', 'tc']].drop_duplicates()
    for s in sorted(e.sector.unique()):
        try: t, y = ev.load(int(s))
        except Exception: continue
        cs = e[e.sector == s]; conj, kinds = list(cs.tc), list(cs.kind)
        for k, c in list(zip(kinds, conj)):
            for o in (c - P / 2, c + P / 2):
                if t.min() + 1 < o < t.max() - 1 and all(abs(o - q) > 1 for q in conj):
                    conj.append(o); kinds.append('B' if k == 'A' else 'A')
        y, amp = ev.deharm(t, y, conj)
        for k, c in list(zip(kinds, conj)) + [(k + 'ctl', c + P / 4) for k, c in zip(kinds, conj)]:
            if not (t.min() + 0.5 < c < t.max() - 0.5): continue
            try: r = ev.fit(t, y, c)
            except Exception: r = None
            if r is None: continue
            x, er, rms, n, cover, dchi = r
            rows.append(dict(tic=tic, sector=s, kind=k, centre=c, tc=x[0], depth_ppt=1e3 * x[1], T14_h=24 * x[2], tau_h=24 * x[3],
                             rms_ppt=1e3 * rms, dchi2=dchi, contacts=''.join('1234'[i] for i in range(4) if cover[i]), harmonic_ppt=1e3 * amp))
D = pd.DataFrame(rows); D.to_csv(HERE + f'longbox-sweep{TAG}.csv', index=False, float_format='%.4f')
P_(f'{len(stars)} stars, {len(D)} windows fitted')
for tic in stars:
    d = D[D.tic == tic]; P = float(GB.loc[tic, 'P'])
    ctl = d[d.kind.str.endswith('ctl') & (d.dchi2 >= 100)]
    for k in ('A', 'B'):
        g = d[(d.kind == k) & (d.dchi2 >= 100) & (d.contacts == '1234')].sort_values('dchi2', ascending=False)
        if len(g) < 2: continue
        med = g.depth_ppt.median()
        agree = g.depth_ppt.max() / g.depth_ppt.min() <= 1.6
        clean = (ctl.depth_ppt < med / 2).all()
        a, b = g.iloc[0], g.iloc[1]; ncyc = round(abs(a.tc - b.tc) / P)
        Pfit = abs(a.tc - b.tc) / ncyc if ncyc else np.nan
        verdict = 'PASS' if agree and clean else 'fail'
        P_(f'TIC {tic} {k}: {verdict}; {len(g)} events {", ".join(f"s{r.sector} {r.depth_ppt:.1f} ppt/{r.T14_h:.0f} h" for r in g.itertuples())}; '
           f'controls with Delta chi2 >= 100: {", ".join(f"s{r.sector} {r.depth_ppt:.1f}" for r in ctl.itertuples()) or "none"}; '
           f'best two {ncyc} cycles apart, {Pfit:.4f} d against Gaia {P:.4f} d')
open(HERE + f'longbox-sweep{TAG}-output.txt', 'w').write('\n'.join(OUT) + '\n')
