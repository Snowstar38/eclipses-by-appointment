"""A clock for every catalogue row, from the review that accepted it -> rows.csv in the cache.   python3 rows.py"""
import os,pandas as pd,numpy as np,glob
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-changers/');os.makedirs(C,exist_ok=True)
R=H+'../../../../'
OUT=C+'rows.csv';s=pd.read_csv(R+'catalogue/systems-table.csv',low_memory=False)
num=lambda x:pd.to_numeric(x.astype(str).str.split('[–-]',regex=True).str[0],errors='coerce')
s['P']=s.eclipse_period_d;s['dep']=num(s.primary_depth_ppt);s['dep2']=num(s.secondary_depth_ppt);s['T14']=num(s.primary_duration_h)
C=[]
F=sorted(glob.glob(R+'reviews/*/host-stars.csv'))+[R+x for x in('magnitude-review.csv','bright73-review.csv','appointments-review.csv','gap-review.csv','remaining-screened-review.csv','bright-followup-review.csv')]+[R+'reviews/duet-findings/'+x for x in('triples/switch-search-sectors.csv','timing/light-travel/sample.csv','infrared/neo-clock.csv','infrared/glow-relation.csv','masses/beaming/sweep-all.csv')]
for pr,f in enumerate(F):
    d=pd.read_csv(f,low_memory=False);i='review_id' if 'review_id' in d else 'row_id'
    e=next((x for x in('epoch_btjd','primary_epoch_btjd','T0') if x in d),None);p=next((x for x in('period_days','P_fit','P') if x in d),None)
    if i not in d or not e or not p: continue
    x=pd.DataFrame(dict(row_id=d[i],T0=pd.to_numeric(d[e],errors='coerce'),Pe=pd.to_numeric(d[p],errors='coerce'),pr=pr,src=os.path.relpath(f,R)));C.append(x.dropna().drop_duplicates('row_id'))
C=pd.concat(C).merge(s[['row_id','P']],on='row_id')
C['off']=abs(C.Pe/C.P-1);C=C[C.off<2e-3].sort_values(['row_id','off','pr'],key=lambda v:(v>1e-4) if v.name=='off' else v,kind='stable').drop_duplicates('row_id')
q=s.merge(C[['row_id','T0','Pe','src']],on='row_id',how='left')
q['Puse']=q.Pe.where(q.Pe.notna(),q.P)
print(len(q),q.T0.notna().sum(),q.P.notna().sum(),'depth',q.dep.notna().sum(),'T14',q.T14.notna().sum())
print(q[q.T0.isna()].method_category.value_counts())
sw=pd.read_csv(R+'reviews/duet-findings/triples/switch-sweep-all.csv.gz')
q['swept']=q.row_id.isin(sw.row_id)
q[['row_id','tic','ra_deg','dec_deg','gaia_g_mag','tess_mag','confidence','Puse','P','T0','T14','dep','dep2','gaia_orbit_type','gaia_orbit_period_d','swept','src','gaia_dr3_source_id']].to_csv(OUT,index=False)
