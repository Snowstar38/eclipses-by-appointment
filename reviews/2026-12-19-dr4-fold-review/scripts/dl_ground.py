import csv, os, urllib.request, concurrent.futures as cf, time, json
KIT='/home/user/kit'; OUT='/home/user/data/qlp'
tics=[r['tic'] for r in csv.DictReader(open(f'{KIT}/03-ground.csv',encoding='utf-8-sig'))]
jobs=[]
for t in tics:
    z=f'{int(t):016d}'
    for s in range(1,105):
        p=f'{OUT}/{t}/s{s:04d}.fits'
        if not os.path.exists(p):
            jobs.append((t,s,f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{z[0:4]}/{z[4:8]}/{z[8:12]}/{z[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{z}_tess_v01_llc.fits',p))
def get(j):
    t,s,u,p=j
    for k in range(3):
        try:
            d=urllib.request.urlopen(u,timeout=60).read(); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(d); return 1
        except urllib.error.HTTPError as e:
            if e.code in (403,404): return 0
        except Exception: time.sleep(1)
    return -1
with cf.ThreadPoolExecutor(24) as ex: r=list(ex.map(get,jobs))
print(len(tics),'tics',len(jobs),'probes',sum(1 for x in r if x==1),'files',sum(1 for x in r if x==-1),'errors')
import collections
print(collections.Counter(len(os.listdir(f'{OUT}/{t}')) if os.path.isdir(f'{OUT}/{t}') else 0 for t in tics))
