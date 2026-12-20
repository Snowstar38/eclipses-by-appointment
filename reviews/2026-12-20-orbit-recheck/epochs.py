"""Read just Gaia G epochs for each source by parquet range queries."""
from base import *
cache.mkdir(exist_ok=True)
import fsspec,pyarrow.compute as pc,pyarrow.parquet as pq
from functools import lru_cache
CDN='https://cdn.gea.esac.esa.int/Gaia/gdr4/Photometry/EpochPhotometry/'
regions=defaultdict(list)
for l in (cache/'ls_EpochPhotometry.txt').read_text().splitlines():
 if 'region=' in l:
  path,size=l.split('\t')[:2]
  regions[path.split('region=')[1].split('/')[0]].append((path.lstrip('./'),int(size)))
fs=fsspec.filesystem('http',block_size=65536,headers={'User-Agent':'house-gaia/1.0'})
def fetch(t):
 sid=int(stars[t]['dr4_id'])
 out=cache/(t+'.parquet')
 if out.exists():return
 code='0123456789AB'[sid>>59]+''.join(str((sid>>i)&3) for i in range(57,34,-2))
 files=sorted(next(regions[code[:k]] for k in range(1,14) if code[:k] in regions))
 lo,hi=0,len(files)-1
 while lo<=hi:
  i=(lo+hi)//2
  path,size=files[i]
  with fs.open(CDN+path,size=size) as f:
   pf=pq.ParquetFile(f)
   idx=pf.schema.names.index('source_id')
   ss=[pf.metadata.row_group(j).column(idx).statistics for j in range(pf.num_row_groups)]
   if sid<ss[0].min:hi=i-1;continue
   if sid>ss[-1].max:lo=i+1;continue
   groups=[j for j,s in enumerate(ss) if s.min<=sid<=s.max]
   a=pf.read_row_groups(groups,columns=['source_id','g_obs_time','g_mag','g_n_obs'])
   a=a.filter(pc.equal(a['source_id'],sid))
   if len(a):
    pq.write_table(a,out)
    print(t,len(a),flush=True)
    return
   break
 print(t,'missing',flush=True)
def attempt(t):
 try:fetch(t)
 except Exception as e:print(t,'failed',str(e)[:200],flush=True)
if __name__=='__main__':
 targets=sorted([t for t,r in stars.items()],key=lambda t:(stars[t].get('Kostov_table2')=='True',-float(stars[t]['depth_ppm'])))
 with ThreadPoolExecutor(6) as ex:list(ex.map(attempt,targets))
