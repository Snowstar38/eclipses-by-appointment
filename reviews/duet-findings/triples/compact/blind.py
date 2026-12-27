"""Does the eclipse clock by itself pick Gaia's outer period?  The times of events/<row>.csv against a straight line plus a wave and its first overtone, at 20,000 outer periods from 20 d (or three pair periods, whichever is longer) to 600 d (even in log); the second eclipses keep their own offset.  Errors have a floor of 1 min; single wild times are clipped at 5 sigma in the score.
Run from the repository root:  python3 reviews/duet-findings/triples/compact/blind.py R4763 R4776 R4767 R4768 R4771 > reviews/duet-findings/triples/compact/blind-output.txt"""
import sys,os,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__))+'/';o=pd.read_csv(D+'rows.csv').set_index('row_id')
for r in sys.argv[1:]:
    d=pd.read_csv(D+f'events/{r}.csv');t=d.btjd.values;e=np.hypot(d.err_min.values,1);k=(d.kind=='sec').values;P0=o.P1[r];c=d.cycle.values;y=(t-t[0]-(c-c[0])*P0)*1440;B=[np.ones(len(t)),c-c.mean()]+([k*1.] if k.any() else []);R=[]
    f0=lambda A:(lambda z:float(np.minimum(((y-A@z)/e)**2,25).sum()))(np.linalg.lstsq(A/e[:,None],y/e,rcond=None)[0]);base=f0(np.array(B).T)
    for P in np.exp(np.linspace(np.log(max(20,3*P0)),np.log(600),20000)):
        w=2*np.pi*t/P;R.append((f0(np.array(B+[np.cos(w),np.sin(w),np.cos(2*w),np.sin(2*w)]).T),P))
    L=[]
    for q in sorted(R):
        if all(abs(q[1]/p[1]-1)>.015 for p in L): L.append(q)
        if len(L)>5: break
    p=d[~k.astype(bool)];s=1-2*(p.cycle.values%2);A=[s]+[(p.sector==u).values*1. for u in p.sector.unique()];z,V=np.linalg.lstsq(np.array(A).T,p.depth.values/p.depth.median()*100,rcond=None)[:2];sd=(V[0]/(len(p)-len(A)))**.5/len(p)**.5 if len(V) else np.nan
    print(f'{r}: {len(d)} eclipses, Gaia {o.P2[r]:.2f} +- {o.eP2[r]:.2f} d; straight clock {base:.0f}; best '+'  '.join(f'{b:.2f} d ({a:.0f})' for a,b in L)+f'; alternate primaries differ in depth by {2*z[0]:.1f} +- {2*sd:.1f}%')
