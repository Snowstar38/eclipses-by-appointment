"""The rows of switch-sweep-all.csv.gz whose eclipses are on in one stretch of time and off in another (a trend, not a bad sector): sectors sorted in time are split at the best place into
a stretch with eclipses and one without (or with under 45% of the depth), each of two events or more, and every sector must sit on its own side.
Run from the repository root: python3 reviews/duet-findings/triples/switch_sweep_pick.py > reviews/duet-findings/triples/switch-sweep-output.txt"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(os.path.join(H,'switch-sweep-all.csv.gz'));cat=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id')
d=d[(d.cover>.6)&d.err_ppt.notna()&(d.err_ppt>0)];F=[]
for (r,k),g in d.groupby(['row_id','kind']):
    g=g.sort_values('btjd');n=len(g)
    if n<2: continue
    dep,e=g.depth_ppt.to_numpy(),np.hypot(g.err_ppt.to_numpy(),.3);nul=g.null_ppt.clip(lower=0).to_numpy();ev=g.events.to_numpy();best=None
    for i in range(1,n):
        for on,off in ((slice(0,i),slice(i,n)),(slice(i,n),slice(0,i))):
            if ev[on].sum()<2 or ev[off].sum()<2: continue
            a=np.average(dep[on],weights=ev[on]);b=np.average(dep[off],weights=ev[off]);ea=max(np.sqrt(np.average(e[on]**2,weights=ev[on])/len(ev[on])),.05*a);eb=np.sqrt(np.average(e[off]**2,weights=ev[off])/len(ev[off]))
            z=(a-b)/np.hypot(ea,eb)
            if b<.5*a and np.mean(dep[on]>.6*a)>=.8 and np.mean(dep[off]<.6*a)>=.8 and a-nul[on].mean()>5*e[on].mean() and (best is None or z>best[0]): best=(z,a,b,'off later' if on.start==0 else 'on later',i)
    if best and best[0]>5:
        t=pd.to_numeric(pd.Series([cat.primary_depth_ppt.get(r) if k=='P' else cat.secondary_depth_ppt.get(r)]),errors='coerce')[0]
        F.append((r,k,cat.eclipse_period_d.get(r),t,best[1],best[2],best[0],best[3],' '.join(f'{int(s)}({y:.1f}):{x:.0f}+-{q:.0f}x{int(v)}' for s,y,x,q,v in zip(g.sector,g.year,dep,e,ev))[:420]))
f=pd.DataFrame(F,columns='row_id kind P table on off z when sectors'.split()).sort_values('z',ascending=False)
f=f[(f.on>4)&~((f.table>0)&((f.on>4*f.table)|(f.on<.3*f.table)))]
print(d.row_id.nunique(),'rows measured in two or more sectors or one;',len(f),'on-off splits in',f.row_id.nunique(),'rows')
for q in f.itertuples(): print(f'{q.row_id} {q.kind} P {q.P:.3f} table {q.table:.0f}  {q.on:.0f} -> {q.off:.0f} ppt ({q.when}, {q.z:.0f})  {q.sectors}')
