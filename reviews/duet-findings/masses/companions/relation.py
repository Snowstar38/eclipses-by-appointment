"""Masses, radii and surface gravities of the companions fitted by eclipse_fit.py, and what they depend on. M1 from the light curve's stellar density and Gaia's
temperature (Enoch et al. 2010, no metallicity term), M2 from the mass function, R2 from M2 and g2. An eccentricity under 3 sigma is taken as zero.
The yardstick is a zero-age one: the Baraffe et al. (2015) radii at 0.5 Gyr from 0.15 Msun up (the grid that ships with ysoisochrone) and at 10 Gyr up to
0.11 Msun (masses/r493_consistency.py); it serves to compare samples, not to test the models. Published: arXiv 2312.11339, 2502.09267, 2610.18338 (34 rows).
Run from the repository root:  python3 reviews/duet-findings/masses/companions/relation.py > reviews/duet-findings/masses/companions/relation-output.txt   (writes companions.csv)"""
import os,warnings,numpy as np,pandas as pd,scipy.optimize as so
from scipy.stats import spearmanr
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));P_=lambda f:os.path.join(H,f)
f=pd.read_csv(P_('fits.csv'));d=f[f.note=='ok'].drop(columns='note').merge(pd.read_csv(P_('sample.csv')),on='row_id').merge(pd.read_csv(P_('gaia-dr3.csv')).rename(columns={'b':'b_gal'}),left_on='sid',right_on='source_id',how='left')
d['Kf']=(d.K_err/d.K_src).fillna(.03);e,ee=d.gaia_eccentricity,d.e_err;c=(e>0)&((e<3*ee)|(ee.isna()&(e<.05)));d['e_use']=np.where(c,0,e)
Fo=np.sqrt(1-e**2)/(1+d.esinw);Fn=np.where(c,1.,Fo);d['lg']+=2*np.log10(Fn/Fo)-np.where(c,.5*np.log10(1-e**2),0);d['lrho']+=3*np.log10(Fn/Fo);d['aR']*=Fn/Fo
d['es_e']=np.where(c,np.minimum(ee.fillna(.02),.03)*.7,np.hypot(ee.fillna(.01)*np.sin(np.radians(d.w)),e*np.cos(np.radians(d.w))*np.radians(d.w_err.fillna(10))))
X=np.log10(d.Teff)-4.1;Fm=1.0361e-7*d.gaia_K1_kms**3*d.P*(1-d.e_use**2)**1.5/d.sini**3;rho2=0.
for _ in range(4):
    r1=np.log10(np.maximum(10**d.lrho-d.k**3*rho2,.3*10**d.lrho));d['M1']=10**(.458+1.430*X+.329*X**2-.042*r1+.067*r1**2+.010*r1**3)
    d['M2']=[so.brentq(lambda m:m**3/(M+m)**2-q,1e-5,90) for q,M in zip(Fm,d.M1)];d['R2']=np.sqrt(6.6743e-8*d.M2*1.98841e33/10**d.lg)/6.957e10;rho2=d.M2/d.R2**3
d['R1_shape']=d.R2/d.k;d['R1_ratio']=d.R1_shape/d.R1;d['lg_err']=np.sqrt(d.lg_e**2+(.434*d.Kf)**2+(.868*d.es_e)**2+.01**2)
d['good']=(d.lg_e<.06)&(d.Kf<.08)&(d.b+d.k<1)&(d.beta<2)&(d.depth_scatter<.12)&(d.n_ecl>=2)&(d.es_e<.06)&d.w.notna()&(abs(np.log(d.depth/d.d1))<.3)&d.M2.between(.09,.75)
d['good']&=~d.row_id.isin(pd.read_csv(P_('../inverted/sides.csv')).query("side=='B'").row_id)      # there the stacked eclipse hides the companion and its depth is light, not area
rm=np.array([[.08,.0971],[.1,.1206],[.11,.1311],[.15,.1744],[.2,.2165],[.25,.2505],[.3,.2894],[.35,.3259],[.4,.3666],[.5,.4568],[.6,.5503],[.7,.6327],[.8,.7144]]);ref=lambda m:np.interp(m,rm[:,0],rm[:,1])
d['dR']=d.R2/ref(d.M2)-1;d['dR_err']=np.hypot(1.15*d.lg_err/2,.9*d.Kf);mad=lambda x:1.4826*np.median(np.abs(x-np.median(x)))
def med(x,s=1): g=np.random.default_rng(s);x=np.asarray(x);return np.median(x),np.std([np.median(g.choice(x,len(x))) for _ in range(500)]),len(x)
def reg(w,y,T,sc):
    A=np.column_stack([np.ones(len(w))]+[t for _,t in T]);Y=w[y].values;F=lambda i:so.least_squares(lambda c:(A[i]@c-Y[i])/sc,np.zeros(A.shape[1]),loss='soft_l1').x;g=np.random.default_rng(2);c=F(np.arange(len(w)));b=np.std([F(g.integers(0,len(w),len(w))) for _ in range(300)],0)
    print(f'  {y}, {len(w)} rows: '+', '.join(f'{n} {a:+.3f} +- {s:.3f}' for (n,_),a,s in zip([('constant',0)]+T,c,b)))
if __name__=='__main__':
    q=d[d.good].copy();w=q[abs(q.dR)<.25].copy();print(f'{len(d)} rows fitted, {len(q)} clean, {len(w)} within 25% of the yardstick radius; median formal error of log g2 {w.lg_e.median():.3f}, with K1, e sin w and 0.01 floor {w.lg_err.median():.3f}')
    U=pd.concat([pd.read_csv(P_(f'published-{n}.csv')).assign(src=n) for n in('2312.11339','2502.09267','2610.18338')]);U['dR']=U.R2/ref(U.M2)-1;U=U[U.name!='J1741+31'].drop_duplicates('name')
    print('R2 over the yardstick, minus 1: this sample %.3f +- %.3f (%d), published %.3f +- %.3f (%d)'%(*med(w.dR),*med(U.dR)));print(f'  scatter {mad(w.dR):.3f}, expected {w.dR_err.median():.3f}')
    for nm,B,m,p in(('M2',((.09,.15),(.15,.2),(.2,.25),(.25,.35),(.35,.5),(.5,.75)),'M2','M2'),('P',((0,4),(4,6),(6,10),(10,60)),'P','P')):
        for a,b in B: x,y=w[w[m].between(a,b)],U[U[p].between(a,b)];print(f'  {nm} {a}-{b}: %.3f +- %.3f (%d); published %.3f +- %.3f (%d); here median M2 {x.M2.median():.3f}, R2 {x.R2.median():.3f}, log g2 {x.lg.median():.3f}'%(*med(x.dR),*med(y.dR)))
    for l,z in(('RUWE under 1.25 and R1 from the shape within a tenth of Gaia\'s',w[(w.ruwe<1.25)&w.R1_ratio.between(.9,1.1)]),('K1 error under 0.03 as published',w[(w.K_err/w.K_src)<.03]),('host under 6,200 K',w[w.Teff<6200]),('host over 6,200 K',w[w.Teff>=6200])): print('  '+l+': %.3f +- %.3f (%d)'%med(z.dR))
    print('regressions (log P from 7 d, M2 from 0.4 per 0.1 Msun, host Teff from 6,000 per 500 K, M1 from 1.2 per 0.1 Msun)')
    T=lambda w,m=None:([('[M/H]',w[m].clip(-1,.5).values+.3)] if m else [])+[('log P',np.log10(w.P.values/7)),('M2',(w.M2.values-.4)/.1),('Teff',(w.Teff.values-6000)/500),('M1',(w.M1.values-1.2)/.1)]
    reg(w,'dR',T(w),.05);k=w[w.mh_gspphot.notna()];reg(k,'dR',T(k,'mh_gspphot'),.05)
    if os.path.exists(P_('secondaries.csv')):
        z=pd.read_csv(P_('secondaries.csv'));d=d.merge(z[['row_id','sec_depth','sec_err','sec_phase','sn']],on='row_id',how='left');z=w.merge(z,on='row_id');z=z[(z.sn>5)&(z.sec_depth>0)&(z.sec_depth/z.k**2<1)].copy();z['shrink']=.93*z.sec_depth/(1-z.sec_depth)*(1+z.M1/z.M2)
        print(f'companion light: {len(z)} second eclipses over 5 sigma. If the companion\'s lines pulled Gaia\'s velocity in full proportion to its light, M2 would be low and dR high by the "shrink"')
        for a,b in((0,.02),(.02,.04),(.04,.07),(.07,.12),(.12,.4)): x=z[z.shrink.between(a,b)];print(f'  shrink {a}-{b}: dR %.3f +- %.3f (%d), M2 {x.M2.median():.2f}'%med(x.dR))
        g=np.random.default_rng(1);F=lambda i:np.polyfit(z.shrink.values[i],z.dR.values[i],1)[0];print('  slope of dR on the shrink %.2f +- %.2f (1 = full pull)'%(F(np.arange(len(z))),np.std([F(g.integers(0,len(z),len(z))) for _ in range(500)])))
        z['MT']=z.Tmag+5*np.log10(z.parallax/100)-.75*z.ag_gspphot.fillna(0)-2.5*np.log10(z.sec_depth);z=z[np.isfinite(z.MT)];c=np.polyfit(z.M2,z.MT,3)
        for _ in range(6): r=z.MT-np.polyval(c,z.M2);g_=abs(r)<.8;c=np.polyfit(z.M2[g_],z.MT[g_],3)
        z['dMT']=z.MT-np.polyval(c,z.M2);print(f'TESS-band absolute magnitude of the companion, {len(z)} rows: cubic in M2 {np.round(c,3)}, scatter {mad(z.dMT):.2f} mag; '+', '.join(f'{m}: {np.polyval(c,m):.2f}' for m in(.15,.2,.3,.4,.5,.6,.7)));z=z[abs(z.dMT)<.9];reg(z,'dMT',T(z),.25)
        s=spearmanr(z.dR,z.dMT);sl=np.median(z.M2*np.polyval(np.polyder(c),z.M2));cv=np.cov(z.dR.clip(-.15,.25),z.dMT)[0,1];print(f'  dR against dMT: Spearman {s[0]:.2f} (p {s[1]:.0e}); an error in ln M2 moves dR by -0.87 and dMT by {-sl:.1f}, so the covariance {cv:.4f} is an M2 error of {np.sqrt(max(0,-cv/(.87*-sl))):.3f}');d=d.merge(z[['row_id','MT']],on='row_id',how='left')
    o=q[abs(q.dR)>.2].sort_values('dR');print('clean rows over 20% from the yardstick');print(o[['row_id','P','M2','R2','dR','lg','lg_err','gaia_eccentricity','esinw','R1_ratio','ruwe','depth']].round(3).to_string(index=False))
    C=['row_id','tic','P','T0','n_ecl','n_sec','T14_h','depth','b','b_e','k','k_e','aR','aR_e','lrho','lg','lg_e','lg_err','M1','M2','R2','dR','dR_err','R1_ratio','good']+[c for c in('sec_depth','sec_err','sec_phase','MT') if c in d];d[C].round(5).to_csv(P_('companions.csv'),index=False,lineterminator='\n')
