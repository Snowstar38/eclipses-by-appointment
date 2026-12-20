"""Ancillary G checks on the least separated host identifications. IDs are DR3 candidates looked up as-is in DR4."""
from base import *
from statistics import median
def select():
 shares=defaultdict(list)
 h={r['tic']:r for r in read(here/'placement/hosts.csv')}
 for r in read(here/'placement/rivals.csv'):
    t=r['tic']
    if r['sector'] in h[t]['good_sectors'].split('|'):
        shares[t,r['source_id']].append(float(r['target_share']))
 return [(t,s) for (t,s),v in shares.items() if median(v)<.7]
if __name__=='__main__':
 if 'get' in sys.argv:
    import epochs,pyarrow.parquet as pq
    keys=select()
    print(len(keys),flush=True)
    for t,s in keys:stars['r'+s]={'dr4_id':s}
    with ThreadPoolExecutor(4) as e:list(e.map(epochs.attempt,['r'+s for t,s in keys]))
    rows=[]
    for t,s in keys:
        f=cache/('r'+s+'.parquet')
        if f.exists():
            for a in pq.ParquetFile(f).read().to_pylist():rows.append(dict(tic=t,**a))
    savecsv(here/'rival-visits.csv',rows)
 import fold_g as g
 g.phot={r['tic']:r for r in read(here/'timing/phot.csv')}
 p={r['tic']:r for r in read(here/'orbits/physical.csv')}
 results=[]
 for t,s in select():
    k='r'+s
    g.visits[k]=[x for x in read(here/'rival-visits.csv') if x['source_id']==s]
    stars[k]={'dr4_id':s}
    g.phot[k]=g.phot[t]
    a=g.measure(k,p[t])
    if a:results.append({**a[0],'tic':t})
 savecsv(here/'rival-g.csv',results)
