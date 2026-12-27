"""TGLC light curves (sectors 1-55, faint and crowded stars) from MAST's public bucket, cached in ~/.cache/duet-tglc.  Imported by events.py."""
import os,re,urllib.request,numpy as np;from astropy.io import fits
B='https://stpubdata.s3.amazonaws.com/';CK=os.path.expanduser('~/.cache/duet-tglc/');os.makedirs(CK,exist_ok=True)
def get(gaia,s):
    f=f'{CK}{gaia}_{s}.fits'
    if os.path.exists(f): return f
    g=f'{int(gaia):019d}';g='00'+g
    for c in range(1,5):
        for k in range(1,5):
            n=f'mast/hlsp/tglc/s{s:04d}/cam{c}-ccd{k}/{g[:4]}/{g[4:8]}/{g[8:12]}/{g[12:16]}/hlsp_tglc_tess_ffi_gaiaid-{gaia}-s{s:04d}-cam{c}-ccd{k}_tess_v1_llc.fits'
            try: urllib.request.urlretrieve(B+n,f);return f
            except urllib.error.HTTPError: pass
def lc(gaia,s,col='aperture_flux'):
    f=get(gaia,s)
    if f is None: return None
    d=fits.open(f)[1].data;k=(d['TESS_flags']==0)&(d['TGLC_flags']==0)&np.isfinite(d[col]);return d['time'][k].astype(float),d[col][k].astype(float)
