"""White dwarfs on Gaia's spectroscopic orbits: stars of the main search whose far-ultraviolet light is far above that of stars of the same colour and size (orbits.csv, orbits-output.txt).
Dust is the SFD column scaled to the star's height above the plane (scale height 125 pc).  The usual FUV share of the light is a running median over colour, dwarfs and evolved stars apart; the white dwarf that would give what is left is read off the Montreal DA models at the larger of 0.6 Msun and Gaia's least mass.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/orbits_excess.py > reviews/duet-findings/ultraviolet/orbits-output.txt   (10 s; its input is orbits_galex.py's table, cut to a few columns)"""
import os,sys,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);R=F+'/../..';sys.path.insert(0,H)
import numpy as np,pandas as pd,cooling;from astropy.coordinates import SkyCoord
a=pd.read_csv(H+'/orbits-measures.csv.gz',low_memory=False);a=a[(a.fov_radius<.58)&(a.sep<6)]
n=a[a.nuv_mag>0].sort_values('nuv_magerr').drop_duplicates('row').set_index('row');f=a[a.fuv_mag>0].sort_values('fuv_magerr').drop_duplicates('row').set_index('row')
g=pd.read_csv(F+'/../2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv').drop_duplicates('source_id').set_index('source_id');y=pd.read_csv(F+'/yield/main-search-yield.csv').drop_duplicates('tic').set_index('tic');C=pd.read_csv(R+'/catalogue/systems-table.csv',dtype=str,low_memory=False).drop_duplicates('tic').set_index('tic')
for k in('R1','M2','giant'): g[k]=y[k].reindex(g.tic).values
g['row_id']=C.row_id.reindex(g.tic.astype(str)).values;z=g.join(n[['nuv_mag','nuv_magerr','E_bv']]).join(f[['fuv_mag','fuv_magerr','fuv_artifact','fuv_weight','FUV_ALPHA_J2000','FUV_DELTA_J2000','E_bv']].rename(columns=dict(E_bv='E2')));z['looked']=z.index.isin(a.row)
z=z[z.parallax>8*z.parallax_error if 'parallax_error' in z else z.parallax>.3].copy();b=SkyCoord(z.ra.values,z.dec.values,unit='deg').galactic.b.rad;d=1000/z.parallax;z['E']=z.E_bv.fillna(z.E2).clip(upper=1.)*.86*(1-np.exp(-d*np.abs(np.sin(b))/125));z['b']=np.degrees(b)
mu=5*np.log10(d)-5;z['bp0']=z.bp_rp-1.31*z.E;z['MG0']=z.phot_g_mean_mag-mu-2.7*z.E;z['MF0']=z.fuv_mag-mu-7.25*z.E;z['MN0']=z.nuv_mag-mu-7.15*z.E;z['FG']=z.MF0-z.MG0;z['fsep']=np.hypot((z.FUV_ALPHA_J2000-z.ra)*np.cos(np.radians(z.dec)),z.FUV_DELTA_J2000-z.dec)*3600
z['dwarf']=z.MG0>np.interp(z.bp0,[.3,.7,.85,1.,1.3,2],[1.3,2.6,3.2,3.9,5,7])
q=z[z.fuv_mag.notna()&(z.fuv_magerr<.36)].copy();print(f'{len(z)} orbits with a parallax, {z.looked.sum()} looked at by GALEX, {len(q)} with a far-ultraviolet magnitude to 0.36 mag')
q['usual']=np.nan
for w in(True,False):
    v=q[q.dwarf==w].sort_values('bp0');q.loc[v.index,'usual']=[np.median(v.FG[(np.abs(v.bp0-c)<=max(.03,np.sort(np.abs(v.bp0-c))[min(24,len(v)-1)]))]) for c in v.bp0]
q['up']=q.usual-q.FG;T=cooling.tab()
def dwarf(MF,m):
    m=min(T,key=lambda k:abs(k-m));t=T[m];t=t[t.Teff.between(7000,90000)].sort_values('FUV');return np.interp(MF,t.FUV,t.Teff),np.interp(MF,t.FUV,t.Age)/1e6,m,np.interp(np.interp(MF,t.FUV,t.Teff),t.sort_values('Teff').Teff,t.sort_values('Teff').NUV)
X=[dwarf(r.MF0,max(.6,min(r.M2 if r.M2==r.M2 else .6,1.2))) for r in q.itertuples()];q['Twd'],q['Myr'],q['mwd'],q['MNwd']=np.array(X).T
if __name__=='__main__':
    for w,l in((True,'dwarfs'),(False,'evolved')): v=q[q.dwarf==w];print(l,len(v));print(v.groupby(pd.cut(v.bp0,[-1,.2,.4,.5,.6,.7,.8,.9,1.,1.1,1.3,2])).agg(n=('FG','size'),FG=('FG','median'),s=('FG',lambda x:1.48*np.median(np.abs(x-np.median(x)))),MF=('MF0','median')).round(2).to_string())
    s=q[(q.up>1.5)&(q.bp0>.45)].sort_values('up',ascending=False);print(len(s));print(s[['tic','row_id','nss_solution_type','period','eccentricity','semi_amplitude_primary','M2','phot_g_mean_mag','bp0','MG0','E','fuv_mag','fuv_magerr','nuv_mag','MF0','MN0','up','fsep','Twd','Myr','MNwd','dwarf','fuv_artifact']].round(2).to_string())
    q[['tic','row_id','nss_solution_type','period','eccentricity','semi_amplitude_primary','R1','M2','phot_g_mean_mag','parallax','E','bp0','MG0','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','MF0','usual','up','fsep','Twd','Myr','mwd','dwarf']].round(4).to_csv(H+'/orbits.csv',lineterminator='\n')
