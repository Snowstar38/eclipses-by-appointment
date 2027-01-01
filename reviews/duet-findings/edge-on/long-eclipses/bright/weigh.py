"""The bright giants that show both eclipses, weighed from Gaia's K1 and the shape: gpair.py's fits put right for the neighbours' light (dilute.py), as more_weigh.py does for the fainter ones.
MINE=the cache python3 bright/weigh.py FOLDER    (gpair.csv there; neighbours in ~/.cache/duet-longlight/nb; without them the shares kept in weighed.csv)  -> bright/weighed.csv"""
import os,sys,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'..');sys.argv,F=sys.argv[:1],sys.argv[1]
import gpair as W,dilute as D
t=pd.read_csv(H+'eclipsing-bright-giants.csv',dtype={'gaia':str}).set_index('gaia');d=pd.read_csv(F+'/gpair.csv');old=pd.read_csv(H+'weighed.csv',dtype={'gaia':str}).set_index('gaia').third_light.to_dict() if os.path.exists(H+'weighed.csv') else {};O=[];rng=np.random.default_rng(2)
for x in d.itertuples():
    i=x.row[1:];s=t.status[i];e=np.hypot(x.ecosw,x.esinw)
    if not s.startswith('solid'): continue
    a=D.l3(x.row)[0];a=old.get(i,np.nan) if a!=a else a;f=1/(1-np.nan_to_num(a));k=x.k*np.sqrt(f);ek=x.k_e*np.sqrt(f)+.15*x.k*(np.sqrt(f)-1)
    Q=np.array([W.weigh(x.P,x.ecosw,x.esinw+rng.normal()*x.esinw_e,x.rsum+rng.normal()*x.rsum_e,max(k+rng.normal()*ek,.01),np.cos(np.radians(x.inc)),x.K1+rng.normal()*x.K1_e) for _ in range(600)]);m=np.median(Q,0);sd=1.4826*np.median(abs(Q-m),0)
    why='both spectra seen' if W.E.q.loc[x.row].k2==W.E.q.loc[x.row].k2 else 'shape loose' if x.chi2n>4 or ek>.1*k or x.flip_cost<9 else "eccentricity not Gaia's" if abs(e-x.gaia_e)>.1 else 'neighbours unasked' if a!=a else "neighbours' light" if a>.4 else 'partner swollen' if m[0]<4.1 else 'velocity and shape disagree' if m[2]<.4 else 'weighed'
    O.append(dict(gaia=i,g=x.g,period=x.P,ecc=e,gaia_e=x.gaia_e,inc=x.inc,third_light=a,light2=x.l2*f,k=k,hotter=(x.l2*f/max(1-x.l2*f,.01)/k**2)**.25,chi2n=x.chi2n,logg2=m[0],logg2_e=sd[0],M1=m[2],M1_e=sd[2],R1=m[3],R1_e=sd[3],M2=m[1],M2_e=sd[1],R2=m[4],R2_e=sd[4],colour_radius=x.gaia_R1,use=why,catalogue_row=t.catalogue_row[i]))
d=pd.DataFrame(O);i=~d.use.isin(['weighed']);d.loc[i,['M1','M1_e','R1','R1_e','M2','M2_e','R2','R2_e']]=np.nan;d=d.sort_values('g').round(4);d.to_csv(H+'weighed.csv',index=False);print(d.use.value_counts().to_dict());w=d[d.use=='weighed'];print(len(w),'weighed; outside the catalogue',w.catalogue_row.isna().sum(),'| M1',w.M1.describe().round(2).to_dict(),'| error',(w.M1_e/w.M1).median().round(3),'| R1 to the radius from colour',(w.R1/w.colour_radius).median().round(3),(w.R1/w.colour_radius).std().round(3))
pd.set_option('display.width',300);pd.set_option('display.max_columns',40);print(w.drop(columns=['use','hotter','inc']).round(3).to_string(index=False));print(d[d.use=='partner swollen'][['gaia','g','period','k','light2','hotter','logg2','logg2_e','third_light','chi2n','catalogue_row']].round(3).to_string(index=False))
