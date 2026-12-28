"""Do close partners light up a giant's chromosphere?  The core of H-alpha in DESI's spectra of the giants with a DR4 orbit, against the partner's distance in radii of the giant.
Filling of the core: median over +-2 A of what barium.py's model leaves, over the level 8-20 A away; in widths of the ordinary giants' scatter at that temperature.  Radius from G, Gaia's parallax and Teff.
After barium.py measure.  Run from the repository root:  python3 reviews/duet-findings/spectra/chromospheres.py > reviews/duet-findings/spectra/chromospheres-output.txt"""
import os,sys,numpy as np,pandas as pd
from scipy.stats import fisher_exact
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);import barium as b
S=b.joined();G=np.load(b.D+'rows-0.npz')['GR'];R=np.load(b.D+'left-R.npy',mmap_mode='r');d=abs(G-6564.61);k=np.flatnonzero(d<20.5);r=np.array(R[:,k[0]:k[-1]+1]);x=d[k[0]:k[-1]+1]
S['fill']=(np.median(r[:,x<2],1)-np.median(r[:,x>8],1))[S.row.values];S=S[(r[:,x<2]!=0).all(1)[S.row.values]].copy()
c=S[~S.orbit];e=pd.qcut(c.teff,15,retbins=True,labels=False)[1];f=lambda t:np.clip(np.searchsorted(e,t)-1,0,14);g=c.fill.groupby(f(c.teff));m=g.median();s=g.agg(lambda v:1.4826*np.median(abs(v-v.median())));S['z']=(S.fill-m.reindex(f(S.teff)).values)/s.reindex(f(S.teff)).values
o=S[S.orbit&S.period.notna()&~S.solution_type.fillna('').str.startswith('Puls')].copy();Mb=o.gm+5*np.log10(o.plx/100)-.1-.35*np.clip((5100-o.teff)/600,0,3);o['radius']=10**(-.2*(Mb-4.74))*(5772/o.teff)**2;o['apart']=215*((1.3+o.m2)*(o.period/365.25)**2)**(1/3)*(1-o.eccentricity)/o.radius
print('giants with no DR4 orbit over 4 widths: %.4f of %d'%((S[~S.orbit].z>4).mean(),(~S.orbit).sum()));print('partner, closest approach in radii of the giant (giants of 1.3 Msun, mean tilt):')
for l,h in((1,4),(4,6),(6,8),(8,11),(11,16),(16,30),(30,60),(60,1e4)): v=o[(o.apart>=l)&(o.apart<h)];print(f'  {l:>3g}-{h:<6g} {len(v):4d}  H-alpha filled in over 4 widths: {(v.z>4).sum():3d} = {(v.z>4).mean():.3f}   median {v.z.median():+.2f}')
for t in(8,11): n=o[o.apart<t];w=o[o.apart>=t];print(f'within {t} radii {(n.z>4).sum()}/{len(n)}, beyond {(w.z>4).sum()}/{len(w)}: Fisher p {fisher_exact([[(n.z>4).sum(),(n.z<=4).sum()],[(w.z>4).sum(),(w.z<=4).sum()]])[1]:.1e}')
v=o[o.z>4].sort_values('apart');print('\nthe filled ones:');print(v[['source_id','period','eccentricity','m2','teff','radius','apart','z']].round(2).to_string(index=False))
c=S[~S.orbit&(S.nss.fillna(0)==0)&S.rv.notna()&S.vd.notna()].copy();c['dv']=abs(c.vd-c.rv);c['gb']=pd.cut(c.gm,[0,12,12.5,13,13.5,14,14.6]);h=c[c.z>4];w=h.gb.value_counts(normalize=True);print('\nfilled ones with no orbit in Gaia:',len(h))
for t in(6,10,20): print(f'  over {t} km/s from Gaia\'s mean: {(h.dv>t).mean():.3f} +- {((h.dv>t).mean()*(1-(h.dv>t).mean())/len(h))**.5:.3f}, other giants as bright {sum(w[k]*(v.dv>t).mean() for k,v in c[c.z<3].groupby("gb",observed=True) if k in w):.3f}')
t=S[(S.z>4)].sort_values('z',ascending=False)[['source_id','ra','dec','gm','bp_rp','teff','logg','feh','z','rv','vd','amp','ruwe','nss','period']].rename(columns={'gm':'g','z':'halpha','rv':'gaia_rv','vd':'desi_rv','period':'dr4_period'});t.round(5).to_csv(H+'chromospheres.csv',index=False);print(len(t),'in chromospheres.csv')
