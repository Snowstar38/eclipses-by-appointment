"""Step 9. Dips in the 2-min light of every member that has it (5,604 stars, 16,433 light curves, 7 min): spots taken off as four harmonics of the rotation, then a 10-h running median.  Run: python3 step9_two_minute.py"""
import os;H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters');os.makedirs(K,exist_ok=True);C_=K
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,io,re,pickle,time,urllib.request,collections,numpy as np,pandas as pd
from astropy.io import fits
from astropy.timeseries import LombScargle as LS
from scipy.ndimage import median_filter
from multiprocessing import Pool
B='https://stpubdata.s3.amazonaws.com/'
def one(k):
    for j in range(4):
        try: b=urllib.request.urlopen(B+k,timeout=40).read();break
        except Exception: time.sleep(.5+j);b=None
    if b is None: return None
    s=int(re.search('/s(\d{4})/',k).group(1));h=fits.open(io.BytesIO(b));d=h[1].data;t=d['TIME'];f=d['PDCSAP_FLUX'].astype(float);q=d['QUALITY'];ok=np.isfinite(t)&np.isfinite(f)&(q==0)
    if ok.sum()<3000: return None
    t,f=t[ok],f[ok];n=1/144.;i=np.floor((t-t[0])/n).astype(int);u,j=np.unique(i,return_inverse=True);c=np.bincount(j);t,f=np.bincount(j,t)/c,np.bincount(j,f)/c;f=f/np.median(f);g=f.copy()
    # spots: strongest period under 12 d with four harmonics, twice, eclipses clipped
    w=np.ones(len(t),bool);A=0
    for it in range(2):
        r=f-median_filter(f,289,mode='nearest') if it==0 else g-1;fr=np.linspace(.08,8,6000);w=r>-3.5*1.4826*np.median(np.abs(r-np.median(r)))
        p=LS(t[w],g[w]).power(fr);F=fr[p.argmax()]
        if p.max()<.05: break
        X=np.c_[tuple([np.ones(len(t)),t-t.mean()]+[y(2*np.pi*h*F*t) for h in range(1,5) for y in(np.sin,np.cos)])]
        for _ in range(3):
            c=np.linalg.lstsq(X[w],g[w],rcond=None)[0];z=g-X@c;w=z>-3*1.4826*np.median(np.abs(z-np.median(z)))
        g=g-X@c+1;A=max(A,F)
    T=[];Y=[]
    for G in np.split(np.arange(len(t)),np.where(np.diff(t)>.3)[0]+1):
        if len(G)<100: continue
        y=g[G]-median_filter(g[G],61,mode='nearest');m=(t[G]>t[G][0]+.15)&(t[G]<t[G][-1]-.15);T.append(t[G][m]);Y.append(y[m])
    if not T: return None
    T,Y=np.concatenate(T),np.concatenate(Y);sd=1.4826*np.median(np.abs(Y-np.median(Y)));return s,T,Y.astype(np.float32),sd,1/A if A else 0,float(h[1].header.get('CROWDSAP') or 1)
def star(a):
    tic,K=a;L=[x for x in map(one,K) if x];E=[];N=0
    for s,t,y,sd,_,_ in L:
        for sg in(1,-1):
            m=sg*y<-4*sd;i=0
            while i<len(m):
                if m[i]:
                    j=i
                    while j+1<len(m) and m[j+1] and t[j+1]-t[j]<.02: j+=1
                    if j-i>=2:
                        if sg==1: E.append((s,float(np.average(t[i:j+1],weights=-y[i:j+1])),float(-y[i:j+1].min()),j-i+1,float(sd)))
                        else: N+=1
                    i=j+1
                else: i+=1
    return tic,len(L),E,N,L
if __name__=='__main__':
    K=pickle.load(open(C_+'/keys.pkl','rb'));m=pd.concat([pd.read_csv(C_+'/sel-tic2.csv'),pd.read_csv(C_+'/sel-tic.csv')]).drop_duplicates('tic').set_index('tic');D=collections.defaultdict(list)
    for k in K:
        t=int(re.search(r'-(\d{16})-',k).group(1))
        if t in m.index: D[t].append(k)
    J=sorted(D.items());print(len(J),'stars',sum(len(v) for v in D.values()),'light curves',flush=True);t0=time.time();o=open(C_+'/ev2.pkl','wb')
    with Pool(16) as p:
        for i,r in enumerate(p.imap_unordered(star,J)):
            pickle.dump(r,o)
            if i%300==0: print(i,round(time.time()-t0),flush=True)
    print('done')
