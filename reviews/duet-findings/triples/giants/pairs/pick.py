"""Which giants to ask -> rows.csv of two caches, duet-gpairs and duet-gpairs2, for ../../../circumbinary/raw-search/light.py (ROWS, LIGHT).
First: G < 12.5 with mass function over 0.2 Msun, 12.5-13.5 over 0.3, and 3,000 each of 0.1-0.2 and 0.01-0.1 to compare.  Second: the rest over 0.25 Msun to G 15.
python3 pick.py giants_dr4_bright.csv   (Fable 5.1's export of DR4's velocity orbits of giants brighter than 12.5, in the house folder; the fainter one is in the repository)"""
import sys,os,pandas as pd,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'
a=pd.read_csv(sys.argv[1],low_memory=False)
b=pd.read_csv(H+'../../../../2026-12-10-fable51-run107-giants/giants_dr4.csv',low_memory=False)
a['src']='bright';b['src']='faint'
g=pd.concat([a,b]).sort_values('significance',ascending=False).drop_duplicates('source_id');g=g[~g.solution_type.str.startswith('Puls')]
g['f']=1.0361e-7*g.k1**3*g.period*(1-g.eccentricity**2)**1.5;g['ek']=g.k1_error/g.k1
g['R']=10**(np.interp(np.clip(g.bp_rp,.9,2.0),[1,1.2,1.4,1.6,1.8,2.0],[.96,1.067,1.109,1.117,1.136,1.152])-g.m_g/5)
def put(q,name):
    C=os.path.expanduser('~/.cache/'+name+'/');os.makedirs(C,exist_ok=True);q.assign(row_id='G'+q.source_id.astype(str),tic=0,ra_deg=q.ra,dec_deg=q.dec,gaia_g_mag=q.g,tess_mag=12.,Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan).to_csv(C+'rows.csv',index=False);print(name,len(q))
k=g[(g.ek<.15)&g.period.between(30,3000)&(g.g>5)]
one=pd.concat([k[(k.g<12.5)&(k.f>.2)|(k.g<13.5)&(k.f>.3)].assign(grp='heavy'),k[(k.g<12.5)&k.f.between(.1,.2)].sample(3000,random_state=1).assign(grp='mid'),k[(k.g<12.5)&k.f.between(.01,.1)].sample(3000,random_state=2).assign(grp='light')]);put(one,'duet-gpairs')
put(g[(g.ek<.2)&g.period.between(15,3500)&(g.g>4)&(g.f>.25)&~g.source_id.isin(one.source_id)].assign(grp='more'),'duet-gpairs2')
