"""The visits that the reviews' clocks put in or within 0.7 h of an eclipse over 25 ppt deep.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/pick.py   (after reduce.py; writes pick.txt)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,numpy as np,pandas as pd
d=pd.read_parquet((O+'red.parquet')); f=pd.read_parquet((O+'fold.parquet'))
import sys; D=RT+'/'; sys.path.insert(0,D+'reviews/duet-findings/second-eclipsers'); os.chdir(D); import search as Z,re
cat=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id'); h=pd.read_csv('reviews/duet-findings/infrared/shape-depth.csv').drop_duplicates('row_id').set_index('row_id'); Ep=Z.ephem()
def num(s): a=[float(q) for q in re.findall(r'[\d.]+',str(s).replace('–',' '))] if str(s)!='nan' else []; return np.mean(a) if a else np.nan
R=[]
for r in d[(d.sec>30)&(d.off<.61)].sort_values('sep').drop_duplicates(['row','eclipse']).itertuples():
    e=Ep.get(int(num(cat.tic[r.row]))) if num(cat.tic[r.row])==num(cat.tic[r.row]) else None
    if e is None: continue
    P,T0,T,sp=e; T=num(cat.primary_duration_h[r.row]) or T; dp=num(cat.primary_depth_ppt[r.row]); ds=num(cat.secondary_depth_ppt[r.row])
    if r.row in h.index:
        if h['T_p'][r.row]==h['T_p'][r.row]: T=h['T_p'][r.row]
        if h.sp[r.row]==h.sp[r.row]: sp=h.sp[r.row]
    if not T==T or T<=0: T=5
    x=(((r.btjd-T0)/P+.5)%1-.5)*P*24; xs=(((r.btjd-T0)/P-sp+.5)%1-.5)*P*24
    R.append(dict(row=r.row,eclipse=r.eclipse,btjd=r.btjd,cps=r.net_n/r.sec,P=P,x=x,xs=xs,T=T,dp=dp,ds=ds,edge=r.edge_n,off=r.off))
q=pd.DataFrame(R); q.to_parquet((O+'pred.parquet')); a=(q['x'].abs()<q['T']/2+.7)&(q.dp>25); b=(q['xs'].abs()<q['T']/2+.7)&(q.ds>25)
k=q[a|b].sort_values('dp',ascending=False); print(len(q),len(k)); print(k.round(3).to_string(index=False))
open((O+'pick.txt'),'w').write(' '.join(f'{r.row}:{r.eclipse}' for r in k[k.cps<300].itertuples()))
