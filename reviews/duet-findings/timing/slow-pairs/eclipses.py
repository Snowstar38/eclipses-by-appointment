"""Every eclipse of the slow pairs (13 days and longer), of either kind, measured in TESS's raw full-frame light of sectors 1-111 -> eclipses.csv.
python3 rows.py; ROWS=~/.cache/slow/rows.csv LIGHT=~/.cache/slow/ python3 ../../circumbinary/raw-search/light.py plan new|old, then run new|old (12 min, network), dips.py (and LC=lc1 OUT=dips1.csv); python3 second.py; python3 eclipses.py (2 min)
Each eclipse is a trapezoid on a straight or bent line; its depth, its width at half depth and its middle are free."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,warnings,numpy as np,pandas as pd
from multiprocessing import Pool
warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../';C=os.path.expanduser(os.environ.setdefault('LIGHT','~/.cache/slow/'))
os.environ.setdefault('ROWS',C+'rows.csv');sys.path[:0]=[R+'circumbinary/raw-search',R+'triples/tipping',R+'ffi-pixels',R+'novelty']
import dips as D,cut as lk
q=D.q
# the other kind of eclipse: its phase and a first guess of its length in hours (second.py)
SEC={r.row:(r.phase,r.hours) for r in pd.read_csv(H+'second.csv').itertuples()} if os.path.exists(H+'second.csv') else {}
def trap(t,tc,w,f):      # w = full width at half depth, f = share of the half width that the slope takes
    x=abs(t-tc);a=w/2*(1-f);b=w/2*(1+f);return np.clip((b-x)/np.maximum(b-a,1e-4),0,1)
def model(t,p):          # averaged over the half hour
    return sum(trap(t+h,*p) for h in(-1/96,0,1/96))/3
def fit(t,y,tc0,w0,sg):
    def go(p):
        m=model(t,p);A=np.c_[np.ones(len(t)),t-tc0,(t-tc0)**2,-m] if len(t)>60 and w0<1 else np.c_[np.ones(len(t)),t-tc0,-m];z=np.linalg.lstsq(A,y,rcond=None)[0];r=(y-A@z)/sg;return (r*r).sum(),z[-1]
    best=(1e99,)
    for tc in tc0+np.linspace(-.5,.5,11)*min(w0,.6):
        for w in w0*np.array([.45,.6,.8,1,1.3]):
            for f in(.15,.6):
                c,d=go((tc,w,f))
                if c<best[0] and d>0: best=(c,d,np.array([tc,w,f]))
    if best[0]>1e98: return None
    c,d,p=best;st=np.array([.05*w0,.1*w0,.15])
    for _ in range(60):
        g=False
        for j in range(3):
            for s in(1,-1):
                u=p.copy();u[j]+=s*st[j];u[2]=np.clip(u[2],.02,1)
                if u[1]<.03: continue
                c2,d2=go(u)
                if c2<c and d2>0: c,d,p,g=c2,d2,u,True
        if not g: st=st/2
        if st[0]<2e-4: break
    e=[]
    for j in(0,1):
        h=.004;u,v=p.copy(),p.copy();u[j]+=h;v[j]-=h;k=(go(u)[0]-2*c+go(v)[0])/h/h;e.append((2/k)**.5*max(1,(c/max(len(t)-6,1))**.5) if k>0 else np.nan)
    m=model(t,p);A=np.c_[np.ones(len(t)),t-tc0,m];ed=(np.linalg.inv(A.T@A)[2,2])**.5*sg*max(1,(c/max(len(t)-6,1))**.5);return p,d,ed,c,e,np.interp(0,[0],[0])
def one(fn):
    Z=np.load(fn);s,c,k=map(int,os.path.basename(fn)[:-4].split('-'));O=[];t0=Z['t'];cr=Z['cr']
    for r in Z.files:
        if '|' in r or r not in q.index: continue
        a=q.loc[r];xy=Z[r+'|xy'];f=Z[r].astype(float);y1,y2,bg,g=D.light(f,xy);y=y2 if a.gaia_g_mag<9.5 else y1;t=t0+lk.delay(t0,a.ra_deg,a.dec_deg)-lk.delay(t0,*cr);y=y/np.median(y);m=np.median(bg);ok=(bg<m+10*1.48*np.median(abs(bg-m))+20)&np.isfinite(y)&(y>.2);sg=max(1.48*np.median(abs(np.diff(y[ok])))/2**.5,1e-5) if ok.sum()>50 else 1
        T0_=a['T14'] if a['T14']==a['T14'] else 3*a.Puse**(1/3)
        for kind,ph,T in [(0,0.,T0_)]+([(1,*SEC[r])] if r in SEC else []):
            w0=T/24*.85;half=T/48+max(.5,.35*T/24)
            for n in range(int((t[0]-a['T0'])/a.Puse-ph)-1,int((t[-1]-a['T0'])/a.Puse-ph)+2):
                tc=a['T0']+(n+ph)*a.Puse;i=(abs(t-tc)<half)&ok;h=T/48
                if (i&(t<tc-h)).sum()<8 or (i&(t>tc+h)).sum()<8 or (i&(abs(t-tc)<h)).sum()<.7*T*2*.9: continue
                z=fit(t[i],y[i],tc,w0,sg)
                if z is None: continue
                p,d,ed,c2,e,_=z;O.append((r,s,kind,n,round(p[0],4),round(e[0],4),round((p[0]-tc)*24,2),round(d*1e3,2),round(ed*1e3,2),round(p[1]*24,2),round(e[1]*24,2),round(p[2],2),round(c2/max(i.sum()-6,1),2),round(float((bg[i].max()-bg[i].min())/np.median(y1)*8e3),1)))
    return O
if __name__=='__main__':
    F=[f for f in glob.glob(C+'lc*/*.npz') if 'tmp' not in f]
    with Pool(4) as p: X=[x for v in p.imap_unordered(one,F,chunksize=4) for x in v]
    d=pd.DataFrame(X,columns='row sector kind lap mid mid_err late_h depth_ppt depth_err width_h width_err slope chi2 sky_ppt'.split()).sort_values(['row','kind','mid']);d.to_csv(H+'eclipses.csv',index=False);print(len(d),'eclipses,',d.row.nunique(),'stars')
