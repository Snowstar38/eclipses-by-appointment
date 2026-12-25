"""How far the no-velocity fits of systems.py can be trusted: against eleven pairs with masses from velocities (published-ages.csv) and against Gaia's K1 (ages.csv).
Run from the repository root:  python3 reviews/duet-findings/old-stars/check.py > reviews/duet-findings/old-stars/check-output.txt"""
import os,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__));p=pd.read_csv(os.path.join(H,'published-ages.csv'));pd.set_option('display.width',200)
half=lambda d,a,x:np.where(d[a]>x,d[a]-d[a+'_lo'],d[a+'_hi']-d[a])
for a in('M1','M2','age'): p['d'+a]=p[a]-p[a+'_pub'] if a=='age' else 100*(p[a]/p[a+'_pub']-1);p['z'+a]=(p[a]-p[a+'_pub'])/half(p,a,p[a+'_pub'])
p['d_total']=100*((p.M1+p.M2)/(p.M1_pub+p.M2_pub)-1);print(p[['row_id','M1','M1_pub','M2','M2_pub','d_total','age','age_pub','dage','mh','mh_pub','chi2_bin']].round(3).to_string(index=False))
print('fit less published: M1 %+.1f%% (scatter %.1f), M2 %+.1f%% (%.1f), M1 + M2 %+.1f%% (%.1f), age %+.1f Gyr (%.1f); in its own errors M1 %.1f, M2 %.1f, age %.1f (rms)'%(p.dM1.mean(),p.dM1.std(),p.dM2.mean(),p.dM2.std(),p.d_total.mean(),p.d_total.std(),p.dage.mean(),p.dage.std(),*[(p['z'+a]**2).mean()**.5 for a in('M1','M2','age')]))
a=pd.read_csv(os.path.join(H,'ages.csv'));G={'R2163':57.342,'R2327':39.105};a['K1_gaia']=[G.get(r,k) for r,k in zip(a.row_id,a.K1_gaia)];a=a[a.K1_gaia.notna()];print("K1 the fit expects, Gaia's, and the companion's share of the light")
for r in a.itertuples(): print(f'  {r.row_id}: {r.K1:.1f} (+{r.K1_hi-r.K1:.1f} -{r.K1-r.K1_lo:.1f}), Gaia {r.K1_gaia:.1f}, light {r.l/(1+r.l):.3f}')
