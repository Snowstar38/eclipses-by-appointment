"""Barium among dwarfs and subgiants of DESI DR1, by whether Gaia DR3 calls the star a binary (non_single_star: 1 astrometric, 2 spectroscopic, 4 eclipsing).  The measure is barium.py's.
Sample: 5,200-6,700 K, log g over 3.7, [Fe/H] over -1.5, G under 15: every DR3 binary, and 26,000 others drawn blind.
Run from the repository root, after epochs.py:  barium_dwarfs.py sample;  spectra_rows.py K dwarfs (K 0-3, side by side, 2 min);  barium_dwarfs.py measure;  barium_dwarfs.py say > reviews/duet-findings/spectra/barium-dwarfs-output.txt"""
import os,sys,numpy as np,pandas as pd
from scipy.stats import fisher_exact
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);import barium as b
D=b.D
def sample():
    import astropy.units as u;from astropy_healpix import HEALPix
    E=pd.read_parquet(D+'epochs-cal.parquet');E=E[E['prog'].isin(['main-backup','special-backup'])&(E.fiberstatus==0)&(E.vrad_err<2)&(E.rvs_warn==0)]
    S=E.groupby(['targetid','prog']).agg(source_id=('source_id','first'),ra=('target_ra','first'),dec=('target_dec','first'),v=('vrad','mean'),teff=('teff','mean'),logg=('logg','mean'),feh=('feh','mean'),alpha=('alphafe','mean'),vsini=('vsini','mean'),g=('phot_g_mean_mag','first'),bp_rp=('bp_rp','first'),plx=('parallax','first'),n=('t','size'),vd=('vcal','mean'),rv=('radial_velocity','first'),ruwe=('ruwe','first'),nss=('non_single_star','first'),sn_b=('sn_b','max')).reset_index()
    S=S[S.teff.between(5200,6700)&(S.logg>3.7)&(S.feh>-1.5)&(S.g<15)];q=S[(S.nss==0)&(S.targetid%7==0)];q=pd.concat([q.sample(26000,random_state=0),S[S.nss>0]]);q['orbit']=False;q['hp']=HEALPix(64,order='nested').lonlat_to_healpix(q.ra.values*u.deg,q.dec.values*u.deg);q.reset_index(drop=True).to_pickle(D+'dwarf-sample.pkl')
def measure():
    S=[];q={k:[] for k in('fb','ib','fr','ir')}
    for K in range(4):
        z=np.load(D+f'dwarfs-{K}.npz');S.append(pd.read_parquet(D+f'dwarfs-{K}.parquet'));GB,GR=z['GB'],z['GR'];[q[k].append(z[k]) for k in q]
    S=pd.concat(S,ignore_index=True);x=S[['teff','logg','feh','alpha','bp_rp']].astype(float).values;ok=np.isfinite(x).all(1)&(S.vsini<20).values&(S.sn_b>25).values;ref=np.flatnonzero(ok&(S.nss==0).values);x=np.clip((np.nan_to_num(x)-x[ok].mean(0))/x[ok].std(0),-4,4);A=np.array([np.ones(len(x))]+[x[:,i] for i in range(5)]+[x[:,i]*x[:,j] for i in range(5) for j in range(i,5)]+[x[:,0]**3,x[:,0]**2*x[:,2]]).T.astype('f4')
    for a,G,f,i in(('B',GB,'fb','ib'),('R',GR,'fr','ir')):
        R=b.left(np.concatenate(q.pop(f)),np.concatenate(q.pop(i)),A,ref)
        for t in(b.BA,{**b.CHECK,'Sr4077':(4078.86,'B'),'Sr4215':(4216.71,'B')}):
            for k,(l,c) in t.items():
                if c==a: S[k]=b.width(G,R,l,a)
    S=S[ok].copy();cl=pd.qcut(S.sn_b,4,labels=False)*10+pd.qcut(S.teff,6,labels=False)
    for k in[*b.BA,*b.CHECK,'Sr4077','Sr4215']: g=S[k].groupby(cl);m=g.transform('median');S['z'+k]=(S[k]-m)/((S[k]-m).abs().groupby(cl).transform('median')*1.4826)
    Z=np.sort(S[['z'+k for k in b.BA]].clip(-8,12).values,1);s=Z[:,:4].sum(1);s-=np.median(s);S['ba']=s/(1.4826*np.median(abs(s)));t=np.sort(-S[['z'+k for k in b.BA]].clip(-8,12).values,1)[:,:4].sum(1);t-=np.median(t);S['anti']=t/(1.4826*np.median(abs(t)));S.drop_duplicates('source_id').to_parquet(D+'barium-dwarfs.parquet')
def say():
    S=pd.read_parquet(D+'barium-dwarfs.parquet');S['kind']=np.select([S.nss==0,(S.nss.astype(int)&1)>0,(S.nss.astype(int)&2)>0],['single to DR3','astrometric','spectroscopic only'],'eclipsing');S['sr']=(S.zSr4077+S.zSr4215)/2**.5;S['sr']/=1.4826*np.median(abs(S.sr-S.sr.median()));S['y']=S.zY4883
    print(len(S),'stars');n=S[S.kind=='single to DR3']
    for t in(3,4,5):
        print(f'barium over {t} widths (as far short of it)')
        for k,q in S.groupby('kind'): print(f'   {k:20s} {(q.ba>t).sum():3d} of {len(q)} = {100*(q.ba>t).mean():.2f}%   ({(q.anti>t).sum()})')
    a=S[S.kind=='astrometric'];print('astrometric against single, over 4 widths: Fisher p %.1e'%fisher_exact([[(a.ba>4).sum(),(a.ba<=4).sum()],[(n.ba>4).sum(),(n.ba<=4).sum()]])[1])
    q=S[S.ba>4];print('strontium of those over 4 widths, median %.1f widths (all %.1f); over 2 widths: %.2f against %.2f; short ones %.2f'%(q.sr.median(),S.sr.median(),(q.sr>2).mean(),(S.sr>2).mean(),(S[S.anti>4].sr>2).mean()))
    for k in[*b.BA,*b.CHECK]: print(f'   {k:7s}{q[k].median()-S[k].median():5.0f} mA  {q["z"+k].median():4.1f} widths')
    print('share over 4 widths by [Fe/H], astrometric and single:',', '.join('%.2f to %.2f: %.1f%% of %d, %.2f%% of %d'%(x,y,100*(u.ba>4).mean(),len(u),100*(v.ba>4).mean(),len(v)) for x,y in((-1.5,-.75),(-.75,-.5),(-.5,-.25),(-.25,0),(0,.6)) for u,v in[(a[a.feh.between(x,y)],n[n.feh.between(x,y)])]))
    print('single to DR3, by RUWE:',', '.join('%g-%g: %.2f%% of %d'%(x,y,100*(u.ba>4).mean(),len(u)) for x,y in((0,1.1),(1.1,1.4),(1.4,2),(2,4),(4,99)) for u in[n[n.ruwe.between(x,y)]]))
    c=S[S.rv.notna()&S.vd.notna()&(S.kind=='single to DR3')];d=abs(c.vd-c.rv-(c.vd-c.rv).median());w=c.ba>4;print('single to DR3, over 8 km/s from Gaia: barium stars %.2f (%d), others %.3f; RUWE over 1.4: %.2f and %.3f'%((d[w]>8).mean(),w.sum(),(d[~w]>8).mean(),(n[n.ba>4].ruwe>1.4).mean(),(n[n.ba<=4].ruwe>1.4).mean()))
    t=q.sort_values('ba',ascending=False)[['source_id','ra','dec','g','bp_rp','plx','teff','logg','feh','ba','sr',*b.BA,'rv','vd','ruwe','nss','kind']].round(5);t.to_csv(H+'barium-dwarfs.csv',index=False)
    print(t.head(25)[['source_id','g','teff','logg','feh','ba','sr','ruwe','kind']].round(2).to_string(index=False))
if __name__=='__main__': globals()[sys.argv[1]]()
