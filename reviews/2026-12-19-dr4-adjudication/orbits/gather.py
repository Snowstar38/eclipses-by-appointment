"""Download QLP light curves for the sparse ground cases."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import urllib.request

def fetch(args):
    t,s=args
    z=f'{int(t):016d}'
    p=Path(f'qlp/{t}/s{s:04d}.fits')
    if p.exists():return
    url=f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{z[0:4]}/{z[4:8]}/{z[8:12]}/{z[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{z}_tess_v01_llc.fits'
    try:
        d=urllib.request.urlopen(url,timeout=20).read()
        if d[:6]!=b'SIMPLE':raise ValueError()
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(d)
        print(t,s,len(d))
    except Exception as exc:print(t,s,exc)
if __name__=='__main__':
    jobs={104878765:[19,59,86],207079645:[1,28,68,95],220144004:[6,87],129685882:[18,58]}
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(fetch,[(t,s) for t,secs in jobs.items() for s in secs]))
    import zipfile, io
    def cutout(job):
        t,ra,dec,sector=job
        p=Path(f'qlp/{t}/cut{sector}.fits')
        if p.exists(): return
        url=f"https://mast.stsci.edu/tesscut/api/v0.1/astrocut?ra={ra}&dec={dec}&y=7&x=7&sector={sector}"
        with zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url,timeout=120).read())) as z:
            p.write_bytes(z.read(next(n for n in z.namelist() if n.endswith(".fits"))))
    cutout((207079645,320.97616667,-37.67552778,105))
