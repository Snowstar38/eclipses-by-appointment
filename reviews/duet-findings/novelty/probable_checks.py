"""Which probable systems has an outside check placed on the target, and which has none?

Joins, for every probable row of overview/systems.csv, the six independent placements in this catalogue:
  ffi   the full-frame-image neighbour census: target aperture z >= 5 in some sector, not off target
        (ffi-pixels/neighbour-census.csv; off-target rows as neighbour_census.py's summary lists them), and the same
        census on epochs from QLP for the rows it had no epoch for (ffi-pixels/census-extension-stars.csv) and, on the QLP
        clocks of novelty/gaia_epoch_unplaced.py, for the rows still unplaced (ffi-pixels/census-unplaced-stars.csv), the
        period-free rows with one reviewed epoch (ffi-pixels/single-events*.csv, and A40's two sector-79 eclipses from a40_s79.py: target aperture at >= 5 sigma, difference
        peak within 1.5 px), and the
        per-system pixel checks of neighbour_check.py (target aperture z >= 5 in some sector)
  ztf   ZTF eclipse on the target (ztf/ztf-eclipse-check-probable.csv, verdict 'eclipse on target'; and the same test
        on the rows nothing else placed, ztf/ztf-unplaced.csv, where the fold reaches z >= 6 at the catalogue period)
  dr4   Gaia DR4 vari_eclipsing_binary row on the target's own source at the period or an alias
        (novelty/dr4-eb-on-target.csv)
  asassn  ASAS-SN fold on the target at >= 4 sigma (t0) or >= 6 sigma (scan, the sliding box) in the house's refolded pass over the 119
        probables ZTF could not settle (reviews/2026-12-11-fable51-run100-refold/run100-probables-summary.txt)
  tpf   SPOC 2-min target pixel files of the rows nothing else placed (ffi-pixels/tpf-place-output.txt, 'on target')
  gaiaep  Gaia DR4 epoch photometry of the target's own source dimming inside the TESS eclipses on one clock
        (novelty/gaia-epoch-placement.csv, written by host-table/r1022_eccentric.py; and novelty/gaia-epoch-unplaced.csv,
        written by novelty/gaia_epoch_unplaced.py, verdict 'on target')
and lists the rows none of them reaches. probable_checks.py runs before census_extension.py (which reads its
list of untested rows) and again after it.

Run from the repository root: python3 reviews/duet-findings/novelty/probable_checks.py
Writes novelty/probable-checks.csv and novelty/probable-checks-output.txt. Needs pandas."""
import os, re
import numpy as np, pandas as pd
D = 'reviews/duet-findings/'
OUT = []
def P_(s): print(s); OUT.append(s)

S = pd.read_csv('overview/systems.csv'); pr = S[S.tier == 'probable'].set_index('review_id')
cen = pd.read_csv(D + 'ffi-pixels/neighbour-census.csv')
cen['z'] = cen.tgt_ppt/cen.tgt_err
off = {'R731', 'R778', 'R1728', 'R1539'}
ffi_on = set(cen[(cen.z >= 5)].review_id) - off
ffi_tested = set(cen.review_id)
ext = pd.read_csv(D + 'ffi-pixels/census-extension-stars.csv') if os.path.exists(D + 'ffi-pixels/census-extension-stars.csv') else pd.DataFrame(columns=['review_id', 'verdict'])
nc = pd.read_csv(D + 'ffi-pixels/neighbour-check.csv')          # the narrow-window and per-system pixel checks
ffi_on |= set(nc[nc.tgt_ppt/nc.tgt_err >= 5].review_id) - off; ffi_tested |= set(nc.review_id)
ffi_on0, ffi_tested0 = set(ffi_on), set(ffi_tested)              # before the extension (census_extension.py's input)
ffi_on |= set(ext[ext.verdict == 'on target'].review_id); ffi_tested |= set(ext.review_id)
cu = D + 'ffi-pixels/census-unplaced-stars.csv'      # the census on TESS's own clocks for the rows still unplaced (census_unplaced.py)
if os.path.exists(cu):
    cu = pd.read_csv(cu); ffi_on |= set(cu[cu.verdict == 'on target'].review_id); ffi_tested |= set(cu.review_id)
for f in ('single-events.csv', 'single-events-r761.csv', 'single-events-a40.csv'):   # period-free rows with one reviewed epoch (single_events.py)
    if os.path.exists(D + 'ffi-pixels/' + f):
        se = pd.read_csv(D + 'ffi-pixels/' + f)
        ffi_on |= set(se[(se.tgt_ppt / se.tgt_err >= 5) & (se.peak_dist < 1.5)].review_id) - off; ffi_tested |= set(se.review_id)
ztf = pd.read_csv(D + 'ztf/ztf-eclipse-check-probable.csv')
ztf_on = set(ztf[ztf.verdict == 'eclipse on target'].row_id); ztf_tested = set(ztf.row_id)
zu = pd.read_csv(D + 'ztf/ztf-unplaced.csv'); zr = pd.read_csv(D + 'ztf/ztf-unplaced-refine.csv')
ztf_on |= set(zr[zr.z_cat >= 6].row_id); ztf_tested |= set(zu[zu.verdict.isin(['eclipse on target', 'not seen'])].row_id)
dr4 = pd.read_csv(D + 'novelty/dr4-eb-on-target.csv'); dr4_on = set(dr4.row_id)
gep = D + 'novelty/gaia-epoch-placement.csv'
gep_on = set(pd.read_csv(gep).row_id) if os.path.exists(gep) else set()
geu = D + 'novelty/gaia-epoch-unplaced.csv'
if os.path.exists(geu):
    g = pd.read_csv(geu); gep_on |= set(g[g.verdict.fillna('').str.startswith('on target')].row_id)
tpo = D + 'ffi-pixels/tpf-place-output.txt'
tpf_on = {l.split(':')[0] for l in open(tpo) if l.rstrip().endswith(': on target')} if os.path.exists(tpo) else set()
tpf_tested = set(pd.read_csv(D + 'ffi-pixels/tpf-place.csv').review_id) if os.path.exists(D + 'ffi-pixels/tpf-place.csv') else set()
asn_on, asn_tested = set(), set()
sec = None
for ln in open('reviews/2026-12-11-fable51-run100-refold/run100-probables-summary.txt'):
    m = re.match(r'== (.+) ==', ln.strip())
    if m: sec = m.group(1); continue
    m = re.match(r'\s*([A-Z]+\d+) TIC', ln)
    if m:
        asn_tested.add(m.group(1))
        if sec == 'on target': asn_on.add(m.group(1))
rows = []
for rid, r in pr.iterrows():
    on = [k for k, s in (('ffi', ffi_on), ('ztf', ztf_on), ('dr4', dr4_on), ('asassn', asn_on), ('tpf', tpf_on), ('gaiaep', gep_on)) if rid in s]
    tested = [k for k, s in (('ffi', ffi_tested), ('ztf', ztf_tested), ('asassn', asn_tested), ('tpf', tpf_tested)) if rid in s]
    on0 = [k for k, s in (('ffi', ffi_on0), ('ztf', ztf_on), ('dr4', dr4_on), ('asassn', asn_on), ('tpf', tpf_on), ('gaiaep', gep_on)) if rid in s]
    tested0 = [k for k, s in (('ffi', ffi_tested0), ('ztf', ztf_tested), ('asassn', asn_tested)) if rid in s]
    rows.append(dict(review_id=rid, tic=r.tic, dec=r.dec_deg, n_on=len(on), on=' '.join(on), tested=' '.join(tested),
                     off_target=rid in {'R731', 'R778', 'R1728'}, n_on_base=len(on0), tested_base=' '.join(tested0)))
df = pd.DataFrame(rows)
df.to_csv(D + 'novelty/probable-checks.csv', index=False)
P_(f'probable rows {len(df)}')
for k in ('ffi', 'ztf', 'dr4', 'asassn', 'tpf', 'gaiaep'):
    P_(f'  on target by {k}: {df.on.str.contains(k).sum()}')
P_(f'  on target by at least one: {(df.n_on > 0).sum()}; by two or more: {(df.n_on >= 2).sum()}')
P_(f'  eclipse on another star (withdraw rows): {df.off_target.sum()}')
none = df[(df.n_on == 0) & ~df.off_target]
P_(f'  no outside placement: {len(none)}')
P_(f'    never tested by ffi/ztf/asassn/tpf: {(none.tested == "").sum()}')
P_(f'    tested, not placed: {(none.tested != "").sum()}')
for k, g in none.groupby('tested'):
    P_(f'      tested by [{k or "none"}]: {len(g)}: ' + ' '.join(g.review_id))
open(D + 'novelty/probable-checks-output.txt', 'w').write('\n'.join(OUT) + '\n')
