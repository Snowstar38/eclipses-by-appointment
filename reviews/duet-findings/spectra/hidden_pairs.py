"""Which star eclipses in the pairs of R5057-R6098 (reviews/2026-12-28-hidden-pairs)?  DESI's velocities of the bright star on the eclipse clock.
Run from the repository root, after epochs.py:  python3 reviews/duet-findings/spectra/hidden_pairs.py > reviews/duet-findings/spectra/hidden-pairs-output.txt"""
import os,numpy as np,pandas as pd
h=pd.read_csv('reviews/2026-12-28-hidden-pairs/host-stars.csv');E=pd.read_parquet(os.path.expanduser('~/.cache/duet-desi/epochs-cal.parquet'));E=E[(E.vrad_err<5)&E.vcal.notna()&E.source_id.isin(h.gaia_dr3)].sort_values('t');print(E.source_id.nunique(),'rows with DESI velocities, those with two or more:')
for r in h[h.gaia_dr3.isin(E.source_id)].itertuples():
    q=E[E.source_id==r.gaia_dr3]
    if len(q)<2: continue
    p=((q.t-r.epoch_btjd)/r.period_days)%1;s=np.hypot(np.hypot(q.vrad_err,q.zerr),.8);A=np.c_[np.ones(len(q)),-np.sin(2*np.pi*p)];print(f'{r.review_id} TIC {r.tic}: eclipses {r.period_days:.4f} d, Gaia {r.dr4_period_days:.2f} d {r.dr4_solution}; phase and velocity: '+', '.join(f'{a:.3f} {v:+.1f}' for a,v in zip(p,q.vcal))+f'; Gaia mean {q.radial_velocity.iloc[0]:+.1f}')
    if len(q)>2 and np.ptp(p)>.15: C=np.linalg.inv((A/s.values[:,None]).T@(A/s.values[:,None]));b=C@((A/s.values[:,None]).T@(q.vcal/s).values);print(f'      round orbit on the eclipse clock: K {b[1]:+.1f} +- {C[1,1]**.5:.1f} km/s, centre {b[0]:+.1f}, chi2 {(((q.vcal-A@b)/s)**2).sum():.1f} for {len(q)-2}')
