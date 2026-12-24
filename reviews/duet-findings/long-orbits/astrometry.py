"""Gaia DR4's astrometric orbits (AstroSpectroSB1, 165 of the 355 long-orbit additions, dr4-nss-rows.csv) against the eclipses.
1. Inclination: cos i over its error, and what is left beyond the largest |cos i| at which the pair still eclipses at its closer conjunction.
2. Size: photocentre orbit a0 (over DR4's parallax) against star 1's own orbit a1 from K1, P, e, i. a0/a1 = 1 - B (1+q)/q, B the companion's share of
   the G light. Rows whose second eclipse is under 10 ppt need B near 0, which tests DR4's sizes and errors; a second eclipse of depth d2 needs
   B >= d2 (the review's TESS depths; the companion cannot lose more light than it has).
3. The companion's light share B with q from the mass function at edge.py's M1, against d2, and the rows whose light share has no second eclipse yet.
Writes astrometry.csv. Run from the repository root:  python3 reviews/duet-findings/long-orbits/astrometry.py > reviews/duet-findings/long-orbits/astrometry-output.txt"""
import os,numpy as np,pandas as pd
from scipy.optimize import brentq
H=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(os.path.join(H,'dr4-nss-rows.csv'))
h=pd.read_csv(os.path.join(H,'..','..','2026-12-23-long-appointments','host-stars.csv')).set_index('review_id');E=pd.read_csv(os.path.join(H,'edge.csv')).set_index('review_id')
x=d[d.solution_type=='AstroSpectroSB1'].copy();x['Pe']=x.rid.map(h.period_days);x=x[abs(x.period/x.Pe-1)<.01].set_index('rid')
for a,b in(('d1','depth_ppt'),('d2','secondary_depth_ppt'),('G','gaia_g_mag')): x[a]=h[b].reindex(x.index)
sw=x.d2>x.d1;x.loc[sw,['d1','d2']]=x.loc[sw,['d2','d1']].values           # the review's reference is not always the deeper kind
i=np.radians(x.inclination);x['ci']=np.cos(i);x['sci']=np.radians(x.inclination_error)*np.sin(i)
def zeta(p): return f'n {len(p)}, robust width {p.abs().median()/.6745:.2f}, >2: {(p.abs()>2).sum()} (chance {.0455*len(p):.1f}), >3: {(p.abs()>3).sum()}'
j=x.join(E[['R1','M1','M2','a','Teff','MG']]);R2=np.minimum(j.M2.clip(upper=1.5)**.9,j.R1);cap=(j.R1+R2)/(j.a*(1-j.eccentricity**2)/(1+j.eccentricity*np.abs(np.sin(np.radians(j.arg_periastron)))))
x['cap']=cap;x['pull']=x.ci/x.sci;x['beyond']=np.sign(x.ci)*(x.ci.abs()-cap).clip(lower=0)/x.sci
print('cos i / error:',zeta(x.pull),f', median error {x.inclination_error.median():.1f} deg; orbits inclined past 90 deg: {(x.ci<0).sum()}');y=x.beyond.dropna();print('beyond the eclipse limit:',f'n {len(y)}, >1: {(y.abs()>1).sum()}, >2: {(y.abs()>2).sum()}, >3: {(y.abs()>3).sum()}');print(x[x.beyond.abs()>1.7][['period','eccentricity','inclination','inclination_error','cap','beyond','gof','G']].round(3).to_string())
for lo,hi in((0,1),(1,2),(2,3),(3,5),(5,12)):
    k=x[x.inclination_error.between(lo,hi)];print(f'  sigma_i {lo}-{hi} deg:',zeta(k.pull),'beyond the limit >2:',int((k.beyond.abs()>2).sum()))
a1=x.semi_amplitude_primary*x.period*86400*np.sqrt(1-x.eccentricity**2)/2/np.pi/1.495978707e8/np.sin(i);x['r']=x.semi_major_axis/x.parallax/a1
x['er']=x.r*np.sqrt((x.semi_major_axis_error/x.semi_major_axis)**2+(x.parallax_error/x.parallax)**2+(x.semi_amplitude_primary_error/x.semi_amplitude_primary)**2+(x.eccentricity*x.eccentricity_error/(1-x.eccentricity**2))**2)
print(f'a0/a1: median {x.r.median():.3f}, 16-84% {x.r.quantile(.16):.2f}-{x.r.quantile(.84):.2f}, median error {x.er.median():.3f}')
def comb(k,l):
    w=1/k.er**2;m=(k.r*w).sum()/w.sum();z=(k.r-m)/k.er;print(f'  {l}: n {len(k)}, weighted mean {m:.3f}+-{w.sum()**-.5:.3f}, scatter/error robust {1.4826*(z-z.median()).abs().median():.2f}, above 1 by 2 sigma: {((k.r-1)/k.er>2).sum()}')
comb(x[x.d2<10],'second eclipse under 10 ppt');comb(x[(x.d2<10)&(j.R1>3)],'  of them giants, R1 > 3');k0=x[(x.d2<10)].join(j[['M1']]);qq=[brentq(lambda q:q**3*m/(1+q)**2-1.0361e-7*K**3*P*(1-e*e)**1.5/np.sin(ii)**3,1e-3,20) for m,K,P,e,ii in zip(k0.M1,k0.semi_amplitude_primary,k0.period,k0.eccentricity,np.radians(k0.inclination))]
cc=1-k0.d2/1000*(1+np.array(qq))/np.array(qq);k0['r']=k0.r/cc;k0['er']=k0.er/cc;comb(k0,'  the first set with each companion given the light its second eclipse takes away')
g3=pd.read_csv(os.path.join(H,'gaia-dr3-rows.csv')).set_index('source_id').parallax;k3=x[x.d2<10].copy();k3['r']=k3.r*k3.parallax/h.gaia_dr3.reindex(k3.index).map(g3);comb(k3[k3.r.notna()],'  the first set with DR3 parallaxes instead')
comb(x[x.d2.between(10,30)],'10-30 ppt');comb(x[x.d2.between(30,80)],'30-80 ppt');comb(x[x.d2>80],'over 80 ppt');comb(x[x.d2.isna()],'no second eclipse seen')
# light share from the mass function at M1: q, then B = (1-r) q/(1+q)
f=1.0361e-7*x.semi_amplitude_primary**3*x.period*(1-x.eccentricity**2)**1.5/np.sin(i)**3
x['q']=[brentq(lambda q:q**3*m/(1+q)**2-ff,1e-3,20) if np.isfinite(m) else np.nan for ff,m in zip(f,j.M1)]
x['B']=(1-x.r)*x.q/(1+x.q);x['eB']=x.er*x.q/(1+x.q)
k=x[x.d2.notna()&x.B.notna()].copy();z=(k.B-k.d2/1000)/k.eB;print(f'light share B against the second eclipse depth: {len(k)} rows, below d2 by 2 sigma: {(z<-2).sum()}, 3 sigma: {(z<-3).sum()}; B - d2 median {(k.B-k.d2/1000).median():+.3f}');print('  below by 1.8 sigma:');print(k[z<-1.8][['period','eccentricity','q','r','er','B','eB','d2','d1','gof','G']].round(3).to_string())
from scipy.stats import spearmanr;print('  Spearman B with d2: %.2f, p %.1e'%spearmanr(k.B,k.d2))
hi=k[k.B/k.eB>4].sort_values('B',ascending=False);print('light share above 4 sigma:');print(hi[['period','q','r','er','B','eB','d2','d1','G']].round(3).to_string())
n=x[x.d2.isna()&(x.B/x.eB>4)];print('the same with no second eclipse:');print(n.join(j[['R1','M1']])[['period','eccentricity','q','r','B','eB','d1','R1','M1','gof','G']].round(3).to_string())
x[['period','eccentricity','inclination','inclination_error','cap','beyond','r','er','q','B','eB','d1','d2']].round(5).to_csv(os.path.join(H,'astrometry.csv'),index_label='review_id',lineterminator='\n')
