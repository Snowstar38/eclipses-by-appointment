"""The wait between a giant's two kinds of eclipse, in TESS's light and as Gaia's velocities have it.   MINE=<light folder> python3 more_spacing.py clock.csv second.csv more-giants.csv out.csv
ph2: turn from the main eclipse to the other.  gaia: the same from Gaia's e, omega and date of closest approach, errors by 2,000 draws; which eclipse is which comes from Gaia's date alone."""
import sys,numpy as np,pandas as pd,eclfit as E
def conj(e,w):   # turns after periastron at which star 2 is in front (nu+w1=pi/2+pi... star 1 behind) and hidden
    O=[]
    for nu in(np.pi/2-w,1.5*np.pi-w):
        x=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));O.append(((x-e*np.sin(x))/2/np.pi)%1)
    return O
c=pd.read_csv(sys.argv[1]).merge(pd.read_csv(sys.argv[2]),on='row');t=pd.read_csv(sys.argv[3]);t['row']='G'+t.gaia.astype(str);c=c.merge(t[['row','gaia','status','kind']],on='row')
c=c[(c.z2>6)&(c.z2>1.15*c.zneg)&c.ph2.between(.06,.94)&c.status.str.startswith('solid')];rng=np.random.default_rng(3);O=[]
for x in c.itertuples():
    r=E.q.loc[x.row];e=np.clip(r.eccentricity+np.append(0,rng.normal(size=2000))*r.eccentricity_error,0,.95);w=np.radians(r.arg_periastron+np.append(0,rng.normal(size=2000))*r.arg_periastron_error)
    a,b=conj(e,w);k=0 if x.kind=='companion crosses' else 1;d=((b-a) if k==0 else (a-b))%1
    s=(d-d[0]+.5)%1-.5;sd=1.4826*np.median(abs(s-np.median(s)));m=(x.ph2-d[0]+.5)%1-.5;f=(x.ph2+d[0]+.5)%1-.5
    O.append(dict(gaia=x.gaia,g=r.gaia_g_mag,period=x.P,ppt=x.ppt,ppt2=x.ppt2,ph2=x.ph2,gaia_ph2=d[0],gaia_err=sd,off=m,other_order=f,e=r.eccentricity,e_err=r.eccentricity_error,kind=x.kind,seen2=x.n2,z2=x.z2))
O=pd.DataFrame(O);O.round(4).to_csv(sys.argv[4],index=False);print(O.drop(columns=['ppt','ppt2']).round(3).to_string());u=O.off.abs();print('median miss',u.median().round(4),'of a turn;',(O.off/np.hypot(O.gaia_err,.004)).abs().round(1).tolist(),'| if the order were swapped',O.other_order.abs().median().round(4))
