"""One line per row: medians over sectors of measured.csv with the star's TIC record. Imported by geometry.py and depths.py."""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))
def table():
    m=pd.read_csv(os.path.join(H,'measured.csv'));t=pd.read_csv(os.path.join(H,'tic.csv'),low_memory=False)
    for c in t.columns:
        if c!='lumclass': t[c]=pd.to_numeric(t[c],errors='coerce')
    s=pd.read_csv(os.path.join(H,'..','beaming','sweep-all.csv'))[['row_id','tic','conf','P','T0','K1','e']]
    m['d1_e']=np.hypot(m.d1_e.where(m.n1>2,m.d1*.05),2e-4);m['d2_e']=np.hypot(m.d2_e.where(m.n2>2,1e-3),1.5e-4);O=[]
    for r,g in m.groupby('row_id'):
        md={c:np.median(g[c]) for c in 'rms s1 c1 s2 c2 s3 c3 s1a c1a s1b c1b w'.split()};d=g.d2.dropna();d1=g.d1.dropna()
        if not len(d) or not len(d1): continue
        O.append(dict(row_id=r,n=len(g),**md,c1_e=1.2533*1.4826*np.median(np.abs(g.c1-md['c1']))/len(g)**.5 if len(g)>2 else np.nan,d1=d1.median(),d2=d.median(),d2_e=max(1.25*1.48*np.median(np.abs(d-d.median()))/len(d)**.5,g.d2_e.min())))
    return pd.DataFrame(O).merge(s,on='row_id').merge(t,left_on='tic',right_on='ID').drop_duplicates('row_id').reset_index(drop=True)
