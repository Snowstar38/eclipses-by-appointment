"""The stars that Gaia DR4 sees near edge-on and that show no eclipse (../../edge-on/outcomes.csv.gz), and those of ../../white-dwarfs/lens-sample.csv, with the light a white dwarf would add as it crosses
-> stars.csv in ~/.cache/duet-quietlight/, and rows.csv for ../../circumbinary/raw-search/light.py there and in ~/.cache/duet-lenslight/.   python3 stars.py"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-quietlight/');os.makedirs(C,exist_ok=True);E=H+'../../edge-on/';W=H+'../../white-dwarfs/'
def table():
    o=pd.read_csv(E+'outcomes.csv.gz');k=pd.read_csv(E+'unseen/orbits.csv.gz').sort_values('significance').drop_duplicates('source_id',keep='last')
    d=o.merge(k.drop(columns='solution_type period eccentricity inclination significance'.split()),on='source_id');d=d[(d.outcome=='none')&~d.catalogued].drop_duplicates('tic').reset_index(drop=True);d['R1']=np.sqrt(1.05/(10**d.logg/2.74e4));d['m1']=1.05;d['set']='quiet'
    l=pd.read_csv(W+'lens-sample.csv')[['tic','ra','dec','R1','m1','m2_dark']].merge(pd.read_csv(W+'lens-dates.csv'),on='tic');l=l[~l.tic.isin(d.tic)&~l.tic.isin(pd.read_csv(E+'eclipsers.csv').tic)];l['set']='lens';d=pd.concat([d,l],ignore_index=True)
    d['M']=d.m2_dark.fillna(0).clip(.4,1.35);d['a']=4.208*d.period**(2/3)*(d.m1+d.M)**(1/3)   # solar units; 1.05 Msun for a star without a weight
    w=np.radians(d.arg_periastron);d['rf']=(1-d.eccentricity**2)/(1+d.eccentricity*np.sin(w))      # distance over a with the partner in front (w: the visible star's)
    d.loc[d.omega_sign.str.startswith('mirror'),'rf']=1.
    d['amp']=8*1.4766*d.M*d.a*d.rf*695700/(d.R1*695700)**2-(.0127*(d.M/.6)**-.6/d.R1)**2          # 2 (R_E/R1)^2 less what it hides; 1.4766 km = G Msun/c^2
    d['dur']=24*d.period/np.pi*d.R1/d.a*d.rf/np.sqrt(1-d.eccentricity**2)                         # hours, through the middle
    s=np.sin(np.radians(d.inclination))*np.radians(d.inclination_error.clip(lower=.05));c=np.cos(np.radians(d.inclination));l=d.R1/d.a/d.rf
    from math import erf;n=np.vectorize(lambda x:.5*(1+erf(x/2**.5)));d['pf']=n((l-c)/s)-n((-l-c)/s);d['row_id']='Q'+d.tic.astype(str);return d.rename(columns=dict(ra='ra_deg',dec='dec_deg'))
if __name__=='__main__':
    d=table();d.to_csv(C+'stars.csv',index=False)
    for n,c in(('quiet',C),('lens',os.path.expanduser('~/.cache/duet-lenslight/'))):
        os.makedirs(c,exist_ok=True);x=d[d['set']==n];pd.DataFrame(dict(row_id=x.row_id,tic=x.tic,ra_deg=x.ra_deg,dec_deg=x.dec_deg,gaia_g_mag=14.,tess_mag=13.5,Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan)).to_csv(c+'rows.csv',index=False)
    print(len(d));print(d.groupby('set')[['period','amp','dur','pf','R1']].median().round(5))
