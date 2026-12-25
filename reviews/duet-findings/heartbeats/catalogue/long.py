"""Heartbeats in the catalogue's long eccentric orbits, which tides.py (P < 45 d) leaves out: rows with P > 45 d, a Gaia e over 0.25, a K1 and a clock, whose Gaia radius and K1 predict a tide over 0.5 ppt peak to peak.  The ringing giants of masses/oscillations/heartbeats.py are left out.
The fit is that script's: Kumar's shape, one free angle (or DR4's omega) and one free size.  R1 is Gaia's (sample.py's recipe there); M1 is 1.3 Msun over 3 Rsun, else R1^1.25 within 0.6-2.5.
Run from the repository root:  python3 reviews/duet-findings/heartbeats/catalogue/long.py > reviews/duet-findings/heartbeats/catalogue/long-output.txt   (writes long.csv; light kept in ~/.cache/duet-osc/long.pkl)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,pickle,numpy as np,pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__));O=os.path.join(HERE,'..','..','masses','oscillations');sys.path[:0]=[O]
import sample as A,light as LT,osc
from multiprocessing import Pool
from scipy.optimize import brentq
import heartbeats as B
d=A.d.copy();d=d[(d.P>45)&(d.gaia_eccentricity>.25)&d.gaia_K1_kms.notna()&d['T0'].notna()&d.R.notna()&(d.R>.5)&~d.gaia_orbit_type.astype(str).str.contains('SB2')&((d.P/d.gaia_orbit_period_d-1).abs()<.02)].drop_duplicates('tic').copy()
d['e']=d.gaia_eccentricity;d['M']=np.where(d.R>3,1.3,np.clip(d.R**1.25,.6,2.5));f=1.0361e-7*d.gaia_K1_kms**3*d.P*(1-d.e**2)**1.5;d['M2']=[brentq(lambda m:m**3/(M+m)**2-x,1e-4,50) for M,x in zip(d.M,f)]
d['R_over_a']=d.R/(4.208*(d.M+d.M2)**(1/3)*d.P**(2/3));d['A']=2/3*B.AL*d.M2/d.M*d.R_over_a**3*1e3;d['Tm']=d.P*24/np.pi*d.R_over_a*1.1;d['dur']=d.dur.fillna(d.primary_duration_h.astype(str).str.extract(r'([\d.]+)')[0].astype(float)).fillna(d.Tm.clip(8,60))
M_=np.linspace(-np.pi,np.pi,4000);d['ptp']=[np.ptp(B.shape(M_,1.,e,a)) for e,a in zip(d.e,d.A)]
old=set(pd.read_csv(O+'/heartbeats.csv').query('predicted_ptp_ppt>1.2').row);S=d[(d.ptp>.5)&~d.row_id.isin(old)].set_index('row_id')
K=os.path.join(osc.K,'long.pkl')
if __name__=='__main__':
    print(len(d),'rows,',len(S),'with a tide over 0.5 ppt predicted',flush=True)
    if not os.path.exists(K):
        with Pool(4) as p:
            J=[x for r in p.map(LT.where,list(zip(S.tic.astype(int),S.ra_deg,S.dec_deg)),chunksize=5) for x in r];pickle.dump([x for o in p.imap_unordered(LT.chunk,[J[i:i+60] for i in range(0,len(J),60)]) for x in o],open(K,'wb'))
    D={}
    for x in pickle.load(open(K,'rb')): D.setdefault(x[0],[]).append(x[1:])
    for t in D: D[t].sort(key=lambda x:x[0])
    B.S=S;osc.lights=lambda n:D;B.L={i:B.light(int(S.tic[i])) for i in S.index if int(S.tic[i]) in D}
    with Pool(4) as p: R=p.map(B.go,[i for i in B.L if len(B.L[i])>3],chunksize=1)
    r=pd.DataFrame(R,columns='row P e R_over_peri predicted_ptp_ppt nu_ecl nu_DR4 factor err wrong_mean wrong_sd factor_DR4 stretches'.split()).round(3);r['tic']=S.tic.reindex(r.row).values;r['R']=S.R.reindex(r.row).round(2).values;r['T_mag']=S.tess_mag.reindex(r.row).values;r['z']=(r.factor/np.hypot(r.err,r.wrong_sd)).round(1);r=r.sort_values('z',ascending=False);r.to_csv(HERE+'/long.csv',index=False);print(r.to_string(index=False))
