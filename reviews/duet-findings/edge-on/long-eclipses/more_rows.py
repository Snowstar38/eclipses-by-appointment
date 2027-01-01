"""The red giants of Fable 5.1's export (G 12.5-15) that ../../faint-giants/wide-giants-pool.csv.gz leaves out: a chance of eclipse over 2% and a dip of over 0.5% to expect -> ~/.cache/duet-giant2light/rows.csv, 15,911 stars.
Their light (network, 25 min, 20 GB), the search and the table, L being the cache and WIN=8,12,16,24,36,54,80,120:
  cd ../../circumbinary/raw-search; ROWS=$L/rows.csv LIGHT=$L/ python3 light.py plan new; ... plan old; ... run new; ... run old
  MINE=$L/ WIN=$WIN python3 longfit.py lc N0.csv; ... lc1 N1.csv; TO=new- python3 candidates_giants.py N0.csv N1.csv      every date asked
  MINE=$L/ WIN=$WIN python3 ondates.py lc D0.csv; ... lc1 D1.csv                                                          Gaia's dates asked
  then sheet.py for the eye, eclfit.py, place.py and clock.py as for the first list, ztf_clock.py, more_table.py"""
import os,pandas as pd,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../';C=os.path.expanduser('~/.cache/duet-giant2light/');os.makedirs(C,exist_ok=True)
p=pd.read_csv(R+'faint-giants/wide-giants-pool.csv.gz')
g=pd.read_csv(R+'../2026-12-10-fable51-run107-giants/giants_dr4.csv',low_memory=False).sort_values('significance',ascending=False).drop_duplicates('source_id')
g=g[~g.solution_type.str.startswith('Puls')&(g.period<2000)]
g['R']=10**(np.interp(np.clip(g.bp_rp,.9,2.0),[1,1.2,1.4,1.6,1.8,2.0],[.96,1.067,1.109,1.117,1.136,1.152])-g.m_g/5)
M1=1.5;f=1.0361e-7*g.k1**3*g.period*(1-g.eccentricity**2)**1.5;m2=np.full(len(g),1.)
for _ in range(80): m2=np.clip((f*(M1+m2)**2)**(1/3),.02,20)
g['m2']=m2;g['a']=4.208*g.period**(2/3)*(M1+m2)**(1/3);g['pe']=np.clip(g.R/g.a/(1-g.eccentricity**2),0,1)
R2=np.where(m2<1,m2**.9,m2**.75);g['R2']=R2;MT=lambda m:np.interp(m,[.1,.2,.3,.5,.7,.85,1.,1.2,1.5,2,3],[13,11,9.9,8.1,6.4,5.2,4.2,3.5,2.6,1.3,0]);MTg=g.m_g-(.35+.55*np.clip(g.bp_rp-.7,0,2)*.9+.0)
g['dcross']=(R2/g.R)**2*1.3;g['dhide']=10**(-.4*(MT(m2)-MTg));g['d']=np.maximum(g.dcross,g.dhide);g['dur']=2*g.R/(2*np.pi*g.a/g.period)*24*np.sqrt(1-g.eccentricity**2)*.8
# the chance of an eclipse is pe, the deeper of the two dips foretold d
r=g[~g.source_id.isin(p.source_id)&(g.k1/g.k1_error>4)&(g.R>1.3)&(g.R<60)].copy()
k=r[(r.d>.005)&(r.pe>.02)];print(len(k),'giants, of which chance tilts %.0f into eclipse'%k.pe.sum())
k.assign(row_id='G'+k.source_id.astype(str),tic=0,ra_deg=k.ra,dec_deg=k.dec,gaia_g_mag=k.g,tess_mag=12.,Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan,R1=k.R,M2=k.m2,p=k.pe,durA_h=k.dur).to_csv(C+'rows.csv',index=False)
