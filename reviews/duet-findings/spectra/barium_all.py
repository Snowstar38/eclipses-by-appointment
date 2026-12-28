"""Barium among all 236,000 Sun-like stars of DESI DR1's backup programme (5,200-6,700 K, log g over 3.7, [Fe/H] over -1.5, G under 15): barium_dwarfs.py's measure, run on the 205,000 that its blind draw left out, in seven shares.
barium_all.py sample      writes the shares, each a ~/.cache/duet-desi under $BA/0 ... $BA/6 (BA defaults to ~/work/ba)
for each share k:         HOME=$BA/k spectra_rows.py 0..3 dwarfs (side by side);  HOME=$BA/k barium_dwarfs.py measure     (2.5 min and 2 GB a share)
barium_all.py say > reviews/duet-findings/spectra/barium-all-output.txt      (writes barium-dwarfs-more.csv)"""
import os,sys,glob;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);import numpy as np,pandas as pd
D=os.path.expanduser('~/.cache/duet-desi/');BA=os.path.expanduser(os.environ.get('BA','~/work/ba'))
def sample():
    import astropy.units as u;from astropy_healpix import HEALPix
    E=pd.read_parquet(D+'epochs-cal.parquet');E=E[E['prog'].isin(['main-backup','special-backup'])&(E.fiberstatus==0)&(E.vrad_err<2)&(E.rvs_warn==0)]
    S=E.groupby(['targetid','prog']).agg(source_id=('source_id','first'),ra=('target_ra','first'),dec=('target_dec','first'),v=('vrad','mean'),teff=('teff','mean'),logg=('logg','mean'),feh=('feh','mean'),alpha=('alphafe','mean'),vsini=('vsini','mean'),g=('phot_g_mean_mag','first'),bp_rp=('bp_rp','first'),plx=('parallax','first'),n=('t','size'),vd=('vcal','mean'),rv=('radial_velocity','first'),ruwe=('ruwe','first'),nss=('non_single_star','first'),sn_b=('sn_b','max')).reset_index()
    S=S[S.teff.between(5200,6700)&(S.logg>3.7)&(S.feh>-1.5)&(S.g<15)&(S.nss==0)&(S.vsini<20)&(S.sn_b>25)&~S.source_id.isin(pd.read_pickle(D+'dwarf-sample.pkl').source_id)].copy();S['orbit']=False;S['hp']=HEALPix(64,order='nested').lonlat_to_healpix(S.ra.values*u.deg,S.dec.values*u.deg);n=int(np.ceil(len(S)/30000))
    for k in range(n): p=f'{BA}/{k}/.cache/duet-desi/';os.makedirs(p,exist_ok=True);S[S.hp%n==k].reset_index(drop=True).to_pickle(p+'dwarf-sample.pkl')
def load():
    O=[]
    for f in sorted(glob.glob(BA+'/*/.cache/duet-desi/barium-dwarfs.parquet')):
        S=pd.read_parquet(f);s=(S.zSr4077+S.zSr4215)/2**.5;S['sr']=s/(1.4826*np.median(abs(s-s.median())));S['share']=f.split('/')[-4];O.append(S)
    return pd.concat(O,ignore_index=True).drop_duplicates('source_id')
def say():
    from scipy.stats import fisher_exact
    S=load();b=S[S.ba>4];a=S[S.anti>4];print(f'{len(S)} stars that DR3 calls single, none in barium-dwarfs.csv: {len(b)} over 4 widths of barium, {len(a)} as far short; by share',b.groupby("share").size().tolist())
    print(f'strontium over 2 widths: {100*(b.sr>2).mean():.0f}% of the barium stars, {100*(a.sr>2).mean():.0f}% of the short ones, {100*(S.sr>2).mean():.0f}% of all')
    for lo,hi in((-1.5,-1),(-1,-.75),(-.75,-.5),(-.5,-.25),(-.25,0),(0,.6)): q=S[S.feh.between(lo,hi)];print(f'   [Fe/H] {lo:5.2f} to {hi:5.2f}: {100*(q.ba>4).mean():.2f}% of {len(q)}')
    for lo,hi in((0,1.1),(1.1,1.4),(1.4,2),(2,4),(4,99)): q=S[S.ruwe.between(lo,hi)];print(f'   RUWE {lo}-{hi}: {100*(q.ba>4).mean():.2f}% of {len(q)}')
    d=abs(S.vd-S.rv-(S.vd-S.rv).median());ok=d.notna()
    for t in(8,15,30,50): w=S.ba>4;x=[(d[w&ok]>t).sum(),(w&ok).sum(),(d[~w&ok]>t).sum(),(~w&ok).sum()];print(f'   over {t} km/s from Gaia: {x[0]} of {x[1]} barium stars = {100*x[0]/x[1]:.1f}%, {100*x[2]/x[3]:.2f}% of the others (Fisher p {fisher_exact([[x[0],x[1]-x[0]],[x[2],x[3]-x[2]]])[1]:.2g})')
    b=b.assign(jump=d[b.index]);C=pd.read_csv(H+'../../../catalogue/systems-table.csv',low_memory=False)[['row_id','tic','gaia_dr3_source_id','eclipse_period_d','primary_depth_ppt','gaia_orbit_period_d']];C['source_id']=pd.to_numeric(C.gaia_dr3_source_id,errors='coerce').fillna(0).astype('int64');m=S.merge(C,on='source_id');print(f'catalogue rows among the {len(S)}: {len(m)}; with barium over 3 widths:');print(m[m.ba>3][['row_id','tic','source_id','eclipse_period_d','primary_depth_ppt','teff','feh','ba','sr','ruwe']].round(2).to_string(index=False))
    print('the largest jumps:');print(b.sort_values('jump',ascending=False).head(20)[['source_id','ra','dec','g','teff','feh','ba','sr','rv','vd','jump','ruwe','n']].round(2).to_string(index=False))
    b.sort_values('ba',ascending=False)[['source_id','ra','dec','g','bp_rp','plx','teff','logg','feh','ba','sr','Ba4554','Ba4934','Ba5853','Ba6141','Ba6497','rv','vd','jump','ruwe']].round(4).to_csv(H+'barium-dwarfs-more.csv',index=False,lineterminator='\n')
if __name__=='__main__': globals()[sys.argv[1]]()
