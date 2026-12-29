"""Who eclipses: twice or more on one period near Gaia's, once of each kind, or once -> lists.parquet"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import pandas as pd,numpy as np,search as S
from summ import lin
W=S.W;c=pd.read_parquet(W+'class.parquet');x=pd.read_parquet(W+'summ.parquet');d=pd.read_parquet(W+'dips.parquet').reset_index(drop=True);b=pd.read_parquet(W+'best.parquet');b=b[~b.index.duplicated()];x=x[~x.index.duplicated()];c=c[~c.index.duplicated()];sP=S.table().drop_duplicates('tic').set_index('tic').sP
g=x[(x.same_cyc>=2)&(x.d>.002)&(x.same/x['cov']>.6)&(x.rms<40)&(x['T']<1.8*x.dur+3)&~((x.rms>12)&(x.d<.02))]
R=[]
for t,r in g.iterrows(): R.append(dict(tic=t,kind='repeats',P=r.Pe,eP_=r.ePe,t0=r.t0,depth=r.d,hours=r['T'],n=int(r.same),cycles=int(r.same_cyc),sectors=int(r.nsec),rms_min=r.rms,dep2=r.B_d if r.B_same_cyc==r.B_same_cyc and r.B_same_cyc>=1 else np.nan,phase2=((r.B_t0-r.t0)/r.Pe)%1 if r.B_same_cyc==r.B_same_cyc and r.B_same_cyc>=2 else np.nan,n2=int(r.B_same) if r.B_same==r.B_same else 0))
have=set(g.index);u=c[(c.left<=1)&~c.index.isin(have)&((c.left==0)|((c.nA>=2)&(c.nA+c.nB>=3)))]
for t,r in u.iterrows():
    k=d[d.tic==t];a=k[k.ph==(1 if r.nA>=r.nB else 2)] if r.n>1 else k;o=k[k.ph==(2 if r.nA>=r.nB else 1)] if r.n>1 else k.iloc[:0]
    if max(k.d)<.003 or (k['T']*24).median()>1.8*r.dur+3: continue
    if len(a)>=2:
        N=np.round((a.c.values-a.c.values[0])/r.Pbest)
        if len(set(N))<2: continue
        p,ep,res=lin(a.c.values,N,np.hypot(a.ec.values,.003));R.append(dict(tic=t,kind='repeats',P=p[1],eP_=ep[1],t0=p[0],depth=a.d.median(),hours=a['T'].median()*24,n=len(a),cycles=len(set(N)),sectors=a.sector.nunique(),rms_min=res.std()*1440,dep2=o.d.median(),phase2=((o.c.iloc[0]-p[0])/p[1])%1 if len(o) else np.nan,n2=len(o)))
    elif r.n==2: R.append(dict(tic=t,kind='one of each',P=np.nan,t0=k.c.iloc[0],depth=k.d.iloc[0],hours=k['T'].iloc[0]*24,n=1,cycles=1,sectors=k.sector.nunique(),dep2=k.d.iloc[1],phase2=((k.c.iloc[1]-k.c.iloc[0])/r.period)%1,n2=1))
    elif r.n==1: R.append(dict(tic=t,kind='one',P=np.nan,t0=k.c.iloc[0],depth=k.d.iloc[0],hours=k['T'].iloc[0]*24,n=1,cycles=1,sectors=1,n2=0))
R=pd.DataFrame(R).set_index('tic');R=R.join(b[['source_id','solution_type','ra','dec','Tmag','g','period','eccentricity','inclination','inclination_error','significance','m1','m2_dark','R1','pe','eP']]);R['sP']=sP.reindex(R.index)
z=pd.read_parquet(W+'ztf.parquet').drop_duplicates('tic').set_index('tic');zz=z[(z.q>25)&(z.q>2*z.ctl)&(z.hit>=2)];R['P_ztf']=zz.P.reindex(R.index);R['ztf_nights']=zz.hit.reindex(R.index)
R['dP']=(R.P-R.period)/R.sP;R.to_parquet(W+'lists.parquet')
n=R[R.eP.isna()];print('catalogued rows found again',(R.eP.notna()&(R.kind=='repeats')).sum(),'| not in the catalogue',n.kind.value_counts().to_dict(),'| of those seen once, repeated by ZTF',(n.kind.ne('repeats')&n.P_ztf.notna()).sum())
