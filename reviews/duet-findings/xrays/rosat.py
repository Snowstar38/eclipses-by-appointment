"""ROSAT's sky survey of 1990-91 as a test of what eROSITA's shows, on the half of the sky eROSITA's public data leave out, and as a look at the same stars thirty years apart.
How bright a pair's corona is for its period and temperature is learned from eRASS1 alone (counts.py, stars.py: a power law in period, linear in temperature, lognormal scatter; Poisson likelihood), then the share of rows ROSAT should have caught is foretold.
Only one number is taken from ROSAT itself, how many counts it needs, set on the western half.   rosat.csv: 2RXS sources within 60 arcsec of a row (matched by Fable 5.1); stars-east.csv: stars.py's values for l < 179.4.
Run from the repository root:  python3 reviews/duet-findings/xrays/rosat.py > reviews/duet-findings/xrays/rosat-output.txt"""
import os,sys,numpy as np,pandas as pd;from scipy.stats import poisson,norm,spearmanr;from scipy.optimize import minimize,brentq;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','old-stars')];import isofit as IF
from astropy.coordinates import SkyCoord
E1=9.3e-13;ER=7.8e-12      # erg/cm2 a count: eRASS1 0.2-2.3 keV; ROSAT PSPC 0.1-2.4 keV, coronae of ordinary hardness (8.31 + 5.30 HR1, HR1 -0.1; Schmitt et al. 1995)
def light(a):
    a=a[a.plx>.2].copy();a['MG']=a.G+5*np.log10((a.plx+.03)/100);a['T']=np.clip(5772/IF.Tcol(.82,0)*IF.Tcol(a.bp_rp-.03,0),3600,9500);a['fbol']=2.518e-5*10**(-.4*(a.G+IF.bc(np.clip(a['T'],3900,8000))));c=SkyCoord(a.ra.values,a.dec.values,unit='deg');a['blat']=c.barycentrictrueecliptic.lat.deg;a['D']=4*np.pi*(3.0857e21/(a.plx+.03))**2;return a[np.isfinite(a.fbol)&np.isfinite(a.P)]
R=pd.read_csv(H+'/rosat.csv').set_index('row_id');W=pd.read_csv(H+'/stars.csv').set_index('row_id');C=pd.read_csv(H+'/counts.csv').set_index('row_id');Ea=light(pd.read_csv(H+'/stars-east.csv').set_index('row_id'));We=light(W.join(C[['exp','n','bkg']],how='inner'));We=We[(We.exp>0)&(We.bkg/We.exp<.05)]
det=pd.read_csv(H+'/detected.csv').set_index('row_id')
# ROSAT's exposure at each row from the exposures of its sources against ecliptic latitude
al=pd.concat([Ea,We]);j=al.join(R[['exposure']],how='inner');b=np.array([-90,-75,-65,-50,-30,0,30,50,65,75,90]);md=[j.exposure[(j.blat>=u)&(j.blat<v)].median() for u,v in zip(b[:-1],b[1:])];nn=[int(((j.blat>=u)&(j.blat<v)).sum()) for u,v in zip(b[:-1],b[1:])];print('ROSAT exposure (s, median) by ecliptic latitude:','; '.join('%d to %d: %.0f (%d)'%q for q in zip(b[:-1],b[1:],md,nn)))
for a in(Ea,We): a['ex']=np.interp(a.blat,(b[:-1]+b[1:])/2,md);a['sep']=R.sep_as.reindex(a.index);a['hit']=a.sep<=40;a['far']=a.sep>40
q=norm.ppf((np.arange(25)+.5)/25)
kinds={'dwarfs under 6,300 K':lambda a:a.MG.between(2.6,12)&(a['T']<6300)&a.P.between(.3,60),'giants':lambda a:(a.MG<2.6)&(a['T']<5600)&(a.P<300)}
def mu(x,a): return x[0]+x[1]*np.log10(a.P/6)+x[2]*(a['T']-5500)/500
def nll(x,a):
    l=10**(mu(x,a).values[:,None]+abs(x[3])*q)*(a.fbol*a.exp/E1).values[:,None]+a.bkg.values[:,None];return -np.log(poisson.pmf(a.n.values[:,None],l).mean(1)+1e-300).sum()
X={};
for nm,f in kinds.items():
    k=We[f(We)];src=poisson.sf(k.n-1,k.bkg)<1e-4;k=k[~src|k.index.isin(det.index)];x=min((minimize(nll,s,args=(k,),method='Nelder-Mead',options=dict(maxiter=3000,xatol=1e-3,fatol=1e-2)) for s in([-4.8,-1,-.3,.5],[-4.4,-.5,0,.8])),key=lambda r:r.fun).x;X[nm]=x
    print(f'{nm}: {len(k)} rows in eRASS1; median log L_X/L_bol {x[0]:.2f} at 6 d and 5,500 K, period power {x[1]:.2f}, {x[2]:+.2f} dex per 500 K, scatter {abs(x[3]):.2f} dex')
def prob(a,x,N): return 1-poisson.cdf(5,(10**(mu(x,a).values[:,None]+abs(x[3])*q)*(a.fbol*a.ex/ER).values[:,None])*N).mean(1)
sel=lambda S:[(S[f(S)],X[nm]) for nm,f in kinds.items()]
chance=40**2/(60**2-40**2)
def seen(k): return k.hit.sum()-k.far.sum()*chance
tot=sum(seen(k) for k,_ in sel(We));N=brentq(lambda n:sum(prob(k,x,n).sum() for k,x in sel(We))-tot,.05,20);print(f"set on the west: six counts at {N:.2f} of the nominal rate, for {tot:.0f} rows with a source")
print('\nEast, never used: rows with a ROSAT source within 40 arcsec (chance matches expected from the 40-60 arcsec ring), against the number foretold')
rng=np.random.default_rng(0)
def line(t,k,p,e=None): print(f'  {t:34s} rows {len(k):4d}  foretold {p.sum():5.1f} +- {np.sqrt((p*(1-p)).sum()):.1f}   seen {k.hit.sum():3d}  (by chance {k.far.sum()*chance:.1f})')
for (k,x),nm in zip(sel(Ea),kinds):
    p=prob(k,x,N);line(nm,k,p);h=k.hit.values;print(f'     mean foretold chance: rows with a source {p[h].mean():.3f}, rows without {p[~h].mean():.4f};  area under the curve {np.mean([(p[i]>p[~h]).mean() for i in np.where(h)[0]]):.2f}')
    flat=[x[0],0,0,x[3]];g=lambda z:sum(prob(k,[z,0,0,x[3]],N))-p.sum();z=brentq(g,-8,-2);pf=prob(k,[z,0,0,x[3]],N);L=lambda p:np.log(np.where(h,p,1-p)).sum();print(f'     log-likelihood gain over brightness alone (one L_X/L_bol for all): {L(p)-L(pf):+.1f}')
    Pb=[.3,2,3,4.5,7,12,60] if 'dw' in nm else [0,10,20,40,300]
    for u,v in zip(Pb[:-1],Pb[1:]): m=(k.P>=u)&(k.P<v);line(f'   {u}-{v} d',k[m],p[m.values]);print(f'{"":60s}brightness alone foretells {pf[m.values].sum():.1f}')
print('\nThirty years apart: western rows on their star in eRASS1 whose light then would give ROSAT 12 counts or more, ecliptic latitudes under 65 deg (nearer the poles its exposure changes too fast to guess)')
z=We[We.index.isin(det.index)].copy();z['Fe']=(z.n-z.bkg)/z.exp*E1;z['ex']=R.exposure.reindex(z.index).fillna(z.ex);z['due']=z.Fe/ER*z.ex;z=z[(z.due>=12)&(z.blat.abs()<65)].sort_values('due',ascending=False);z['cts']=R.count_rate.reindex(z.index).where(z.hit)*z.ex;z['ratio']=np.log10(z.cts/z.due);z['sig']=np.hypot(1/np.sqrt(z.cts),1/np.sqrt(z.n))/2.303
print(z[['P','G','MG','T','n','ex','due','cts','ratio','sig']].round(2).to_string());h=z.hit;print(f'  {len(z)} rows, {h.sum()} seen by ROSAT; ROSAT over eROSITA {z.ratio[h].median():+.2f} dex (median), scatter {1.4826*np.median(np.abs(z.ratio[h]-z.ratio[h].median())):.2f}, of which counting {np.sqrt((z.sig[h]**2).median()):.2f}; not seen, so fainter than some 8 counts then, by a factor of:',' '.join('%s %.0f'%(r,z.due[r]/8) for r in z.index[~h]))
print('\nEastern rows with a source, brightest for their light first');v=Ea[Ea.hit].copy();v['logR']=np.log10(R.count_rate.reindex(v.index)*ER/v.fbol);v['logLX']=np.log10(R.count_rate.reindex(v.index)*ER*v.D);print(v[['tic','P','e','G','bp_rp','MG','T','sep','logLX','logR']].sort_values('logR',ascending=False).round(2).to_string())
