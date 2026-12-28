"""Cuts the two tables the scripts here use.  Needs the house's export of every DR4 orbit on the sky with G < 15 and 5,200-6,700 K (yardstick.part1of10 ... 10of10.csv.gz, 1,395,514 rows) in $YARD, and the DESI caches of spectra/ (epochs.py, then spectra_rows.py K dwarfs and barium_dwarfs.py measure on the sample this makes).
python3 reviews/duet-findings/white-dwarfs/tables.py orbits    -> round-orbits.csv.gz (e < 0.1), stretched-orbits.csv.gz (e 0.3-0.7, 40,000 of them drawn blind)
python3 reviews/duet-findings/white-dwarfs/tables.py sample    -> ~/.cache/duet-desi/dwarf-sample.pkl: every DESI dwarf with a DR4 orbit and some 14,000 others as the yardstick of ordinary spectra
python3 reviews/duet-findings/white-dwarfs/tables.py barium    -> barium-orbits.csv.gz"""
import os,sys,glob,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';D=os.path.expanduser('~/.cache/duet-desi/')
def yard(cols=None): return pd.concat([pd.read_csv(f,usecols=cols) for f in sorted(glob.glob(os.path.expanduser(os.environ['YARD'])+'/*.csv.gz'))],ignore_index=True)
def save(t,n): t.to_csv(H+n,index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print(n,len(t))
def orbits():
    t=yard();t['snr']=(t.a0_mas/t.a0_mas_error).round(1);k=t.solution_type.isin(['Orbital','AstroSpectroSB1'])&(t.snr>25)&t.m2_dark.between(.1,1.5)&(t.logg>4)&t.m1.between(.8,1.3)&(t.parallax/t.parallax_error>40)
    s=t[k].drop_duplicates('source_id')[['source_id','period','eccentricity','inclination','g','teff','parallax','m1','m2_dark','snr']].round(4);save(s[s.eccentricity<.1],'round-orbits.csv.gz');h=s[s.eccentricity.between(.3,.7)];save(h.sample(40000,random_state=0).sort_values('source_id')[['source_id','period','eccentricity','m1','m2_dark']],'stretched-orbits.csv.gz')
def sample():
    import astropy.units as u;from astropy_healpix import HEALPix
    Y=yard(['source_id']).source_id.unique();E=pd.read_parquet(D+'epochs-cal.parquet');E=E[E['prog'].isin(['main-backup','special-backup'])&(E.fiberstatus==0)&(E.vrad_err<2)&(E.rvs_warn==0)]
    S=E.groupby(['targetid','prog']).agg(source_id=('source_id','first'),ra=('target_ra','first'),dec=('target_dec','first'),v=('vrad','mean'),teff=('teff','mean'),logg=('logg','mean'),feh=('feh','mean'),alpha=('alphafe','mean'),vsini=('vsini','mean'),g=('phot_g_mean_mag','first'),bp_rp=('bp_rp','first'),plx=('parallax','first'),n=('t','size'),vd=('vcal','mean'),rv=('radial_velocity','first'),ruwe=('ruwe','first'),nss=('non_single_star','first'),sn_b=('sn_b','max')).reset_index()
    S=S[S.teff.between(5000,6900)&(S.logg>3.5)&(S.feh>-2)&(S.g<15)&(S.vsini<20)&(S.sn_b>25)];y=S.source_id.isin(Y);q=pd.concat([S[y],S[~y].sample(max(5000,32000-y.sum()),random_state=0)]);q['orbit']=q.source_id.isin(Y);q['hp']=HEALPix(64,order='nested').lonlat_to_healpix(q.ra.values*u.deg,q.dec.values*u.deg);q.reset_index(drop=True).to_pickle(D+'dwarf-sample.pkl');print(len(S),y.sum(),len(q))
def barium():
    S=pd.read_parquet(D+'barium-dwarfs.parquet');s=(S.zSr4077+S.zSr4215)/2**.5;S['sr']=s/(1.4826*np.median(abs(s-s.median())));t=yard();t['snr']=t.a0_mas/t.a0_mas_error
    t=t[t.solution_type.isin(['Orbital','AstroSpectroSB1'])&t.m2_dark.notna()].sort_values('snr').drop_duplicates('source_id',keep='last')[['source_id','period','eccentricity','inclination','parallax','parallax_error','m1','m2_dark','snr']]
    m=S[['source_id','ra','dec','g','teff','logg','feh','alpha','vd','ba','anti','sr']].merge(t,on='source_id');save(m[(m.snr>8)&(m.period<3000)].sort_values('source_id').round(4),'barium-orbits.csv.gz')
if __name__=='__main__': globals()[sys.argv[1]]()
