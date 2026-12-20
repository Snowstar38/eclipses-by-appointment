"""Fit one or more batches without a network connection. Outputs go to a new directory."""
import os, sys, json, csv, argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'timing'))
import measure, summarize, physical

def run(r):
    pair={k:measure.measure(r['tic'],r,prewhiten=(k=='wave')) for k in ('plain','wave')}
    return summarize.choose(pair)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--batch',nargs='+',type=int)
    ap.add_argument('--tic',nargs='+')
    ap.add_argument('--jobs',type=int,default=2)
    ap.add_argument('--out',type=Path,default=Path('results'))
    a=ap.parse_args()
    rows=[r for r in physical.read(HERE/'queue.csv') if (not a.batch or int(r['batch']) in a.batch) and (not a.tic or r['tic'] in a.tic)]
    if not rows:ap.error('No matching stars')
    if a.batch and set(a.batch)!={int(r['batch']) for r in rows}:ap.error('Unknown or empty batch')
    if a.tic and set(a.tic)!={r['tic'] for r in rows}:ap.error('Unknown TIC or mismatched batch')
    for r in rows:
        if not (HERE/'curves'/(r['batch']+'.npz')).exists():ap.error('Missing curves/'+r['batch']+'.npz')
    a.out.mkdir(parents=True,exist_ok=False)
    os.chdir(a.out)
    Path('orbits').mkdir()
    Path('timing/stars').mkdir(parents=True)
    Path('orbits/orbit-inputs.csv').write_bytes((HERE/'orbits/orbit-inputs.csv').read_bytes())
    phot=[]
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        for r in pool.map(run,rows):
            Path('timing/stars',r['tic']+'.json').write_text(json.dumps(r,allow_nan=False,separators=(',',':'))+'\n',encoding='utf8')
            phot.append(summarize.summarize(r))
            if len(phot)%20==0:print(len(phot),'of',len(rows),flush=True)
    with open('timing/phot.csv','w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(phot[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(phot)
    physical.process()
    print('Wrote',len(rows),'trial measurements. No source or prior-signal decisions made.')
if __name__=='__main__':main()

