"""Where in K2's 4-arcsec pixels each eclipse sits: target pixel files, the image foretold for the middle of each primary from the day around it (every pixel a line in time and a quadratic in the pointing) less the image seen, the difference's light centre against the star's (Gaia position through the file's WCS, and the out-of-eclipse image's own centre).
Run from the repository root:  python3 reviews/duet-findings/k2/place.py   (writes place.csv; reads about 0.6 GB)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import io,sys,urllib.request,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from astropy.io import fits;from multiprocessing import Pool
D=os.path.dirname(os.path.abspath(__file__));B='https://stpubdata.s3.amazonaws.com/k2/public/';C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');EV=pd.read_csv(D+'/events.csv')
def one(a):
    r,key=a;u=B+key.replace('lightcurves','target_pixel_files').replace('_llc.fits','_lpd-targ.fits.gz')
    for _ in range(3):
        try: b=urllib.request.urlopen(u,timeout=100).read();break
        except Exception as e: b=None
    if b is None or len(b)<10**5: return dict(row_id=r,note='no file')
    import gzip;b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b;h=fits.open(io.BytesIO(b));d=h[1].data;t=d['TIME'].astype(float)+2454833-2457000;F=d['FLUX'].astype(float);q=d['QUALITY'].astype(int);m=h[2].data;ok=np.isfinite(t)&((q&(1|2|4|8|32|64|128|32768|1048576))==0)&np.isfinite(F[:,m>0]).all(1);pc=np.c_[d['POS_CORR1'],d['POS_CORR2']].astype(float);ok&=np.isfinite(pc).all(1)
    H=h[1].header;px=H['1CRPX5'],H['2CRPX5'];ra0,de0=H['1CRVL5'],H['2CRVL5'];cd=np.array([[H['11PC5']*H['1CDLT5'],H['12PC5']*H['1CDLT5']],[H['21PC5']*H['2CDLT5'],H['22PC5']*H['2CDLT5']]]);sky=np.array([(C.ra_deg[r]-ra0)*np.cos(np.radians(de0)),C.dec_deg[r]-de0]);tx,ty=np.linalg.solve(cd,sky)+np.array(px)-1
    o=[];sg='c%d'%h[0].header['CAMPAIGN'];g=EV[(EV.row_id==r)&(EV.set=='k2')&(EV.kind=='pri')&EV.err_min.notna()];g=g[(g.depth>.6*g.depth.median())];yy,xx=np.mgrid[:m.shape[0],:m.shape[1]];DD=0;OO=0;n=0
    for e in g.itertuples():
        T=e.T14_h/24;i=ok&(np.abs(t-e.btjd)<.25*T);far=np.ones(len(t),bool)
        for z in EV[(EV.row_id==r)&(EV.set=='k2')&(np.abs(EV.btjd-e.btjd)<4)].itertuples(): far&=np.abs(t-z.btjd)>.6*T
        k=ok&far&(np.abs(t-e.btjd)<max(1.2,.6*T+.6))
        if i.sum()<1 or k.sum()<25: continue
        Q=lambda j:np.c_[np.ones(j.sum()),t[j]-e.btjd,pc[j],pc[j]**2,pc[j,:1]*pc[j,1:]]        # K2 rolls by up to a pixel every six hours: each pixel follows the pointing
        c=np.linalg.lstsq(Q(k),np.nan_to_num(F[k]).reshape(k.sum(),-1),rcond=None)[0];base=(Q(i)@c).mean(0).reshape(m.shape);diff=base-np.nan_to_num(F[i]).mean(0);bs=lambda I:I-np.median(I[m>0]) ;DD=DD+diff;OO=OO+base;n+=1;o.append(diff)
    if not n: return dict(row_id=r,seg=sg,note='no clean eclipse')
    def cen(I):
        j=np.unravel_index(np.where(m>0,I,-1e9).argmax(),I.shape);s=(np.abs(yy-j[0])<=1)&(np.abs(xx-j[1])<=1);v=np.clip(I[s],0,None);return (v*xx[s]).sum()/v.sum(),(v*yy[s]).sum()/v.sum()
    a,b=cen(DD),cen(OO);E=np.array([np.subtract(cen(z),b) for z in o]);return dict(row_id=r,seg=sg,n=n,diff_x=a[0],diff_y=a[1],star_x=b[0],star_y=b[1],wcs_x=tx,wcs_y=ty,off_arcsec=3.98*np.hypot(a[0]-b[0],a[1]-b[1]),scatter_arcsec=3.98*np.hypot(*E.std(0))/np.sqrt(max(n-1,1)) if n>1 else np.nan,wcs_off_arcsec=3.98*np.hypot(a[0]-tx,a[1]-ty),depth_all_pixels=np.nansum(DD[m>0])/np.nansum(OO[m>0]))
def safe(a):
    try: return one(a)
    except Exception as e: return dict(row_id=a[0],note=repr(e)[:90])
if __name__=='__main__':
    M=pd.read_csv(D+'/match.csv')
    with Pool(6) as p: R=p.map(safe,list(zip(M.row_id,M.key)),chunksize=1)
    o=pd.DataFrame(R).merge(C[['confidence','gaia_g_mag']],left_on='row_id',right_index=True);o.round(4).to_csv(D+'/place.csv',index=False,lineterminator='\n');print(o.round(3).to_string())
