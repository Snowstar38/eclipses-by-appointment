"""Hidden pairs listed at half their true period: two like stars eclipse each other in turn, half an orbit apart, and pass for one eclipse twice as often.
Of the pairs with one kind of eclipse, every second eclipse (pull/times.csv.gz, times-fainter.csv.gz, times-new.csv.gz) is set against the ones between: in depth, sector by sector, and in time.  Control: the same with the eclipses of the pairs whose second kind is known, where every second one is the same eclipse.
python3 twins.py  (20 s) -> twins.csv, twins-output.txt"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H];import numpy as np,pandas as pd,photometry as F
h=pd.concat([pd.read_csv(H+'../../../'+x+'/host-stars.csv',low_memory=False) for x in('2026-12-28-hidden-pairs','2026-12-28-more-hidden-pairs','2026-12-29-fainter-pairs')]).drop_duplicates('tic').set_index('tic')
T=pd.concat([pd.read_csv(H+f) for f in('../pull/times.csv.gz','times-fainter.csv.gz','times-new.csv.gz')]);T=T[(T.second==0)&(T.err_d<.02)]
def one(g):
    D,E,t,e=[],[],[],[];C=[]
    for s,q in g.groupby('sector'):
        k=(q.cycle%2==0).values;d=q.depth.values;b=np.median(d);k_=abs(d-b)<.6*abs(b)+.003;q=q[k_];k=k[k_];d=d[k_]
        if k.sum()<3 or (~k).sum()<3: continue
        r=1.4826*np.median(np.r_[abs(d[k]-np.median(d[k])),abs(d[~k]-np.median(d[~k]))]);v=r*np.sqrt(1/k.sum()+1/(~k).sum())*1.15;D.append((d[k].mean()-d[~k].mean())/d.mean());E.append(max(v,.002*d.mean())/d.mean())
        X=np.c_[np.ones(len(q)),q.cycle-q.cycle.mean(),np.where(k,.5,-.5)];w=1/np.hypot(q.err_d.values,.3/1440);y=q.btjd.values-q.btjd.mean()
        for _ in range(4): c=np.linalg.lstsq(X*w[:,None],y*w,rcond=None)[0];z=(y-X@c)*w;w=w/np.sqrt(1+(z/3)**2)**.5
        cv=np.linalg.pinv((X*w[:,None]).T@(X*w[:,None]));t.append(c[2]*1440);e.append(np.sqrt(cv[2,2]*max(1,np.median(z**2)/.455))*1440)
    if not D: return None
    D,E,t,e=map(np.array,(D,E,t,e));f=lambda a,s:((a/s**2).sum()/(s**-2.).sum(),(s**-2.).sum()**-.5*max(1,np.sqrt(((a-(a/s**2).sum()/(s**-2.).sum())**2/s**2).sum()/max(len(a)-1,1))))
    a,b=f(D,E),f(t,e);return dict(sectors=len(D),events=len(g),depth_diff=a[0],depth_err=a[1],late_min=b[0],late_err=b[1])
O=[]
for tic,g in T.groupby('tic'):
    r=one(g)
    if r and tic in h.index: q=h.loc[tic];O.append(dict(review_id=q.review_id,tic=tic,tier=q.tier,period_d=q.period_days,depth_ppt=q.depth_ppt,second_ppt=q.secondary_depth_ppt,duration_h=q.duration_h,**r))
x=pd.DataFrame(O);x['z_depth']=x.depth_diff/x.depth_err;x['z_time']=x.late_min/x.late_err;x['one_kind']=x.second_ppt.isna()|(x.second_ppt<.02*x.depth_ppt);x['twins']=x.one_kind&((x.z_depth.abs()>5)|(x.z_time.abs()>5))
x.round(4).sort_values(['twins','z_depth'],key=lambda v:v.abs() if v.name=='z_depth' else v,ascending=False).to_csv(H+'twins.csv',index=False,lineterminator='\n')
S=[f'{len(x)} pairs with even and odd eclipses timed; {x.one_kind.sum()} with one kind of eclipse, {(~x.one_kind).sum()} with two (the control)']
for nm,v in(('one kind',x[x.one_kind]),('control',x[~x.one_kind])): S.append(f'{nm}: every second eclipse differs in depth by 5 sigma in {(v.z_depth.abs()>5).sum()}, in time in {(v.z_time.abs()>5).sum()}, either {((v.z_depth.abs()>5)|(v.z_time.abs()>5)).sum()} of {len(v)}; by 4: {((v.z_depth.abs()>4)|(v.z_time.abs()>4)).sum()}; robust widths {1.4826*v.z_depth.abs().median():.2f} {1.4826*v.z_time.abs().median():.2f}')
pd.set_option('display.width',220);S.append(x[x.twins].sort_values('z_depth',key=abs,ascending=False)[['review_id','tic','tier','period_d','depth_ppt','sectors','events','depth_diff','depth_err','z_depth','late_min','late_err','z_time']].round(3).to_string(index=False));print('\n'.join(S));open(H+'twins-output.txt','w').write('\n'.join(S)+'\n')
