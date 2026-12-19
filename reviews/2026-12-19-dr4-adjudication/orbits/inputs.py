"""Extract the four-parameter covariance and input rows used in physical.py."""
import csv, io, json, zipfile
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
import sys
from physical import read, write
review, kit, nss = map(Path,sys.argv[1:])
ground = read(review/'ground-survey.csv')
catalog = read(review/'host-stars.csv')
with zipfile.ZipFile(kit) as z:
    targets = json.loads(z.read('short-targets.json'))
    table = pq.read_table(io.BytesIO(z.read('short-orbits.parquet'))).to_pylist()
rows = {}
for x in catalog:
    t=x['tic']
    g=targets[t]['gaia']
    a=[r for r in table if str(r['source_id'])==str(g['source_id']) and r['solution_type']==g['nss_solution_type']]
    rows[t]=min(a,key=lambda r:abs(r['period']-float(g['period'])))
    assert abs(rows[t]['period']-float(g['period']))<1e-8
    assert str(g['source_id'])==x['gaia_dr3']
groundids={int(x['gaia_dr3']):x['tic'] for x in ground}
for r in pq.read_table(nss,filters=[('source_id','in',list(groundids))]).to_pylist():
    if 'SB' in r['solution_type']:
        t=groundids[r['source_id']]
        assert t not in rows
        rows[t]=r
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
write('orbit-inputs.csv',sorted(out,key=lambda x:int(x['tic'])))
