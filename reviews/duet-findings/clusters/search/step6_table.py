"""Step 6. The table of cluster eclipsers: step 5's list with the pixel check (../on_star.py; on-star.csv) and the published systems recognised.  Run: python3 step6_table.py  (writes ../eclipsers.csv)"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters')
g=pd.read_csv(K+'/good.csv');f=pd.read_csv(K+'/fin.csv')
x=f[f.tic==435883224].copy();x['P2']=x.P;y=f[f.tic==458123688].copy();y['P2']=2*y.P          # outside the cuts: V818 Tau's spots, TIC 458123688's unequal eclipses
g=pd.concat([g,x,y]).drop_duplicates('tic');g.loc[g.tic==238616144,'P2']=2*g[g.tic==238616144].P
o=pd.read_csv(os.path.join(H,'on-star.csv'));o['snr']=pd.to_numeric(o.snr,errors='coerce');o=o[(o.snr>8)&(o.eclipses>0)];m=o.groupby('tic').arcsec.agg(['median','max','size'])
g=g.join(m,on='tic');g['source']=np.where(g['median'].isna(),'not checked',np.where((g['median']<5.5)&(g['max']<8),'on the star',np.where((g['median']>10)&(g.Tmag>7.5),'another star','unclear')))
KN={435883224:'V818 Tau (HD 27130)',125754991:'HD 23642',67515742:'DS And',130541250:'EPIC 219552514 (Torres et al. 2020)',130633912:'CWW 89A b, brown dwarf (TOI-7497)',130279985:'R1024 = EPIC 219394517 (Torres et al. 2018)',43152097:'Frasca et al. 2023 (arXiv 2307.14081)',15247229:'TOI-1188, false positive',237185205:'TOI-1191, false positive (neighbour)'}
g['known_as']=g.tic.map(KN).fillna('')
t=pd.DataFrame(dict(tic=g.tic,gaia_dr3=g.Source.astype('int64'),cluster=g.Name,age_Myr=g.age,ra=g.RA_ICRS.round(5),dec=g.DE_ICRS.round(5),tess_mag=g.Tmag.round(2),bp_rp=g['BP-RP'].round(3),period_d=g.P2.round(5),T0_btjd=g['T0'].round(4),depth_ppt=g.depth.round(1),epochs_seen=g.nhit,offset_arcsec=g['median'].round(1),source=g.source,known_as=g.known_as)).sort_values(['source','age_Myr','cluster']);t.to_csv(os.path.join(H,'..','eclipsers.csv'),index=False)
print(len(t),t.source.value_counts().to_dict());pd.set_option('display.width',220);print(t.drop(columns=['gaia_dr3','ra','dec']).to_string(index=False))
