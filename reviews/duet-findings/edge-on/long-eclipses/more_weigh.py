"""The giants of more-giants.csv that show both eclipses, weighed: gpair.py's fits (more-gpair.csv) put right for the neighbours' light (dilute.py).  -> more-weighed.csv   MINE=~/.cache/duet-giant2light/ python3 more_weigh.py > more-weighed-output.txt   (with the neighbours' CSVs in place; without them the shares in more-weighed.csv are used)"""
import os,numpy as np,pandas as pd,gpair as W,dilute as D
d=pd.read_csv('more-gpair.csv');old=pd.read_csv('more-weighed.csv').set_index('gaia').third_light.to_dict() if os.path.exists('more-weighed.csv') else {};O=[];rng=np.random.default_rng(2)
for x in d.itertuples():
    a=D.l3(x.row)[0];a=old.get(int(x.row[1:]),np.nan) if a!=a else a;f=1/(1-np.nan_to_num(a));k=x.k*np.sqrt(f);ek=x.k_e*np.sqrt(f)+.15*x.k*(np.sqrt(f)-1)
    Q=np.array([W.weigh(x.P,x.ecosw,x.esinw+rng.normal()*x.esinw_e,x.rsum+rng.normal()*x.rsum_e,max(k+rng.normal()*ek,.01),np.cos(np.radians(x.inc)),x.K1+rng.normal()*x.K1_e) for _ in range(800)]);m=np.median(Q,0);s=1.4826*np.median(abs(Q-m),0)
    e=np.hypot(x.ecosw,x.esinw);meq=4*m[5];A=(W.G*2*meq*x.P**2/4/np.pi**2)**(1/3);r1=x.rsum/(1+k);l2=x.l2*f
    why='mostly neighbours\' light' if a>.5 else 'partner swollen' if m[0]<4.1 else 'order of the eclipses or shape loose' if x.flip_cost<9 or ek>.1*k or x.chi2n>2.1 else 'eccentricity not Gaia\'s' if abs(e-x.gaia_e)>.1 else 'weighed'
    O.append(dict(gaia=int(x.row[1:]),g=x.g,period=x.P,ecc=e,gaia_e=x.gaia_e,inc=x.inc,third_light=a,light2=l2,k=k,r1=r1,hotter=(l2/(1-l2)/k**2)**.25,chi2n=x.chi2n,logg2=m[0],logg2_e=s[0],M2=m[1],M2_e=s[1],M1=m[2],M1_e=s[2],R1=m[3],R1_e=s[3],R2=m[4],R2_e=s[4],use=why,equal_M=meq if m[0]<4.1 else np.nan,equal_R1=r1*A if m[0]<4.1 else np.nan,equal_R2=r1*k*A if m[0]<4.1 else np.nan))
d=pd.DataFrame(O);i=d.use=='partner swollen';d.loc[i,['M2','M2_e','M1','M1_e','R1','R1_e','R2','R2_e']]=np.nan
d=d.sort_values('g').round(4);d.to_csv('more-weighed.csv',index=False);pd.set_option('display.width',330);pd.set_option('display.max_columns',60);print(d.round(3).to_string(index=False))
