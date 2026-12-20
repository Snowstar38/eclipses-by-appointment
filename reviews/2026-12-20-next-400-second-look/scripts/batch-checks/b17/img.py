import gzip, json, sys
import numpy as np
ROOT='/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400'
want=sys.argv[1]
with gzip.open(ROOT+'/placement/images.jsonl.gz','rt') as f:
    for line in f:
        r=json.loads(line)
        if str(r.get('tic'))!=want: continue
        for sec in r['sectors']:
            print({k:(v if not isinstance(v,(list,dict)) else type(v).__name__) for k,v in sec.items()})
            for key,v in sec.items():
                if isinstance(v,list) and len(v)>5 and isinstance(v[0],list):
                    a=np.array(v,float)
                    sc=np.nanmax(np.abs(a))
                    print(' ',key,'max at (row,col)',np.unravel_index(np.nanargmax(a),a.shape),'scale',sc)
                    for row in a: print('   '+' '.join(f'{x/sc*99:4.0f}' for x in row))
