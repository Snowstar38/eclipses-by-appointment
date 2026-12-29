"""R10572 (TIC 382256022): light from TESS's full-frame cubes, time and depth of every eclipse -> eclipses.csv, and where on the sky the light goes missing.
  python3 light.py > light-output.txt     (cutouts to ~/.cache/duet-r10572; needs network and tess-point)
After 2022 the depth is read at the straight clock's time (err 9: no time)."""
import os,sys,numpy as np,time
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H+'/../../ffi-pixels',H+'/../../novelty'];C=os.path.expanduser('~/.cache/duet-r10572/');os.makedirs(C,exist_ok=True)
from concurrent.futures import ThreadPoolExecutor
import ffi_wcs as W,tess_cube as TC
from tess_stars2px import tess_stars2px_function_entry as X
S={382256022:(82.14715585,-59.11217937)}
def one(a):
    tic,s=a;ra,de=S[tic]
    try:
        try: L=[l for l in W.locate(s,ra,de)]
        except Exception: L=[]
        o=X(tic,ra,de,trySector=s)
        if not L or not np.isfinite(L[0][2]): L=[(int(o[4][0]),int(o[5][0]),float(o[6][0])-1,float(o[7][0])-1)] if len(o[3]) and o[3][0]==s else []
        if not L: return tic,s,None
        cam,ccd,col,r=L[0];r0,c0=int(round(r))-6,int(round(col))-6;d=TC.cached_cutout(s,cam,ccd,r0,c0,13,f'cl{tic}')
        np.savez_compressed(C+f'{tic}-{s}.npz',t=(d['TSTART']+d['TSTOP'])/2,q=d.get('DQUALITY',d.get('QUALITY')),f=d['flux'].astype(np.float32),r=r-r0,c=col-c0);return tic,s,'ok'
    except Exception as e: return tic,s,repr(e)[:90]
J=[]
for tic,(ra,de) in S.items():
    o=X(tic,ra,de);J+=[(tic,int(s)) for s in o[3] if s<112]
J=[j for j in J if not os.path.exists(C+f'{j[0]}-{j[1]}.npz')];print(len(J),J,flush=True)
with ThreadPoolExecutor(8) as p:
    for r in p.map(one,J): print(r,round(time.process_time()),flush=True)
def lc(tic,s,rad=1.6):
    d=np.load(C+f'{tic}-{s}.npz');f=d['f'].astype(float);t=d['t'];k=(d['q']==0)&np.isfinite(f).all(axis=(0,1));f,t=f[:,:,k],t[k]
    y,x=np.mgrid[:13,:13];R=np.hypot(y-d['r'],x-d['c']);M=np.median(f,2);lo=(R>=2.5)&(M<=np.percentile(M[R>=2.5],35));bg=np.median(f[lo],axis=0);z=(f-bg)[R<=rad].sum(0)
    g=(bg<np.median(bg)+6*1.4826*np.median(abs(bg-np.median(bg)))+30);return t[g],z[g]/np.median(z[g]),np.median(z)
def flat(t,z,ph=None,W=.75):
    # running median trend of window W d, two passes with dips masked
    w=np.ones(len(t),bool);o=np.empty(len(t))
    for it in range(2):
        for i in range(len(t)):
            a,b=np.searchsorted(t,[t[i]-W,t[i]+W]);q=w[a:b];o[i]=np.median(z[a:b][q]) if q.sum()>5 else np.nan
        r=z/o;s=1.4826*np.nanmedian(abs(r-np.nanmedian(r)));w=r>1-2.5*s
    return z/o
import glob,re,csv
tic,P,T,h2,W=382256022,9.4850089,2041.96034,.5079,.068
def shape(u,W): return np.clip((W-abs(u))/(W*.6),0,1)
o_=open(H+'/eclipses.csv','w');w_=csv.writer(o_,lineterminator='\n');w_.writerow('sector kind n btjd err depth derr'.split())
for s in sorted(int(re.search(r'-(\d+).npz',g)[1]) for g in glob.glob(C+f'{tic}-*.npz')):
    t,z,m=lc(tic,s);r=flat(t,z);dt=np.median(np.diff(t))
    for kd,h in((0,0),(1,h2)):
        for k in range(int(np.ceil((t[0]-T)/P-h)),int((t[-1]-T)/P-h)+1):
            c=T+(k+h)*P;w=(abs(t-c)<.5)&np.isfinite(r);x,y=t[w]-c,r[w]
            if w.sum()<.75/dt: continue
            n=np.std(np.diff(y))/2**.5;G=np.arange(-.06,.0601,.001);V=[]
            def f(a):
                q=np.mean([shape(x-a+u,W) for u in np.linspace(-.4,.4,5)*dt],0);A=np.c_[np.ones(len(x)),x,-q];p=np.linalg.lstsq(A,y,rcond=None)[0];return ((y-A@p)**2).sum()/n**2,p[2],n*np.linalg.pinv(A.T@A)[2,2]**.5
            V=np.array([f(a) for a in G]);i=V[:,0].argmin();q=V[:,0]-V[i,0];b=q<1
            if s<45 and V[i,1]>3.5*V[i,2] and 0<i<len(G)-1: w_.writerow([s,kd,k,round(c+G[i],4),round(max(np.ptp(G[b])/2,.002),4),round(V[i,1],4),round(V[i,2],4)])
            elif s>45: v=f(0.);w_.writerow([s,kd,k,round(c,4),9,round(v[1],4),round(v[2],4)])
o_.close();import pandas as pd;d=pd.read_csv(H+'/eclipses.csv');X=[]
for s in list(range(1,14))+list(range(27,37)):
    f=np.load(C+f'382256022-{s}.npz');F=f['f'].astype(float);t=f['t'];k=(f['q']==0)&np.isfinite(F).all((0,1));F=F[:,:,k];t=t[k];D=0;E=0
    for r in d[(d.sector==s)&(d.err<1)].itertuples():
        a=abs(t-r.btjd)<.04;b=(abs(t-r.btjd)>.11)&(abs(t-r.btjd)<.3)
        if a.sum()<2 or (t[b]<r.btjd).sum()<3 or (t[b]>r.btjd).sum()<3: continue
        D=D+F[:,:,b].mean(2)-F[:,:,a].mean(2)
    if np.isscalar(D): continue
    y,x=np.mgrid[:13,:13];R=np.hypot(y-f['r'],x-f['c']);D=D-np.median(D[R>4]);m=(R<2.6);bst=None
    for a in np.arange(-2,2.01,.05):
        for b in np.arange(-2,2.01,.05):
            g=np.exp(-((y-f['r']-a)**2+(x-f['c']-b)**2)/(2*.85**2))[m];q=(g*D[m]).sum()/(g*g).sum();v=((D[m]-q*g)**2).sum()
            if bst is None or v<bst[0]: bst=(v,a,b)
    X.append((s,bst[1],bst[2]));
X=np.array(X);print(X.round(2).tolist());print('median offset px',np.median(X[:,1:],0),'scatter',1.48*np.median(abs(X[:,1:]-np.median(X[:,1:],0)),0))
