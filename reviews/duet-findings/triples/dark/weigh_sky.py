"""weigh.py's stars without velocities: Gaia's wobble stands in for the lone star's path.  It is a little smaller, by the light the pair gives; that light is taken from the pair's own weight (two like dwarfs at least, 2.5 times that at most, never under what its eclipses take).
Only pairs that are plainly the faint part: eclipses together under 6% of the light, wobble and clock both on DR4's date (quarter_off over 8), and a result that hangs together (the pair's light under 0.35).
python3 weigh_sky.py  (30 s) -> weighed-sky.csv, weighed-sky-output.txt"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H];import photometry as F,wobble as B
from clock import cols,fit,U
from concurrent.futures import ProcessPoolExecutor
def one(a):
    r,(R,two),MG=a;k_=np.isfinite(R[:,1:4]).all(1);R,two=R[k_],two[k_];n,t,e=R[:,1],R[:,2],np.maximum(np.hypot(R[:,3],.4/1440),1e-4);T0=t[len(t)//2];n=n-np.round(np.median(n));c=np.polyfit(n,t-T0,1,w=1/e);y=t-T0-np.polyval(c,n);Z=np.c_[np.ones(len(n)),n]
    if two.std()>0: Z=np.c_[Z,two]
    rr=fit(Z,y,e)[3];e=e*max(1,1.05*np.median(abs(np.diff(rr))));c0=fit(Z,y,e)[0];k=Z.shape[1];g=np.random.default_rng(5);D=[];a0_=r.semi_major_axis/r.parallax;sa=a0_*np.hypot(r.semi_major_axis_error/r.semi_major_axis,.01);dep=(r.depth_ppt+np.nan_to_num(r.secondary_depth_ppt))/1e3
    for i in range(240):
        z=g.normal(size=4)*(i>1);sg=1 if i%2 else -1;w=np.radians(r.arg_periastron+z[0]*r.arg_periastron_error);Tp=r.t_periastron_btjd+(.9*z[0]+.44*z[1])*r.t_periastron_error;P=r.period+z[2]*r.period_error;ec=float(np.clip(r.eccentricity+z[3]*r.eccentricity_error,0,.95));L,Q=cols(t,P,Tp,ec,w,r.inclination);pc=r.period_days**2/(2*np.pi*P)*(1-ec*ec)**-1.5;f=.45;q=None
        a0=a0_+sa*g.normal();u=np.exp(g.uniform(0,np.log(2.5)));sh=.03
        for _ in range(6):
            q=fit(np.c_[Z,sg*L],y-f*pc*Q,e);ap=max(q[1][k],1e-3);a1=a0
            for _ in range(4): a=a1+ap;a1=a0+sh*a;M=(a1+ap)**3/(P/365.25)**2;pr=M*a1/(a1+ap);sh=max(dep,min(.6,u*2*10**(-.4*(float(B.mag(pr/2))-MG))))
            f=np.clip(ap/(ap+a1),0,.9)
        ap=ap+g.normal()*q[2][k];M=(a1+ap)**3/(P/365.25)**2;D.append((q[0] if q[1][k]>0 else 1e9,a1,ap,M*ap/(a1+ap),M*a1/(a1+ap),sh))
    D=np.array(D);W=np.exp(-.5*(D[:,0]-D[:,0].min()));D=D[g.choice(len(D),3000,p=W/W.sum())];m=np.median(D,0);s=1.48*np.median(abs(D-m),0)
    return dict(review_id=r.name,tic=int(r.tic),pair_d=r.period_days,wide_d=r.period,epochs=len(np.unique(np.round(t/60))),times=len(t),straight=c0,on_orbit=D[:,0].min(),lit_path_au=m[1],pair_path_au=m[2],pair_path_err=s[2],lone=m[3],lone_err=s[3],pair=m[4],pair_err=s[4],light=m[5],MG=MG)
if __name__=='__main__':
    T=pd.concat([pd.read_csv(f) for f in(H+'../pull/times.csv.gz',H+'times-fainter.csv.gz',H+'times-new.csv.gz')]);C='sector cycle btjd err_d depth chi2'.split();Z={t:U.prep(*(g[g.second==i][C].values for i in(0,1))) for t,g in T.groupby('tic')};t=B.table().sort_values('significance',ascending=False).drop_duplicates('review_id').set_index('review_id')
    d=F.hosts();d=d[d.solution_type.isin(['Orbital','OrbitalAlternative'])].sort_values('significance',ascending=False);d=d[~d.index.duplicated()];g=lambda n:pd.read_csv(H+n).set_index('review_id')[['with','against']].min(axis=1);b=g('clock.csv');q=g('clock-control-0.25.csv')-b;c=pd.read_csv(H+'clock.csv').set_index('review_id');k=c[(c.straight-b>20)&(q>8)&(c.epochs>=4)].index;d=d[d.index.isin(k)&((d.depth_ppt+d.secondary_depth_ppt.fillna(0))<60)&d.arg_periastron_error.notna()];d=d[t.MG.reindex(d.index).notna()]
    with ProcessPoolExecutor(3) as p: x=pd.DataFrame(p.map(one,[(r,Z[int(r.tic)],float(t.MG[i])) for i,r in d.iterrows()])).set_index('review_id')
    x['colour']=t.colour;x['shines_like']=[np.exp(np.interp(-m,-B.MS[:,1],np.log(B.MS[:,0]))) for m in x.MG+2.5*np.log10(1/(1-x.light))];x['good']=(x.on_orbit/x.times<1.6)&(x.on_orbit<.6*x.straight)&(x.pair_path_err/x.pair_path_au<.12)&(x.light<.35)&(x.lone_err/x.lone<.2);x=x.sort_values(['good','lone_err'],ascending=[False,True]);x.round(4).reset_index().to_csv(H+'weighed-sky.csv',index=False,lineterminator='\n');pd.set_option('display.width',250,'display.max_columns',40);s='%d stars, %d good\n'%(len(x),x.good.sum())+x[x.good].drop(columns='good').round(2).to_string();print(s);open(H+'weighed-sky-output.txt','w').write(s+'\n')
