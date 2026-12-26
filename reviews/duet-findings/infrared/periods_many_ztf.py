"""The period test of periods.py with ZTF DR23's light in place of NEOWISE's (points scaled to one scatter): for each row the tabled period's gain beside the three best that TESS allows.
Run from the repository root:  python3 reviews/duet-findings/infrared/periods_many_ztf.py R1035 R2914 ...   (periods-many-ztf-output.txt: rows over 10 d and 30 ppt with no Gaia orbit, north of -28 deg, G 12-15.5, the first 125 of 153)"""
import sys,os;sys.path[:0]=['reviews/duet-findings/infrared','reviews/duet-findings/ztf'];import periods as Q,ztf_lc,numpy as np,pandas as pd
from multiprocessing import Pool
s=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id')
def one(r):
    f=lambda c:float(pd.to_numeric(s[c][r],errors='coerce'));Pt=f('eclipse_period_d')
    if f('dec_deg')<-28: return f'{r} too far south'
    try:
        T14=(f('primary_duration_h') if np.isfinite(f('primary_duration_h')) else 5.5)/24;dp=f('primary_depth_ppt')/1e3;d2=f('secondary_depth_ppt')/1e3;L=Q.light(int(s.tic[r]));E=Q.events(L,dp,T14)
        if np.isfinite(d2) and .3*dp<d2<.6*dp: E=sorted(E+[x for x in Q.events(L,d2,T14) if min([abs(x[1]-y[1]) for y in E] or [9])>.2],key=lambda x:x[1])
        X=[]
        for q in ztf_lc.lightcurves(f('ra_deg'),f('dec_deg')):
            t=np.array(q['t'])+69.2/86400;m=np.array(q['mag'])
            if len(t)<15: continue
            y=1-10**(-.4*(m-np.median(m)));n=max(1.4826*np.median(np.abs(y)),.006);X+=[(a,b*.012/n) for a,b in zip(t,y)]
        if not X: return f'{r} no ZTF'
        X=sorted(X);t=np.array([x[0] for x in X]);d=np.array([x[1] for x in X]);R=Q.solve(E,L,t,d,.012,T14,Pt)
        if not R: return f'{r} no solution; events '+' '.join(f'{b:.2f}({1e3*c:.0f})' for a,b,c in E)
        tab=min(R,key=lambda q:abs(q[1]-Pt));o=[]
        for g,P,ph,rms,seen,w in R[:40]:
            if all(abs(P-u[1])>.05 for u in o): o.append((g,P,w))
        return f'{r} table {Pt:.4f} gain {tab[0] if abs(tab[1]-Pt)<.03 else -1:.0f}; '+'; '.join(f'P {P:.4f} gain {g:.0f} '+' '.join(f'{1e3*a:.0f}({n})' for a,n in w) for g,P,w in o[:3])
    except Exception as x: return f'{r} {x!r}'[:160]
if __name__=='__main__':
    with Pool(6) as p:
        for x in p.imap(one,sys.argv[1:]): print(x,flush=True)
