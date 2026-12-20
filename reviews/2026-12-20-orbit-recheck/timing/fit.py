"""Fit with and without prewhitening, one process per star."""
import os
for var in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[var]='1'
import time, sys, csv, json, traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from eclib import CACHE
from measure import measure

HERE=Path(__file__).resolve().parent
KIT=HERE.parent

def run(row):
    t=row['tic']
    result={}
    for m in ('plain','wave'):
        try:
            result[m]=measure(t,row,prewhiten=(m=='wave'))
            result[m]['clock_corrected']=True
        except Exception:
            result[m]=dict(tic=t,status='error',detail=traceback.format_exc())
    path=CACHE/'fit'/f'{t}.json'
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(result),encoding='utf8')
    tmp.replace(path)
    return t,result['plain']['status'],result['wave']['status']

def main():
    (CACHE/'fit').mkdir(parents=True, exist_ok=True)
    rows=list(csv.DictReader((KIT/'queue.csv').open(encoding='utf-8-sig')))
    todo=set(sys.argv[1:])
    pending={r['tic']:r for r in rows if (r['tic'] in todo if todo else not (CACHE/'fit'/(r['tic']+'.json')).exists())}
    n=len(pending)
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=5) as pool:
        submitted=[]
        while pending:
            for t,row in list(pending.items()):
                if (CACHE/'index'/f'{t}.json').exists():
                    submitted.append(pool.submit(run,row))
                    del pending[t]
            if not pending:break
            if time.monotonic()-start > 600:raise RuntimeError(f'No download index for {len(pending)} targets. Run download.py first.')
            time.sleep(1)
        for i,j in enumerate(as_completed(submitted),1):
            out=j.result()
            if i%25==0 or 'error' in out or i==n:print(i,n,out,round(time.monotonic()-start,2),flush=True)

if __name__=='__main__':main()
