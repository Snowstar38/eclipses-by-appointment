"""The rows whose companion the eclipses and Gaia's velocities can weigh: catalogue rows in triples/k1-test.csv (SB1-family orbit at the eclipse period)
with a companion of 0.08-0.9 Rsun by depth, a host under 3.5 Rsun and no second eclipse over 0.35 of the first; Gaia's omega and its errors from whichever
orbit table in the repository holds the row's own solution (period to 1%, e to 0.0006); QLP sectors from tess-point. Writes sample.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/companions/sample.py   (needs tess-point; about 1 min)"""
import os,subprocess,warnings,numpy as np,pandas as pd
from tess_stars2px import tess_stars2px_function_entry as S
warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));RT=os.path.join(H,'..','..','..','..')
A=[]
for f in subprocess.run(['git','-C',RT,'ls-files','*.csv'],capture_output=True,text=True).stdout.split('\n'):
    p=os.path.join(RT,f)
    if '/companions/' in f or not os.path.isfile(p): continue
    try: h=pd.read_csv(p,nrows=0).columns
    except Exception: continue
    if not {'arg_periastron','eccentricity','period'}<=set(h) or not {'source_id','tic'}&set(h): continue
    d=pd.read_csv(p,low_memory=False);o=pd.DataFrame({c:pd.to_numeric(d[c],errors='coerce') if c in d else np.nan for c in('period','eccentricity','eccentricity_error','arg_periastron','arg_periastron_error','semi_amplitude_primary','semi_amplitude_primary_error')})
    for c in('source_id','tic'): o[c]=pd.to_numeric(d[c],errors='coerce').astype('Int64') if c in d else pd.array([pd.NA]*len(d),dtype='Int64')
    A.append(o)
A=pd.concat(A,ignore_index=True);A=A[A.arg_periastron.notna()&(A.period>0)]
k=pd.read_csv(os.path.join(H,'..','..','triples','k1-test.csv'));s=k[(k.R1<3.5)&(k.R2<.9)&(k.R2>.08)&~(k.d2/k.d1>.35)].copy()
t=pd.read_csv(os.path.join(RT,'catalogue','systems-table.csv'),low_memory=False).set_index('row_id')
for c,d in(('sid','gaia_dr3_source_id'),('ra','ra_deg'),('dec','dec_deg'),('dur','primary_duration_h'),('Tmag','tess_mag')): s[c]=s.row_id.map(t[d])
O=[]
for r in s.itertuples():
    q=A[((A.source_id==r.sid)|(A.tic==r.tic)).fillna(False).astype(bool)];q=q[(abs(q.period/r.eclipse_period_d-1)<.01)&(abs(q.eccentricity-r.gaia_eccentricity)<.0006)]
    if not len(q): O.append((np.nan,)*5);continue
    q=q.assign(z=q.semi_amplitude_primary_error.notna()*2+q.eccentricity_error.notna()).sort_values('z',ascending=False,kind='stable').iloc[0];O.append((q.arg_periastron,q.arg_periastron_error,q.eccentricity_error,q.semi_amplitude_primary,q.semi_amplitude_primary_error))
s[['w','w_err','e_err','K_src','K_err']]=O
i,_,_,sec,*_=S(np.arange(len(s)),s.ra.values,s.dec.values);m={}
for a,b in zip(i,sec):
    if b<=98: m.setdefault(int(a),set()).add(int(b))
s['secs']=[' '.join(map(str,sorted(m.get(a,())))) for a in range(len(s))]
s.drop(columns=['R2','M2','ratio','K_over','M1']).to_csv(os.path.join(H,'sample.csv'),index=False,lineterminator='\n');print(len(s),'rows,',s.w.notna().sum(),'with omega')
