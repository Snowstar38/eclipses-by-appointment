"""The gap between primary and secondary eclipse in K2 (2014-2018) and in TESS (2020-2025): does it move as relativity turns the orbit?  Gaps are clock-free. The rates foretold are those of timing/orbits-turning/turning.csv (relativity plus tides, minutes a year).
Run from the repository root:  python3 reviews/duet-findings/k2/turning.py > reviews/duet-findings/k2/turning-output.txt   (writes turning.csv)"""
import os,numpy as np,pandas as pd
D=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(D+'/events.csv');d=d[d.err_min.notna()];TP=pd.read_csv(D+'/../timing/orbits-turning/turning.csv').drop_duplicates('row_id').set_index('row_id');PE=pd.read_csv(D+'/periods.csv');PE=PE[PE.kind=='pri'].set_index('row_id').P
def good(x): m=x.depth.median();x=x[(x.depth>.75*m)&(x.depth<1.3*m)&(x.err_min<4*x.err_min.median())];return x
def mean(y,e):
    m=np.median(y);k=np.abs(y-m)<=max(5*1.4826*np.median(np.abs(y-m)),4*np.median(e),.5);y,e=y[k],e[k];w=1/e**2;u=(w*y).sum()/w.sum();return u,w.sum()**-.5*max(1,np.sqrt((w*(y-u)**2).sum()/max(len(y)-1,1)))
O=[]
for r,g in d.groupby('row_id'):
    P=PE.get(r,np.nan);P=P if P==P else g.P0.iloc[0];o=[]
    for s,x in g.groupby('seg'):
        a,b=good(x[x.kind=='pri']),good(x[x.kind=='sec'])
        if not len(a) or not len(b): continue
        t0=a.btjd.iloc[0];f=lambda q:((q.btjd-t0+P/2)%P-P/2).values*1440;pa,ea=mean(f(a),np.hypot(a.err_min.values,.2));pb,eb=mean(((b.btjd-t0-pa/1440)%P).values*1440,np.hypot(b.err_min.values,.2));o.append((s[0]=='c',np.r_[a.btjd,b.btjd].mean(),pb,np.hypot(ea,eb)))
    if not any(q[0] for q in o) or all(q[0] for q in o): continue
    t,y,e=np.array([q[1:] for q in o]).T;t=t/365.25;w=1/e**2;tm=(w*t).sum()/w.sum();S=(w*(t-tm)**2).sum();b=(w*(t-tm)*y).sum()/S;c=(w*(y-(w*y).sum()/w.sum()-b*(t-tm))**2).sum();se=S**-.5*max(1,np.sqrt(c/max(len(y)-2,1)))
    p=TP.loc[r] if r in TP.index else None;O.append(dict(row_id=r,P=P,phase=y[-1]/1440/P,n=len(y),span_yr=np.ptp(t),rate=b,rate_e=se,foretold=np.nan if p is None else p.pred,tide=np.nan if p is None else p.pred_tide,e=np.nan if p is None else p.e))
o=pd.DataFrame(O);o.round(5).to_csv(D+'/turning.csv',index=False,lineterminator='\n');print(o.round(4).to_string())
q=o[o.foretold.notna()&(o.rate_e<.6)&(o.row_id!='R1692')&(o.row_id!='R1026')];w=1/q.rate_e**2;p=q.foretold;k=(w*p*q.rate).sum()/(w*p*p).sum();print('%d rows; size of the turning over the foretold: %.2f +- %.2f; chi2 %.1f with it, %.1f with none'%(len(q),k,(w*p*p).sum()**-.5,(w*(q.rate-p)**2).sum(),(w*q.rate**2).sum()))
