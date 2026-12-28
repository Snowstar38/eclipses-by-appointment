"""Hot white dwarfs beside the barium dwarfs and beside ordinary wobbling stars: GALEX far-ultraviolet light (barium-galex.csv.gz) over what a star of that temperature gives, read as a 0.6-Msun white dwarf.
python3 reviews/duet-findings/spectra/barium_uv.py > reviews/duet-findings/spectra/barium-uv-output.txt"""
import os,sys,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../ultraviolet');import cooling
import numpy as np,pandas as pd;from scipy.stats import fisher_exact;from astropy.coordinates import SkyCoord
a=pd.read_csv(H+'barium-galex.csv.gz');S=pd.read_pickle(os.path.expanduser(os.environ.get('GP','~/.cache/duet-ba'))+'/sample-wide.pkl').drop_duplicates('source_id').set_index('source_id');a=a[(a.fov_radius<.58)&(a.sep<6)];L=a.groupby('source_id').agg(set=('set','first'),E=('E_bv','median'))
f=a[(a.fuv_mag>0)&(a.fuv_magerr<.4)].sort_values('fuv_magerr').drop_duplicates('source_id').set_index('source_id')
z=L.join(S[['ra','dec','g','bp_rp','plx','teff','logg','feh','ba','ruwe','rv','vd']]).join(f[['fuv_mag','fuv_magerr','FUV_ALPHA_J2000','FUV_DELTA_J2000']]).join(pd.read_csv(H+'barium-infrared.csv').set_index('source_id')[['xK','xW1']])
z=z[z.plx>.8].copy();b=SkyCoord(z.ra.values,z.dec.values,unit='deg').galactic.b.rad;d=1000/z.plx;z['E']=z.E.clip(upper=1)*.86*(1-np.exp(-d*abs(np.sin(b))/125));z['MF']=z.fuv_mag-5*np.log10(d)+5-7.25*z.E;z['fsep']=np.hypot((z.FUV_ALPHA_J2000-z.ra)*np.cos(np.radians(z.dec)),z.FUV_DELTA_J2000-z.dec)*3600
T=cooling.tab()[.6];T=T[T.Teff.between(7000,90000)].sort_values('FUV');z['Twd']=np.interp(z.MF,T.FUV,T.Teff);z['Myr']=np.interp(z.MF,T.FUV,T.Age)/1e6
h=z.MF<11.2     # a white dwarf over 15,000 K; the hottest of these stars gives M_FUV 13 by itself
h&=(z.teff<6400)&(z.fsep<3.5);n={k:(int(h[z['set']==k].sum()),int(((z['set']==k)&(z.teff<6400)).sum())) for k in('barium','barium, single to DR3','wobbling','single')}
print('seen by GALEX, under 6,400 K; far-ultraviolet light of a white dwarf over 15,000 K (cooled for under some 190 Myr):',n);print('barium against wobbling: Fisher p %.2g; wobbling against single: %.2g'%tuple(fisher_exact([[u[0],u[1]-u[0]],[v[0],v[1]-v[0]]])[1] for u,v in((n['barium'],n['wobbling']),(n['wobbling'],n['single']))))
q=z[h].sort_values(['set','MF'])[['set','ra','dec','g','teff','feh','ba','ruwe','rv','vd','fuv_mag','fuv_magerr','MF','Twd','Myr','fsep','xK','xW1']];print(q.round(3).to_string());q.round(5).reset_index().to_csv(H+'hot-white-dwarfs.csv',index=False,lineterminator='\n')
w=q[q['set']=='wobbling'];o=z[(z['set']=='wobbling')&~h];print('infrared over the forecast (G-W1), wobbling with a hot white dwarf %.3f, the other wobbling %.3f'%(w.xW1.median(),o.xW1.median()))
