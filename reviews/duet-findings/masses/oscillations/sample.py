"""The catalogue's giants: rows with P > 3 d and T < 12.3 whose Gaia DR3 colour, parallax and extinction (where Gaia has one) give more than 3.2 Rsun under 5,600 K, with the frequency nu_max a 1.3-Msun star of that size would ring at.
Gaia rows come from the tables already in the repository and, for the 303 rows without one, from MAST's bucket (long-orbits/gaia_rows.py, kept in gaia-extra.csv).
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/sample.py   (writes giants.csv)"""
import sys,glob,os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..');K=os.path.expanduser('~/.cache/duet-osc');os.makedirs(K,exist_ok=True)
R=D+os.sep;sys.path[:0]=[R+'second-eclipsers',R+'long-orbits']
import search as S,gaia_rows as G
E=S.ephem()
c=pd.read_csv(R+'../../catalogue/systems-table.csv',low_memory=False)
c=c[(c.eclipse_period_d>3)&(c.tess_mag<12.5)&c.gaia_dr3_source_id.notna()].copy();c['source_id']=c.gaia_dr3_source_id.astype('int64')
COL=pd.read_csv(R+'long-orbits/gaia-dr3-rows.csv',nrows=1).columns;X=os.path.join(H,'gaia-extra.csv')
h=pd.concat([pd.read_csv(R+f) for f in ('long-orbits/gaia-dr3-rows.csv','masses/companions/gaia-dr3.csv','masses/inverted/gaia-dr3.csv','masses/pulsators/gaia-hosts.csv','masses/donors/gaia-dr3.csv')]+[pd.read_csv(R+'masses/giants/sample.csv').rename(columns={'gaia_dr3_source_id':'source_id'})])
h=h[[x for x in COL if x in h.columns]].drop_duplicates('source_id')
if not os.path.exists(X): n=c[(c.eclipse_period_d>5)&~c.source_id.isin(h.source_id)];G.fetch(list(n.source_id.unique()),40).to_csv(X,index=False)
g=pd.concat([h,pd.read_csv(X)]).drop_duplicates('source_id')
d=c.merge(g[[x for x in g.columns if x not in('ra','dec')]],on='source_id',how='left')
def rad(d):
    # Teff from gspphot, else template, else dereddened-free colour; bolometric correction in G from Andrae+2018 polynomial
    col=d.phot_bp_mean_mag-d.phot_rp_mean_mag
    T=d.teff_gspphot.fillna(d.rv_template_teff);T=T.fillna(5040/(0.4929+0.5092*col-0.0353*col**2))
    A=d.ag_gspphot.fillna(0);x=T-5772
    bc=np.where(T>4000,6.0e-2+6.731e-5*x-6.647e-8*x**2+2.859e-11*x**3-7.197e-15*x**4,1.749+1.977e-3*x+3.737e-7*x**2-8.966e-11*x**3-4.183e-14*x**4)
    M=d.phot_g_mean_mag+5*np.log10(d.parallax/100)-A;L=10**(-.4*(M+bc-4.74));return T,L**.5*(5772/T)**2
d['T'],d['R']=rad(d)
d['clock']=[E[t][:4] if t in E else (np.nan,)*4 for t in d.tic];d[['P','T0','dur','ps']]=pd.DataFrame(d.clock.tolist(),index=d.index);d['P']=d.P.fillna(d.eclipse_period_d)
d['a']=4.208*(1.3+.8)**(1/3)*d.P**(2/3)   # Rsun, for Mtot 2.1
d['numax']=3090*1.3*d.R**-2*(d['T']/5777)**-.5
k=d[(d.R>3.2)&(d['T']<5600)&(d.tess_mag<12.3)]
if __name__=='__main__':
    k[['row_id','tic','source_id','ra_deg','dec_deg','tess_mag','P','T0','dur','ps','gaia_orbit_type','gaia_eccentricity','gaia_K1_kms','T','R','a','numax','ag_gspphot','ruwe','vbroad']].round(5).to_csv(os.path.join(H,'giants.csv'),index=False);print(len(c),'rows,',len(k),'giants,',(k.tess_mag<11.5).sum(),'brighter than T 11.5')
