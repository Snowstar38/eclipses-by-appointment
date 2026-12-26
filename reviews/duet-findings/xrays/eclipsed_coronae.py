"""Does the X-ray glow dim when the cooler or the hotter star is covered?  eROSITA sweeps over a star every 4 hours for a day or more; each sweep is one short look at a known orbital phase.
fetch: for each source of detected.csv, the photons (0.2-2.3 keV) in 40 arcsec per sweep, with everything else inside 15 arcmin (sources cut) as the measure of exposure -> sweeps.csv
fold : the looks inside an eclipse against the same star's looks outside, all stars together, and with the phases turned round at random.
flares: every look against the same star's other looks.
Run from the repository root:  python3 reviews/duet-findings/xrays/eclipsed_coronae.py fetch|fold|flares"""
import os,sys,io,re,gzip,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from counts import get,B,Q
from astropy.io import fits;from astropy.time import Time;from multiprocessing import Pool
def one(a):
    n,S=a;O=[]
    try:
        r,d=n[:3],n[3:];k=f'{Q}{d}/{r}/';pre=re.search(r'EXP_010/(\w\w)01_',get(B+f'?list-type=2&max-keys=20&prefix={k}EXP_010/').decode()).group(1)
        e=fits.open(io.BytesIO(gzip.decompress(get(B+k+f'EXP_010/{pre}01_{n}_020_EventList_c010.fits.gz'))))[1].data;m=(e['PI']>200)&(e['PI']<2300);R,D,T=(np.asarray(e[c][m],float) for c in('RA','DEC','TIME'))
    except Exception as x: print(n,repr(x)[:80],flush=True);return O
    for i,ra,de in S:
        x=(R-ra)*np.cos(np.radians(de))*3600;y=(D-de)*3600;z=np.hypot(x,y);w=z<900;t=T[w];zz=z[w];xx=x[w];yy=y[w]
        h,_,_=np.histogram2d(xx,yy,bins=30,range=[[-900,900]]*2);bad=h>np.median(h)+5*np.sqrt(np.median(h)+1);ix=np.clip(((xx+900)//60).astype(int),0,29);iy=np.clip(((yy+900)//60).astype(int),0,29);ok=~bad[ix,iy]&(zz>80);src=zz<40
        o=np.argsort(t);t,ok,src=t[o],ok[o],src[o];g=np.cumsum(np.r_[0,np.diff(t)>3000])
        for j in range(g[-1]+1): q=g==j;s_=q&src;tt=t[s_].mean() if s_.sum()>2 else np.median(t[q]);O.append((i,n,round(tt,1),int(s_.sum()),int((q&ok).sum())))
    return O
if __name__=='__main__' and sys.argv[1]=='fetch':
    d=pd.read_csv(H+'/detected.csv');c=pd.read_csv(H+'/counts.csv',dtype=dict(tile=str)).set_index('row_id');s=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id');G={}
    for i in d.row_id: G.setdefault(c.tile[i].zfill(6),[]).append((i,s.ra_deg[i],s.dec_deg[i]))
    with Pool(8) as p: R=p.map(one,sorted(G.items()),chunksize=1)
    pd.DataFrame([x for r in R for x in r],columns=['row_id','tile','time','n','field']).sort_values(['row_id','time']).to_csv(H+'/sweeps.csv',index=False,lineterminator='\n')
if __name__=='__main__' and sys.argv[1]=='fold':
    v=pd.read_csv(H+'/sweeps.csv');v=v[v.field>=20];U=H+'/../';c=pd.read_csv(H+'/counts.csv').set_index('row_id')
    v['btjd']=Time(51543.875+v.time/86400,format='mjd',scale='tt').tdb.jd-2457000;D=pd.read_csv(H+'/detected.csv').set_index('row_id');s=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id');s[['primary_duration_h','primary_depth_ppt','secondary_depth_ppt','gaia_eccentricity']]=s[['primary_duration_h','primary_depth_ppt','secondary_depth_ppt','gaia_eccentricity']].apply(pd.to_numeric,errors='coerce')
    E={}
    for f,cols in(('masses/beaming/sweep-all.csv','P T0'),('masses/oscillations/giants.csv','P T0'),('masses/giants/sample.csv','P T0'),('masses/companions/companions.csv','P T0'),('timing/light-travel/sample.csv','P T0'),('timing/orbits-turning/stars.csv','P T0'),('masses/both-stars/clocks.csv','P T0')):
        for q in pd.read_csv(U+f).itertuples(): E[q.row_id]=(q.P,q.T0)
    ps={q.row_id:q.phase for q in pd.read_csv(U+'timing/orbits-turning/stars.csv').itertuples()}
    v=v[v.row_id.isin(E)].copy();v['P']=v.row_id.map(lambda r:E[r][0]);v['ph']=((v.btjd-v.row_id.map(lambda r:E[r][1]))/v.P)%1;v['W']=v.row_id.map(lambda r:s.primary_duration_h[r])/24/v.P;v=v[v.W.notna()]
    v['ps']=v.row_id.map(lambda r:ps.get(r,.5) if np.isfinite(ps.get(r,.5)) else .5);v['ecc']=v.row_id.map(s.gaia_eccentricity);v['d1']=v.row_id.map(s.primary_depth_ppt);v['d2']=v.row_id.map(s.secondary_depth_ppt);v['bg']=v.row_id.map(c.bkg)
    def test(v,ph,c0,k=.35):
        z=np.abs((ph-c0+.5)%1-.5);i=(z<k*v.W).values;o=(np.minimum(np.abs((ph+.5)%1-.5),np.abs((ph-v.ps+.5)%1-.5))>.6*v.W).values
        r=v.assign(ni=v.n*i,fi=v.field*i,no=v.n*o,fo=v.field*o,ft=v.field).groupby('row_id').agg(ni=('ni','sum'),fi=('fi','sum'),no=('no','sum'),fo=('fo','sum'),ft=('ft','sum'),bg=('bg','first'));r=r[(r.fi>0)&(r.fo>0)]
        # each star's in-eclipse share of its own counts, given exposures; Mantel-Haenszel ratio
        T=(r.fi+r.fo);b=r.bg/r.ft;a=(r.ni-b*r.fi)*r.fo/T;w=(r.no-b*r.fo)*r.fi/T;return r,a.sum()/w.sum(),r.ni.sum(),((r.no/r.fo)*r.fi).sum()
    rng=np.random.default_rng(1)
    print(v.row_id.nunique(),'sources with a clock;',len(v),'sweeps;',v.n.sum(),'photons; median sweeps',v.groupby('row_id').size().median())
    P={'all':v,'P < 4 d':v[v.P<4],'P 4-12 d':v[(v.P>=4)&(v.P<12)],'P > 12 d':v[v.P>=12],'deep (> 100 ppt)':v[v.d1>100],'like depths (d2/d1 > 0.6)':v[(v.d2/v.d1>.6)]}
    for nm,u in P.items():
        for w,c0 in(('primary',0.),('second',u.ps.values)):
            r,m,ni,ex=test(u,u.ph.values,c0);ids=u.row_id.unique();S=[]
            for _ in range(300): j=pd.Series(rng.random(len(ids)),ids);S.append(test(u,(u.ph+u.row_id.map(j)).values%1,c0)[1])
            S=np.array(S);S=S[np.isfinite(S)];print(f'{nm:26s} {w:8s} stars seen inside {len(r):3d}, photons {ni:5d}, due {ex:7.1f}, ratio {m:.2f}; random phases {np.median(S):.2f} ({np.percentile(S,16):.2f}-{np.percentile(S,84):.2f}), share as low {np.mean(S<=m):.3f}')
    r,_,_,_=test(v,v.ph.values,0.);r['due']=r.no/r.fo*r.fi;r['P']=[E[i][0] for i in r.index];r['M_G']=D.MG.reindex(r.index);r['d1']=s.primary_depth_ppt.reindex(r.index);print(r[r.due>5].round(2).to_string())
    k=[('0.0',0),('0.1',.1),('0.2',.2),('0.3',.3),('0.4',.4),('0.5',.5),('0.6',.6),('0.7',.7),('0.8',.8),('0.9',.9)];u=v[(v.P<12)]
    g=u.groupby('row_id');rt=(g.n.sum()/g.field.sum());e=u.row_id.map(rt)*u.field;b=((u.ph+.05)%1*10).astype(int)
    print('counts over due by phase, P < 12 d:',' '.join(f'{x/10:.1f}: {u.n[b==x].sum()/e[b==x].sum():.2f}+-{np.sqrt(u.n[b==x].sum())/e[b==x].sum():.2f}' for x in range(10)))
if __name__=='__main__' and sys.argv[1]=='flares':
    from scipy.stats import poisson
    v=pd.read_csv(H+'/sweeps.csv');v=v[v.field>=10];O=[]
    for i,g in v.groupby('row_id'):
        n=g.n.values;f=g.field.values
        for k in range(len(n) if len(n)>3 else 0): o=np.arange(len(n))!=k;r=np.random.default_rng(k);lam=r.gamma(n[o].sum()+.5,1/f[o].sum(),4000)*r.gamma(f[k]+.5,1,4000);O.append((i,g.time.values[k],n[k],round((n[o].sum()+.5)/f[o].sum()*f[k],2),poisson.sf(n[k]-1,lam).mean()))
    o=pd.DataFrame(O,columns='row_id time n due chance'.split());print(len(o),'looks at',o.row_id.nunique(),'stars;',(o.chance<3e-3).sum(),'brighter than chance 0.003 allows, where',round(.003*len(o)),'are due');print(o[o.chance<3e-3].sort_values('chance').round(5).to_string(index=False))
