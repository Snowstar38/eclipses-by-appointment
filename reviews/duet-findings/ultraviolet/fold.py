"""Brightness of each star in each visit against its neighbours in the same visits, folded on the reviews' clocks.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/fold.py   (after reduce.py; writes fold.parquet)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,numpy as np,pandas as pd,sys
pass; D=(F+'/infrared/')
v=pd.read_parquet(O+'red.parquet'); c=pd.read_parquet(O+'comps.parquet')
v=v[(v.sec>30)&(v.off<.58)&(v.edge_n==0)&np.isfinite(v.net_n)&(v.net_n>30)].sort_values('sep').drop_duplicates(['row','eclipse'])
n=v.groupby('row').eclipse.transform('nunique'); print(len(v),'clean visits',v.row.nunique(),'stars;',(n>1).sum(),'visits of',v[n>1].row.nunique(),'stars seen twice or more')
c=c.drop_duplicates(['row','eclipse','ra','dec']); C=dict(tuple(c.groupby('row')))
R=[]
for r,g in v[n>1].groupby('row'):
    k=C.get(r); E=g.eclipse.values
    if k is None: continue
    k=k[k.eclipse.isin(E)]; ra0,de0=g.ra.mean(),g.dec.mean(); x=((k.ra-ra0+180)%360-180)*np.cos(np.radians(de0))*3600; y=(k.dec-de0)*3600
    # link comparison stars by position (4")
    L=[]; X=np.c_[x,y]; lab=np.full(len(k),-1); cen=[]
    from scipy.spatial import cKDTree
    t=cKDTree(X); 
    for i in np.argsort(-k.net.values):
        if lab[i]<0: j=[q for q in t.query_ball_point(X[i],4) if lab[q]<0]; lab[j]=len(cen); cen.append(i)
    k=k.assign(lab=lab,d=np.hypot(x,y)); k=k[k.d>15].drop_duplicates(['lab','eclipse']); M=k.pivot(index='lab',columns='eclipse',values='net').reindex(columns=E)
    s=np.log(M); w=1/(1/M+.03**2)            # Poisson and 3% flat-field scatter
    z=pd.Series(np.log(g.sec.values),index=E); zn=pd.Series(0.,index=E); ze=pd.Series(np.nan,index=E)
    s=s[(s.notna().sum(axis=1)>=2)]; w=w.loc[s.index].where(s.notna())
    if len(s)<3: continue
    for it in range(12):
        m=((s-z)*w).sum(axis=1)/w.sum(axis=1); res=(s-z).sub(m,axis=0); w2=w.where(res.abs()*np.sqrt(w)<4)
        dz=(res*w2).sum()/w2.sum(); z=z+dz.fillna(0); zn=w2.notna().sum(); 
        rm=res*np.sqrt(w)
    ze=1/np.sqrt(w2.sum())
    o=g.set_index('eclipse'); f=np.log(o.net_n)-z.reindex(o.index)
    for e in o.index: R.append(dict(row=r,eclipse=e,btjd=o.btjd[e],sec=o.sec[e],off=o.off[e],net=o.net_n[e],lf=f[e],lfe=np.hypot(o.err_n[e]/o.net_n[e],np.nan_to_num(ze.get(e,np.nan),nan=.2)),ncomp=int(zn.get(e,0)),netf=o.net_f[e],errf=o.err_f[e],x=o.xcenter[e],y=o.ycenter[e]))
d=pd.DataFrame(R); q=pd.read_csv(D+'neo-clock.csv').set_index('row_id'); h=pd.read_csv(D+'shape-depth.csv').drop_duplicates('row_id').set_index('row_id'); j=pd.read_csv(D+'joint-period.csv'); print(j.columns.tolist())
import sys; sys.path.insert(0,D+'../second-eclipsers'); pass; import search as Z
cat=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id'); Ep=Z.ephem()
def num(s):
    import re; a=[float(q) for q in re.findall(r'[\d.]+',str(s).replace('–',' '))] if str(s)!='nan' else []; return np.mean(a) if a else np.nan
for a in('P','T0','T','dep','sp','ds'): d[a]=np.nan
for r,g in d.groupby('row'):
    tic=num(cat.tic[r]); e=Ep.get(int(tic)) if tic==tic else None
    if e is None: continue
    P,T0,T,sp=e; T=num(cat.primary_duration_h[r]) or T; dep=num(cat.primary_depth_ppt[r]); ds=num(cat.secondary_depth_ppt[r])
    if r in h.index: 
        if h['T_p'][r]==h['T_p'][r]: T=h['T_p'][r]; dep=h.dp[r]*1e3; ds=h.ds[r]*1e3
        sp=h.sp[r] if h.sp[r]==h.sp[r] else sp
    d.loc[g.index,['P','T0','T','dep','sp','ds']]=[P,T0,T,dep,sp,ds]
d['x_h']=(((d.btjd-d.T0)/d.P+.5)%1-.5)*d.P*24; d['xs_h']=(((d.btjd-d.T0)/d.P-d.sp+.5)%1-.5)*d.P*24
d.to_parquet(O+'fold.parquet'); print(len(d),d.row.nunique()); print(d[['lfe','ncomp','sec','net']].describe().round(3).to_string())
