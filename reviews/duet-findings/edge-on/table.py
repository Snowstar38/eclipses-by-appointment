"""eclipsers.csv: every star that eclipses by lists.py, not in the catalogue, with where its dips sit on the pixels (pixels.py) and who in the lists at hand named it before; outcomes.csv.gz: all stars searched.
The lists at hand: novelty/public-ledger/claims.csv, the TOI list and Kostov tables kept in reviews/2026-11-05-catalogue-recovery/catalogues, the December reviews' excluded.csv, and skydex (github.com/macrogrants/skydex, cloned at $SKYDEX, default ~/ext/skydex).
python3 reviews/duet-findings/edge-on/table.py   (10 s, from the repository root)"""
import os,glob,pandas as pd,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'));X=os.path.expanduser(os.environ.get('SKYDEX','~/ext/skydex'))+'/findings/code/'
l=pd.read_parquet(W+'lists.parquet');l=l[~l.index.duplicated()];n=l[l.eP.isna()].copy()
a=pd.concat([pd.read_parquet(f) for f in glob.glob(W+'place*.parquet')]);a=a[a.off.notna()&(a.sn.abs()>8)&(a.peak>0)];g=a.groupby('tic').off.agg(offset_px='median',sectors_placed='size');n=n.join(g)
S={}
def add(name,ids):
    for i in ids.dropna().astype(str): S.setdefault(i.split('.')[0],set()).add(name)
c=pd.read_csv(H+'../novelty/public-ledger/claims.csv',dtype=str)
for k,x in c.groupby('list'): add(k,x.id)
for f in('gaia-dr4-astrometric-eclipses/catalog.csv','gaia-dr4-tess-long-period-eclipsing-binaries/catalog.csv'):
    x=pd.read_csv(X+f,dtype=str)
    if f.startswith('gaia-dr4-astro'): add('skydex (minimumnz) known before',x.gaia_dr4[x.status!='candidate']);add('skydex (minimumnz) candidate',x.gaia_dr4[x.status=='candidate'])
    else: add('skydex long-period',x.gaia_dr4_source_id)
x=pd.read_csv(X+'gaia-dr4-astrometric-eclipses/search_stage/selected_known_check.csv',dtype=str);add('VSX, Prsa and others (checked by skydex)',x.source_id[x.any_known.isin(['True','1','1.0'])])
C='reviews/2026-11-05-catalogue-recovery/catalogues/';t=pd.read_csv(C+'toi.csv',dtype=str,comment='#');add('TOI',t[[k for k in t if k.lower() in('tic id','tid','tic','tic_id')][0]])
hv={}
for f in('reviews/2026-12-25-edge-on-appointments/excluded.csv','reviews/2026-12-28-hidden-pairs/excluded.csv'):
    for r in pd.read_csv(f,dtype=str).itertuples(): hv[r.gaia_dr4]=r.outcome
n['named_before']=['; '.join(sorted(S.get(str(s),set())|S.get(str(i),set()))) for i,s in zip(n.index,n.source_id)];n['house_outcome']=n.source_id.astype(str).map(hv).fillna('')
k=n.P.notna();n.loc[k,'t0']+=np.ceil((2000-n.t0[k])/n.P[k])*n.P[k]   # epoch: the first eclipse after BTJD 2000
n['place']=np.where(n.offset_px.isna(),'not measured',np.where(n.offset_px>.8,'off the star','on the star'))
o=n.reset_index().rename(columns=dict(eP_='P_err',t0='epoch_btjd',n='eclipses',cycles='cycles_spanned',dep2='second_depth',phase2='second_phase',n2='second_eclipses',source_id='gaia_dr4',period='gaia_period',sP='gaia_period_error',P_ztf='ztf_period'))
K=['tic','gaia_dr4','ra','dec','g','kind','P','P_err','epoch_btjd','depth','hours','eclipses','cycles_spanned','sectors','second_depth','second_phase','second_eclipses','ztf_period','ztf_nights','solution_type','gaia_period','gaia_period_error','eccentricity','inclination','inclination_error','significance','m1','m2_dark','pe','offset_px','place','named_before','house_outcome']
R=dict(ra=5,dec=5,g=3,P=6,P_err=6,epoch_btjd=4,depth=5,hours=2,second_depth=5,second_phase=4,ztf_period=5,gaia_period=4,gaia_period_error=4,eccentricity=3,inclination=2,inclination_error=2,significance=1,m1=3,m2_dark=3,pe=3,offset_px=2);o=o[K].round(R).sort_values(['kind','g'],key=lambda s:s.map({'repeats':0,'one of each':1,'one':2}) if s.name=='kind' else s);o.to_csv(H+'eclipsers.csv',index=False)
b=pd.read_parquet(W+'best.parquet');b=b[~b.index.duplicated()].join(pd.read_parquet(W+'cover.parquet').drop_duplicates('tic').set_index('tic'),rsuffix='_c');b['outcome']=pd.Series(l.kind).reindex(b.index).fillna('none');b['catalogued']=b.index.isin(l.index[l.eP.notna()])
b=b[b.cov1.notna()];b.index.name='tic';b=b.reset_index()[['tic','source_id','solution_type','period','eccentricity','inclination','significance','logg','m2_dark','pe','cov1','cov2','outcome','catalogued']].round(4);b.to_csv(H+'outcomes.csv.gz',index=False)
print('searched',len(b),'| listed',len(o),o.kind.value_counts().to_dict());print('place',pd.crosstab(o.kind,o.place).to_string());print('median offset',o.offset_px.median())
r=o[o.kind=='repeats'];print('repeats named before',(r.named_before!='').sum(),'of',len(r));print(o[o.named_before!=''].named_before.str.split('; ').explode().value_counts().to_string());print(o.house_outcome.value_counts().to_string())
u=r[(r.named_before=='')&(r.house_outcome=='')&(r.place=='on the star')];print('repeating, on the star, in none of these lists:',len(u));print(pd.cut(r.P,[0,5,10,20,50,100,200,1000]).value_counts().sort_index().to_string())
d=abs(r.P-r.gaia_period)/r.gaia_period_error;print('period off Gaia, sigma: median',round(d.median(),2),'within 2:',round((d<2).mean(),3));print(r[r.place!='off the star'].sort_values('P').tail(6)[['tic','P','depth','eclipses','offset_px','named_before']].to_string())
