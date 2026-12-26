"""The catalogue in XMM-Newton's fourth serendipitous catalogue (4XMM-DR14, on HEASARC's public bucket): sources within 5 arcsec of a row, and the light curves of the bright ones from the first observation that saw them.
match : -> xmm.csv (0.2-2 and 2-12 keV fluxes in erg/cm2/s, the catalogue's variability numbers), with the same match 60 and 120 arcsec off as a control
light : events of the MOS and pn cameras in 20 arcsec round the star, background from a ring 40-90 arcsec -> xmm-light.csv.gz (time in BTJD, phase of the orbit, keV)
Run from the repository root:  python3 reviews/duet-findings/xrays/xmm.py match|light [all]"""
import os,sys,io,re,gzip,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);U=H+'/../'
from counts import get,B
from astropy.io import fits;from astropy.time import Time;from astropy.coordinates import SkyCoord;from astropy.wcs import WCS;from multiprocessing import Pool
KEEP=['A87','R2306','R2255','R948','R2646']          # the five that xmm_look.py reads; 'light all' takes every bright source
def clocks():
    E={}
    for f in('masses/beaming/sweep-all.csv','masses/oscillations/giants.csv','masses/giants/sample.csv','masses/companions/companions.csv','timing/light-travel/sample.csv','timing/orbits-turning/stars.csv','masses/both-stars/clocks.csv'):
        for q in pd.read_csv(U+f).itertuples(): E[q.row_id]=(q.P,q.T0)
    return E
def one(a):
    i,sr,ra,de=a;ob=str(sr)[1:11];K=[]
    try:
        x=''.join(get(B+f'?list-type=2&prefix=xmm/data/rev0/{ob}/PPS/P{ob}{q}&max-keys=1000').decode() for q in('M1S','M2S','PNS'));fs=re.findall(r'<Key>([^<]*(?:M[12]S\d+MIEVLI|PNS\d+PIEVLI)\d*\.FTZ)</Key>',x)
        for f in fs:
            b=get(B+f);b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b;h=fits.open(io.BytesIO(b));e=h['EVENTS'];hd=e.header;c=[n.upper() for n in e.columns.names];jx=c.index('X')+1;jy=c.index('Y')+1
            w=WCS(naxis=2);w.wcs.ctype=[hd[f'TCTYP{jx}'],hd[f'TCTYP{jy}']];w.wcs.crval=[hd[f'TCRVL{jx}'],hd[f'TCRVL{jy}']];w.wcs.crpix=[hd[f'TCRPX{jx}'],hd[f'TCRPX{jy}']];w.wcs.cdelt=[hd[f'TCDLT{jx}'],hd[f'TCDLT{jy}']];px,py=w.wcs_world2pix(ra,de,1);s=abs(hd[f'TCDLT{jx}'])*3600
            t=e.data;r=np.hypot(t['X']-px,t['Y']-py)*s;k=(r<90)&(t['PI']>200)&(t['PI']<10000)&(t['PATTERN']<=(4 if 'PNS' in f else 12));z=np.where(r[k]<20,1,np.where(r[k]>40,0,-1));m=z>=0
            for u,v,g in zip(t['TIME'][k][m],t['PI'][k][m],z[m]): K.append((i,ob,os.path.basename(f)[11:13],round(float(u),1),int(v),int(g)))
    except Exception as x: print(i,ob,repr(x)[:80],flush=True)
    return K
if __name__=='__main__':
    s=pd.read_csv('catalogue/systems-table.csv',low_memory=False)
    if sys.argv[1]=='match':
        t=fits.open(io.BytesIO(gzip.decompress(get(B+'xmm/data/catalogues/4XMM_DR14cat_slim_v1.0.fits.gz'))))[1].data;c=SkyCoord(np.asarray(t['SC_RA'],float),np.asarray(t['SC_DEC'],float),unit='deg');f=lambda o:SkyCoord(s.ra_deg.values,s.dec_deg.values+o/3600,unit='deg').match_to_catalog_sky(c)
        i,d,_=f(0);d=d.arcsec;m=d<5;g=lambda n:np.asarray(t[n][i[m]],float)
        o=pd.DataFrame(dict(row_id=s.row_id[m],tic=s.tic[m],P=s.eclipse_period_d[m],G=s.gaia_g_mag[m],srcid=t['SRCID'][i[m]].astype(np.int64),sep=d[m],ml=g('SC_DET_ML'),soft=sum(g(f'SC_EP_{k}_FLUX') for k in(1,2,3)),soft_e=sum(g(f'SC_EP_{k}_FLUX_ERR')**2 for k in(1,2,3))**.5,hard=g('SC_EP_4_FLUX')+g('SC_EP_5_FLUX'),hard_e=(g('SC_EP_4_FLUX_ERR')**2+g('SC_EP_5_FLUX_ERR')**2)**.5,fvar=g('SC_FVAR'),var=t['SC_VAR_FLAG'][i[m]],mjd=g('MJD_FIRST'),n_obs=t['N_DETECTIONS'][i[m]]))
        o.to_csv(H+'/xmm.csv',index=False,lineterminator='\n',float_format='%.5g');print(len(o),'rows with a source within 5 arcsec; control places 60 and 120 arcsec off:',(f(60)[1].arcsec<5).sum(),(f(120)[1].arcsec<5).sum())
    if sys.argv[1]=='light':
        o=pd.read_csv(H+'/xmm.csv');o=o[(o.ml>120)&(o.row_id.isin(KEEP)|(sys.argv[2:]==['all']))].merge(s[['row_id','ra_deg','dec_deg']]);E=clocks()
        with Pool(8) as p: R=p.map(one,list(o[['row_id','srcid','ra_deg','dec_deg']].itertuples(index=False,name=None)),chunksize=1)
        v=pd.DataFrame([x for r in R for x in r],columns='row_id obs cam time eV source'.split());v['btjd']=(Time(50814+v.time/86400,format='mjd',scale='tt').tdb.jd-2457000).round(5);v['phase']=[round(((b-E[r][1])/E[r][0])%1,5) if r in E else np.nan for b,r in zip(v.btjd,v.row_id)]
        v.drop(columns='time').to_csv(H+'/xmm-light.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print(v.groupby(['row_id','source']).size().unstack())
