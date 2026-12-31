"""Where the 11,376 stars of ../../edge-on/outcomes.csv.gz are: the place written in each Gaia id (to 0.9'), then the exact one from the head of one QLP light curve of the star -> places.csv in the cache.
python3 places.py   (network, 2 min; ../raw-search/light.py's cube headers must be cached or it reads them)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd,urllib.request,urllib.error,re
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-edgelight/');sys.path[:0]=[H+'../../ffi-pixels',H+'../../novelty']
import ffi_wcs as FW
def pix2ang(ipix,ns=4096):
    """nested HEALPix pixel -> ra, dec"""
    jr=np.array([2,2,2,2,3,3,3,3,4,4,4,4]);jp=np.array([1,3,5,7,0,2,4,6,1,3,5,7]);f=ipix//ns**2;p=ipix%ns**2;x=np.zeros_like(p);y=np.zeros_like(p)
    for b in range(12): x|=((p>>(2*b))&1)<<b;y|=((p>>(2*b+1))&1)<<b
    r=jr[f]*ns-x-y-1;n=np.where(r<ns,r,np.where(r>3*ns,4*ns-r,ns));z=np.where(r<ns,1-n**2/(3*ns**2),np.where(r>3*ns,-1+n**2/(3*ns**2),(2*ns-r)*2/(3*ns)));k=np.where((r<ns)|(r>3*ns),0,(r-ns)&1);j=(jp[f]*n+x-y+1+k)//2;j=np.where(j>4*n,j-4*n,j);j=np.where(j<1,j+4*n,j);return np.degrees((j-(k+1)*.5)*np.pi/2/n)%360,np.degrees(np.arcsin(z))
u=lambda a,d:np.array([np.cos(np.radians(d))*np.cos(np.radians(a)),np.cos(np.radians(d))*np.sin(np.radians(a)),np.sin(np.radians(d))])
if __name__=='__main__':
    o=pd.read_csv(H+'../../edge-on/outcomes.csv.gz');ra,de=pix2ang(o.source_id.values//2**35)
    e=pd.read_csv(H+'../../edge-on/eclipsers.csv').set_index('gaia_dr4');i=o.source_id.isin(e.index);d=np.hypot((ra[i]-o.source_id[i].map(e.ra))*np.cos(np.radians(de[i])),de[i]-o.source_id[i].map(e.dec))*60;print('place from the id against the true one, arcmin: median %.2f, worst %.2f'%(d.median(),d.max()))
    V=[(s,FW.cube_meta(s,c,k)['wcs']) for s in range(1,99) for c in range(1,5) for k in range(1,5)];X=np.array([u(w['CRVAL1'],w['CRVAL2']) for _,w in V])
    def head(a):
        t,x,y=a;S=sorted({V[i][0] for i in np.flatnonzero(X@u(x,y)>np.cos(np.radians(9.5))) if (lambda p:p is not None and 50<p[0]<2085 and 6<p[1]<2040)(FW.sky2pix(V[i][1],x,y))});z=f'{int(t):016d}'
        for s in S:
            for v in((2,1) if 74<=s<=79 else (1,)):
                try: b=urllib.request.urlopen(urllib.request.Request(f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{z[:4]}/{z[4:8]}/{z[8:12]}/{z[12:]}/hlsp_qlp_tess_ffi_s{s:04d}-{z}_tess_v{v:02d}_llc.fits',headers={'Range':'bytes=0-8639'}),timeout=60).read().decode('ascii','replace')
                except Exception: continue
                g=[re.search(k+r'\s*=\s*([-+\d.eE]+)',b) for k in('RA_OBJ','DEC_OBJ','TESSMAG')]
                if g[0] and g[1]: return (t,)+tuple(float(m[1]) if m else np.nan for m in g)+(s,)
        return t,x,y,np.nan,0
    with ThreadPoolExecutor(48) as p: R=list(p.map(head,zip(o.tic,ra,de)))
    r=pd.DataFrame(R,columns='tic ra dec tmag sector'.split());r['gap']=np.hypot((r.ra-ra)*np.cos(np.radians(de)),r.dec-de)*60;r.to_csv(C+'places.csv',index=False);print(len(r),(r.sector>0).sum(),r.gap[r.sector>0].describe())
