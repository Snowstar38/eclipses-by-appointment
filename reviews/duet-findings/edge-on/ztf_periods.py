"""Does ZTF see the same eclipse again?  Each TESS dip is carried through ZTF's nights on every period Gaia allows.
ztf_periods.py fetch (3 min); ztf_periods.py 1 ; ztf_periods.py 1.137 and 0.871 are the controls, wrong periods"""
import sys,os
if sys.argv[1:]==['fetch']:
    import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../ztf');import pandas as pd

    import ztf_fast as Z
    W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'));c=pd.read_parquet(W+'class.parquet').reset_index();c=c[c.eP.isna()&((c.n<=2)|(c.period>60))&(c.g>11.5)];print(len(c));Z.fetch(c[['source_id','ra','dec']],'edge',2)
    sys.exit()
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import glob,numpy as np,pandas as pd,numba as nb,search as S
W=S.W;c=pd.read_parquet(W+'class.parquet').reset_index();d=pd.read_parquet(W+'dips.parquet').reset_index(drop=True);sP=S.table().set_index('source_id').sP
z=pd.concat([pd.read_parquet(f) for f in glob.glob(''+os.path.expanduser('~')+'/.cache/duet-ztf-giants/edge-*.parquet')]);z=z[z.band.isin(['g','r'])]
@nb.njit(cache=True)
def scan(t,y,s,c0,T,D,P):
    o=np.empty(len(P));n=np.zeros(len(P),np.int64)
    for i in range(len(P)):
        q=0.;m=0
        for j in range(len(t)):
            x=(t[j]-c0)/P[i];x=abs(x-np.round(x))*P[i]
            if x<T*.5:
                e=D*min(1.,(1-2*x/T)/.5);q+=(y[j]**2-(y[j]-e)**2)/s[j]**2
                if x<.3*T: m+=1
        o[i]=q;n[i]=m
    return o,n
R=[];FAC=float(sys.argv[1]) if len(sys.argv)>1 else 1.;OUTP='ztf.parquet' if FAC==1 else 'ztf-wrong%g.parquet'%FAC
for sid,g in z.groupby('source_id'):
    r=c[c.source_id==str(sid)];
    if not len(r): continue
    r=r.iloc[0];k=d[d.tic==r.tic].sort_values('d',ascending=False);a=k.iloc[0];t=[];y=[];s=[]
    for (_,b),h in g.groupby(['obj','band']):
        m=h.mag-h.mag.median();sg=max(1.48*np.median(abs(m)),.008);t.append(h.t.values);y.append(m.values);s.append(np.full(len(h),sg))
    t,y,s=map(np.concatenate,(t,y,s));y=np.clip(y,-3*s,None);D=-2.5*np.log10(1-min(a.d,.7));same=k[abs(np.log(k.d/a.d))<.35];
    P0=r.Pbest if (r.nA>=2 or r.nB>=2) else r.period;w=5*sP[r.source_id];dP=.12*a['T']/((abs(t-a.c)).max()/r.period);G=np.arange(FAC*r.period-w,FAC*r.period+w,dP);G=G[:200000]
    q,n=scan(t,y,s,a.c,a['T'],D,G);i=q.argmax();ctl=[]
    for f in np.linspace(.08,.92,24): q2,_=scan(t,y,s,a.c+f*r.period,a['T'],D,G);ctl.append(q2.max())
    R.append(dict(tic=r.tic,source_id=r.source_id,g=r.g,period=r.period,sP=sP[r.source_id],nrep=max(r.nA,r.nB),n=r.n,d=a.d,T=a['T']*24,N=len(t),P=G[i],q=q[i],hit=n[i],ctl=max(ctl),ctl2=np.sort(ctl)[-3],c0=a.c,trials=len(G),Pbest=r.Pbest))
o=pd.DataFrame(R);o['ok']=(o.q>15)&(o.q>1.5*o.ctl)&(o.hit>=2);o.to_parquet(W+OUTP);print(len(o),o.ok.sum(),'controls passing',((o.ctl>15)&(o.ctl>1.5*np.maximum(o.q,o.ctl2))).sum())
v=o[(o.nrep>=2)&o.ok];print('repeaters: ZTF period vs TESS, in d',(v.P-v.Pbest).describe().to_dict());u=o[(o.nrep<2)&o.ok];print(len(u),'singles gain a period of',(o.nrep<2).sum());print(((u.P-u.period)/u.sP).describe());print(u.sort_values('P').round(3).drop(columns='source_id').to_string())
