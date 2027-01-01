"""One row a star: bright/eclipsing-bright-giants.csv, from the fits, places, clocks and second eclipses.   python3 bright_table.py FOLDER (fit.csv place.csv clock.csv second.csv there)"""
import sys,os,pickle,numpy as np,pandas as pd
W=sys.argv[1]+'/';H=os.path.dirname(os.path.abspath(__file__))+'/';q=pd.read_csv(os.path.expanduser('~/.cache/duet-brightgiant/rows.csv')).set_index('row_id');NOW=4384.0+24.1
f=pd.read_csv(W+'fit.csv').merge(pd.read_csv(W+'place.csv').drop_duplicates(['row','f']),on=['row','f'],how='left');c=pd.read_csv(W+'clock.csv').set_index('row');s2=pd.read_csv(W+'second.csv').set_index('row')
s=pd.read_csv(H+'../../../../catalogue/systems-table.csv',low_memory=False,usecols=['row_id','gaia_dr3_source_id']);cat=dict(zip('G'+pd.to_numeric(s.gaia_dr3_source_id,errors='coerce').astype('Int64').astype(str),s.row_id))
L=pd.read_csv(H+'../../novelty/public-ledger/claims.csv',low_memory=False,dtype=str);ids=set()
for k in L.columns:
    v=L[k].dropna();v=v[v.str.fullmatch(r'\d{15,19}')];ids|=set('G'+v)
import re,glob,gzip
HERE={}
for p in sorted(glob.glob(H+'../../**/*.csv',recursive=True)):
    b=os.path.basename(p)
    if os.path.dirname(p).endswith('long-eclipses') or any(z in p for z in('/edge-on/eclipsers.csv','new-eclipsers','faint-giants/','eclipsing-partners')):
        if '/bright/' in p or b in('wide-giants-pool.csv',): continue
        for x in set(re.findall(r'\d{15,19}',open(p,errors='ignore').read())): HERE.setdefault('G'+x,os.path.basename(os.path.dirname(p))+'/'+b)
def conj(a):
    w=np.radians(a.arg_periastron);e=a.eccentricity;O=[]
    for nu in(np.pi/2-w,1.5*np.pi-w): x=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));O.append(a.t_periastron+936.875+(x-e*np.sin(x))/2/np.pi*a.period)
    return O
day=lambda t:(pd.Timestamp('2014-12-08 12:00')+pd.Timedelta(days=float(t))).strftime('%Y-%m-%d %H:%M');O=[]
for r,g in f.groupby('row'):
    a=q.loc[r];k=c.loc[r];m=g.loc[(g.t-k.t).abs().idxmin()];off=g.off_star.median();T0=k.t if k.P!=k.P else k.T0;P,Pe=(k.P,k.Pe) if k.P==k.P else (a.period,a.period_error)
    d=[((m.t-x)/a.period+.5)%1-.5 for x in conj(a)];i=int(abs(d[1])<abs(d[0]));turn=d[i];seen=int(k.n_used) if k.P==k.P else 1;half=min(m.left,m.right)<=6
    on=abs(turn)<min(.05,.02+4*a.period_error*abs(m.t-a.t_periastron-936.9)/a.period**2)
    bad=(off>1 or (off>.6 and m.ppt>25 and a.g>8)) and a.g>6.5   # the two stars brighter than that spill along their column, and wide apertures put the loss on them (bright/orion/, ../../masses/beats/giants/hidden/)
    st='neighbour' if bad else 'tentative' if (m.eye!='eclipse' or off>.5 or half or not np.isfinite(off)) and not (seen>2 and off<=.6) else 'solid' if on else 'solid, not on Gaia date'
    n=int(np.ceil((NOW-T0)/P));err=np.hypot(n*Pe,max(min(np.nan_to_num(k.te,nan=.05),1),.003));x=s2.loc[r] if r in s2.index else None;two=x is not None and x.z2>6 and x.z2>1.15*x.zneg and .06<x.ph2<.94;dep,ot,op=k.ppt,(x.ph2 if two else np.nan),(x.ppt2 if two else np.nan)
    if two and op>dep: T0+=ot*P;ot=1-ot;dep,op=op,dep;i=1-i;k=k.copy();k['te']=np.hypot(np.nan_to_num(k.te),.06*k.w_h/24);n=int(np.ceil((NOW-T0)/P))      # the deeper kind is called the main one
    O.append(dict(gaia=r[1:],g=round(a.g,2),ra=round(a.ra,5),dec=round(a.dec,5),period=round(P,5),period_err=round(Pe,5),period_from='eclipses' if k.P==k.P else 'Gaia',gaia_period=round(a.period,4),e=round(a.eccentricity,3),k1=round(a.k1,2),eclipses_seen=seen,mid_btjd=round(T0,3),hours=round(k.w_h,1),depth_ppt=round(dep,1),kind=('companion crosses','companion hidden')[i] if on else '',other_turn=round(ot,3) if two else '',other_ppt=round(op,1) if two else '',off_gaia_turn=round(turn,4),pixels_off=round(off,2),giant_rsun=round(a.R1,1),companion_msun=round(a.M2,2),next_utc=day(T0+n*P) if not bad else '',next_err_d=round(err,3),status=st,catalogue_row=cat.get(r,''),in_public_ledger=r in ids,already_here=HERE.get(r,'')))
d=pd.DataFrame(O).sort_values('g');d.to_csv(H+'bright/eclipsing-bright-giants.csv',index=False)
if __name__=='__main__':
    print(len(d),d.status.value_counts().to_dict());n=d[(d.status!='neighbour')&(d.catalogue_row=='')];print('outside the catalogue',len(n),n.status.value_counts().to_dict(),'ledger',n.in_public_ledger.sum());u=n[n.status.str.startswith('solid')];print('already in these folders',(u.already_here!='').sum(),u.already_here.value_counts().head(8).to_dict());print('solid new',len(u),'G<8',(u.g<8).sum(),'G<9',(u.g<9).sum(),'G<10',(u.g<10).sum(),'P>100',(u.period>100).sum(),'P>365',(u.period>365).sum(),'day+',(u.hours>24).sum(),'both kinds',(u.other_turn!='').sum(),'median off date',u.off_gaia_turn.abs().median(),'px',u.pixels_off.median(),'clock',(u.period_from=='eclipses').sum())
    pd.set_option('display.width',300);pd.set_option('display.max_columns',40);print(u.head(25)[['gaia','g','period','hours','depth_ppt','kind','giant_rsun','companion_msun','eclipses_seen','next_utc','next_err_d','in_public_ledger','status']].to_string(index=False));print(u.sort_values('period').tail(12)[['gaia','g','period','hours','depth_ppt','giant_rsun','eclipses_seen','next_utc','next_err_d','off_gaia_turn']].to_string(index=False));print(u.sort_values('depth_ppt').tail(15)[['gaia','g','ra','dec','period','hours','depth_ppt','kind','k1','giant_rsun','companion_msun','status']].to_string(index=False))
