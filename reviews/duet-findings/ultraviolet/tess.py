"""All TESS light curves of a TIC number on MAST's public bucket: two-minute, TESS-SPOC and QLP."""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import sys,os,numpy as np,pandas as pd,urllib.request,re,io
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
B='https://stpubdata.s3.amazonaws.com/'
def ls(p):
    x=urllib.request.urlopen(B+'?list-type=2&prefix='+p,timeout=40).read().decode(); return re.findall('<Key>([^<]*)',x)
def lc(tic,kinds=('two','qlp','spoc')):
    t='%016d'%tic; d='/'.join(t[i:i+4] for i in(0,4,8,12)); J=[]
    for s in range(1,112):
        J+= [('qlp',s,'tess/public/mast/hlsp/qlp/s%04d/%s/'%(s,d)),('qlp',s,'mast/hlsp/qlp/s%04d/%s/'%(s,d)),('spoc',s,'mast/hlsp/tess-spoc/s%04d/target/%s/'%(s,d))]
        J+= [('two',s,'tess/public/tid/s%04d/%s/'%(s,d))]
    J=[j for j in J if j[0] in kinds]
    def f(j):
        try: return [(j[0],j[1],k) for k in ls(j[2]) if k.endswith('lc.fits') or k.endswith('llc.fits')]
        except Exception as e: return []
    with ThreadPoolExecutor(32) as p: K=[x for r in p.map(f,J) for x in r]
    def g(k):
        try:
            h=fits.open(io.BytesIO(urllib.request.urlopen(B+k[2],timeout=60).read())); a=h[1].data; n=a.names; fx='PDCSAP_FLUX' if 'PDCSAP_FLUX' in n else 'SAP_FLUX'; y=np.array(a[fx],float); q=np.array(a['QUALITY']) if 'QUALITY' in n else 0
            m=np.isfinite(y)&np.isfinite(a['TIME'])&((q&(0b101010111111 if k[0]!='qlp' else 4095))==0); return k[0],k[1],np.array(a['TIME'],float)[m],y[m]/np.nanmedian(y[m])
        except Exception as e: return None
    with ThreadPoolExecutor(16) as p: return [r for r in p.map(g,K) if r]
if __name__=='__main__':
    for r in lc(int(sys.argv[1])): print(r[0],r[1],len(r[2]),r[2][0].round(1),r[2][-1].round(1))
