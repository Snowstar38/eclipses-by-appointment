"""Bright giants whose unseen partner must weigh over 1.15 Msun (giant of 1.5, edge-on) -> rows.csv for ../../../circumbinary/raw-search/light.py (ROWS, LIGHT)
python3 pick.py giants_dr4_bright.csv|.pkl"""
import sys,os,pandas as pd,numpy as np
a=pd.read_pickle(sys.argv[1]) if sys.argv[1].endswith('pkl') else pd.read_csv(sys.argv[1],low_memory=False)
g=a[~a.solution_type.str.startswith('Puls')].sort_values('significance',ascending=False).drop_duplicates('source_id').copy();g['f']=1.0361e-7*g.k1**3*g.period*(1-g.eccentricity**2)**1.5
g['a1_s']=g.k1*g.period*86400*np.sqrt(1-g.eccentricity**2)/2/np.pi/299792.458   # the giant's swing, light seconds
q=g[(g.g>5)&(g.g<12.5)&(g.k1_error/g.k1<.15)&g.period.between(30,3300)&(g.f>.2)&(g.a1_s>60)];C=os.path.expanduser(os.environ['LIGHT'])
q=q.assign(row_id='G'+q.source_id.astype(str),tic=0,ra_deg=q.ra,dec_deg=q.dec,gaia_g_mag=q.g,tess_mag=12.,Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan);q.to_csv(C+'rows.csv',index=False);print(len(q),q.a1_s.describe())
