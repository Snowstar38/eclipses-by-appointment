"""Masses and radii of the ringing giants from nu_max and dnu, their companions' from Gaia's K1, and what the orbits say about them.
Two sets of reference values: the Sun's (3,076 and 135.1 uHz) and the empirical one of Themessl et al. 2018 from eclipsing giants (nu_max 3,137, dnu 130.8), which the 'M' and 'R' columns use.  'Mg' weighs the star without dnu, from nu_max and Gaia's radius.  Errors carry 1.5% in nu_max, 0.5% in dnu and 120 K on top of the measured ones; companions assume an edge-on orbit.
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/weigh.py > reviews/duet-findings/masses/oscillations/weigh-output.txt   (writes weighed.csv)"""
import os,numpy as np,pandas as pd
from scipy.optimize import brentq
from scipy.stats import fisher_exact
H=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(H+'/giants-dnu.csv').merge(pd.read_csv(H+'/giants.csv').drop(columns=['row_id','numax']),on='tic');o=pd.read_csv(H+'/giants-osc.csv').set_index('tic');rng=np.random.default_rng(1);N=4000;W=[]
for r in d.to_dict('records'):
    nm=r['numax_seis']*(1+rng.normal(size=N)*np.hypot(r['numax_err']/r['numax_seis'],.015));dn=r['dnu']*(1+rng.normal(size=N)*np.hypot(r['dnu_err']/r['dnu']/2,.005));T=r['T']+rng.normal(size=N)*120;q=lambda a,b:((nm/a)**3*(dn/b)**-4*(T/5777)**1.5,(nm/a)*(dn/b)**-2*(T/5777)**.5)
    Ms,Rs=q(3076,135.1);M,R=q(3137,130.8);K,P,e=r['gaia_K1_kms'],r['P'],r['gaia_eccentricity'];w=dict(row_id=r['row_id'],tic=r['tic'],tess_mag=r['tess_mag'],T=round(r['T']),numax=r['numax_seis'],numax_err=r['numax_err'],dnu=r['dnu'],contrast=r['contrast'],hump=o.amp_near[r['tic']],P=P,e=e,K1=K,M=np.median(M),M_err=M.std(),R=np.median(R),R_err=R.std(),R_sunref=np.median(Rs),M_sunref=np.median(Ms),R_gaia=r['Rgaia'],Mg=np.median(nm/3137*(T/5777)**.5)*r['Rgaia']**2,has_ag=r['ag_gspphot']==r['ag_gspphot'])
    if K==K and 'SB2' not in str(r['gaia_orbit_type']): f=1.0361e-7*K**3*P*(1-e*e)**1.5;m=[brentq(lambda x:x**3/(y+x)**2-f,1e-4,30) for y in M[:500]];w.update(M2=np.median(m),M2_err=np.std(m))
    a=4.208*(w['M']+w.get('M2',w['M']))**(1/3)*P**(2/3);w['R_over_a']=w['R']/a;W.append(w)
w=pd.DataFrame(W).round(4);w['grade']=np.where(w.contrast>1.5,'solid',np.where(w.contrast>1.3,'tentative','hump only'));w.to_csv(H+'/weighed.csv',index=False)
print(w[['row_id','grade','numax','dnu','hump','P','e','M','M_err','R','R_err','R_gaia','Mg','M2','M2_err','R_over_a']].round(2).to_string(index=False));k=w.contrast>1.5
for n,j in(('all solid',k),('with an extinction from Gaia',k&w.has_ag),('without',k&~w.has_ag)):
    for c in('R_sunref','R'): x=(w[c]/w.R_gaia)[j];s=1.4826*(x-x.median()).abs().median();print('%s, %d: %s/R_gaia %.3f +- %.3f, scatter %.3f'%(n,j.sum(),c,x.median(),1.253*s/j.sum()**.5,s))
z=w[w.R_over_a.between(.05,.13)&~w.row_id.isin(['R1154','R738'])];h=z.Mg>2;c=z.e<.08;T=[[int((h&c).sum()),int((h&~c).sum())],[int((~h&c).sum()),int((~h&~c).sum())]]
print('R/a 0.05-0.13, circular (e < 0.08) and not: over 2 Msun %s, under %s; Fisher p %.2g'%(*T,fisher_exact(T)[1]));print('over 2:',', '.join('%s (%.1f, e %.2f, %.0f d)'%v for v in zip(z.row_id[h],z.Mg[h],z.e[h],z.P[h])));print('under 2 and circular:',', '.join(z.row_id[~h&c]))
C=1.0361e-7*174.995*(1-.527**2)**1.5;r=w[w.row_id=='R4122'].iloc[0];print('R4122, double-lined: light beyond the ringing giant %.2f of the total;'%(1-(r.R/r.R_gaia)**2),end='')
for n,m in(('empirical',r.M),('solar',r.M_sunref)): k2=brentq(lambda x:C*(28.44+x)**2*x-m,5,99);print(' %s references: %.2f Msun, so K2 %.1f km/s if K1 (28.44) is the giant\'s, or %.1f if it is the other star\'s;'%(n,m,k2,(m/C/28.44)**.5-28.44),end='')
print()
