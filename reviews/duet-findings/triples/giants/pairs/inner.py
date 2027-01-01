"""Repeating dips of 0.2-12 d in the giants' light, CCD by CCD, drifts shared by a CCD's stars taken out -> one spectrum a star-sector in $LIGHT/sp.   LIGHT=cache/ python3 inner.py lc|lc1"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,ctypes,numpy as np,time,warnings
from multiprocessing import Pool
warnings.filterwarnings('ignore')
C=os.path.expanduser(os.environ.get('LIGHT','~/.cache/duet-gpairs/'));os.makedirs(C+'sp',exist_ok=True)
HD=os.path.dirname(os.path.abspath(__file__))+'/';WK=os.path.expanduser(os.environ.get('WORK','~/.cache/duet-gpairs-work/'));os.makedirs(WK,exist_ok=True)
if not os.path.exists(WK+'bls.so'): os.system('cc -Ofast -march=native -shared -fPIC -o %sbls.so %sbls.c -lm'%(WK,HD))
lib=ctypes.CDLL(WK+'bls.so');P_=np.ctypeslib.ndpointer
lib.bls.argtypes=[P_(float),P_(float),ctypes.c_int,ctypes.c_double,ctypes.c_double,ctypes.c_int,P_(np.float32)]
F0,DF,NF=.085,.0005,9800
yy,xx=np.mgrid[:7,:7]
def light(f,xy):
    r=np.hypot(xx-xy[0],yy-xy[1]);m=np.median(f,2);far=(r>2.7)&(m<=np.percentile(m[r>2.7],35));bg=np.median(f[far],0);g=f-bg;return g[r<=1.6].sum(0),g[r<=2.6].sum(0),bg,g
def hp(t,y,win=1.5):
    k=np.arange(0,len(t),4);a=np.searchsorted(t,t[k]-win/2);b=np.searchsorted(t,t[k]+win/2);m=np.array([np.median(y[i:j]) for i,j in zip(a,b)]);return y/np.interp(t,t[k],m)-1
def mad(x): return 1.4826*np.median(abs(x-np.median(x)))
def frame(fn):
    Z=np.load(fn);t=Z['t'];R=[r for r in Z.files if '|' not in r and r not in('t','cr')];Y=[];K=[];BG=[]
    for r in R:
        f=Z[r].astype(float);a,b,bg,g=light(f,Z[r+'|xy']);m=np.median(a)
        if not m>200: continue
        a=np.where(np.isfinite(a),a,m);z=hp(t,a/m);Y.append(z);K.append(r);BG.append(bg/m)
    if not Y: return t,K,None,None,Z['cr']
    Y=np.array(Y);BG=np.array(BG);s=np.array([mad(y) for y in Y]);N=np.clip(Y/s[:,None],-4,4)
    bad=np.median(abs(N),0)>2.2;edge=np.r_[True,np.diff(t)>.4]|np.r_[np.diff(t)>.4,True];
    for k in(1,2,3): edge|=np.roll(edge,1)*(np.arange(len(t))>0) if k<3 else False
    ok=~(bad|edge)
    if len(K)>=12:
        nc=min(4,len(K)//8+1);U=np.linalg.svd(N[:,ok]-0,full_matrices=False)[2][:nc]
        for i in range(len(Y)):
            # shared moves taken out, fitted with the star's own dips clipped
            c=N[i][ok]@U.T;Y[i][ok]-=s[i]*(c@U)
    return t,K,Y,ok,Z['cr']
def one(fn):
    o=C+'sp/'+os.path.basename(fn)
    if os.path.exists(o): return 0
    t,K,Y,ok,cr=frame(fn)
    if Y is None: return 0
    T=t[ok]-t[0];D=np.zeros((len(K),NF),'f4');s=np.zeros(len(K));d=np.zeros(NF,'f4')
    for i,y in enumerate(Y):
        y=y[ok];s[i]=mad(y);z=np.ascontiguousarray(np.clip(y/s[i],-60,5));lib.bls(np.ascontiguousarray(T),z,len(T),F0,DF,NF,d);D[i]=d
    np.savez(o[:-4]+'.tmp.npz',K=np.array(K),D=D.astype('f2') if 0 else D,s=s,t0=t[0]);os.replace(o[:-4]+'.tmp.npz',o);return len(K)
if __name__=='__main__':
    F=[f for f in sorted(glob.glob(C+sys.argv[1]+'/*.npz'),key=os.path.getsize)[::-1] if 'tmp' not in f];F=F[:int(sys.argv[2])] if len(sys.argv)>2 else F;t=time.time()
    with Pool(4) as p: print(len(F),sum(p.imap_unordered(one,F)),time.time()-t)
