"""Write image stacks and only the astrometry missing in the previous 400-star pack."""
from retrieve import fields,cache,meta,first,img,here,json,gzip,ThreadPoolExecutor,Path
import numpy as np

def key(x):
    return '-'.join(str(x[k]) for k in ('sector','cam','ccd'))
def main():
    out=[]
    for t in sorted(fields|{"1340608","191851104","300394159","348804216","48477974"}):
        z=json.loads((cache/(t+'.json')).read_bytes())
        out.append(z)
    with gzip.GzipFile('remeasured.jsonl.gz','wb',mtime=0) as f:
        for x in out:f.write((json.dumps(x,allow_nan=False,separators=(',',':'))+'\n').encode())
    keys={key(x) for z in out for a in z['stacks'].values() for x in a}
    known=json.loads((img/'wcs.json').read_bytes())
    archive=json.loads((first/'placement/wcs.json').read_bytes())
    if Path("extra-wcs.json").exists():archive.update(json.loads(Path("extra-wcs.json").read_bytes()))
    missing=sorted(keys-set(known)-set(archive))
    print("total new keys",len(keys)-len(keys&set(known)),"request",len(missing))
    with ThreadPoolExecutor(5) as pool:
        for k,w in pool.map(meta,[tuple(map(int,k.split('-'))) for k in missing]):
            assert 'CRVAL1' in w and np.isfinite(list(w.values())).all(),(k,w)
            archive['-'.join(map(str,k))]=w
    extra={k:archive[k] for k in sorted(keys-set(known))}
    Path('extra-wcs.json').write_text(json.dumps(extra,separators=(',',':'),allow_nan=False),encoding="utf8")
if __name__=='__main__':main()
