"""The same flare search in the 2-min SPOC light (sectors 1-111) of the pool stars that have it. Keys from clusters/search/step8_keys.py (run it first, 40 s).
Run from the repository root:  python3 reviews/duet-findings/flares/detect_spoc.py   (network, 3 min; writes ~/.cache/duet-flares/spoc.pkl)"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import detect as D_
import pickle,re,io,time,numpy as np,pandas as pd,sys
from astropy.io import fits
from multiprocessing import Pool
def ld(k):
    for i in range(5):
        try: b=D_.urllib.request.urlopen('https://stpubdata.s3.amazonaws.com/'+k,timeout=60).read();break
        except Exception: time.sleep(1+i)
    d=fits.open(io.BytesIO(b))[1].data;q=d['QUALITY'];m=(q&(1|2|4|8|16|32|128|2048|4096|8192|16384))==0;t=d['TIME'];f=d['SAP_FLUX'].astype(float);m&=np.isfinite(t)&np.isfinite(f)&(f>0)
    return [np.asarray(a[m],float) for a in(t,f,d['MOM_CENTR1'],d['MOM_CENTR2'],d['SAP_BKG'])]
def one(a):
    tic,s,k,P=a
    try: t,f,X,Y,K=ld(k)
    except Exception: return None
    if len(t)<4000: return None
    r,T0,dep,cov,dt,T=D_.flat(t,f,P);sg,e=D_.events(t,r,X,Y,K,P,T0);_,n=D_.events(t,r,X,Y,K,P,T0,-1)
    return (tic,s,P,T0,dep,cov,sg,len(t),0,T,np.median(f)),[(tic,s,1)+x for x in e]+[(tic,s,-1)+x for x in n]
if __name__=='__main__':
    K=pickle.load(open(os.path.expanduser('~/.cache/duet-clusters/keys.pkl'),'rb'));D=pd.read_csv(os.path.join(D_.H,'pool.csv')).drop_duplicates('tic').set_index('tic').P.to_dict()
    J=[]
    for k in K:
        i=int(re.search(r'-(\d{16})-',k).group(1))
        if i in D: J.append((i,int(re.search(r'-s(\d{4})-',k).group(1)),k,D[i]))
    print(len(J),len({j[0] for j in J}),flush=True);t0=time.time()
    with Pool(16) as p: R=[x for x in p.imap_unordered(one,J,chunksize=4) if x]
    pickle.dump(R,open(os.path.join(D_.CACHE,'spoc.pkl'),'wb'));print(len(R),time.time()-t0)
