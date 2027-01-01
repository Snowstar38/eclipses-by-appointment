"""What the search on Gaia's dates (ondates.py) finds there and at dates moved by parts of a turn.   python3 ondates_chance.py D0.csv D1.csv > ondates-output.txt"""
import sys,pandas as pd,numpy as np
d=pd.concat([pd.read_csv(f) for f in sys.argv[1:]]);d['ok']=(d.ppt2.between(.4*d.ppt,1.8*d.ppt))&(d.bg.abs()<.5*d.ppt)
b=d[d.ok&(d.z>6)].assign(b=lambda x:(x.t/.5).round(),s=lambda x:x.f.str.split('-').str[0].astype(int));cnt=b.groupby(['s','b']).row.nunique().to_dict();d['s']=d.f.str.split('-').str[0].astype(int);d['sh']=[sum(cnt.get((s,round(t/.5)+k),0) for k in(-1,0,1)) for s,t in zip(d.s,d.t)]
d=d[d.ok&(d.sh<=6)&(d['cov']>.6)];SH=(0.,.13,.21,.29,.37,-.13,-.21,-.29)
if __name__=='__main__':
    print(len(d),d[d['shift']==0].row.nunique())
    g=d.groupby(['row','side','shift']).z.agg(['max','size']);
    for c in(6,7,8,10,12,15): print(c,[(s,int((g.xs(s,level='shift')['max']>c).sum())) for s in SH])
    for c in(3.5,4,5,6): print('two or more',c,[(s,int((d[(d['shift']==s)&(d.z>c)].groupby(['row','side']).size()>1).sum())) for s in SH])
