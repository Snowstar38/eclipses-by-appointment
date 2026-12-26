"""Rows whose eclipse NEOWISE never catches at any phase: whatever the true period near the tabled one, a share T/P of the exposures falls in the inner part of an eclipse; none is seen as deep as half the tabled depth.
Expected = exposures times (time spent deeper than half depth)/P, for the primary alone; chance = probability of none (visit by visit, so exposures of one eclipse count once).
Run from the repository root:  python3 reviews/duet-findings/infrared/neo_absent.py   (after neo_clock.py; prints neo-absent-output.txt)"""
import os,sys,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import neo_clock as N
z=pd.read_csv(D+'/neo-clock.csv').set_index('row_id');C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');E=dict(list(N.load().groupby('row_id')));O=[];rng=np.random.default_rng(1)
for r in z.index[(z.amp<.55)&(z.amp_e<.25)]:
    x=z.loc[r];t,y,s=N.light(E[r]);n=max(1.4826*np.nanmedian(np.abs(y)),.006)
    if x.depth*.5<3.5*n: continue
    k=y>.5*x.depth;T=x.T_h/24*.67;q=rng.random(4000)*x.P;hit=np.array([((((t-a)%x.P)<T)).sum() for a in q])
    O.append(dict(row=r,conf=C.confidence[r],P=x.P,depth=x.depth,scatter=n,exposures=len(t),expected=hit.mean(),deep=int(k.sum()),deep_visits=len(set((t[k]//20).astype(int))),chance_none=(hit==0).mean(),amp=x.amp,amp_e=x.amp_e))
o=pd.DataFrame(O).sort_values('chance_none');print(o.round(4).to_string(index=False))
