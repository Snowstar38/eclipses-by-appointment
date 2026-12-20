"""Extract DR4 orbital covariance inputs. Run in review folder with path to NssTwoBodyOrbit."""
from pathlib import Path
import csv,sys,numpy as np,pyarrow.parquet as pq,pyarrow.compute as pc
with open('queue.csv',encoding='utf8') as file:
 targets={int(x['dr4_id']):x for x in csv.DictReader(file)}
assert len(targets)==540
import pyarrow as pa
ids=pa.array(list(targets))
rows={}
for file in Path(sys.argv[1]).glob('*.parquet'):
 pf=pq.ParquetFile(file)
 a=pf.read(columns=['source_id'])
 ix=pc.is_in(a['source_id'],value_set=ids)
 if not pc.any(ix).as_py():continue
 for r in pf.read().filter(ix).to_pylist():
    x=targets[r['source_id']]
    if r['solution_type']!=x['sol'] or abs(r['period']-float(x['gaia_period_d']))>1e-6:continue
    assert x['tic'] not in rows
    rows[x['tic']]=r
assert len(rows)==len(targets)

# Packed Gaia DR4 NSS triangle in solution-specific parameter order (December 13 kit).
order={'SB1':(1,3,4,5),'SB2':(1,4,5,6),'AstroSpectroSB1':(12,11,6,13),'AstroSpectroSB2':(13,12,6,14)}
out=[]
for t,r in rows.items():
    sol=r['solution_type']
    idx=order[sol.split('ScanAngle')[0]]
    def corr(i,j):
        a,b=sorted([idx[i],idx[j]])
        return r['correlations'][b*(b-1)//2+a]
    d=dict(tic=t,source_id=r['source_id'],solution=sol)
    for k in ('period','eccentricity','arg_periastron','t_periastron'):
        d[k]=r[k]
        d[k+'_error']=r[k+'_error']
    for j in range(1,4):
        for i in range(j):
            d[f'corr_{i}{j}']=corr(i,j)
    assert np.isfinite(list(d.values())[3:]).all()
    out.append(d)

with open('orbits/orbit-inputs.csv','w',encoding='utf8',newline='') as file:
 w=csv.DictWriter(file,fieldnames=list(out[0]),lineterminator='\n')
 w.writeheader()
 w.writerows(sorted(out,key=lambda x:int(x['tic'])))
