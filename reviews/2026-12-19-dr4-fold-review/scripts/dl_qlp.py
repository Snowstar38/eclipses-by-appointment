"""Download every QLP light curve listed in short-targets.json for the TICs of queues 01 and 02 from the public S3 mirror."""
import sys, os, json, csv, urllib.request, concurrent.futures as cf, time
KIT = '/home/user/kit'; OUT = '/home/user/data/qlp'
tg = json.load(open(f'{KIT}/short-targets.json', encoding='utf8'))
tics = []
for f in ('01-eye-read.csv', '02-needs-eye-review.csv'):
    for r in csv.DictReader(open(f'{KIT}/{f}', encoding='utf-8-sig')):
        if r['tic'] not in tics: tics.append(r['tic'])
jobs = []
for t in tics:
    for s, uri in tg[t]['qlp']:
        p = f'{OUT}/{t}/s{int(s):04d}.fits'
        if not os.path.exists(p): jobs.append((t, s, 'https://stpubdata.s3.amazonaws.com/mast/hlsp/' + uri[len('mast:HLSP/'):], p))
print(len(tics), 'tics', len(jobs), 'files to get', flush=True)
def get(j):
    t, s, u, p = j
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for k in range(4):
        try:
            d = urllib.request.urlopen(u, timeout=90).read()
            open(p + '.part', 'wb').write(d); os.replace(p + '.part', p); return (t, s, len(d))
        except urllib.error.HTTPError as e:
            if e.code in (403, 404): return (t, s, -e.code)
            time.sleep(1 + k)
        except Exception as e:
            time.sleep(1 + k)
    return (t, s, -1)
n = 0; bad = []; tot = 0; t0 = time.time()
with cf.ThreadPoolExecutor(32) as ex:
    for t, s, r in ex.map(get, jobs):
        n += 1
        if r < 0: bad.append((t, s, r))
        else: tot += r
        if n % 500 == 0: print(n, len(bad), f'{tot/1e6:.0f} MB', f'{time.time()-t0:.0f}s', flush=True)
print('done', n, 'bad', len(bad), f'{tot/1e6:.0f} MB', f'{time.time()-t0:.0f}s')
json.dump(bad, open('/home/user/work/qlp_bad.json', 'w'))
