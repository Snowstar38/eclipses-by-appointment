"""Tidally tilted pulsations beyond the catalogue: every star with a tabled period of 0.9-6 d in the repository's reviews (tilted-pool.csv: eclipsers, rejected candidates, known binaries, Gaia orbits), and seven published ones.
1. QLP light of the last three 200-s sectors, running median of 0.12 d off, peaks over 7 c/d; stars with a peak at 6 times the local mean go on.
2. All sectors 27-98: ephemeris refitted from the light curve itself (deeper minimum), both conjunctions cut out, the orbit's fold and a 0.4-d running median taken off, peaks that recur; pairs of them 2 f_orb apart
   are refitted at exactly that spacing in each sector and their phase difference read at the conjunction. The same for four false spacings (0.83, 0.91, 1.09, 1.17 times), the control.
3. A pair counts as locked when it is there in 60% of the sectors (two at least), its phase difference scatters by under 20 deg about a value within 30 deg of 0 or 180, and both lines are over 11 c/d (below that
   the leftovers of a drifting orbital wave make combs at phase 0).
Writes tilted-wide-pairs.csv (true spacing) and tilted-wide-curves.csv; tilted_wide_table.py makes the table and the figure.
Run from the repository root:  python3 reviews/duet-findings/masses/pulsators/tilted_wide.py > reviews/duet-findings/masses/pulsators/tilted-wide-output.txt   (network, 5 min and 1.5 GB of light curves on 4 cores)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','..','long-orbits')];import qlp
from astropy.io import fits;from scipy.ndimage import median_filter;from multiprocessing import Pool;from concurrent.futures import ThreadPoolExecutor
KNOWN={355151781:('HD 74423',1.580747),160268882:('CO Cam',1.2709927),63328020:('TIC 63328020',1.1057),184743498:('TIC 184743498',1.053236),321254859:('EL CMi',1.05385),287869463:('TIC 287869463',1.374536)}
KF=(1,.83,.91,1.09,1.17)
def spec(t,y,fmax,os_=5):
    df=1/np.ptp(t)/os_;n=int(2**np.ceil(np.log2(4*fmax/df)));dt=1/(n*df);i=np.floor((t-t[0])/dt).astype(int);g=np.bincount(i,y-y.mean(),minlength=n)[:n];F=np.fft.rfft(g)*2/len(t);f=np.arange(len(F))*df;k=(f>=7)&(f<=fmax);return f[k],np.abs(F)[k]
def lsq(t,y,fs):
    X=np.column_stack([g(2*np.pi*f*t) for f in fs for g in(np.sin,np.cos)]+[np.ones(len(t))]);c=np.linalg.lstsq(X,y,rcond=None)[0];return c[:-1:2]+1j*c[1:-1:2],y-X@c
def raw(tic,s):
    p=next((q for q in(os.path.join(qlp.CACHE,f'{int(tic):016d}_{s}_{v}.fits') for v in('v01','v02')) if os.path.exists(q)),None)      # get() has fetched what exists
    if p is None: return None
    try: d=fits.open(p)[1].data
    except Exception: return None
    q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[ok],f[ok]
    return (t,f/np.median(f),np.median(np.diff(t))) if len(t)>800 else None
def filt(t,f,dt):
    g=np.r_[0,np.where(np.diff(t)>.3)[0]+1,len(t)];A=[];B=[];n=int(.12/dt)|1
    for a,b in zip(g[:-1],g[1:]):
        if b-a<4*n: continue
        y=f[a:b]/median_filter(f[a:b],n,mode='nearest')-1;A.append(t[a+n:b-n]);B.append(y[n:n and -n or None])
    if not A: return None
    t,y=np.concatenate(A),np.concatenate(B)*1e3;s=1.4826*np.median(np.abs(y));k=np.abs(y)<5*s;return t[k],y[k]
def peaks(t,y,fm,n=10):
    y=y.copy();F=[]
    for _ in range(n):
        f,a=spec(t,y,fm);j=a.argmax();w=np.abs(f-f[j])<3;sn=a[j]/a[w].mean()
        if sn<5: break
        F.append((f[j],a[j],sn));y=lsq(t,y,[f[j]])[1]
    return F
def fold_remove(t,f,P,T0,n=100):
    ph=((t-T0)/P)%1;b=(ph*n).astype(int);B=np.array([np.median(f[b==k]) if (b==k).sum()>3 else np.nan for k in range(n)]);k=np.isfinite(B);return f/np.interp(ph,(np.where(k)[0]+.5)/n,B[k],period=1)
def segs(t,gap=.3): g=np.r_[0,np.where(np.diff(t)>gap)[0]+1,len(t)];return list(zip(g[:-1],g[1:]))
def ephem(L,P0):
    """per sector minimum of the fold, then a line through all sectors; the deeper eclipse"""
    n=160;R=[];ref=None
    X=[]
    for s,(t,f,dt) in L:
        f=f.copy()
        for a,b in segs(t,.8):
            if b-a>50: f[a:b]/=np.polyval(np.polyfit(t[a:b]-t[a],f[a:b],2),t[a:b]-t[a])
        X.append((s,t,f,dt))
    # template from the longest sector
    best=max(X,key=lambda x:len(x[1])/max(1,x[3]*200));_,t,f,_=best;ph=(t/P0)%1;b=(ph*n).astype(int);B=np.array([np.median(f[b==k]) if (b==k).any() else np.nan for k in range(n)]);k=np.isfinite(B);B=np.interp(np.arange(n),np.where(k)[0],B[k],period=n);B=np.convolve(np.r_[B[-2:],B,B[:2]],np.ones(3)/3,'same')[2:-2];i=B.argmin();T0=(i+.5)/n*P0
    g=lambda ph:np.interp(ph%1,(np.arange(n)+.5)/n,B,period=1)
    E=[]
    for s,t,f,dt in X:
        c0=np.round((t.mean()-T0)/P0)
        d=np.linspace(-.12,.12,241)*P0;chi=[np.sum((f-g((t-x)/P0))**2) for x in d];j=int(np.argmin(chi));x=d[j]
        if 0<j<240: q=np.polyfit(d[j-1:j+2]*1,chi[j-1:j+2],2);x=-q[1]/2/q[0] if q[0]>0 else x
        E.append((c0,T0+c0*P0+x,s))
    E=np.array(E)
    if len(E)>1 and np.ptp(E[:,0])>0:
        # sequential fit from the template sector outwards to keep the cycle count
        o=np.argsort(abs(E[:,1]-best[1].mean()));P=P0;T=T0;use=[]
        for k in o:
            cyc=np.round((E[k,1]-T)/P);r=E[k,1]-T-cyc*P;r=(r+P/2)%P-P/2;use.append((cyc,T+cyc*P+r))
            u=np.array(use)
            if np.ptp(u[:,0])>0: P,T=np.polyfit(u[:,0],u[:,1],1)
        u=np.array(use);rms=np.std(u[:,1]-np.polyval([P,T],u[:,0]))
    else: P,T,rms=P0,T0,np.nan
    # which minimum is deeper is kept; depth of both
    return P,T,rms,B.max()-B.min(),B.max()-min(B[(i+n//2+q)%n] for q in range(-4,5))
def light(L,P,T0,w):
    out=[]
    for s,(t,f,dt) in L:
        if dt>.03: continue
        u=((t-T0)/P*2);m=np.abs(u-np.round(u))/2*P>w;t1,f1=t[m],f[m].copy()
        for a,b in segs(t1,.8):
            if b-a>50: f1[a:b]/=np.polyval(np.polyfit(t1[a:b]-t1[a],f1[a:b],2),t1[a:b]-t1[a])
        f1=fold_remove(t1,f1,P,T0);A=[];B=[];n=int(.4/dt)|1
        for a,b in segs(t1,.45):
            if b-a<1.5*n: continue
            y=f1[a:b]/median_filter(f1[a:b],n,mode='nearest')-1;q=n//3;A.append(t1[a+q:b-q]);B.append(y[q:-q])
        if not A: continue
        t2,y=np.concatenate(A),np.concatenate(B)*1e3;sg=1.4826*np.median(np.abs(y));k=np.abs(y)<5*sg
        if k.sum()>500: out.append((s,t2[k]-T0,y[k],dt))
    return out
def job(a):
    tic,P0,S,K=a
    L=[(s,x) for s in S for x in [raw(tic,s)] if x and np.ptp(x[0])>10]
    if not L: return None
    try: P,T0,rms,rng,d2=ephem(L,P0)
    except Exception as e: return None
    w=max(.045*P,.03);Z=light(L,P,T0,w)
    if not Z: return None
    Q=sorted([(*k,s) for s,t,y,dt in Z for k in peaks(t,y,min(90.,.45/dt),14)],key=lambda x:-x[2]);U=[]
    for f0,am,sn,s in Q:
        m=[u for u in U if abs(u[0]-f0)<.035]
        if m: m[0][1]+=1
        else: U.append([f0,1,sn])
    U=[u for u in U if len(Z)<3 or u[1]>=max(2,.25*len(Z))][:18];F=[u[0] for u in U];out=[]
    for kf in K:
        fo=1/P*kf
        for u in F:
            for v in F:
                if abs(v-u-2*fo)>.025: continue
                if kf==1 and abs(u*P-round(u*P))<.04: continue
                R=[]
                for s,t,y,dt in Z:
                    if .47/dt<v: continue
                    b=1/np.ptp(t);ot=[k for k in F if abs(k-u)>.035 and abs(k-v)>.035 and k<.5/dt];y1=lsq(t,y,ot)[1] if ot else y
                    m=(u+v)/2+max(((abs(lsq(t,y1,[(u+v)/2-fo+e,(u+v)/2+fo+e])[0])**2).sum(),e) for e in np.linspace(-.7,.7,29)*b)[1]
                    c,res=lsq(t,y,[m-fo,m+fo]+[k for k in ot if min(abs(k-m+fo),abs(k-m-fo))>.9*b]);sg=1.4826*np.median(np.abs(res))*np.sqrt(2/len(t))
                    if min(abs(c[0]),abs(c[1]))>3*sg: R.append((s,np.angle(c[1]/c[0]),np.hypot(sg/abs(c[0]),sg/abs(c[1])),abs(c[0]),abs(c[1])))
                if not R: continue
                s,psi,e,a1,a2=map(np.array,zip(*R));we=1/np.hypot(e,.1)**2;m=np.angle((np.exp(1j*psi)*we).sum());d=np.angle(np.exp(1j*(psi-m)));out.append((tic,P0,P,T0,rms,rng,d2,kf,u,v,np.median(a1),np.median(a2),len(R),len(Z),np.degrees(m),np.degrees(np.sqrt((d**2*we).sum()/we.sum())),' '.join(f'{int(i)}:{np.degrees(p):+.0f}' for i,p in zip(s,psi))))
    return out

def curve(a,nb=16):
    tic,P,T0,S,u,v=a;Z=np.zeros(nb,complex);Q=np.zeros(nb);fo=1/P;L=[(s,x) for s in S for x in [raw(tic,s)] if x and np.ptp(x[0])>10]
    for s,t,y,dt in light(L,P,T0,max(.045*P,.03)):
        if .47/dt<v: continue
        b=1/np.ptp(t);ot=[k[0] for k in peaks(t,y,min(90.,.45/dt),14) if min(abs(k[0]-u),abs(k[0]-v))>.9*b];y1=lsq(t,y,ot)[1] if ot else y
        m=(u+v)/2+max(((abs(lsq(t,y1,[(u+v)/2-fo+e,(u+v)/2+fo+e])[0])**2).sum(),e) for e in np.linspace(-.7,.7,57)*b)[1];c,res=lsq(t,y,[m-fo,m+fo]+ot)
        y2=y-sum(k.real*np.sin(2*np.pi*f*t)+k.imag*np.cos(2*np.pi*f*t) for k,f in zip(c[2:],ot));rot=np.exp(-1j*np.angle(c[0]+c[1]));i=((t/P)%1*nb).astype(int)
        for k in range(nb):
            g=i==k
            if g.sum()>=25: sg=np.std(res[g])*np.sqrt(2/g.sum());Z[k]+=lsq(t[g],y2[g],[m])[0][0]*rot/sg**2;Q[k]+=1/sg**2
    with np.errstate(all='ignore'): return pd.DataFrame(dict(tic=tic,f1=round(u,4),f2=round(v,4),phase=(np.arange(nb)+.5)/nb,amp_ppt=abs(Z/Q),err=Q**-.5,pulsation_phase_deg=np.degrees(np.angle(Z/Q))))[Q>0]
def secs(a):
    from tess_stars2px import tess_stars2px_function_entry as S2P
    _,_,_,s,*_=S2P(0,*a);return [int(x) for x in s if 27<=x<=98 and x!=80]
def first(a):
    tic,S=a;m=0
    for s in [x for x in S if x>=56][-3:]:
        x=raw(tic,s);z=filt(*x) if x else None
        if z is None or len(z[0])<600 or np.ptp(z[0])<8: continue
        m=max([m]+[q[2] for q in peaks(*z,min(90,.45/x[2]))[:3]])
    return m
def get(J):
    J=[(t,s) for t,s in J if not any(os.path.exists(os.path.join(qlp.CACHE,f'{int(t):016d}_{s}_{v}.fits')) for v in('v01','v02'))]
    with ThreadPoolExecutor(60) as p: list(p.map(lambda a:qlp.get(*a),J))
def safe(a):
    try: return job(a) or []
    except Exception: return []
if __name__=='__main__':
    T=pd.read_csv(os.path.join(H,'tilted-pool.csv'));cat=pd.read_csv(os.path.join(H,'..','..','..','..','catalogue','systems-table.csv'),low_memory=False).drop_duplicates('tic').set_index('tic').row_id
    with Pool(4) as p:
        S=dict(zip(T.tic,p.map(secs,list(zip(T.ra_deg,T.dec_deg)),chunksize=50)));get([(t,s) for t in T.tic for s in [x for x in S[t] if x>=56][-3:]])
        m=dict(zip(T.tic,p.map(first,[(t,S[t]) for t in T.tic],chunksize=10)));hot=[t for t in T.tic if m[t]>6];get([(t,s) for t in hot for s in S[t]]);PP=dict(zip(T.tic,T.periods_d))
        for t in KNOWN: S[t]=[s for s in range(27,99) if s!=80]
        get([(t,s) for t in KNOWN for s in S[t]])
        J=[(t,float(q),S[t],KF) for t in hot if t not in KNOWN for q in str(PP[t]).split()]+[(t,KNOWN[t][1],S[t],KF) for t in KNOWN]
        z=pd.DataFrame([o for r in p.map(safe,J,chunksize=2) for o in r],columns='tic P0 P T0 rms_d range d2 kf f1 f2 A1 A2 n n_sec phase_deg scatter_deg sectors'.split())
        z=z.sort_values('n',ascending=False,kind='stable').drop_duplicates(['tic','kf','f1']);z['row_id']=[cat.get(t,'') for t in z.tic];z['known']=[KNOWN.get(t,('',))[0] for t in z.tic]
        z['ok']=(z.n>=2)&(z.n>=.6*z.n_sec);z['locked']=z.ok&(z.scatter_deg<20)&(abs(np.sin(np.radians(z.phase_deg)))<.5)&(z.f1>11)
        q=z[z.ok&(z.known=='')&(z.f1>11)];print(len(T),'stars with a period of 0.9-6 d;',len(hot),'with a peak over 7 c/d at 6 times the local mean\n\nspacing over 2 f_orb: pairs in 3 or more sectors | of them locked | pairs in 2 sectors | locked')
        for k in KF: g=q[q.kf==k];print(f'  {k:.2f}: {(g.n>2).sum()} | {(g[g.n>2].locked).sum()} | {(g.n==2).sum()} | {(g[g.n==2].locked).sum()}')
        k=z[(z.kf==1)&z.locked].sort_values(['known','tic','f1']);z[z.kf==1].sort_values(['tic','f1']).round(5).to_csv(os.path.join(H,'tilted-wide-pairs.csv'),index=False,lineterminator='\n')
        c=pd.concat(p.map(curve,[(r.tic,r.P,r.T0,S[r.tic],r.f1,r.f2) for r in k.itertuples()],chunksize=1));c.round(4).to_csv(os.path.join(H,'tilted-wide-curves.csv'),index=False,lineterminator='\n')
