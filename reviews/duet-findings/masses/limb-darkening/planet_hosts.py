"""The comparison sample: Sun-like stars crossed by hot Jupiters (Open Exoplanet Catalogue), found in the TIC on MAST's public bucket by position, brighter than Tmag 12.
Run from the repository root:  python3 reviews/duet-findings/masses/limb-darkening/planet_hosts.py <open_exoplanet_catalogue.txt from github.com/OpenExoplanetCatalogue/oec_tables>   (writes planet-hosts-sample.csv; measure.py control uses it)"""
import os,sys,numpy as np,pandas as pd,healpy,pyarrow.parquet as pq;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','..','clusters')]
import tic_photometry as TP;G=TP.G;from concurrent.futures import ThreadPoolExecutor
d=pd.read_csv(sys.argv[1]);d=d[(d.radius>.65)&(d.radius<2.3)&d.period.between(.8,12)&d.hoststar_temperature.between(4800,7000)&d.hoststar_radius.notna()&d.hoststar_mass.notna()&(d.discoverymethod=='transit')&(d.list.str.contains('Confirmed'))&~d.name.str.contains('Kepler|KIC|KOI|CoRoT|OGLE|SWEEPS|EPIC|K2|WTS|POTS|NGTS|Qatar')]
hms=lambda s,k:(lambda a:np.sign(float(a[0]) if a[0][0]!='-' else -1 or 1)*0+(abs(float(a[0]))+float(a[1])/60+float(a[2])/3600)*(-1 if a[0].startswith('-') else 1)*k)(s.split())
d['ra']=[hms(s,15) for s in d.system_rightascension];d['dec']=[hms(s,1) for s in d.system_declination];C=['ID','ra','dec','Tmag','Teff','logg','MH','contratio','rad','mass']
def one(x):
    try:
        ra,de=x
        for o in range(12):
            p=int(healpy.ang2pix(2**o,ra,de,nest=True,lonlat=True))
            if (o,p) in TP.P: break
        f=G.F(TP.B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,p//10000*10000,p));y=max(0,f.n-2**20);f.c.append((y,f.n,f.get(y,f.n)));pf=pq.ParquetFile(f);m=pf.metadata;N=[m.schema.column(i).name for i in range(m.num_columns)];h=N.index('_healpix_29');V=healpy.ang2vec(ra,de,lonlat=True);R=healpy.query_disc(2**14,V,np.radians(20/3600),nest=True,inclusive=True)*4**15;B=[]
        for g in range(m.num_row_groups):
            s=m.row_group(g).column(h).statistics
            if s and not any(s.min<=r+4**15 and r<=s.max for r in R): continue
            for c in C: q=m.row_group(g).column(N.index(c));a=min([z for z in(q.dictionary_page_offset,q.data_page_offset) if z]);f.c.append((a,a+q.total_compressed_size,f.get(a,a+q.total_compressed_size)))
            t=pf.read_row_group(g,columns=C,use_threads=False).to_pandas();f.c=f.c[:1];r=np.hypot((t.ra-ra)*np.cos(np.radians(de)),t.dec-de)*3600;B.append(t[(r<20)&(t.Tmag<12)])
        t=pd.concat(B).sort_values('Tmag');return t.iloc[0].to_dict() if len(t) else {}
    except Exception as e: return dict(err=repr(e)[:80])
if __name__=='__main__':
    with ThreadPoolExecutor(24) as p: r=pd.DataFrame(list(p.map(one,d[['ra','dec']].itertuples(index=False,name=None))),index=d.index)
    print(len(d),r.ID.notna().sum(),r.err.dropna().value_counts().head(3) if 'err' in r else '')
    o=d[['name','period','radius','hoststar_mass','hoststar_radius','hoststar_metallicity','hoststar_temperature']].join(r[[c for c in C if c in r]].rename(columns=dict(ra='ra_tic',dec='dec_tic')));o=o[o.ID.notna()].drop_duplicates('ID');o['ID']=o.ID.astype(int);o['logg_host']=4.438+np.log10(o.hoststar_mass)-2*np.log10(o.hoststar_radius);o.to_csv(os.path.join(H,'planet-hosts-sample.csv'),index=False,lineterminator='\n');print(len(o));print(o.head(8).to_string())
