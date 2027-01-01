"""The dips of long.py that stand clear of the star's rises and of other stars' faults -> long-dips-kept.csv.   python3 long_pick.py C0.csv C1.csv"""
import sys,pandas as pd,numpy as np
d=pd.concat([pd.read_csv(x) for x in sys.argv[1:]],ignore_index=True);rise=d[d.sign<0].groupby('row').sn.max();d['rise']=d.row.map(rise).fillna(6);p=d[d.sign==1].copy()
b=p[p.sn>12].assign(b=lambda x:(x.t/.5).round()).groupby(['s','b']).row.nunique().to_dict();p['sh']=[sum(b.get((s,round(t/.5)+k),0) for k in(-1,0,1))-int(sn>12) for s,t,sn in zip(p.s,p.t,p.sn)]
k=p[(p.sn>13)&(p.sn>1.5*p.rise)&p.d26.between(.4*p.ppt,1.8*p.ppt)&(p['sh']<=3)&(p['cov']>.55)&(p.phase.abs()*p.Puse>p.w/48+.2)].copy()
k['n']=k.groupby('row').row.transform('size');k['dph']=k.groupby('row').phase.transform(lambda v:np.ptp(np.mod(v,1)) if len(v)>1 else np.nan)
k.sort_values('sn',ascending=False).to_csv('long-dips-kept.csv',index=False);print(len(p),len(k),k.row.nunique())
