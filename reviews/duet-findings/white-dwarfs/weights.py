"""A second opinion on DR4's weights for the visible stars of barium-orbits.csv.gz, from DESI's temperature and metals, G and the parallax on the tracks of old-stars/tracks.py (a dust disc of 0.67 mag/kpc in G at the plane, 125 pc high): adds m1_tracks and m2_tracks.
python3 reviews/duet-findings/white-dwarfs/weights.py   (40 s; run old-stars/tracks.py first)"""
import sys,os,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../old-stars');import tracks,numpy as np,pandas as pd
from astropy.coordinates import SkyCoord
from multiprocessing import Pool
O=np.load(tracks.F)['O'];ZG=np.log10(tracks.ZG);w=tracks.MG>=.6;M=tracks.MG[w];L,T=O[1][:,w],10**O[2][:,w];pri=(np.gradient(M)*M**-2.3)[:,None]
def bc(T): d=T-5772.;return .06+6.731e-5*d-6.647e-8*d**2+2.859e-11*d**3-7.197e-15*d**4
def one(a):
    fe,mg,te=a;z=np.clip(np.log10(.014)+fe+.21*np.clip(-fe/.8,0,1),ZG[0],ZG[-1]);j=np.clip(np.searchsorted(ZG,z)-1,0,len(ZG)-2);u=(z-ZG[j])/(ZG[j+1]-ZG[j]);t=(1-u)*T[j]+u*T[j+1]
    p=np.nan_to_num(np.exp(-.5*((4.74-2.5*((1-u)*L[j]+u*L[j+1])-bc(t)-mg)/.06)**2-.5*((t-te)/90)**2)*pri);s=p.sum();return (p*M[:,None]).sum()/s if s>1e-12 else np.nan
if __name__=='__main__':
    q=pd.read_csv(H+'barium-orbits.csv.gz');b=abs(np.sin(SkyCoord(q.ra.values,q.dec.values,unit='deg').galactic.b.rad));A=.67*.125*(1-np.exp(-1000/q.parallax*b/125))/np.maximum(b,.05);MG=q.g+5*np.log10(q.parallax/100)-A
    with Pool(4) as p: q['m1_tracks']=np.round(p.map(one,list(zip(q.feh,MG,q.teff)),chunksize=200),4)
    f=q.m2_dark**3/(q.m1+q.m2_dark)**2;x=np.full(len(q),.5)
    for _ in range(100): x=(f*(q.m1_tracks+x)**2)**(1/3)
    q['m2_tracks']=x.round(4);q.to_csv(H+'barium-orbits.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print(q.m1_tracks.notna().sum(),'of',len(q),'; ratio to DR4\'s, by [Fe/H]',(q.m1_tracks/q.m1).groupby(pd.cut(q.feh,[-1.5,-.7,-.4,-.2,0,.5])).median().round(3).to_dict())
