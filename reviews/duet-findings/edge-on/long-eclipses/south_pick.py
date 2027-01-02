"""south: dips worth an eye, one sheet entry a star"""
import numpy as np,pandas as pd,os
C=os.path.expanduser('~/.cache/duet-southgiant/');q=pd.read_csv(C+'rows.csv').drop_duplicates('row_id').set_index('row_id');d=pd.concat([pd.read_csv('N0.csv'),pd.read_csv('N1.csv')],ignore_index=True)
for c,k in(('period','period'),('pe','period_error'),('dur','durA_h'),('p','p'),('g','g'),('ruwe','ruwe')):
    d[c]=d.row.map(q[k]) if k in q else np.nan
d['rise']=d.f.map(str)+d.row;rs=d[d.sign<0].groupby('row').sn.max();d['rise']=d.row.map(rs).fillna(5);p=d[d.sign==1].copy()
b=p[p.sn>10].assign(b=lambda x:(x.t/.5).round()).groupby(['f','b']).row.nunique().to_dict();p['sh']=[sum(b.get((s,round(t/.5)+k),0) for k in(-1,0,1))-int(sn>10) for s,t,sn in zip(p.f,p.t,p.sn)]
ok=p.d26.between(.4*p.ppt,1.8*p.ppt)&(p['cov']>.55)&(p.sh<=2)
A=ok&(p.sn>12)&(p.sn>1.3*p.rise)
# repeats at whole numbers of Gaia's turns, and the same at wrong periods
def rep(f):
    K=set()
    for r,g in p[ok&(p.sn>7)].groupby('row'):
        if len(g)<2: continue
        P=q.period[r]*f;s=.0015*P;t,w,y=g.t.values,g.w.values,g.ppt.values
        for i in range(len(g)):
            for j in range(i+1,len(g)):
                x=abs(t[i]-t[j]);n=round(x/P)
                if n>0 and abs(x-n*P)<min(.3*max(w[i],w[j])/24+n*s,.04*P) and .6<y[i]/y[j]<1.6 and .5<w[i]/w[j]<2: K|={g.index[i],g.index[j]}
    return K
R=rep(1.);print('A',p[A].row.nunique(),'repeats',p.loc[list(R)].row.nunique(),'at wrong periods',[p.loc[list(rep(f))].row.nunique() for f in(.93,1.07,1.11,.89)])
u=p[A|p.index.isin(R)].copy();u['rep']=u.index.isin(R);u['how']=np.where(A[u.index],'A','')+np.where(u.rep,'R','');u=u.sort_values('sn',ascending=False);u['n']=u.groupby('row').f.transform('nunique');u.to_csv('look-all.csv',index=False)
o=u.drop_duplicates('row').reset_index(drop=True);o['k']=o.index;o['turn']=0.;o.to_csv('look.csv',index=False);print(len(o),o.how.value_counts().to_dict(),o.sn.describe().round(1).to_dict())
