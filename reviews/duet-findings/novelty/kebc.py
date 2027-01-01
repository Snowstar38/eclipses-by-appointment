"""The Kepler Eclipsing Binary Catalog (3,584 stars of Kepler and K2, held in the repository) against every catalogue row and every list of new eclipsers and hidden pairs in these folders, by place on the sky.
python3 kebc.py > kebc-output.txt"""
import os,glob,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../../'
L=[l.split(',') for l in open(R+'reviews/2026-11-05-faint-band/fresh-review/shared-catalogues/kebc-all-enabled-campaigns.csv') if l.startswith(('True','False'))]
k=pd.DataFrame([(r[1],r[2],float(r[3]),float(r[8]),float(r[9])) for r in L],columns='id field P ra dec'.split());k=k[~((k.ra==-1)&(k.dec==-1))].reset_index(drop=True);o=np.argsort(k.dec.values);kd=k.dec.values[o]
def look(nm,d,name,ra,de,P):
    n=0
    for a,x,y,p in zip(d[name],d[ra],d[de],d[P] if P else [np.nan]*len(d)):
        if not np.isfinite(y): continue
        lo,hi=np.searchsorted(kd,[y-.008,y+.008])
        for j in o[lo:hi]:
            s=np.hypot((k.ra[j]-x)*np.cos(np.radians(y)),k.dec[j]-y)*3600
            if s<(6 if k.field[j]=='Kepler' else 25): n+=1;print('  %s  P %s | %s %s P %s, %.1f", KEBC over ours %.5f'%(a,p,k.field[j],k.id[j],k.P[j],s,k.P[j]/p if p==p else np.nan))
    print('%s: %d of %d in KEBC'%(nm,n,len(d)))
s=pd.read_csv(R+'catalogue/systems-table.csv',low_memory=False);look('catalogue/systems-table.csv',s,'row_id','ra_deg','dec_deg','eclipse_period_d')
for f in sorted(glob.glob(H+'../**/*.csv',recursive=True)):
    if os.path.getsize(f)>3e6: continue
    try: d=pd.read_csv(f,low_memory=False)
    except Exception: continue
    c=list(d.columns);ra=next((x for x in('ra','ra_deg','RA') if x in c),None);de=next((x for x in('dec','dec_deg','DEC') if x in c),None)
    nm=os.path.relpath(f,H+'..')
    if not ra or not de or len(d)>4000 or not any(w in nm for w in('long-eclipses','new-eclipsers','shadows','hidden-pairs','giants/pairs','beats','faint-giants/pairs','two-giants','edge-on/')): continue
    d=d[pd.to_numeric(d[de],errors='coerce').notna()].copy();d[ra]=pd.to_numeric(d[ra]);d[de]=pd.to_numeric(d[de])
    P=next((x for x in('period','clock_d','true_period','P','orbit_d','eclipse_period_d','period_d','pair_d') if x in c and pd.api.types.is_numeric_dtype(d[x])),None);i=next((x for x in('row_id','gaia_dr4','source_id','gaia','tic') if x in c),c[0]);look(nm,d.drop_duplicates(i),i,ra,de,P)
