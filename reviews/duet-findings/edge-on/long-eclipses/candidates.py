"""Dips of longfit.py that stand clear of the star's own rises and of other stars' faults, beside Gaia's dates and the lists at hand -> s2.csv, for sheet.py and the eye.   candidates.py L0.csv L1.csv"""
import sys,os,glob,numpy as np,pandas as pd
R=os.path.dirname(os.path.abspath(__file__))+'/../../';C=os.path.expanduser('~/.cache/duet-longlight/')
q=pd.read_csv(C+'rows.csv').set_index('row_id');d=pd.concat([pd.read_csv(f) for f in sys.argv[1:]],ignore_index=True)
K={}
for f in glob.glob(R+'edge-on/**/*.csv',recursive=True)+glob.glob(R+'circumbinary/edge-on-stars/*.csv')+glob.glob(R+'triples/**/*.csv',recursive=True)+glob.glob(R+'faint-giants/**/*.csv',recursive=True)+glob.glob(R+'masses/**/*.csv',recursive=True)+[R+'../../catalogue/systems-table.csv']:
    b=os.path.basename(f)
    if b in('uv-output.txt','outcomes.csv','rows.csv') or 'uv-' in b: continue
    try: c=next((x for x in pd.read_csv(f,nrows=0).columns if x.lower() in('tic','tic_id')),None)
    except Exception: continue
    if c:
        for t in pd.to_numeric(pd.read_csv(f,usecols=[c],low_memory=False)[c],errors='coerce').dropna().astype(int).unique(): K.setdefault(t,set()).add(b)
def near(r,t):
    a=q.loc[r];b=(9e9,0,'')
    for nm in('conj_a_btjd','conj_b_btjd'):
        n=round((t-a[nm])/a.period);x=t-a[nm]-n*a.period;s=np.hypot(n*a.period_error,min(a.t_periastron_error,.1*a.period)+.01*a.period)
        if abs(x)<abs(b[0]): b=(x,x/s,nm[5])
    return b
d['tic']=d.row.str[1:].astype(int);v=[near(r,t) for r,t in zip(d.row,d.t)];d['off'],d['z'],d['side']=[[x[i] for x in v] for i in range(3)];d['turn']=d.off/d.row.map(q.period)
for c in('period','dur','R','m2_dark','outcome','significance'): d[c]=d.row.map(q[c])
rise=d[d.sign<0].groupby('row').sn.max();d['rise']=d.row.map(rise).fillna(5)
p=d[d.sign==1].copy();bn=p.assign(b=(p.t/.5).round()).groupby(['s','b']).size().to_dict();p['sh']=[sum(bn.get((s,round(t/.5)+k),0) for k in(-1,0,1))-1 for s,t in zip(p.s,p.t)]
p['known']=[';'.join(sorted(K.get(t,[])))[:60] for t in p.tic]
p.to_csv('cand.csv',index=False)
p=pd.read_csv('cand.csv');p['known']=p.known.fillna('')
b=p[p.sn>12].assign(b=lambda x:(x.t/.5).round()).groupby(['s','b']).row.nunique().to_dict();p['sh']=[sum(b.get((s,round(t/.5)+k),0) for k in(-1,0,1))-int(sn>12) for s,t,sn in zip(p.s,p.t,p.sn)]
ok=p.d26.between(.45*p.ppt,1.7*p.ppt)&(p['sh']<=3)
A=ok&(p.sn>15)&(p.sn>1.5*p.rise)&(p['cov']>.6)
def Bf(c): return ok&c&(p.sn>7)&(p.sn>1.2*p.rise)&p.w.between(.3*p.dur,1.8*p.dur)
B=Bf((p.turn.abs()<.04)&(p.off.abs()<12))
for n,m in(('A',A),('B',B)):
    u=p[m];print(n,len(u),u.row.nunique(),'unknown stars',u[u.known==''].row.nunique(),'on date',(u.turn.abs()<.04).mean().round(2),(u[u.known==''].turn.abs()<.04).mean().round(2))
u=p[(A|B)];u=u.assign(cls=np.where(A[u.index],'A','B'));un=u[u.known==''].copy();un['k']=un.groupby('row').sn.transform('max');un=un.sort_values(['k','row','t'],ascending=[False,True,True]);print(un.row.nunique(),len(un))
C=Bf((p.turn.abs()-.15).abs()<.02)&~A;print('control same width, B-only:',p[C].row.nunique(),'B only',p[B&~A].row.nunique())
un.to_csv('s2.csv',index=False);print(u[u.known!=''].known.str[:40].value_counts().head(5))
