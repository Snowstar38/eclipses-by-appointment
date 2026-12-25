"""TESS 2-min and TESS-SPOC light curves from the public bucket, cached."""
import os,urllib.request,urllib.parse,re,numpy as np,sys
from astropy.io import fits
from concurrent.futures import ThreadPoolExecutor
B='https://stpubdata.s3.amazonaws.com/';C=os.path.expanduser('~/.cache/duet-spoc');os.makedirs(C,exist_ok=True)
def ls(p):
    x=urllib.request.urlopen(B+'?list-type=2&prefix='+urllib.parse.quote(p),timeout=40).read().decode();return re.findall('<Key>(.*?)</Key>',x)
def one(a):
    tic,s=a;t=f'{tic:016d}';d='/'.join(t[i:i+4] for i in range(0,16,4))
    for p in (f'tess/public/tid/s{s:04d}/{d}/',f'mast/hlsp/tess-spoc/s{s:04d}/target/{d}/'):
        try: K=[k for k in ls(p) if k.endswith('lc.fits') and 'fast' not in k]
        except Exception: continue
        if K:
            o=os.path.join(C,os.path.basename(K[0]))
            if not os.path.exists(o): urllib.request.urlretrieve(B+K[0],o)
            h=fits.open(o)[1].data;q=h['QUALITY'];ok=np.isfinite(h['TIME'])
            return s,('2min' if '/tid/' in p else 'ffi'),h['TIME'][ok],h['SAP_FLUX'][ok].astype(float),h['PDCSAP_FLUX'][ok].astype(float),q[ok]
def header(tic,s):
    import glob
    for o in glob.glob(os.path.join(C,f'*{tic:016d}*')):
        h=fits.open(o)
        if h[0].header['SECTOR']==s: return h[1].header
def allsec(tic,secs=range(1,112)):
    with ThreadPoolExecutor(30) as P: return [x for x in P.map(one,[(tic,s) for s in secs]) if x]
if __name__=='__main__':
    for t in map(int,sys.argv[1:]): print(t,[(x[0],x[1]) for x in allsec(t)])
