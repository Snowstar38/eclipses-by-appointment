"""The two lists as they go in the folder: giants.csv and long.csv, one row a star, with the next eclipse"""
import os,numpy as np,pandas as pd,pickle
NOW=4407.5;day=lambda t:(pd.Timestamp('2014-12-08 12:00')+pd.Timedelta(days=float(t))).strftime('%Y-%m-%d %H:%M')
def build(ev,pl,ck,rows,out,tent,bad,second,nb=None,fits={}):
    e=pd.read_csv(ev).merge(pd.read_csv(pl),on=['row','f'],how='left');c=pd.read_csv(ck).set_index('row');q=pd.read_csv(rows).set_index('row_id');s=pd.read_csv(second).set_index('row') if second else pd.DataFrame();O=[]
    for r,g in e.groupby('row'):
        if r in bad: continue
        a=q.loc[r];k=c.loc[r];off=g.off_star.median();m=g.loc[(g.ppt/g.rms).idxmax()] if 'sn' not in g else g.loc[g.sn.idxmax()];P,Pe,T0,src,nn=(k.P,k.Pe,k.T0,'eclipses',int(k.n_used)) if k.P==k.P else (a.period,a.period_error if a.period_error==a.period_error else .002*a.period,k.t,'Gaia',len(g))
        if r in fits: P,Pe=fits[r];T0=k.t;src='both eclipses'
        on=(g.turn.abs().min()<.06) or (g.z.abs().min()<2.5);n=int(np.ceil((NOW-T0)/P));nx=T0+n*P;ne=np.hypot(n*Pe,max(min(np.nan_to_num(k.te,nan=.03),1),.003));st='tentative' if (r in tent or off>1.2 or off!=off) else ('solid' if on else 'eclipse solid, not on Gaia date')
        o=dict(star=r[1:],gaia=a.get('source_id',r[1:]),g=a.gaia_g_mag if nb is None else (nb.G.get(r,np.nan)),ra=round(a.ra_deg,4),dec=round(a.dec_deg,4),period=round(P,5),period_err=round(Pe,5),period_from=src,gaia_period=round(a.period,4),eclipses_seen=nn,mid_btjd=round(T0,3),hours=round(k.w_h,1),depth_ppt=round(k.ppt,1),kind='companion crosses' if str(k.side).upper()=='A' else 'companion hidden',off_gaia_turn=round(float(g.turn.loc[g.turn.abs().idxmin()]),4),pixels_off=round(off,2),next_utc=day(nx) if on or src!='Gaia' else '',next_err_d=round(ne,3),status=st)
        if r in s.index and s.z2[r]>6 and s.z2[r]>1.15*s.zneg[r] and .06<s.ph2[r]<.94: o.update(second_phase=round(s.ph2[r],3),second_ppt=round(s.ppt2[r],1))
        O.append(o)
    d=pd.DataFrame(O).sort_values('g');d['earlier']=d.star.map(pd.read_csv('earlier.csv',dtype=str).set_index('star').earlier);k=d.index[d.star=='1868957875022150528']   # seen in part by the search; the numbers are lobe.py's
    if len(k):
        nx=3547.874+np.ceil((NOW-3547.874)/35.9689)*35.9689
        for c,v in dict(eclipses_seen=6,mid_btjd=3547.874,hours=47.,depth_ppt=570.,kind='companion hidden',next_utc=day(nx),next_err_d=.007,second_phase=.5).items(): d.loc[k,c]=v
    d.to_csv(out,index=False);return d
# TIC 93954286 has one eclipse of each kind, which fixes no period
f={x[0]:(x[1][0],3*x[2][0]) for x in pickle.load(open('pairfit.pkl','rb')) if x[0]!='Q93954286'};n=pd.read_csv('long-nb.csv').set_index('row')
ge=pd.read_csv('gev.csv');T=set(ge[ge.tent].row)-{'G1868957875022150528'};p=pd.read_csv('gplace.csv');offs=set(p.groupby('row').off_star.median().loc[lambda x:x>1.4].index)
fit2=pd.concat([pd.read_csv('gpair.csv')]).set_index('row')
G=build('gev.csv','gplace.csv','gclock.csv',os.path.expanduser('~')+'/.cache/duet-giantlight/rows.csv','giants.csv',T,offs,'gsecond.csv',None,{'G1868957875022150528':(35.9689,.0003)})
S=pd.DataFrame([dict(row='Q'+t,ph2=a,ppt2=b,z2=9,zneg=1) for t,a,b in(('146479013',.494,15.8),('148994191',.5,15.3),('157250977',.5,42.5),('20423599',.5,71.2),('206657848',.492,42.3),('326430954',.5,28.),('396469340',.5,22.6),('93954286',.60,24.2))]);S.to_csv('qsecond.csv',index=False)
Lg=build('ev2.csv','place.csv','qclock.csv',os.path.expanduser('~')+'/.cache/duet-longlight/rows.csv','long.csv',{'Q20635295','Q23731028','Q426360745','Q118922534','Q357369996','Q154354750','Q218530805'},set(),'qsecond.csv',n,f)
pd.set_option('display.width',300);pd.set_option('display.max_columns',40);pd.set_option('display.max_rows',300)
for d in(G,Lg): print(len(d),d.status.value_counts().to_dict(),d.period_from.value_counts().to_dict(),(d.period>100).sum(),d.hours.max(),(d.next_utc!='').sum())
print(Lg.drop(columns=['gaia','ra','dec','gaia_period']).to_string(index=False));x=G[(G.status=='solid')];print(x.drop(columns=['gaia','ra','dec','gaia_period','pixels_off']).head(45).to_string(index=False));print('excluded',len(offs))
