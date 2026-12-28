"""The far-ultraviolet light of the white dwarfs on round orbits: 3,946 stars of round-orbits.csv.gz under 6,350 K, parallax over 1.6 mas, period 150-2,000 d, more than 20 deg from the Milky Way's plane (uv-sample.csv: positions from the TIC), in GALEX's merged catalogue.
python3 reviews/duet-findings/white-dwarfs/uv.py fetch    (network, 5 min -> uv-measures.csv.gz)
python3 reviews/duet-findings/white-dwarfs/uv.py say > reviews/duet-findings/white-dwarfs/uv-output.txt    (writes hot.csv)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../ultraviolet');import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
def fetch():
    import giants_galex as GG,healpy;from concurrent.futures import ProcessPoolExecutor;A=GG.A;d=pd.read_csv(H+'uv-sample.csv');Q={}
    for r in d.itertuples():
        for o in range(12):
            p=int(healpy.ang2pix(2**o,r.ra,r.dec,nest=True,lonlat=True))
            if (o,p) in A.U.P: Q.setdefault((o,p),[]).append((r.source_id,r.ra,r.dec));break
    K=[(tuple(map(int,k)),s) for k,s in Q.items()];np.random.default_rng(0).shuffle(K);print(len(d),'stars',len(K),'files',flush=True)
    with ProcessPoolExecutor(12) as ex: R=[y for x in ex.map(A.grp,K) for y in x]
    a=pd.DataFrame(R).rename(columns=dict(row='source_id'));a[['source_id','sep','type','img','fov_radius','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','fuv_weight','E_bv','FUV_ALPHA_J2000','FUV_DELTA_J2000']].round(5).to_csv(H+'uv-measures.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print('done',len(a))
def say():
    import cooling;from scipy.stats import fisher_exact,mannwhitneyu;from astropy.coordinates import SkyCoord
    s=pd.read_csv(H+'uv-sample.csv').merge(pd.read_csv(H+'round-orbits.csv.gz').drop(columns='g'),on='source_id').set_index('source_id');a=pd.read_csv(H+'uv-measures.csv.gz');a=a[(a.fov_radius<.58)&(a.sep<6)];s=s.join(a.groupby('source_id').agg(E=('E_bv','median'),w=('fuv_weight','max')),how='inner')
    s=s[(s.w>60)].copy();f=a[(a.fuv_mag>0)&(a.fuv_magerr<.4)].sort_values('fuv_magerr').drop_duplicates('source_id').set_index('source_id');s=s.join(f[['fuv_mag','fuv_magerr','FUV_ALPHA_J2000','FUV_DELTA_J2000']])
    b=abs(np.sin(SkyCoord(s.ra.values,s.dec.values,unit='deg').galactic.b.rad));d=1000/s.parallax;s['E']=s.E.clip(upper=1)*.86*(1-np.exp(-d*b/125));s['MF']=s.fuv_mag-5*np.log10(d)+5-7.25*s.E;s['off']=np.hypot((s.FUV_ALPHA_J2000-s.ra)*np.cos(np.radians(s.dec)),s.FUV_DELTA_J2000-s.dec)*3600
    s['deep']=5*np.log10(d)-5+7.25*s.E+11.2<20.0          # a white dwarf of M_FUV 11.2 would have been seen in a 100-s tile
    s=s[s.deep];s['hot']=(s.MF<11.2)&(s.off<3.5);print(len(s),'stars looked at deeply enough to see a white dwarf of M_FUV 11.2 (15,000 K at 0.6 Msun);',s.hot.sum(),'have one')
    s['kind']=np.select([s.m2_dark.between(.38,.49),s.m2_dark.between(.52,.59),s.m2_dark.between(.59,.75)],['lighter kind, 0.38-0.49','heavier kind, 0.52-0.59','heavier kind, 0.59-0.75'],'neither, 0.30-0.38, 0.49-0.52, 0.75-0.80')
    for t in(11.2,10.0): h=(s.MF<t)&(s.off<3.5);print(f'M_FUV under {t}:','; '.join(f'{k}: {h[s.kind==k].sum()} of {(s.kind==k).sum()} = {100*h[s.kind==k].mean():.1f}%' for k in sorted(s.kind.unique())))
    n=lambda k:(int(s.hot[s.kind.str.startswith(k)].sum()),int((s.kind.str.startswith(k)).sum()));L,M,V=n('lighter'),n('heavier kind, 0.52'),n('heavier kind, 0.59');t=lambda x,y:fisher_exact([[x[0],x[1]-x[0]],[y[0],y[1]-y[0]]])[1];print('Fisher p: lighter against 0.52-0.59 %.2g, lighter against 0.59-0.75 %.2g, 0.52-0.59 against 0.59-0.75 %.2g'%(t(L,M),t(L,V),t(M,V)))
    B=[.3,.38,.42,.46,.49,.53,.56,.59,.62,.66,.8];print('by weight:',', '.join(f'{x:.2f}-{y:.2f}: {s.hot[s.m2_dark.between(x,y)].sum()} of {s.m2_dark.between(x,y).sum()}' for x,y in zip(B[:-1],B[1:])))
    print('chance: far-ultraviolet sources so bright 3.5-6 arcsec away (an area 1.9 times that inside 3.5):',int(((s.MF<11.2)&(s.off>=3.5)).sum()))
    X=cooling.tab((.4,.45,.5,.55,.6,.65,.7));print('time a white dwarf spends over M_FUV 11.2 (Bergeron et al., carbon cores over 0.45):',{m:round(float(np.interp(11.2,x.sort_values('FUV').FUV,x.sort_values('FUV').Age))/1e6) for m,x in((m,q[q.Teff.between(8000,60000)]) for m,q in X.items())},'Myr')
    h=s[s.hot];c=s[~s.hot]
    for k in('lighter','heavier'): u,v=(z[z.kind.str.startswith(k)].eccentricity for z in(h,c));print(f'{k} kind: median e {u.median():.3f} of {len(u)} hot, {v.median():.3f} of {len(v)} cool (rank p {mannwhitneyu(u,v)[1]:.2g})')
    M=np.linspace(.2,.8,6001);line=np.interp(s.period,1.3e5*M**6.25/(1+4*M**4)**1.5,M);k=s.period.between(380,1100)&s.m2_dark.between(.33,.5);r=s.m2_dark-line;q=lambda z:f'{r[z].median():+.3f} +- {1.25*r[z].std()/z.sum()**.5:.3f} ({z.sum()})';print('partner less the stripped giant\'s line (380-1,100 d, 0.33-0.50 Msun): cool',q(k&~s.hot),', hot',q(k&s.hot),', M_FUV under 8.5',q(k&(s.MF<8.5)&(s.off<3.5)),', 8.5-11.2',q(k&s.hot&(s.MF>8.5)))
    h.reset_index()[['source_id','tic','ra','dec','g','teff','period','eccentricity','inclination','m1','m2_dark','fuv_mag','fuv_magerr','MF','off']].sort_values('MF').round(4).to_csv(H+'hot.csv',index=False,lineterminator='\n');print(h.sort_values('fuv_mag')[['g','period','eccentricity','m1','m2_dark','fuv_mag','MF','off']].head(12).round(3).to_string())
if __name__=='__main__': globals()[sys.argv[1]]()
