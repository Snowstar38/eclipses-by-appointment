"""Lone star and hidden pair weighed by the sizes of their two paths, with no model of any star.  Gaia's velocities give the lit star's path (K1, period, shape, tilt), the light-travel swing of the eclipses the pair's; together they are the wide orbit,
and Kepler's law gives the whole mass and each path its share.  The third star's pull on the pair is set by the same masses (flat orbits).  Every DR4 orbit with velocities and sky both (AstroSpectroSB1) whose clock swing beats a straight one by 20.
good: Gaia's own dates also beat dates a quarter of an orbit off by 8 (quarter_off, from clock.py's control).  K1's error is not in our tables: 2% is taken.  light: the pair's share of the light, from how much smaller Gaia's wobble is than the lit star's path; dwarfs: what two like dwarfs of the pair's weight would give.
python3 weigh.py  (1 min) -> weighed.csv, weighed-output.txt"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H];import photometry as F,wobble as B
from clock import cols,fit,U
from concurrent.futures import ProcessPoolExecutor
def one(a):
    r,(R,two)=a;k_=np.isfinite(R[:,1:4]).all(1);R,two=R[k_],two[k_];n,t,e=R[:,1],R[:,2],np.maximum(np.hypot(R[:,3],.4/1440),1e-4);T0=t[len(t)//2];n=n-np.round(np.median(n));c=np.polyfit(n,t-T0,1,w=1/e);y=t-T0-np.polyval(c,n);Z=np.c_[np.ones(len(n)),n]
    if two.std()>0: Z=np.c_[Z,two]
    rr=fit(Z,y,e)[3];e=e*max(1,1.05*np.median(abs(np.diff(rr))));c0=fit(Z,y,e)[0];k=Z.shape[1];g=np.random.default_rng(5);D=[]
    for i in range(300):
        z=g.normal(size=5)*(i>0);w=np.radians(r.arg_periastron+z[0]*r.arg_periastron_error);Tp=r.t_periastron_btjd+(.9*z[0]+.44*z[1])*r.t_periastron_error;P=r.period+z[2]*r.period_error;ec=float(np.clip(r.eccentricity+z[3]*r.eccentricity_error,0,.95));L,Q=cols(t,P,Tp,ec,w,r.inclination)
        a1=r.dr4_K1*(1+.02*z[4])*P*np.sqrt(1-ec*ec)*86400/(2*np.pi)/1.495979e8/np.sin(np.radians(r.inclination));pc=r.period_days**2/(2*np.pi*P)*(1-ec*ec)**-1.5;f=.45
        for _ in range(4): q=fit(np.c_[Z,-L],y-f*pc*Q,e);ap=q[1][k];f=np.clip(ap/(ap+a1),0,.9)
        D.append((q[0],a1,ap+g.normal()*q[2][k],P,q[2][k]))
    D=np.array(D);W=np.exp(-.5*(D[:,0]-D[:,0].min()));i=g.choice(len(D),3000,p=W/W.sum());D=D[i];a1,ap,P=D[:,1],np.maximum(D[:,2],.01),D[:,3];M=(a1+ap)**3/(P/365.25)**2;a0=r.semi_major_axis/r.parallax;sh=a1/(a1+ap)*(1-a0*(1+g.normal(size=3000)*r.semi_major_axis_error/r.semi_major_axis)/a1);lone,pair=M*ap/(a1+ap),M*a1/(a1+ap)
    return dict(review_id=r.name,tic=int(r.tic),pair_d=r.period_days,wide_d=r.period,sectors=len(set(R[:,0])),epochs=len(np.unique(np.round(t/60))),times=len(t),straight=c0,on_orbit=D[:,0].min(),pull_min=np.ptp(f*pc*Q)*1440,swing_min=np.ptp(np.median(ap)*L)*1440,lit_path_au=np.median(a1),pair_path_au=np.median(ap),pair_path_err=ap.std(),lone=np.median(lone),lone_err=lone.std(),pair=np.median(pair),pair_err=pair.std(),light=np.median(sh),light_err=sh.std())
if __name__=='__main__':
    T=pd.concat([pd.read_csv(f) for f in(H+'../pull/times.csv.gz',H+'times-fainter.csv.gz',H+'times-new.csv.gz') if os.path.exists(f)]);C='sector cycle btjd err_d depth chi2'.split();Z={t:U.prep(*(g[g.second==i][C].values for i in(0,1))) for t,g in T.groupby('tic')};d=F.hosts();d=d[d.solution_type.str.startswith('AstroSpectroSB1')&d.dr4_K1.notna()].sort_values('significance',ascending=False);d=d[~d.index.duplicated()];c=pd.read_csv(H+'clock.csv').set_index('review_id');k=c[(c.straight-c[['with','against']].min(axis=1))>20].index;d=d[d.index.isin(k)]
    with ProcessPoolExecutor(4) as p: x=pd.DataFrame(p.map(one,[(r,Z[int(r.tic)]) for _,r in d.iterrows()])).set_index('review_id')
    t=B.table().sort_values('significance',ascending=False).drop_duplicates('review_id').set_index('review_id');x=x.join(t[['MG','colour','ebv','depth_ppt','secondary_depth_ppt','tier']]);x['dwarfs']=2*10**(-.4*(B.mag(x.pair/2)-x.MG));x['noise']=x.on_orbit/x.times
    q=[pd.read_csv(H+'clock-control-%s.csv'%v).set_index('review_id')[['with','against']].min(axis=1) for v in('0.25','0.12')];b=c[['with','against']].min(axis=1);x['quarter_off']=q[0]-b;x['eighth_off']=q[1]-b
    x['good']=(x.quarter_off>8)&(x.lone_err>0)&(x.epochs>=4)&(x.noise<1.6)&(x.pair_path_err/x.pair_path_au<.12)&(x.pair_path_au>.1)&(x.on_orbit<.6*x.straight);x=x.sort_values(['good','lone_err'],ascending=[False,True]);x.round(4).reset_index().to_csv(H+'weighed.csv',index=False,lineterminator='\n');pd.set_option('display.width',250,'display.max_columns',40);s='%d stars, %d good\n'%(len(x),x.good.sum())+x[x.good].drop(columns=['good','sectors','ebv','tier']).round(3).to_string();print(s);open(H+'weighed-output.txt','w').write(s+'\n')
