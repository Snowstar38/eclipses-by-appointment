"""R9651 (TIC 235947601): light from TESS's full-frame cubes, time and depth of every eclipse, seen (err < 1) or due -> eclipses.csv.   python3 light.py   (cutouts to ~/.cache/duet-r9651)"""
import os,sys,numpy as np,time
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H+'/../../ffi-pixels',H+'/../../novelty'];C=os.path.expanduser('~/.cache/duet-r9651/');os.makedirs(C,exist_ok=True)
from concurrent.futures import ThreadPoolExecutor
import ffi_wcs as W,tess_cube as TC
from tess_stars2px import tess_stars2px_function_entry as X
S={235947601:(297.34618206,78.38069538)}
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
tic,P,T,h2,W=235947601,18.7682543,1990.784,.5045,.068
def shape(u,W): return np.clip((W-abs(u))/(W*.6),0,1)
w_=csv.writer(open(H+'/eclipses.csv','w'),lineterminator='\n');w_.writerow('sector kind n btjd err depth derr'.split())
for s in sorted(int(re.search(r'-(\d+).npz',g)[1]) for g in glob.glob(C+f'{tic}-*.npz')):
    t,z,m=lc(tic,s);r=flat(t,z);dt=np.median(np.diff(t))
    for kd,h in((0,0),(1,h2)):
        for k in range(int(np.ceil((t[0]-T)/P-h)),int((t[-1]-T)/P-h)+1):
            c=T+(k+h)*P;w=(abs(t-c)<.5)&np.isfinite(r);x,y=t[w]-c,r[w]
            if w.sum()<.75/dt: continue
            n=np.std(np.diff(y))/2**.5;G=np.arange(-.08,.0801,.001);V=[]
            def f(a):
                q=np.mean([shape(x-a+u,W) for u in np.linspace(-.4,.4,5)*dt],0);A=np.c_[np.ones(len(x)),x,-q];p=np.linalg.lstsq(A,y,rcond=None)[0];return ((y-A@p)**2).sum()/n**2,p[2],n*np.linalg.pinv(A.T@A)[2,2]**.5
            V=np.array([f(a) for a in G]);i=V[:,0].argmin();q=V[:,0]-V[i,0];b=q<1
            if s<21 and V[i,1]>3.5*V[i,2] and 0<i<len(G)-1: w_.writerow([s,kd,k,round(c+G[i],4),round(max(np.ptp(G[b])/2,.002),4),round(V[i,1],4),round(V[i,2],4)])
            elif s>21: v=f(0.);w_.writerow([s,kd,k,round(c,4),9,round(v[1],4),round(v[2],4)])
