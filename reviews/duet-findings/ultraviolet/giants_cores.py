"""Hot companions of 20,271 fainter giants with Gaia DR4 orbits (giants_galex.py), none of them in orbits_helium.py's sample: which orbits have them, against the law that ties a core's mass to its orbit.
These giants are 2-3 kpc away and too red for GALEX to see by themselves (one in a hundred is seen in FUV), so an FUV detection on the star counts as a hot companion or an active giant.  Edge: the mass function of an edge-on core of Tauris & Savonije's (1999) mass beside 1.4 Msun; x = mass function / edge.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/giants_cores.py > reviews/duet-findings/ultraviolet/giants-output.txt   (10 s; writes giants.csv; giants-measures.csv.gz comes from giants_galex.py)"""
import os,numpy as np,pandas as pd;from scipy.stats import fisher_exact;from scipy.spatial import cKDTree
H=os.path.dirname(os.path.abspath(__file__))+'/';d=pd.read_csv(H+'../../2026-12-10-fable51-run107-giants/giants_dr4.csv').set_index('source_id');a=pd.read_csv(H+'giants-measures.csv.gz');a=a[(a.fov_radius<.58)&(a.sep<6)].copy()
a['fsep']=np.hypot((a.FUV_ALPHA_J2000-a.row.map(d.ra))*np.cos(np.radians(a.row.map(d.dec))),a.FUV_DELTA_J2000-a.row.map(d.dec))*3600
g=a[(a.fuv_mag>0)&(a.fuv_magerr<.36)&(a.fsep<4)].sort_values('fuv_magerr').drop_duplicates('row').set_index('row');n=a[a.nuv_mag>0].sort_values('nuv_magerr').drop_duplicates('row').set_index('row')
z=d.loc[a.row.unique()].join(g[['fuv_mag','fuv_magerr','E_bv','fsep']]).join(n[['nuv_mag']]);z['fw']=a.groupby('row').fuv_weight.max().reindex(z.index);z['seen']=z.fuv_mag.notna()
z['f']=1.0361e-7*z.k1**3*z.period*(1-z.eccentricity**2)**1.5;z['core']=(z.period/1.2e5)**(1/4.5)+.12;z['x']=z.f/(z.core**3/(z.core+1.4)**2);z['MF']=z.fuv_mag+5*np.log10(z.parallax/100)-7.25*.86*z.E_bv;z['FN']=z.fuv_mag-z.nuv_mag;z['hot']=z.seen&(z.FN.fillna(0)<1.3)&(z.MF<10.2)
X=[0,.2,.5,1,1.3,3,10,1e4];S=lambda q,c='seen':f'{q[c].sum()} of {len(q)}'
print(len(z),'giants measured by GALEX,',(z.fw>0).sum(),'of them with an FUV exposure,',z.seen.sum(),'seen in FUV,',z.hot.sum(),'of these hot (FUV-NUV under 1.3, M_FUV under 10.2)\n\nseen in FUV by period and x')
for lo,hi in((10,25),(25,60),(60,150),(150,400),(400,1000),(1000,1e4)):
    for l,k in(('round, e < 0.1',z.eccentricity<.1),('eccentric, e > 0.15',z.eccentricity>.15)):
        q=z[z.period.between(lo,hi)&k];u,v=q[q.x.between(.05,1)],q[q.x.between(1.3,10)];p=fisher_exact([[u.seen.sum(),(~u.seen).sum()],[v.seen.sum(),(~v.seen).sum()]],alternative='greater')[1];print(f'  {lo:5d}-{hi:<6g} {l:20s} under the edge {S(u):10s} over it (1.3-10) {S(v):10s} p {p:.2g}')
q=z[z.period>150];print('\nover 150 d, all eccentricities, by x: seen; hot')
for m,k in zip(X[:-1],X[1:]): r=q[q.x.between(m,k)];print(f'  {m:g}-{k:g}: {S(r)} ({100*r.seen.mean():.2f}%); {S(r,"hot")} ({100*r.hot.mean():.2f}%)')
u,v=q[q.x.between(.05,1)],q[q.x.between(1.3,10)]
for c in('seen','hot'): print(f'  {c}: under the edge {S(u,c)}, over it {S(v,c)}, p {fisher_exact([[u[c].sum(),(~u[c]).sum()],[v[c].sum(),(~v[c]).sum()]],alternative="greater")[1]:.1g}')
w=pd.concat([u,v]);w['L']=np.r_[np.ones(len(u)),np.zeros(len(v))];F=np.c_[np.log(w.parallax)/.3,(w.g-13)/.5,(w.bp_rp-1.2)/.12,np.log(w.period)/.7,np.log(w.fw.clip(lower=30))];T=cKDTree(F);print('\nagainst the 30 giants nearest in distance, brightness, colour, period and exposure:')
for c in('seen','hot'):
    k=w[c].values;_,j=T.query(F[k],k=31);e=w.L.values[j[:,1:]].mean(1);print(f'  {c}: {w.L[k].sum():.0f} of {k.sum()} under the edge, {e.sum():.1f} +- {np.sqrt((e*(1-e)).sum()):.1f} expected')
s=z[z.hot].sort_values('MF');print(f'\n{len(s)} hot companions; periods {s.period.quantile(.16):.0f}-{s.period.quantile(.84):.0f} d (16-84%), e median {s.eccentricity.median():.2f}, over 150 d {(s.period>150).sum()}');C=['ra','dec','g','bp_rp','m_g','period','eccentricity','k1','f','x','fuv_mag','nuv_mag','E_bv','MF','fsep'];print(s[C].round(3).to_string());z[z.seen][C[:7]+['eccentricity_error']+C[7:]+['hot']].round(5).to_csv(H+'giants.csv',lineterminator='\n')
