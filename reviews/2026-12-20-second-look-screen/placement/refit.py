"""Repeat the earlier review's catalogue projection, scene and pair tests on new stacks."""
from base import *
import numpy as np
from collections import defaultdict
from contextlib import chdir

sys.path.insert(0,str(img))
with chdir(img):
    import fit as F
new=packed(here/'remeasured.jsonl.gz')
F.W.update(json.loads((here/'extra-wcs.json').read_bytes()))
for t,o in new.items():
    F.imgs[t]['sectors']=o['stacks']['primary']
    targets[t]['depth_ppt']=str(o['clocks']['primary']['depth_ppt'])
F.targets=[targets[t] for t in new]

def run():
    fields=[]
    plates=[]
    pairs=[]
    with chdir(img):
        for x,a in F.gather():
            t=x['tic']
            fields.extend(y for y in a if y['test'] or y['source_id']==x['gaia_dr3'])
            for kind,stacks in new[t]['stacks'].items():
                for s in stacks:
                    if not s.get('diff_fit') or not s.get('direct_fit') or s.get('diff_peak_snr',0)<5:continue
                    z=F.sector(s,a)
                    if not z:continue
                    d,test=z
                    plates.append(dict(d,kind=kind))
                    pairs.extend(dict(y,kind=kind) for y in test)
    for filename,data in [('new-sectors',plates),('new-rivals',pairs),('new-neighbours',fields)]:
        write(here/(filename+'.csv'),data)
        print(filename,len(data))

if __name__=='__main__':run()
