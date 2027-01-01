"""The same for the giants -> s2g.csv.   candidates_giants.py G0.csv G1.csv"""
import sys,os,numpy as np,pandas as pd
R=os.path.dirname(os.path.abspath(__file__))+'/../../';C=os.path.expanduser(os.environ.get('MINE','~/.cache/duet-giantlight/'));OUT=os.environ.get('TO','')
q=pd.read_csv(C+'rows.csv').set_index('row_id');f=pd.read_csv(R+'faint-giants/wide-giants-found.csv');fs=dict(zip(f.source_id,f.grade));old=set()
import glob
for x in glob.glob(R+'faint-giants/*.csv')+glob.glob(R+'faint-giants/pairs/*.csv')+[R+'../../catalogue/systems-table.csv',R+'edge-on/eclipsers.csv']:
    b=os.path.basename(x)
    if any(k in b for k in('giant-eclipse-fits','giant-eclipsers','close-giants-eclipsers','systems-table','eclipsers','pairs','hidden','giant-tess-search-vetting')):
        d=pd.read_csv(x,low_memory=False);c=next((k for k in('source_id','gaia_dr4','gaia_dr3_source_id') if k in d),None)
        if c: old|=set(pd.to_numeric(d[c],errors='coerce').dropna().astype('int64'))
d=pd.concat([pd.read_csv(x) for x in sys.argv[1:]],ignore_index=True);d['sid']=d.row.str[1:].astype('int64')
def ph(e,w,k):
    nu=(np.pi/2 if k=='A' else 1.5*np.pi)-np.radians(w);E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return ((E-e*np.sin(E))/2/np.pi)%1
def near(r,t):
    a=q.loc[r];b=(9e9,0,'')
    for k in'AB':
        T=a.t_periastron+2457936.875-2457000+ph(a.eccentricity,a.arg_periastron,k)*a.period;n=round((t-T)/a.period);x=t-T-n*a.period;s=np.hypot(n*np.nan_to_num(a.period_error,nan=.001*a.period),min(np.nan_to_num(a.t_periastron_error,nan=.1*a.period),.1*a.period)+.01*a.period)
        if abs(x)<abs(b[0]): b=(x,x/s,k)
    return b
v=[near(r,t) for r,t in zip(d.row,d.t)];d['off'],d['z'],d['side']=[[x[i] for x in v] for i in range(3)];d['period']=d.row.map(q.period);d['turn']=d.off/d.period
for c,k in(('dur','durA_h'),('R1','R1'),('p','p'),('g','g'),('k1','k1'),('ecc','eccentricity')): d[c]=d.row.map(q[k])
d['rise']=d.row.map(d[d.sign<0].groupby('row').sn.max()).fillna(5);p=d[d.sign==1].copy();p['known']=[('found:'+str(fs[s])) if s in fs else ('old' if s in old else '') for s in p.sid];p.to_csv(OUT+'candg.csv',index=False)
b=p[p.sn>12].assign(b=lambda x:(x.t/.5).round()).groupby(['s','b']).row.nunique().to_dict();p['sh']=[sum(b.get((s,round(t/.5)+k),0) for k in(-1,0,1))-int(sn>12) for s,t,sn in zip(p.s,p.t,p.sn)]
ok=p.d26.between(.4*p.ppt,1.8*p.ppt)&(p['sh']<=3)
A=ok&(p.sn>15)&(p.sn>1.5*p.rise)&(p['cov']>.6)
def Bf(c,lo=7,ri=1.2): return ok&c&(p.sn>lo)&(p.sn>ri*p.rise)&p.w.between(.25*p.dur,1.5*p.dur)
B=Bf((p.turn.abs()<.04)&(p.off.abs()<12));D=Bf((p.turn.abs()-.15).abs()<.02)
for n,m in(('A',A),('B',B),('control for B',D)):
    u=p[m];print(n,len(u),u.row.nunique(),'unknown stars',u[u.known==''].row.nunique(),'on date known/unknown',*[np.round(float((v.turn.abs()<.04).mean()),2) if len(v) else None for v in(u[u.known!=''],u[u.known==''])])
u=p[(A|B)];u=u.assign(cls=np.where(A[u.index],'A','B'));un=u[u.known==''].copy();un['k']=un.groupby('row').sn.transform('max');un=un.sort_values(['k','row','t'],ascending=[False,True,True]);un.to_csv(OUT+'s2g.csv',index=False);print(un.row.nunique(),len(un))
pd.set_option('display.width',250);print(un.head(40)[['row','g','s','t','w','dur','ppt','sn','turn','z','side','period','R1','rise']].round(3).to_string())
