"""Is the third star itself a pair?  Dips on a clock that is neither of Gaia's two, in the light of the SB1SB1 and SB2SB1 stars (and the drifting ones), and where on the pixels they come from.
  known    the eclipses on Gaia's inner period, to be cut out -> known.csv;  then  blind.py known.csv
  cand     the blind search's finds that fit no simple multiple of Gaia's inner period, their period and shape over all sectors -> cu.csv for ../../clusters/on_star.py cu.csv place.csv
  show     partners.csv and partners-output.txt
All in $EDGE.   python3 reviews/duet-findings/triples/two-orbits/partners.py STEP"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../../faint-giants/pairs',H+'../../edge-on']
from scipy.optimize import brentq
W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'))
share=lambda f,M:brentq(lambda y:y**3/(M+y)**2-f,1e-5,500)
def stars():
    s=pd.read_parquet(W+'sample.parquet').merge(pd.read_csv(W+'tic.csv',dtype={'source_id':str})[['source_id','tic','ra','dec']],on='source_id').drop_duplicates('tic').set_index('tic')
    f1=1.0361e-7*s.semi_amplitude_primary**3*s.period*(1-s.eccentricity**2)**1.5;f2=1.0361e-7*s.semi_amplitude_primary2**3*s.period2*(1-s.eccentricity2**2)**1.5
    m1=np.where(s.R>4,1.4,np.interp(s.bp_rp.fillna(.7),[-.1,.1,.3,.5,.65,.82,1.,1.3,1.6],[3,2.2,1.75,1.4,1.2,1.,.85,.7,.6]))      # tilts of 60 deg
    s['m1']=m1;s['m2']=[share(f/.65,m) if f==f else np.nan for f,m in zip(f1,m1)];s['m3']=[share(f/.65,a+b) if f==f else np.nan for f,a,b in zip(f2,m1,s.m2)];return s
def step_known():
    x=pd.read_parquet(W+'summ.parquet');O=[]
    for t,r in x.iterrows():
        P=r.Pe if r.Pe==r.Pe and r.ePe<2e-3*r.P else r.P;h=max(r['T'] if r['T']==r['T'] else 3,2.5)/24*.65;T0=r.t0 if r.t0==r.t0 else r.b0;O+=[(t,P,T0,h),(t,P,T0+(r.ph2-r.b0 if r.s2>5 else P/2),h)]
    pd.DataFrame(O,columns=['tic','P','T0','h']).to_csv(W+'known.csv',index=False)
def multiple(q):
    h=np.zeros(len(q),bool)
    for m in(1,2,3,4,5,.5,1/3,.25,.2,1.5,2/3,.75,4/3,2.5,.4): h|=abs(q/m-1)<.02
    return h
def _ref(a):
    import coh,bls,blind
    i,L,P,known=a
    try:
        L=blind.mask(sorted(L,key=lambda x:x[0]),known);O=coh.light;coh.light=lambda q,i:L;r=coh.refine((None,i,P));coh.light=O;r['secs']='|'.join(str(s) for s in ([x[0] for x in L if x[0]>26][-3:] or [x[0] for x in L][-3:]));return r
    except Exception as e: return dict(source_id=i,P=P,err=repr(e)[:80])
def step_cand():
    import search as S;from multiprocessing import Pool
    s=stars();b=pd.read_parquet(W+'blind.parquet');k=pd.read_csv(W+'known.csv');b2=pd.read_parquet(W+'blind2.parquet');b=pd.concat([b[~b.tic.isin(k.tic)],b2]).set_index('tic').join(s[['period','period2','m3']],how='inner');b['alias']=multiple((b.P/b.period).values);c=b[(b.z>25)&~b.alias&(b.P<8.8)]
    D=S.load();K={t:[tuple(x) for x in g[['P','T0','h']].values] for t,g in k.groupby('tic')};J=[(int(t),D[t],r.P,K.get(t,[])) for t,r in c.iterrows()];del D
    with Pool(4) as p: o=pd.DataFrame(p.map(_ref,J,chunksize=2)).rename(columns=dict(source_id='tic'))
    o=o.merge(b[['z','per']],left_on='tic',right_index=True);o.to_csv(W+'coh.csv',index=False);b.reset_index().to_parquet(W+'searched.parquet')
    q=o[(o.S/o.S_sin>.55)&(o.S>60)];pd.DataFrame(dict(tic=q.tic,ra=s.ra.reindex(q.tic).values,dec=s.dec.reindex(q.tic).values,P=q.P,T0=q['T0'],dur_h=q.w_d*24,sectors=q.secs)).to_csv(W+'cu.csv',index=False);print(len(b),len(c),len(o),len(q))
if __name__=='__main__': globals()['step_'+sys.argv[1]]()
