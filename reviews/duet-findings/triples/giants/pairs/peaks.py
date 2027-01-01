"""One short clock a star: the sectors' spectra added up .   LIGHT=cache/ python3 peaks.py peaks.csv"""
import glob,os,numpy as np,pandas as pd,collections,time,sys
from multiprocessing import Pool
C=os.path.expanduser(os.environ.get('LIGHT','~/.cache/duet-gpairs/'));F0,DF,NF=.085,.0005,9800;f=F0+DF*np.arange(NF)
from numpy.lib.stride_tricks import sliding_window_view as sw
def med(x,n=401):
    k=np.arange(0,len(x),50);p=np.pad(x,n//2,mode='reflect');m=np.median(sw(p,n)[k],1);return np.interp(np.arange(len(x)),k,m)
def star(a):
    r,L=a;S=0;I=[]
    for fn,i in L:
        D=Z[fn][i].astype(float);e=D-med(D);e/=1.4826*np.median(abs(e))+1;I.append(D-med(D));S=S+np.clip(D-med(D),None,4e3)
    S=np.array(S);sg=1.4826*np.median(abs(S-np.median(S)));n=S/sg;O=[];I=np.array(I);T=n.copy()
    for k in range(3):
        j=int(T.argmax());w=slice(max(j-3,0),j+4);own=I[:,w].max(1);O.append((r,len(L),round(1/f[j],5),round(n[j],1),round(S[j],1),int((own>12).sum()),int((own>25).sum()),round(float(own.max()/max(own.sum(),1)),2),k));
        for h in(1,2,3,4,.5,1/3,.25,1.5,2/3): T[abs(f-f[j]*h)<.012]=-9
    return O
def load(fn):
    z=np.load(fn);return os.path.basename(fn),z['K'],z['D'],z['s']
if __name__=='__main__':
    t=time.time();global_rows=collections.defaultdict(list);Z={}
    with Pool(4) as p: X=p.map(load,[x for x in glob.glob(C+'sp/*.npz') if 'tmp' not in x])
    for fn,K,D,s in X:
        Z[fn]=D
        for i,r in enumerate(K): global_rows[r].append((fn,i))
    with Pool(4) as p: O=[x for v in p.imap_unordered(star,list(global_rows.items()),chunksize=50) for x in v]
    d=pd.DataFrame(O,columns='row ns P z dchi n12 n25 share k'.split());d.to_csv(sys.argv[1],index=False);print(len(global_rows),time.time()-t);a=d[d.k==0];print([(x,int((a.z>x).sum())) for x in(8,10,15,20,40)])
