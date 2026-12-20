"""Fetch listed QLP products from the public S3 mirror or MAST. Resume by TIC and sector."""
import csv, hashlib, json, os, sys, threading, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from eclib import CACHE, QLP, read_table

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
local = threading.local()

def fetch(job):
    t, s, uri = job
    dest = QLP / t / f's{s:04d}.fits'
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not hasattr(local, 'session'):
        local.session = requests.Session()
    issues = []
    urls = ['https://stpubdata.s3.amazonaws.com/mast/hlsp/' + uri.removeprefix('mast:HLSP/'),
            'https://mast.stsci.edu/api/v0.1/Download/file?uri=' + uri]
    source = 'cached'
    for url in urls + urls:
        try:
            if not dest.exists():
                with local.session.get(url,timeout=(8,45)) as req:
                    if req.status_code != 200:
                        issues.append(str(req.status_code))
                        if len(issues)==2 and all(v in ('403','404') for v in issues): break
                        continue
                    assert req.content.startswith(b'SIMPLE  =')
                    tmp = dest.with_suffix('.part')
                    tmp.write_bytes(req.content)
                    h0,h1,c = read_table(tmp)
                    assert 'TIME' in c and 'SAP_FLUX' in c and int(h0.get('SECTOR',s))==s and int(h0.get('TICID',t))==int(t)
                    tmp.replace(dest)
                    source = 's3' if url==urls[0] else 'mast'
            return dict(tic=t,sector=s,uri=uri,source=source,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),issues='|'.join(issues))
        except Exception as ex:
            issues.append(type(ex).__name__)
            time.sleep(.5)
    return dict(tic=t,sector=s,uri=uri,source='failed',sha256='',issues='|'.join(issues))

def main():
    if (KIT/'short-targets.json').exists():
        tg = json.loads((KIT/'short-targets.json').read_text(encoding='utf-8-sig'))
    else:
        tg = {}
        for row in csv.DictReader((HERE/'products.csv').open(encoding='utf-8-sig')):
            tg.setdefault(row['tic'],{'qlp':[]})['qlp'].append((int(row['sector']),row['uri']))
    tics = sys.argv[1:] or [r['tic'] for r in csv.DictReader((KIT/'queue.csv').open(encoding='utf-8-sig'))]
    idx = CACHE/'index'
    idx.mkdir(parents=True,exist_ok=True)
    jobs = {}
    for t in tics:
        jobs[t] = [(t,int(s),u) for s,u in tg[t]['qlp']]
        assert len(set(j[1] for j in jobs[t]))==len(jobs[t])
    flat = [j for t in tics for j in jobs[t]]
    print(len(jobs),len(flat),flush=True)
    res = {t:[] for t in tics}
    errors = 0
    begin = time.monotonic()
    with ThreadPoolExecutor(max_workers=12) as pool:
        for i,fut in enumerate(as_completed(pool.submit(fetch,j) for j in flat),1):
            r = fut.result()
            t = r['tic']
            errors += r['source']=='failed'
            res[t].append(r)
            if len(res[t])==len(jobs[t]):
                tmp = idx/f'{t}.part'
                tmp.write_text(json.dumps(sorted(res[t],key=lambda q:q['sector'])),encoding='utf8')
                tmp.replace(idx/f'{t}.json')
            if i%100==0 or i==len(flat):print(i,errors,round(time.monotonic()-begin,2),flush=True)

if __name__=='__main__':main()
