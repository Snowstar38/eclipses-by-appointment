"""Step 8. Every 2-min light curve on the public bucket: its keys, sectors 1-111 (1.7 million, 35 s).  Run: python3 step8_keys.py"""
import os;H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters');os.makedirs(K,exist_ok=True)
import urllib.request,urllib.parse,re,time,pickle
from multiprocessing import Pool
B='https://stpubdata.s3.amazonaws.com/?list-type=2&prefix='
def ask(u):
    for k in range(6):
        try: return urllib.request.urlopen(u,timeout=30).read().decode()
        except Exception: time.sleep(.5+k)
    return ''
def go(a):
    p=a;out=[];tok=None
    while True:
        x=ask(B+urllib.parse.quote(p)+('&continuation-token='+urllib.parse.quote(tok,safe='') if tok else ''))
        out+=[k for k in re.findall('<Key>([^<]*)</Key>',x) if k.endswith('s_lc.fits') and 'fast' not in k];m=re.search('<NextContinuationToken>(.*?)<',x)
        if not m: return out
        tok=m.group(1).replace('&amp;','&')
K_=K
if __name__=='__main__':
    t=time.time();J=[f'tess/public/tid/s{s:04d}/0000/000{d}/' for s in range(1,112) for d in range(0,10)]+[f'tess/public/tid/s{s:04d}/0000/0010/' for s in range(1,112)]
    K=[]
    with Pool(48) as p:
        for i,r in enumerate(p.imap_unordered(go,J)):
            K+=r
            if i%200==0: print(i,len(K),round(time.time()-t),flush=True)
    pickle.dump(K,open(K_+'/keys.pkl','wb'));print(len(K),round(time.time()-t))
