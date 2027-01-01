"""The same for fainter giants (G 12.5-13.6, north of -28), and bright ones with lighter partners -> two more caches"""
import sys,os,pandas as pd,numpy as np
def prep(a):
    g=a[~a.solution_type.str.startswith('Puls')].sort_values('significance',ascending=False).drop_duplicates('source_id').copy();g['f']=1.0361e-7*g.k1**3*g.period*(1-g.eccentricity**2)**1.5;g['a1_s']=g.k1*g.period*86400*np.sqrt(1-g.eccentricity**2)/2/np.pi/299792.458;return g[(g.k1_error/g.k1<.15)&g.period.between(30,3300)&(g.a1_s>60)]
def put(q,n):
    C=os.path.expanduser('~/.cache/'+n+'/');os.makedirs(C,exist_ok=True);q.assign(row_id='G'+q.source_id.astype(str),tic=0,ra_deg=q.ra,dec_deg=q.dec,gaia_g_mag=q.g,tess_mag=12.,Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan).to_csv(C+'rows.csv',index=False);print(n,len(q))
b=prep(pd.read_pickle(sys.argv[1]));f=prep(pd.read_csv(sys.argv[2],low_memory=False))
put(f[(f.g>=12.5)&(f.g<13.6)&(f.f>.2)],'duet-beats5');print('light partners',((b.g>5)&(b.g<12.5)&b.f.between(.1,.2)).sum())
l=b[(b.g>5)&(b.g<12.5)];put(pd.concat([l[l.f.between(.1,.2)].sample(2500,random_state=1),l[l.f.between(.01,.1)].sample(2500,random_state=2)]),'duet-beats6')
