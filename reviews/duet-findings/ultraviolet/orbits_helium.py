"""Evolved stars on round orbits with a light companion that glows in the far ultraviolet: how many, and what the orbit and the light say of the companion (helium.csv, helium-output.txt).
Mass of the core that stable overflow leaves at period P: Tauris & Savonije (1999), solar composition.  Radius: the hot star's FUV light set against a 0.5-Msun DA model of the same temperature (cooling.py) and its radius.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/orbits_helium.py > reviews/duet-findings/ultraviolet/helium-output.txt   (after orbits_excess.py; 5 s)"""
import os,sys,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import numpy as np,pandas as pd,cooling;from scipy.stats import fisher_exact;from scipy.optimize import brentq
q=pd.read_csv(H+'/orbits.csv');q['f']=1.0361e-7*q.semi_amplitude_primary**3*q.period*(1-q.eccentricity.fillna(0)**2)**1.5
w=q[~q.dwarf&(q.bp0>.55)&q.nss_solution_type.eq('SB1')&(q.fsep<4)&(q.f>.0005)].copy();n=lambda s,u:(s.up>u).sum()
print('evolved stars (BP-RP over 0.55) with a far-ultraviolet magnitude and more far-ultraviolet light than usual for their colour, by orbit; light = mass function under 0.008 Msun, heavy = 0.008-0.1')
for lo in(15,20,25,30):
    for ec in(.05,.1):
        for u in(1.,1.2,1.5,2.):
            a,b,c=(w[(w.period>lo)&k] for k in((w.f<.008)&(w.eccentricity<ec),(w.f<.008)&(w.eccentricity>.15),w.f.between(.008,.1)&(w.eccentricity<ec)));p=[fisher_exact([[n(a,u),len(a)-n(a,u)],[n(x,u),len(x)-n(x,u)]],alternative='greater')[1] for x in(b,c)]
            print(f'  P > {lo} d, round = e < {ec}, over {u} mag: round and light {n(a,u)} of {len(a)}, eccentric and light {n(b,u)} of {len(b)} (p {p[0]:.1g}), round and heavy {n(c,u)} of {len(c)} (p {p[1]:.1g})')
s=w[(w.period>20)&(w.f<.008)&(w.eccentricity<.13)&(w.up>1.2)].copy();core=lambda P:(P/1.2e5)**(1/4.5)+.12
def sini(f,m2,m1): return (f*(m1+m2)**2)**(1/3)/m2
T=cooling.tab()[.5];lg=T.logg;Rm=np.sqrt(.5*6.674e-8*1.989e33/10**lg)/6.957e10
def radius(MF,t): return np.interp(t,T.Teff,Rm)*10**(.2*(np.interp(t,T.Teff,T.FUV)-MF))
s['core']=core(s.period)
for m in(1.2,1.6,2.4): s[f'sini{m}']=sini(s.f,s.core,m)
for t in(15000,20000,30000,40000): s[f'R{t//1000}']=[radius(x,t) for x in s.MF0]
s['FN0']=s.fuv_mag-s.nuv_mag-.1*s.E;s=s.sort_values('MF0')
print(f'\n{len(s)} stars: round (e < 0.13), light, over 20 d and 1.2 mag');print(s[['tic','period','eccentricity','semi_amplitude_primary','f','bp0','MG0','E','fuv_mag','FN0','MF0','up','core','sini1.2','sini1.6','sini2.4','R15','R20','R30','R40']].round(4).to_string(index=False))
s.round(4).to_csv(H+'/helium.csv',index=False,lineterminator='\n')
print('largest mass function among them %.4f; an edge-on orbit gives %.4f, %.4f and %.4f for giants of 1.2, 1.6 and 2.4 Msun at 40 d; round orbits over 20 d with 0.008-0.02: %d of %d over 1.2 mag'%(s.f.max(),*(core(40)**3/(core(40)+m)**2 for m in(1.2,1.6,2.4)),*(lambda k:((k.up>1.2).sum(),len(k)))(w[(w.period>20)&w.f.between(.008,.02)&(w.eccentricity<.13)])))
x=s[s.tic==70723522].iloc[0];print(f"\nTYC 6992-827-1 (TIC 70723522), published from Hubble spectra as 0.28 Msun at 15,750 K beside 1.31 Msun, i 26 +- 2 deg, K1 5.38 (arXiv 2211.08440): here core {x.core:.3f} Msun, i {np.degrees(np.arcsin(sini(x.f,x.core,1.31))):.0f} deg, radius at 15,750 K {radius(x.MF0,15750):.4f} Rsun (log g {np.log10(6.674e-8*.28*1.989e33/(radius(x.MF0,15750)*6.957e10)**2):.2f})")
y=q[q.tic==200436851].iloc[0];print('\nTIC 200436851, a dwarf: P %.3f e %.3f K1 %.2f f %.4f M_FUV %.2f bp0 %.2f M_G %.2f'%(y.period,y.eccentricity,y.semi_amplitude_primary,y.f,y.MF0,y.bp0,y.MG0))
for m1 in(.85,.95,1.05): print('  star of %.2f Msun: companion at least %.2f Msun'%(m1,brentq(lambda m:m**3/(m1+m)**2-y.f,.05,3)))
for m,t in cooling.tab().items():
    t=t[t.Teff.between(7000,90000)].sort_values('FUV');te=np.interp(y.MF0,t.FUV,t.Teff);print(f'  white dwarf of {m} Msun: {te:.0f} K, cooling for {np.interp(y.MF0,t.FUV,t.Age)/1e6:.0f} Myr')
from orbits_excess import z
E=z.E.fillna(.05);z['bp0']=z.bp_rp-1.31*E;z['MG0']=z.phot_g_mean_mag+5*np.log10(z.parallax/100)-2.7*E;z['dwarf']=z.MG0>np.interp(z.bp0,[.3,.7,.85,1.,1.3,2],[1.3,2.6,3.2,3.9,5,7])          # stars GALEX never saw: dust 0.05
z=z[~z.dwarf&(z.bp0>.55)&(z.nss_solution_type=='SB1')].copy();z['f']=1.0361e-7*z.semi_amplitude_primary**3*z.period*(1-z.eccentricity**2)**1.5;z=z[(z.period>25)&z.f.between(.0005,.008)&(z.eccentricity<.1)];z['fuv_seen']=z.fuv_mag.notna()&(z.fuv_magerr<.36)
print(f'\n{len(z)} evolved stars of the search are round, light and over 25 d: {z.fuv_seen.sum()} with a far-ultraviolet magnitude, {(z.looked&~z.fuv_seen).sum()} looked at without one, {(~z.looked).sum()} never looked at (round-light.csv)')
z[['tic','period','eccentricity','semi_amplitude_primary','f','phot_g_mean_mag','bp_rp','parallax','ra','dec','looked','fuv_seen']].round(5).sort_values('f').to_csv(H+'/round-light.csv',lineterminator='\n')
