"""How many stars that Gaia says are edge-on do eclipse: due twice while TESS looked against seen repeating"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import pandas as pd,numpy as np
W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'));b=pd.read_parquet(W+'best.parquet');b=b[~b.index.duplicated()].join(pd.read_parquet(W+'cover.parquet').drop_duplicates('tic').set_index('tic'));l=pd.read_parquet(W+'lists.parquet');b['ecl']=b.index.isin(l.index[l.kind=='repeats']);b['any']=b.index.isin(l.index)
b=b[b.cov2.notna()&(b.solution_type=='AstroSpectroSB1')].copy();b['exp']=b.pe*b.cov2;b['exp1']=b.pe*b.cov1
print('AstroSpectroSB1 all: stars',len(b),'due twice',round(b.exp.sum()),'seen repeating',b.ecl.sum(),'| due at all',round(b.exp1.sum()),'seen at all',b['any'].sum())
def T(q,c,B):
    r=q.groupby(pd.cut(q[c],B)).agg(n=('ecl','size'),due=('exp','sum'),seen=('ecl','sum'));r['ratio']=r.seen/r.due;r['err']=np.sqrt(r.seen+1)/r.due;print(c);print(r.round(2).to_string())
T(b,'pe',[.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,1]);T(b,'significance',[0,10,15,20,30,50,1000])
q=b[(b.period<100)&(b.logg>3.8)];T(q,'eccentricity',[0,.05,.1,.15,.25,.4,.6,1])
for n,k in(('round e<.1',q.eccentricity<.1),('e>.15',q.eccentricity>.15)): s=q[k];print(n,round(s.exp.sum(),1),s.ecl.sum(),round(s.ecl.sum()/s.exp.sum(),3),'+-',round(np.sqrt(s.ecl.sum())/s.exp.sum(),3));T(s,'m2_dark',[0,.3,.45,.6,.75,3])
for lo,hi in((10,15),(15,25),(25,50),(50,100)): r,s=[q[k&q.period.between(lo,hi)] for k in(q.eccentricity<.1,q.eccentricity>.15)];print(lo,hi,'round',round(r.ecl.sum()/r.exp.sum(),2),round(r.exp.sum()),'stretched',round(s.ecl.sum()/s.exp.sum(),2),round(s.exp.sum()))
# each round orbit against its three nearest stretched ones in period, a0 over its error, partner mass, chance and temperature
from scipy.spatial import cKDTree
a=pd.read_parquet(W+'sample.parquet');a=a[a.solution_type=='AstroSpectroSB1'].drop_duplicates('source_id').set_index('source_id');q=q[(q.period>10)&(q.cov2>0)].copy();q['sn']=(a.a0_mas/a.a0_mas_error).reindex(q.source_id).values
F=lambda x:np.c_[np.log(x.period)/.25,np.log(x.sn)/.2,x.m2_dark/.08,x.pe/.1,x.teff/200];q=q[np.isfinite(F(q)).all(1)];r,s=q[q.eccentricity<.1],q[q.eccentricity>.15];i=cKDTree(F(s)).query(F(r),k=3)[1]
print('10-100 d: round',r.ecl.sum(),'of',round(r.exp.sum(),1),'=',round(r.ecl.sum()/r.exp.sum(),2),'| stretched ones like them',round(s.ecl.values[i].sum()/s.exp.values[i].sum(),2))
for n,k in(('a0 over 25 errors',r.sn>25),('significance over 30',r.significance>30)): print('  round,',n,r.ecl[k].sum(),'of',round(r.exp[k].sum(),1))
