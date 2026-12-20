"""Extract per-frame barycentric timestamps and reference position from the TESS FFI cube headers."""
import sys
from pathlib import Path
import numpy as np
from concurrent.futures import ThreadPoolExecutor,as_completed
from eclib import _hdr, QLP, CACHE, read_table, DT, SZ

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'placement'))
from ranges import get

OUT=CACHE/'clocks'
SECTORS=(14,15,80,83,85)

def key(p):
    h=_hdr(p.read_bytes(),0)[0]
    return int(p.stem[1:]),int(h['CAMERA']),int(h['CCD'])

def clockpath(k):
    return OUT/('%d-%d-%d.npz'%k)

def load(k):
    path=clockpath(k)
    if path.exists():return k
    s,c,d=k
    url=f'https://stpubdata.s3.amazonaws.com/tess/public/mast/tess-s{s:04d}-{c}-{d}-cube.fits'
    header=get(url,0,23040)
    h0,o=_hdr(header,0);h1,d1=_hdr(header,o)
    n=[int(h1[f'NAXIS{i}']) for i in (1,2,3,4)]
    off2=d1+-(-(4*n[0]*n[1]*n[2]*n[3])//2880)*2880
    h2,t0=_hdr(get(url,off2,off2+180000),0)
    nr,nc=int(h2['NAXIS2']),int(h2['NAXIS1'])
    raw=get(url,off2+t0,off2+t0+nr*nc)
    arr=np.frombuffer(raw,np.uint8).reshape(nr,nc)
    cols={}
    off=0
    for i in range(1,int(h2['TFIELDS'])+1):
        col=h2[f'TTYPE{i}']; fmt=h2[f'TFORM{i}']; num=int(''.join(ch for ch in fmt if ch.isdigit()) or 1); typ=fmt.strip('0123456789')[0]
        if col in ('TSTART','TSTOP','CRVAL1','CRVAL2','CD1_1'):
            cols[col]=np.frombuffer(arr[:,off:off+SZ[typ]].tobytes(),DT[typ]).astype(float)
        off+=SZ[typ]*num
    assert off==nc
    valid=(abs(cols['CD1_1'])>0)&np.isfinite(cols['CRVAL1']+cols['CRVAL2'])
    i=np.argmin(np.where(valid,abs(np.arange(nr)-nr//2),1e10))
    assert valid[i]
    np.savez_compressed(path,tc=(cols['TSTART']+cols['TSTOP'])/2,ra=cols['CRVAL1'][i],dec=cols['CRVAL2'][i])
    return k

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    keys=sorted(set(key(p) for p in QLP.glob('*/*.fits') if int(p.stem[1:]) in SECTORS))
    print('cube headers',len(keys),flush=True)
    with ThreadPoolExecutor(5) as pool:
        for j,f in enumerate(as_completed(pool.submit(load,k) for k in keys)):
            try:print(j,f.result(),flush=True)
            except Exception as ex:print('error',ex,flush=True)
