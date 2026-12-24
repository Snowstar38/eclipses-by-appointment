"""Rows for roche.py, from masses/beaming/sweep-all.csv: hosts of 6,500 K and over (or no Gaia velocity) under 12 d whose steady light swing outside eclipse is more than a detached
main-sequence companion can make: twice-an-orbit half-amplitude over 1.5 times 1.2 q (R1/a)^3 (q from Gaia's K1, R1 and M1 from Gaia: triples/k1-test.csv) and over 1.5 ppt, or a once-an-orbit
half-amplitude, faintest at the eclipse, over 2.5 ppt; each at least 4 times its sector-to-sector scatter, and the sine term under half of the larger. Writes candidates.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/donors/select_rows.py > reviews/duet-findings/masses/donors/select-output.txt"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));z=pd.read_csv(os.path.join(H,'..','beaming','sweep-all.csv'));k=pd.read_csv(os.path.join(H,'..','..','triples','k1-test.csv'))
z=z.merge(k[['row_id','Teff','R1','M1','M2','R2','ratio','gaia_g_mag','ruwe']],on='row_id',how='left');a=((z.M1+z.M2)*(z.P/365.25)**2)**(1/3)*215.03;z['aR']=a/z.R1;z['ell_ms']=1.2*z.M2/z.M1*(z.R1/a)**3*1e6
A,B=-z.c2,-z.c1;st=lambda c,s:c>4*s.fillna(c/5)
ok=((A>1.5*z.ell_ms)&(A>1500)&st(A,z.dc2))|((B>2500)&st(B,z.dc1));z['sel']=ok&(z.s1.abs()<.5*np.maximum(A,B))
v=z[z.K1.notna()&z.Teff.notna()];h=v[v.Teff>=6500]
print(f'{len(z)} rows under 12 d with a light curve; {len(v)} with a Gaia K1 and host values, {len(h)} of them hosts of 6,500 K and over')
print('selected: %d of %d hot hosts, %d of %d cooler hosts, %d of %d rows with no velocity orbit'%(h.sel.sum(),len(h),v[v.Teff<6500].sel.sum(),(v.Teff<6500).sum(),z[z.K1.isna()].sel.sum(),z.K1.isna().sum()))
q=z[z.sel].sort_values(['K1','P']);C=['row_id','tic','conf','P','K1','e','Teff','R1','ratio','ruwe','depth','aR','ell_ms','s1','c1','dc1','c2','dc2','n_sec'];print(q[C].round(3).to_string(index=False));q[C].round(4).to_csv(os.path.join(H,'candidates.csv'),index=False,lineterminator='\n')
l=v[v.ratio<.7];print('rows of k1_test.py under M2/R2 0.7 in this sweep: %d; selected here: %s'%(len(l),', '.join(l[l.sel].row_id)))
