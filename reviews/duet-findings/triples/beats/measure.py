"""beats.py measure: finds each host star's steady waves (3-72 a day) and times them week by week"""
import os,sys,json,glob;D9=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[D9,D9+'../apsides',D9+'../../timing',D9+'../../long-orbits',D9+'../compact']
import common as K,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
H1,H2=K.hosts();TT=K.times();W=K.wide()
def hosts():
    """hosts of colour (BP-RP)0 under 0.62: late A stars, F stars and hotter ones"""
    w=pd.read_csv(D9+'../dark/wobble.csv').drop_duplicates('tic').set_index('tic');p=pd.read_csv(D9+'../dark/photometry.csv').drop_duplicates('ID').set_index('ID');w['c0']=(p.gaiabp-p.gaiarp).reindex(w.index)-1.33*w.ebv.clip(0,1.2).fillna(0);return w[w.c0<.62]
def fetch(t):
    import qlp as Q
    from astropy.io import fits
    D={}
    for s in range(1,99):
        r=Q.lc(int(t),s)
        if r is not None: D[s]=r
    if not D: return t,None,D
    h=fits.getheader(sorted(glob.glob(os.path.expanduser(f'~/.cache/long-orbits-qlp/{t:016d}_*.fits')))[0]);return t,(h['RA_OBJ'],h['DEC_OBJ']),D
def flat(t,D,ra,de):
    """each sector's light with the pair's eclipses and all slow changes out"""
    import time_offsets as TO;O={};P=float(H1.period_days[t] if t in H1.index else H2.P.get(t,np.nan));g=TT[(TT.tic==t)&(TT.depth>0)&(TT.err_d<.03)]
    for s,(x,f) in sorted(D.items()):
        x,f=x.astype(float),f.astype(float);k=f>0;x,f=x[k],f[k]
        if len(x)<300 or s in(14,15): continue
        if s in(80,83,85): x=x-np.ravel(TO.correction_min(s,x,ra,de,tic=t))/1440
        m=np.ones(len(x),bool)
        for k in(0,1):
            c=g.btjd[g.second==k].to_numpy()
            if len(c): c=c[abs(c-x.mean()).argmin()];m&=abs((x-c+P/2)%P-P/2)>min(.12*P,.3)
        dt=np.median(np.diff(x));n=max(5,int(.35/dt));y=f/np.median(f);b=pd.Series(y).rolling(n,center=True,min_periods=n//3).median();y=y/b.rolling(n//2+1,center=True,min_periods=1).mean().to_numpy()-1;sd=1.48*np.nanmedian(abs(y[m])) if m.sum()>100 else 0
        ok=m&np.isfinite(y)&(abs(y)<6*sd)
        if ok.sum()>200: O[s]=(x[ok],y[ok],dt)
    return O,P
def modes(D,nm=14,fmin=3.,fmax=72):
    """waves that stand out in the sectors' summed power, taken off one by one"""
    df=1/162;F=np.arange(int(fmin/df),int(fmax/df))*df;Y={s:v[1].copy() for s,v in D.items()};O=[]
    for q in range(nm):
        S=np.zeros(len(F));N=np.zeros(len(F))
        for s,(x,_,dt) in D.items():
            h=1/(4*F[-1]);n=int(np.ceil(1/df/h));h=1/df/n;i=np.round((x-x[0])/h).astype(int);G=np.fft.rfft(np.bincount(i%n,Y[s],minlength=n))[np.round(F/df).astype(int)];k=F<.485/dt;S[k]+=(abs(G)**2/len(x)/np.var(Y[s]))[k];N[k]+=1
        j=np.where(N>0,(S-N)/np.sqrt(np.maximum(N,1)),0).argmax()
        if S[j]<N[j]+7*np.sqrt(N[j])+12: break
        O.append((float(F[j]),S[j]-N[j]))
        for s,(x,_,dt) in D.items():
            if F[j]<.5/dt:
                R=[]
                for g in F[j]+np.linspace(-1,1,9)*df: M=np.c_[np.sin(2*np.pi*g*x),np.cos(2*np.pi*g*x)];R.append(Y[s]-M@np.linalg.lstsq(M,Y[s],rcond=None)[0])
                Y[s]=min(R,key=lambda r:(r*r).sum())
    return O
def star(a):
    t,c,D=a
    if c is None: return []
    D,P=flat(t,D,*c);O=modes(D) if len(D)>1 else [];al=[f for f,_ in O];R=[]
    for f,S in O:
        k=f*P
        if S<80 or(P<8 and abs(k-round(k))/P<.012): continue        # too weak, or a multiple of the pair's own orbit
        for s,(x,y,dt) in D.items():
            g=[q for q in al if q<.5/dt]
            if f not in g: continue
            n=len(g);b=2*np.pi*np.outer(x,g);M=np.c_[np.cos(b),np.sin(b)];p=np.linalg.lstsq(M,y,rcond=None)[0];r=y-M@p;i=g.index(f);z=r+M[:,[i,n+i]]@p[[i,n+i]];v=r.var()*1.3;e=np.linspace(x[0],x[-1]+1e-6,max(1,int(round(np.ptp(x)/7)))+1)
            for l,h in zip(e[:-1],e[1:]):
                q=(x>=l)&(x<h)
                if q.sum()<=60: continue
                C=(z[q]*np.exp(-2j*np.pi*f*(x[q]-3000))).sum();sn=abs(C)/np.sqrt(q.sum()/2*v)
                if sn>4: R.append((t,f,s,x[q].mean(),-np.angle(C)/2/np.pi/f*1440,1440/sn/2/np.pi/f))
    return R
def main():
    w=hosts()
    with ThreadPoolExecutor(32) as ex: L=list(ex.map(fetch,w.index))
    new(L)
    with ProcessPoolExecutor(4) as ex: R=[r for x in ex.map(star,L,chunksize=4) for r in x]
    save(R)
def save(R): d=pd.DataFrame(R,columns='tic wave sector btjd delay_min err_min'.split());d.round(dict(wave=5,btjd=3,delay_min=3,err_min=3)).to_csv(D9+'delays.csv.gz',index=False,compression=dict(method='gzip',mtime=0));print(len(d),'delays of',d.tic.nunique(),'stars')
def cube(a):
    import psf
    try: return a[:2],psf.star(str(a[0]),*a[1:],2)
    except Exception as e: return a[:2],None
def new(L):
    """sectors 99-111 from the full-frame cubes, for the stars that vibrate"""
    from tess_stars2px import tess_stars2px_function_entry as tp
    with ProcessPoolExecutor(4) as ex: v=list(ex.map(star,L,chunksize=4))
    k=[i for i,r in enumerate(v) if r];r=tp(np.array([L[i][0] for i in k]),*[np.array([L[i][1][q] for i in k]) for q in(0,1)]);at={L[i][0]:i for i in k};J=[(int(t),int(s),*L[at[t]][1]) for t,s in zip(r[0],r[3]) if 99<=s<=111]
    with ProcessPoolExecutor(12) as ex:
        for (t,s),x in ex.map(cube,J):
            if x is not None: L[at[t]][2][s]=x
