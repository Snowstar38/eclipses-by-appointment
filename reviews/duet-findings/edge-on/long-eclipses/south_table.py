"""One row a star for the giants south of -28: bright/southern-giants.csv, from the fits, places, clocks, second eclipses and the eye's verdicts.
python3 south_table.py FOLDER      (fit.csv place.csv clock.csv second.csv verdicts.csv there; rows.csv from south_rows.py)"""
import sys,os,re,glob,numpy as np,pandas as pd
W=sys.argv[1]+'/';H=os.path.dirname(os.path.abspath(__file__))+'/';q=pd.read_csv(os.path.expanduser('~/.cache/duet-southgiant/rows.csv')).drop_duplicates('row_id').set_index('row_id');NOW=4407.7
f=pd.read_csv(W+'fit.csv').merge(pd.read_csv(W+'place.csv').drop_duplicates(['row','f']),on=['row','f'],how='left');c=pd.read_csv(W+'clock.csv').set_index('row');s2=pd.read_csv(W+'second.csv').set_index('row');eye=pd.read_csv(W+'verdicts.csv').set_index('row').eye
s=pd.read_csv(H+'../../../../catalogue/systems-table.csv',low_memory=False,usecols=['row_id','gaia_dr3_source_id']);cat=dict(zip('G'+pd.to_numeric(s.gaia_dr3_source_id,errors='coerce').astype('Int64').astype(str),s.row_id))
L=pd.read_csv(H+'../../novelty/public-ledger/claims.csv',low_memory=False,dtype=str);ids=set()
for k in L.columns: v=L[k].dropna();ids|=set('G'+v[v.str.fullmatch(r'\d{15,19}')])
HERE={}
for p in sorted(glob.glob(H+'../../**/*.csv',recursive=True)):
    b=os.path.basename(p)
    if b in('southern-giants.csv','wide-giants-pool.csv') or not(os.path.dirname(p).endswith('long-eclipses') or any(z in p for z in('/edge-on/eclipsers.csv','new-eclipsers','faint-giants/','eclipsing-partners','giants-with-pairs','eclipsing-bright-giants'))): continue
    for x in set(re.findall(r'\d{15,19}',open(p,errors='ignore').read())): HERE.setdefault('G'+x,os.path.basename(os.path.dirname(p))+'/'+b)
day=lambda t:(pd.Timestamp('2014-12-08 12:00')+pd.Timedelta(days=float(t))).strftime('%Y-%m-%d %H:%M')
NB={'G5332597520343676160':'a contact-like pair of 0.442 d, 20 arcsec off, in the same light','G5259453918041623936':'a pair of 4.07 d, 15 arcsec off, in the same light','G5874048821654193792':'TIC 294803663, published triply eclipsing triple (2.246 and 153.14 d, Rappaport et al. 2023)','G5335226727540945536':'triply eclipsing, its partner a pair of 1.8563 d (../../../triples/giants/t307257111/)','G5544536426753203584':'R3589; a pair of 1.155 d, 23 arcsec off, in the same light','G5625832804677156608':'R5461: a triple whose hidden pair turns in 4.0389 d'}
ART={'G6617501651933255936','G6774185529226937088','G6616618709736130816'}      # one dip, the same minute of sector 1: the spacecraft's
O=[]
for r,g in f.groupby('row'):
    if r in ART or r not in c.index: continue
    a=q.loc[r];k=c.loc[r];m=g.loc[(g.t-k.t).abs().idxmin()];off=g.off_star.median();rep=k.P==k.P;P,Pe=(k.P,k.Pe) if rep else (a.period,a.period_error);T0=k.T0 if rep else k.t;n_=int(k.n_used) if rep else 1;half=min(m.left,m.right)<=6
    bad=off>1 or (off>.6 and m.ppt>25 and a.g>8);ok=eye.get(r)=='eclipse' and off<=.5 and not half
    st='neighbour' if bad else 'solid' if ok or (n_>2 and off<=.6) else 'tentative'
    x=s2.loc[r] if r in s2.index else None;two=x is not None and x.z2>6 and x.z2>1.15*x.zneg and .06<x.ph2<.94;dep,ot,op=k.ppt,(x.ph2 if two else np.nan),(x.ppt2 if two else np.nan)
    if two and op>dep: T0+=ot*P;ot=1-ot;dep,op=op,dep
    n=int(np.ceil((NOW-T0)/P));err=np.hypot(n*Pe,max(min(np.nan_to_num(k.te,nan=.05),1),.003)+(.06*k.w_h/24 if two else 0))
    O.append(dict(gaia=r[1:],g=round(a.g,2),ra=round(a.ra,5),dec=round(a.dec,5),period=round(P,5),period_err=round(Pe,5),period_from='eclipses' if rep else 'Gaia',gaia_period=round(a.period,4),e=round(a.eccentricity,3),k1=round(a.k1,2),tilt=round(a.inclination,2),tilt_err=round(a.inclination_error,2),chance=round(a.p,2),eclipses_seen=n_,mid_btjd=round(T0,3),hours=round(k.w_h,1),depth_ppt=round(dep,1),other_turn=round(ot,3) if two else '',other_ppt=round(op,1) if two else '',pixels_off=round(off,2),giant_rsun=round(a.R1,1),companion_msun=round(a.M2,2),next_utc=day(T0+n*P) if not bad else '',next_err_d=round(err,3),status=st,catalogue_row=cat.get(r,''),in_public_ledger=r in ids,already_here=HERE.get(r,''),note=NB.get(r,'')))
d=pd.DataFrame(O).sort_values('g');d.to_csv(H+'bright/southern-giants.csv',index=False)
print(len(d),d.status.value_counts().to_dict());n=d[(d.status!='neighbour')&(d.catalogue_row=='')];print('outside the catalogue',len(n),n.status.value_counts().to_dict());u=n[n.status=='solid'];w=u[(~u.in_public_ledger)&(u.already_here=='')];print('solid outside',len(u),'in no list here',len(w),'| G<8',(u.g<8).sum(),'G<9',(u.g<9).sum(),'G<10',(u.g<10).sum(),'P>100',(u.period>100).sum(),'P>365',(u.period>365).sum(),'over a day',(u.hours>24).sum(),'clock',(u.period_from=='eclipses').sum(),'both kinds',(u.other_turn!='').sum(),'px',u.pixels_off.median(),'catalogue rows among the found',((d.catalogue_row!='')&(d.status!='neighbour')).sum())
k=u[u.period_from=='eclipses'];print('own clock against Gaia: median |dP|/P %.1e'%(abs(k.period/k.gaia_period-1).median()),' within 1%%: %d of %d'%((abs(k.period/k.gaia_period-1)<.01).sum(),len(k)))
pd.set_option('display.width',300);pd.set_option('display.max_columns',40);C=['gaia','g','ra','dec','period','period_from','hours','depth_ppt','other_ppt','giant_rsun','companion_msun','eclipses_seen','next_utc','next_err_d','in_public_ledger','already_here']
print(u.head(22)[C].to_string(index=False));print(u.sort_values('depth_ppt').tail(12)[C].to_string(index=False));print(u.sort_values('period').tail(8)[C].to_string(index=False));z=u[(u.next_err_d<.5)&(u.depth_ppt>50)].sort_values('next_utc');print(z.head(14)[C].to_string(index=False))
# who eclipses, by the chance that Gaia's tilt gives
