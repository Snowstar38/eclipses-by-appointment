"""Do Sun-like stars on round orbits of 10-100 d hide white dwarfs?  GALEX's far ultraviolet for 990 on round orbits (e < 0.1) and 1,600 on stretched ones (e > 0.15), whatever their tilt: AstroSpectroSB1, under 6,350 K, parallax over 1.6 mas, more than 15 deg from the Milky Way's plane (uv-sample.csv.gz).
python3 reviews/duet-findings/edge-on/uv.py fetch    (network, 5 min -> uv-measures.csv.gz)
python3 reviews/duet-findings/edge-on/uv.py say > reviews/duet-findings/edge-on/uv-output.txt"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../ultraviolet');import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
def fetch():
    import giants_galex as GG,healpy;from concurrent.futures import ProcessPoolExecutor;A=GG.A;d=pd.read_csv(H+'uv-sample.csv.gz');Q={}
    for r in d.itertuples():
        for o in range(12):
            p=int(healpy.ang2pix(2**o,r.ra,r.dec,nest=True,lonlat=True))
            if (o,p) in A.U.P: Q.setdefault((o,p),[]).append((r.source_id,r.ra,r.dec));break
    K=[(tuple(map(int,k)),s) for k,s in Q.items()];np.random.default_rng(0).shuffle(K);print(len(d),'stars',len(K),'files',flush=True)
    with ProcessPoolExecutor(12) as ex: R=[y for x in ex.map(A.grp,K) for y in x]
    a=pd.DataFrame(R).rename(columns=dict(row='source_id'));a[['source_id','sep','fov_radius','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','fuv_weight','E_bv','FUV_ALPHA_J2000','FUV_DELTA_J2000']].round(5).to_csv(H+'uv-measures.csv.gz',index=False,compression=dict(method='gzip',mtime=0));print('done',len(a))
def say():
    from scipy.stats import fisher_exact;from astropy.coordinates import SkyCoord
    s=pd.read_csv(H+'uv-sample.csv.gz').set_index('source_id');a=pd.read_csv(H+'uv-measures.csv.gz');a=a[(a.fov_radius<.58)&(a.sep<6)];s=s.join(a.groupby('source_id').agg(E=('E_bv','median'),w=('fuv_weight','max')),how='inner');s=s[s.w>60].copy()
    f=a[(a.fuv_mag>0)&(a.fuv_magerr<.4)].sort_values('fuv_magerr').drop_duplicates('source_id').set_index('source_id');s=s.join(f[['fuv_mag','fuv_magerr','FUV_ALPHA_J2000','FUV_DELTA_J2000']])
    b=abs(np.sin(SkyCoord(s.ra.values,s.dec.values,unit='deg').galactic.b.rad));d=1000/s.parallax;s['E']=s.E.clip(upper=1)*.86*(1-np.exp(-d*b/125));s['MF']=s.fuv_mag-5*np.log10(d)+5-7.25*s.E;s['off']=np.hypot((s.FUV_ALPHA_J2000-s.ra)*np.cos(np.radians(s.dec)),s.FUV_DELTA_J2000-s.dec)*3600
    s=s[5*np.log10(d)-5+7.25*s.E+11.2<20.];R=s.eccentricity<.1;print(len(s),'stars looked at deeply enough for a white dwarf of M_FUV 11.2 (15,000 K at 0.6 Msun), as white-dwarfs/uv.py;',R.sum(),'on round orbits')
    for t in(10.,11.2,12.5):
        h=(s.MF<t)&(s.off<3.5);x,n,y,m=h[R].sum(),R.sum(),h[~R].sum(),(~R).sum();print(f'  M_FUV under {t}: round {x} of {n} = {100*x/n:.1f}%, stretched {y} of {m} = {100*y/m:.1f}%, Fisher p {fisher_exact([[x,n-x],[y,m-y]])[1]:.2g}')
    s['hot']=(s.MF<11.2)&(s.off<3.5)
    for n,c,B in(('period, round','period',[10,15,25,50,100]),('partner, round','m2_dark',[0,.3,.45,.6,.75,1.4])): print(n,', '.join(f'{u}-{v}: {s.hot[R&s[c].between(u,v)].sum()} of {(R&s[c].between(u,v)).sum()}' for u,v in zip(B[:-1],B[1:])))
    print('so bright but 3.5-6 arcsec off (chance):',((s.MF<11.2)&(s.off>=3.5)).sum());print(s[s.hot].sort_values('MF')[['tic','g','teff','period','eccentricity','inclination','m1','m2_dark','fuv_mag','MF','off','ra','dec']].round(3).to_string())
if __name__=='__main__': globals()[sys.argv[1]]()
