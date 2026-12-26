"""The two periods that NEOWISE changes (periods.py), against ZTF's light, which had no part in the choice.  ZTF DR23 points within a third of an eclipse length of the eclipses that each period foretells.
Run from the repository root:  python3 reviews/duet-findings/infrared/periods_ztf.py > reviews/duet-findings/infrared/periods-ztf-output.txt"""
import os,sys,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D+'/../ztf');import ztf_lc
s=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id')
for r,T,C in(('R1035',5.6,((23.5507,1538.717,2264.638),(31.742383,1538.717,2264.638))),('R2914',7.,((29.32384,1488.345,2204.807),(33.32248744,1488.345,2204.807),(48.87307,1488.345,2204.807)))):
    X=[]
    for q in ztf_lc.lightcurves(float(s.ra_deg[r]),float(s.dec_deg[r])):
        t=np.array(q['t'])+69.2/86400;m=np.array(q['mag']);
        if len(t)<15: continue
        y=1-10**(-.4*(m-np.median(m)));X+=[(a,b,max(1.4826*np.median(np.abs(y)),.006),q['filter']) for a,b in zip(t,y)]
    X=sorted(X);t=np.array([x[0] for x in X]);y=np.array([x[1] for x in X]);e=np.array([x[2] for x in X]);print(f'{r}: {len(t)} ZTF points, BTJD {t.min():.0f} to {t.max():.0f}, scatter {np.median(e):.3f}; points over 7% faint: '+' '.join(f'{a:.2f}({1e3*b:.0f}{x[3]})' for a,b,x in zip(t,y,X) if b>.07))
    for P,a,b in C:
        for c,n in((a,'first'),(b,'second')): d=((t-c)/P+.5)%1*P-.5*P;k=np.abs(d)<T/72;print(f'   P {P:.5f} {n} kind: {k.sum()} points inside; depths '+' '.join(f'{u:.2f}:{1e3*v:.0f}' for u,v in zip(t[k],y[k])))
