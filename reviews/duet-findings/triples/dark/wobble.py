"""Does a third star's light fit its weight?  Gaia's wobble (a0) is the wide orbit's size times |mass share - light share| of the third star.
Every hidden pair with a DR4 orbit over 8 times its error, against 4 million ordinary triples (three main-sequence stars, the heaviest up to 1.5 mag brighter than its youth), kept where they give the star's
absolute magnitude (parallax, TIC dust 0.5-1.6 times) and leave the pair at least 0.85 of the light its two eclipses take.   python3 wobble.py   (1 min) -> wobble.csv, wobble-output.txt
heavier: how many errors (a0's, and 4% of it) the wobble exceeds the largest that 99.9% of the kept triples give.  need: the third star's least mass if it gave no light and the pair is of ordinary stars (median, 5%, 95%)."""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);import photometry as F
MS=np.array([(2.6,.4,-.05),(2.3,.97,0),(1.88,1.86,.25),(1.61,2.46,.38),(1.33,3.28,.587),(1.18,3.84,.69),(1.08,4.26,.782),(1.018,4.55,.823),(.985,4.82,.85),(.94,5.09,.9),(.87,5.65,.98),(.78,6.05,1.1),(.73,6.72,1.3),(.70,7.06,1.41),(.63,7.6,1.65),(.57,8.15,1.84),(.50,8.9,2.09),(.44,9.55,2.23),(.37,10.6,2.5),(.27,11.3,2.7),(.23,12.,2.94),(.162,13.4,3.35),(.102,15.,4.)])[::-1]
mag=lambda m:np.interp(np.log(m),np.log(MS[:,0]),MS[:,1]);col=lambda m:np.interp(np.log(m),np.log(MS[:,0]),MS[:,2]);AU=215.03;K=4.2083/AU      # a (au) = K (M P^2)^(1/3)
def library(n=4_000_000,seed=1):
    g=np.random.default_rng(seed);m1=np.exp(g.uniform(np.log(.12),np.log(2.6),n));m2=m1*g.uniform(.1,1,n)**.7;m2=np.maximum(m2,.102);m3=np.exp(g.uniform(np.log(.102),np.log(2.6),n));top=np.maximum(m1,m3);k=g.uniform(0,1.5,n)*np.clip((top-.8)/.15,0,1);e=g.normal(0,.2,(3,n))
    L=[10**(-.4*(mag(m)+e[i]-k*(m==top))) for i,m in enumerate((m1,m2,m3))];S=sum(L);M=m1+m2+m3;f=m3/M;b=L[2]/S;o=np.argsort(S);return dict(MG=(-2.5*np.log10(S))[o],a=(M**(1/3)*(f-b))[o],pair=(1-b)[o],mp=(m1+m2)[o],m3=m3[o],s1=(np.maximum(L[0],L[1])/S)[o])
def table():
    t=pd.read_csv(H+'photometry.csv').set_index('ID');d=F.hosts().reset_index();d=d.join(t[['gaiabp','gaiarp','ebv','Teff','Kmag']],on='tic');d['a0']=d.semi_major_axis/d.parallax;d['a0_err']=d.a0*np.hypot(d.semi_major_axis_error/d.semi_major_axis,(d.parallax_error/d.parallax).fillna(.01))
    d['ebv']=d.ebv.fillna(.1);d['MG0']=d.gaia_g_mag+5*np.log10(d.parallax/100);d['MG']=d.MG0-2.5*d.ebv;d['colour']=d.gaiabp-d.gaiarp-1.3*d.ebv;d['depths']=(d.depth_ppt.fillna(0)+d.secondary_depth_ppt.fillna(0))/1e3;return d
if __name__=='__main__':
    B=library();d=table();R=[];S_=-B['MG'];d=d.sort_values('significance',ascending=False).drop_duplicates('review_id')
    for r in d.itertuples():
        lo,hi=r.MG0-2.5*1.6*r.ebv-.1,r.MG0-2.5*.5*r.ebv+.1;s=slice(*np.searchsorted(S_,[-hi,-lo]));k=B['pair'][s]>=min(.98,.85*r.depths);s=slice(s.start,s.stop,max(1,(s.stop-s.start)//60000));k=B['pair'][s]>=min(.98,.85*r.depths);a=B['a'][s][k]*K*r.period**(2/3)
        if len(a)<300: R.append((np.nan,)*6);continue
        up=np.quantile(a,.999);dn=-np.quantile(a,.001);top=max(up,dn);e=np.hypot(r.a0_err,.04*r.a0);
        p=B['mp'][s][k];w=B['pair'][s][k]>.93;p=p[w][:4000] if w.sum()>20 else np.array([np.nan]);x=np.exp(np.linspace(np.log(.05),np.log(30),400));F_=x/(p[:,None]+x)**(2/3)*K*r.period**(2/3);need=np.array([np.interp(r.a0,f,x) for f in F_[:600]]) if np.isfinite(p).all() else np.array([np.nan])
        R.append(((r.a0-top)/e,up,dn,*np.quantile(need,[.5,.05,.95])))
    d[['heavier','most_dark_third','most_bright_third','need','need_lo','need_hi']]=np.array(R);c='review_id tic gaia_dr4 tier period_days period eccentricity inclination significance solution_type a0 a0_err parallax gaia_g_mag MG colour ebv Teff depth_ppt secondary_depth_ppt depths dr4_K1 heavier most_dark_third most_bright_third need need_lo need_hi clock clock_swing_ratio'.split();x=d[c].sort_values('heavier',ascending=False);x.round(4).to_csv(H+'wobble.csv',index=False,lineterminator='\n')
    pd.set_option('display.width',260,'display.max_columns',40);print(len(d),'pairs;',(d.heavier>0).sum(),'over the most an ordinary triple gives;',(d.heavier>3).sum(),'by 3 errors');print(x[x.heavier>1].drop(columns=['gaia_dr4','solution_type']).round(3).head(90).to_string(index=False))
