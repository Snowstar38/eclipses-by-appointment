"""What neo-clock.csv says of the whole catalogue: how many tabled clocks find their eclipses in NEOWISE, how deep, how well they keep time back to 2014, and which bend.
Run from the repository root:  python3 reviews/duet-findings/infrared/neo_census.py   (after neo_clock.py; prints neo-census-output.txt)"""
import os,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__));z=pd.read_csv(D+'/neo-clock.csv').set_index('row_id');C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');z['c']=C.confidence.reindex(z.index)
print(len(z),'rows read,',(z.gain>30).sum(),'with a dip found near the tabled clock (chi2 gain over 30, a shift of up to three eclipses allowed)')
for c,g in z[z.amp_e<.2].groupby('c'):
    s=g.amp/g.amp_e>5;print(f'{c}: {len(g)} rows that should show at 5 sigma or better; {s.sum()} ({100*s.mean():.0f}%) do at the tabled clock with no shift; median depth {g.amp.median():.2f} of the tabled (TESS) one, middle half {g.amp.quantile(.25):.2f}-{g.amp.quantile(.75):.2f}')
    print('   not at the clock:',' '.join(sorted(f'{r}({a:.2f}+-{e:.2f})' for r,a,e in zip(g.index[~s],g.amp[~s],g.amp_e[~s]))))
for i,n in((0,'2014 to September 2017'),(1,'to August 2019'),(2,'to January 2022'),(3,'to July 2024')):
    k=(z[f'g{i}']>25)&(z[f'e{i}']<20)&(z.amp_e<.2);d=z[f's{i}'][k];print(f'{n}: {k.sum()} clocks timed to better than 20 min, median shift {d.median():+.1f} min, middle two thirds within {(d.quantile(.84)-d.quantile(.16))/2:.0f} min (median error {z[f"e{i}"][k].median():.0f})')
k=(z.g0>25)&(z.g3>16);e=np.hypot(z.e0,z.e3)
w=z[k&(z.z0>16)&(z.s0-z.s3).abs().gt(4*e)&(z.s0.abs()>25)].copy();w['bend']=w.s0-w.s3
print('clocks that show in both ends and are off by more than 25 min before September 2017 (min late in the four stretches, chi2 against no shift):')
for r,x in w.sort_values('z0',ascending=False).iterrows(): print('  ',r,x.c,'P %.4f'%x.P,' '.join('%+.0f'%x[f's{i}'] if x[f'g{i}']>9 else '-' for i in range(4)),'  %.0f'%x.z0)
