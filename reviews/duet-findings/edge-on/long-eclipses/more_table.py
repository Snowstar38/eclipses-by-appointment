"""more-giants.csv, one row a star of the second list: from more-events.csv, more-ztf.csv and clock.py's table.   python3 more_table.py more-clock.csv more-second.csv"""
import os,sys,numpy as np,pandas as pd
C=os.path.expanduser('~/.cache/duet-giant2light/');q=pd.read_csv(C+'rows.csv').set_index('row_id');e=pd.read_csv('more-events.csv');c=pd.read_csv(sys.argv[1]).set_index('row');NOW=4407.6;Z=pd.read_csv('more-ztf.csv').set_index('row')
S2=pd.read_csv(sys.argv[2]).set_index('row')
def kind(a,t,P):   # which conjunction of Gaia's orbit the eclipse at t sits on
    w=np.radians(a.arg_periastron);e=a.eccentricity;O=[]
    for nu in(np.pi/2-w,1.5*np.pi-w):
        x=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));O.append(abs(((t-936.875-a.t_periastron)/a.period-(x-e*np.sin(x))/2/np.pi+.5)%1-.5))
    return 'neither' if min(O)>.06 else ('companion crosses','companion hidden')[int(O[1]<O[0])]
def other(r):      # turn and depth of the other kind of eclipse, where second.py finds it beyond doubt
    if r not in S2.index: return '',''
    x=S2.loc[r];return (round(x.ph2,3),round(x.ppt2,1)) if x.z2>6 and x.z2>1.15*x.zneg and .06<x.ph2<.94 else ('','')
day=lambda t:(pd.Timestamp('2014-12-08 12:00')+pd.Timedelta(days=float(t))).strftime('%Y-%m-%d %H:%M')
O=[]
for r,g in e.groupby('row'):
    a=q.loc[r];k=c.loc[r];g=g[g.rms>0];m=g.loc[(g.ppt/g.rms).idxmax()];off=np.nanmedian(g.off_star) if g.off_star.notna().any() else np.nan
    sm=g[(g.ppt/g.ppt.max()>0)];P,Pe,T0,src,nn=(k.P,k.Pe,k.T0,'eclipses',int(k.n_used)) if k.P==k.P else (a.period,a.period_error,m.t,'Gaia',1)
    if r in Z.index and Z.seen[r]: P,Pe,T0,src,nn=Z.period[r],Z.err[r]*.5,(m.t if k.P!=k.P else k.T0),'TESS and ZTF',len(g)
    if r=='G2075716810381985152': P,Pe,T0,src,nn=922.26379,.053,3314.8646,'TESS and ZTF',5
    on=(g.turn.abs().min()<.05);deep=g.ppt.max()
    st='neighbour' if off>1 or (off>.6 and deep>20) else 'tentative' if m.tent or off>.5 or off!=off else ('solid' if on else 'solid, not on Gaia date')
    n=int(np.ceil((NOW-T0)/P));ne=np.hypot(n*Pe,max(min(np.nan_to_num(k.te,nan=.03),1),.003))
    O.append(dict(gaia=r[1:],g=round(a.g,2),ra=round(a.ra,5),dec=round(a.dec,5),period=round(P,5),period_err=round(Pe,5),period_from=src,gaia_period=round(a.period,4),e=round(a.eccentricity,3),k1=round(a.k1,2),eclipses_seen=len(g) if src=='Gaia' else nn,mid_btjd=round(T0,3),hours=round(k.w_h,1),depth_ppt=round(k.ppt,1),kind=kind(a,T0,P),other_turn=other(r)[0],other_ppt=other(r)[1],off_gaia_turn=round(float(g.turn.loc[g.turn.abs().idxmin()]),4),pixels_off=round(off,2),giant_rsun=round(a.R1,1),companion_msun=round(a.m2,2),next_utc=day(T0+n*P) if st!='neighbour' else '',next_err_d=round(ne,3),status=st,dates=' '.join('%.2f'%t for t in sorted(g.t)),ztf_nights=(int(Z.nights[r]) if r in Z.index and Z.seen[r] else '')))
d=pd.DataFrame(O).sort_values('g');d.to_csv('more-giants.csv',index=False);print(d.status.value_counts().to_dict(),d.period_from.value_counts().to_dict());pd.set_option('display.width',320);pd.set_option('display.max_columns',40);pd.set_option('display.max_rows',300)
if __name__=='__main__': print(d[d.status!='neighbour'].drop(columns=['ra','dec','k1','dates','period_err','gaia_period']).to_string(index=False))
