"""The Supplement's 'Next eclipses' lists (supplement-1) against Table A1b's P and T0.
Needs pdftotext (poppler) besides numpy and pandas, and next-eclipses.csv from next_eclipses.py.
Run from the repository root: python3 reviews/duet-findings/paper-text/supplement_next.py"""
import re, subprocess, numpy as np, pandas as pd
D = 'reviews/duet-findings/paper-text/'
L = subprocess.run(['pdftotext', '-layout', 'supplement-1-original-and-early-reviews.pdf', '-'], capture_output=True, text=True).stdout.split('\n')
blocks, grab, buf = [], False, []
for i, ln in enumerate(L):
    if ln.startswith('Next eclipses'):
        grab, buf, start = True, [ln[13:]], i; continue
    if grab:
        if re.match(r'^[A-Z][a-z]', ln) or ln.strip() == '':
            blocks.append((start + 1, re.split(r'\bA\d+\. [A-Z]', re.sub(r'\s+', ' ', ' '.join(buf)))[0])); grab = False
        else: buf.append(ln.strip())
a = pd.read_csv(D + 'next-eclipses.csv'); a['T0'] = a.T0_bjd - 2457000
rows = []
for line, txt in blocks:
    ts = [float(x) for x in re.findall(r'(?<![\d.])(4\d{3}\.\d{1,5})(?!\d)', txt)]
    if not ts: continue
    best = None
    for s in a.itertuples():   # the system whose T0 grid holds the most of the block's times (within 15 min)
        ph = (((np.array(ts) - s.T0) / s.P_d) + 0.5) % 1 - 0.5
        n = int((np.abs(ph) * s.P_d * 1440 < 15).sum())
        if best is None or n > best[0]: best = (n, s, ph)
    n, s, ph = best
    for t, p in zip(ts, ph):
        rows.append(dict(sup_line=line, label=s.label, P_d=s.P_d, t_btjd=t, phase=round(p % 1, 5),
                         on_T0_grid=abs(p) * s.P_d * 1440 < 15, off_min=round(p * s.P_d * 1440, 1) if abs(p) * s.P_d * 1440 < 15 else '',
                         decimals=len(str(t).split('.')[1])))
o = pd.DataFrame(rows); o.to_csv(D + 'supplement-next.csv', index=False)
pr = o[o.on_T0_grid]; pr_off = pr.off_min.astype(float)
print(f'{len(blocks)} Next-eclipses blocks; {o.label.nunique()} systems; {len(pr)} times on the T0 grid, {len(o) - len(pr)} elsewhere (secondaries, conjunctions)')
print('on-grid times within 3 min of T0 + nP:', (pr_off.abs() <= 3).sum())
print('beyond 3 min:')
print(pr[pr_off.abs() > 3][['label', 'P_d', 't_btjd', 'off_min', 'decimals']].to_string(index=False))
sec = o[~o.on_T0_grid].groupby('label').phase.agg(['count', 'min', 'max'])
sec['spread_d'] = (sec['max'] - sec['min']) * a.set_index('label').P_d.reindex(sec.index)
print('systems whose other times spread by more than 0.01 d in phase (each explained by its own quoted error or a second listed conjunction):')
print(sec[(sec.spread_d > 0.01) & (sec.spread_d < 0.5 * a.set_index('label').P_d.reindex(sec.index))].round(4).to_string())
