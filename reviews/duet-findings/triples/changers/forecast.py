"""Seasons, depths and next eclipses from every reading close to the best.  python3 forecast.py ROW ... -> forecast.csv, forecast.txt"""
import sys,os,json,numpy as np,pandas as pd,fit3 as F
from datetime import datetime,timedelta
from multiprocessing import Pool
SOLS=json.load(open(F.H+'solutions.json'))
dt=lambda b:(datetime(2014,12,8,12)+timedelta(days=float(b))).strftime('%Y-%m-%d %H:%M')
def path(s,x,y0,y1): m,R,L,o=s.allpass(x,F.T_(y0),F.T_(y1));return o,s.dep(R,L,o),R,L
def one(row):
    Q=SOLS[row];best=Q[0][0];Q=[q for q in Q if q[0]<best+30][:8];s=F.S(row,0);A=[];tn=s.t.mean()
    for c,f,x in Q:
        s=F.S(row,f);x=np.array(x);o,d,R,L=path(s,x,1990,2070);y=F.Y(o[:,0]);r=dict(c=c,f=f,lean=F.lean(x),x=x)
        thr=.005;on=y[d>thr];z=y[(d>thr)&(y>2018.5)&(y<2026.95)];g=np.flatnonzero(np.diff(on)>3);S=[(a,b) for a,b in zip(np.r_[on[0],on[g+1]],np.r_[on[g],on[-1]])] if len(on) else []
        r['season']=next(((a,b) for a,b in S if b>2018.5 and a<2026.95),(np.nan,np.nan));r['back']=next((a for a,b in S if a>max(2026.95,r['season'][1])),np.nan)
        for k,w in(('main',o[:,2]<0),('second',o[:,2]>=0)):
            for yr in(2019,2023,2027,2030,2035): j=w&(abs(y-yr)<.12);r[f'{k}{yr}']=1e3*d[j].max() if j.any() else np.nan
            j=w&(o[:,0]>4408);r[k+'T']=o[j,0][:6];r[k+'D']=1e3*d[j][:6]
        r['top']=1e3*d.max();r['toptime']=y[d.argmax()];A.append(r)
    b=A[0];x=b['x'];m=np.exp(x[:3]);rg=lambda v:(np.nanmin(v),np.nanmax(v)) if np.isfinite(v).any() else (np.nan,np.nan);res,gs,_=s.light(x,True) if len(Q)==1 else F.S(row,Q[0][1]).light(x,True)
    e0=rg(np.array([a['season'][0] for a in A]));e1=rg(np.array([a['season'][1] for a in A]));bk=rg(np.array([a['back'] for a in A]));q=F.cat.loc[row]
    n=min(len(a['mainT']) for a in A);T=np.array([a['mainT'][:min(n,3)] for a in A]);Dp=np.array([a['mainD'][:min(n,3)] for a in A])
    return dict(row=row,tic=int(q.tic),G=q.gaia_g_mag,ra=q.ra_deg,dec=q.dec_deg,tier=q.confidence,P=round(s.P,5),P3=round(float(x[12]),1),chi2=round(float(res@res)),points=len(res),readings=len(A),lean=round(b['lean']),lean_lo=round(min(a['lean'] for a in A)),lean_hi=round(max(a['lean'] for a in A)),m1=round(m[0],2),m2=round(m[1],2),m3=round(m[2],2),begin=round(b['season'][0],1),begin_lo=round(e0[0],1),begin_hi=round(e0[1],1),end=round(b['season'][1],1),end_lo=round(e1[0],1),end_hi=round(e1[1],1),back=round(b['back'],1),back_lo=round(bk[0],1),back_hi=round(bk[1],1),**{f'{k}{y}':round(b[f'{k}{y}'],1) for y in(2019,2023,2027,2030,2035) for k in('main','second')},main2027_lo=round(rg(np.array([a['main2027'] for a in A]))[0],1),main2027_hi=round(rg(np.array([a['main2027'] for a in A]))[1],1),deepest=round(b['top'],0),deepest_year=round(b['toptime'],1),next_main=' '.join(f'{dt(T[0,i])}(+-{1440*np.ptp(T[:,i])/2:.0f}min,{Dp[0,i]:.1f}ppt);' for i in range(T.shape[1])))
if __name__=='__main__':
    R=sys.argv[1:] or list(SOLS)
    with Pool(4) as p: O=p.map(one,R,chunksize=1)
    d=pd.DataFrame(O);d.to_csv(F.H+'forecast.csv',index=False);pd.set_option('display.width',300);print(d[['row','G','P','P3','chi2','points','readings','lean','lean_lo','lean_hi','m1','m2','m3','begin','begin_lo','begin_hi','end','end_lo','end_hi','back','main2019','main2023','main2027','main2027_lo','main2027_hi','main2030','deepest']].to_string(index=False))
