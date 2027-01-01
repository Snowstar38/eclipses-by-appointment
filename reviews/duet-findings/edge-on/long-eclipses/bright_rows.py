"""The red giants brighter than G 12.5 of Fable 5.1's export (95,036 DR4 velocity orbits, kept in the house folder, from-house .../giants_dr4_bright.csv): a chance of eclipse over 2% and a dip of over 0.3% to expect -> ~/.cache/duet-brightgiant/rows.csv.
python3 bright_rows.py giants_dr4_bright.csv      then the steps listed in more_rows.py, with L=~/.cache/duet-brightgiant"""
import os,sys,pandas as pd,numpy as np
C=os.path.expanduser('~/.cache/duet-brightgiant/');os.makedirs(C,exist_ok=True)
g=pd.read_csv(sys.argv[1],low_memory=False).sort_values('significance',ascending=False).drop_duplicates('source_id')
g=g[~g.solution_type.str.startswith('Puls')&(g.period<2500)]
g['R']=10**(np.interp(np.clip(g.bp_rp,.9,2.0),[1,1.2,1.4,1.6,1.8,2.0],[.96,1.067,1.109,1.117,1.136,1.152])-g.m_g/5)
M1=1.5;f=1.0361e-7*g.k1**3*g.period*(1-g.eccentricity**2)**1.5;m2=np.full(len(g),1.)
for _ in range(80): m2=np.clip((f*(M1+m2)**2)**(1/3),.02,20)
g['m2']=m2;g['a']=4.208*g.period**(2/3)*(M1+m2)**(1/3);g['pe']=np.clip(g.R/g.a/(1-g.eccentricity**2),0,1)
R2=np.where(m2<1,m2**.9,m2**.75);MT=lambda m:np.interp(m,[.1,.2,.3,.5,.7,.85,1.,1.2,1.5,2,3],[13,11,9.9,8.1,6.4,5.2,4.2,3.5,2.6,1.3,0]);MTg=g.m_g-(.35+.495*np.clip(g.bp_rp-.7,0,2))
g['d']=np.maximum((R2/g.R)**2*1.3,10**(-.4*(MT(m2)-MTg)));g['dur']=2*g.R/(2*np.pi*g.a/g.period)*24*np.sqrt(1-g.eccentricity**2)*.8
r=g[(g.k1/g.k1_error>4)&(g.R>1.3)&(g.R<80)];k=r[(r.d>.003)&(r.pe>.02)];print(len(g),len(r),len(k),'giants asked, of which chance tilts %.0f into eclipse; periods'%k.pe.sum(),k.period.describe().round(1).to_dict(),'G',k.g.describe().round(1).to_dict())
k.assign(row_id='G'+k.source_id.astype(str),tic=0,ra_deg=k.ra,dec_deg=k.dec,gaia_g_mag=k.g,tess_mag=12.,Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan,R1=k.R,M2=k.m2,p=k.pe,durA_h=k.dur).to_csv(C+'rows.csv',index=False)
