"""The interval between the two eclipses of each near-circular pair, on QLP's SAP light, for the test in delay.py of light's travel time across the orbits.
Each sector: one shift for all its primaries and one for all its secondaries, every eclipse with its own straight baseline, against a template that is the same forwards and
backwards in time (smoothed trapezoid with limb darkening, averaged over the exposure; its length, ingress and curvature fitted to the primaries, then to the secondaries where they are deep
enough), so that nothing in the method prefers a late or an early secondary. Null: the same interval between a sector's odd and even primaries.
Reads sample.csv (sample.py); writes stars.csv (one line per row) and sectors.csv (one per row and sector; seconds).
Run from the repository root:  python3 reviews/duet-findings/timing/light-travel/fit.py [n]   (after download.py; every n-th row; about 11 min on 4 cores)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,glob,warnings,numpy as np,pandas as pd
from multiprocessing import Pool
from astropy.io import fits
from scipy.optimize import least_squares
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';CA=os.path.expanduser('~/.cache/long-orbits-qlp')
G=np.array([-.4,-.2,0,.2,.4])
def shape(x,W,tau,c,ex):
    def f(z):
        z=np.abs(z);s=np.clip((W/2-z)/(tau*W),0,1);s=s*s*(3-2*s);return s*(1+c*(1-np.minimum(2*z/W,1)**2))/(1+c)
    return np.mean([f(x+g*ex) for g in G],0)
def load(tic):
    L=[]
    for p in glob.glob(f'{CA}/{tic:016d}_*.fits'):
        s=int(os.path.basename(p).split('_')[1])
        try: d=fits.open(p,memmap=False)[1].data
        except Exception: continue
        q=d['QUALITY'];t=np.array(d['TIME'],float);f=np.array(d['SAP_FLUX'],float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0)
        if ok.sum()>300: t,f=t[ok],f[ok];L.append((s,t,f/np.median(f),np.median(np.diff(t))))
    return sorted(L,key=lambda a:a[0])
def events(L,P,T0,ph,W):
    pad=np.clip(.45*W,.06,.35);hw=min(W/2+pad,.24*P);E=[]
    for s,t,f,ex in L:
        for n in range(int(np.floor((t[0]-T0)/P-ph)),int(np.ceil((t[-1]-T0)/P-ph))+1):
            c=T0+(n+ph)*P;a,b=np.searchsorted(t,(c-hw,c+hw));x=t[a:b]-c
            if len(x)<.8*2*hw/ex or len(x)<8 or np.diff(x).max()>max(2.5*ex,.1*W): continue
            y=f[a:b];E.append((s,n,x,y/np.median(y),ex,c))
    return E
def proj(x,Y):
    B=np.c_[np.ones(len(x)),x/np.ptp(x)];return Y-B@np.linalg.lstsq(B,Y,rcond=None)[0]
def secfit(ev,W,tau,c,dt0,clip=True):
    """one shift and one depth for the events given; returns dt, err, D, errD, chi"""
    dt=dt0;h=W/200;keep=[np.ones(len(e[2]),bool) for e in ev]
    for it in range(8):
        A=[];Y=[];R=[]
        for e,k in zip(ev,keep):
            x=e[2][k];T=shape(x-dt,W,tau,c,e[4]);Tp=(shape(x-dt+h,W,tau,c,e[4])-shape(x-dt-h,W,tau,c,e[4]))/(2*h)
            M=proj(x,np.c_[-T,Tp,e[3][k]]);A.append(M[:,:2]);Y.append(M[:,2])
        a=np.vstack(A);y=np.concatenate(Y);co,*_=np.linalg.lstsq(a,y,rcond=None);r=y-a@co;n=len(y)-2-2*len(ev)
        if n<5 or co[0]==0: return None
        s=np.sqrt((r**2).sum()/n);step=np.clip(co[1]/co[0],-.1*W,.1*W);dt+=step
        if abs(dt-dt0)>.35*W: return None
        if it==2 and clip:
            i=0;k2=[];sg=1.4826*np.median(np.abs(r))
            for k in keep: m=k.sum();q=k.copy();q[k]=np.abs(r[i:i+m])<5*max(sg,1e-9);k2.append(q);i+=m
            if all(q.sum()>7 for q in k2): keep=k2
        elif it>3 and abs(step)<1e-6: break
    cv=np.linalg.inv(a.T@a)*s*s;rho=np.corrcoef(r[1:],r[:-1])[0,1];be=np.sqrt((1+max(rho,0))/(1-min(max(rho,0),.8)))
    return dt,np.sqrt(cv[1,1])/abs(co[0])*be,co[0],np.sqrt(cv[0,0])*be,s
def foldfit(ev,sh,p0):
    """shape from every event, shifted by its sector's dt"""
    X=[];Y=[];
    ev=[e for e in ev if e[0] in sh]
    if not ev: return None
    if len(ev)>60: ev=[ev[i] for i in np.linspace(0,len(ev)-1,60).astype(int)]
    ex=np.array([e[4] for e in ev])
    def res(p):
        W,tau,c=p;o=[]
        for e in ev:
            x=e[2]-sh[e[0]];M=proj(x,np.c_[-shape(x,W,tau,c,e[4]),e[3]]);D=(M[:,0]@M[:,1])/(M[:,0]@M[:,0]+1e-30);o.append(M[:,1]-D*M[:,0])
        return np.concatenate(o)
    sg=1.4826*np.median(np.abs(res(p0)))+1e-9
    r=least_squares(lambda p:np.nan_to_num(res(p)/sg),p0,bounds=([.45*p0[0],.02,-.3],[1.9*p0[0],.5,2.]),x_scale=[p0[0]*.1,.05,.2],loss='soft_l1',max_nfev=25);return r.x
def group(ev):
    g={}
    for e in ev: g.setdefault(e[0],[]).append(e)
    return g
def job(r):
    L=load(int(r.tic));o=dict(row_id=r.row_id)
    if not L: return o,[]
    P,T0=r.P,r.T0;W=(r.T14/24 if r.T14==r.T14 and r.T14<.2*P*24 else .06*P**.6);W=np.clip(W,.05,.15*P)
    # locate the primary: scan
    ev=events(L,P,T0,0,W*1.6)
    if len(ev)<2: return dict(o,note='few primaries'),[]
    p=(W,.25,.2);sh={}
    for s,g in group(ev).items():
        best=None
        for d in np.linspace(-.45*W,.45*W,7):
            z=secfit(g,*p,d,False)
            if z and z[2]>0 and (best is None or z[4]<best[4]): best=z
        if best and best[2]/best[3]>5: sh[s]=best[0]
    if not sh: return dict(o,note='no primary'),[]
    try:
        for k in range(2):
            p=foldfit(ev,sh,p)
            if p is None: return dict(o,note='shape'),[]
            ev=events(L,P,T0,0,p[0]*1.05);sh={}
            for s,g in group(ev).items():
                z=secfit(g,*p,np.median(list(sh.values())) if sh else 0)
                if z and z[2]>0 and z[2]/z[3]>5: sh[s]=z[0]
            if not sh: return dict(o,note='lost'),[]
    except Exception as x: return dict(o,note='err '+str(x)[:40]),[]
    pri={s:secfit(g,*p,sh[s])+(len(g),np.mean([e[5] for e in g])) for s,g in group(ev).items() if s in sh and secfit(g,*p,sh[s])}
    if not pri: return dict(o,note='lost'),[]
    # period: line through sector shifts
    if len(pri)>1:
        t=np.array([v[6] for v in pri.values()]);d=np.array([v[0] for v in pri.values()]);w=1/np.array([np.hypot(v[1],3e-4) for v in pri.values()]);q=np.polyfit(t-T0,d,1,w=w)
    else: q=[0,pri[list(pri)[0]][0]]
    line=lambda t:np.polyval(q,t-T0)
    o.update(P=P*(1+q[0]),W=p[0],tau=p[1],c=p[2],d_pri=np.median([v[2] for v in pri.values()]),n_pri=sum(v[5] for v in pri.values()))
    # secondary, near half phase, primary's length; own ingress and curvature when deep
    ev2=[e for e in events(L,P,T0,.5,p[0]*1.05) if e[0] in pri]
    if not ev2: return dict(o,note='no sec data'),[]
    ev2=[(s,n,x-line(c),y,ex,c) for s,n,x,y,ex,c in ev2];g2=group(ev2);best=None
    for d in np.linspace(-.3,.3,7)*p[0]:
        z=secfit(ev2,*p,d,False)
        if z and z[2]>0 and (best is None or z[4]<best[4]): best=z
    if best is None: return dict(o,note='no sec'),[]
    z=secfit(ev2,*p,best[0])
    if not z or z[2]/z[3]<6: return dict(o,note='weak sec',sn2=z[2]/z[3] if z else np.nan),[]
    p2=p
    if z[2]/z[3]>25:
        try: p2=foldfit(ev2,{s:z[0] for s in g2},p)
        except Exception: p2=p
        z=secfit(ev2,*p2,z[0]) or z
    o.update(dt2=z[0]*86400,dt2_e=z[1]*86400,d_sec=z[2],sn2=z[2]/z[3],n_sec=len(ev2),W2=p2[0],tau2=p2[1])
    out=[]
    for s,g in g2.items():
        y=secfit(g,*p2,z[0]);v=pri[s]
        go,ge=[[e for e in group(ev).get(s,[]) if e[1]%2==k] for k in(1,0)];n1,n0=(secfit(go,*p,v[0]) if go else None),(secfit(ge,*p,v[0]) if ge else None);nul=((n1[0]-n0[0])*86400,np.hypot(n1[1],n0[1])*86400) if n1 and n0 else (np.nan,np.nan)
        if y and y[2]>0 and y[2]/y[3]>3: out.append(dict(null=nul[0],null_e=nul[1],row_id=r.row_id,sector=s,t=v[6],np=v[5],ns=len(g),dp=(v[0]-line(v[6]))*86400,dp_e=v[1]*86400,ds=y[0]*86400,ds_e=y[1]*86400,Dp=v[2],Ds=y[2]))
    return o,out
if __name__=='__main__':
    d=pd.read_csv(H+'sample.csv');a=sys.argv[1:]
    if a: d=d.iloc[::int(a[0])]
    with Pool(4) as p: R=p.map(job,[r for _,r in d.iterrows()],chunksize=4)
    pd.DataFrame([a for a,_ in R]).round(7).to_csv(H+'stars.csv',index=False,lineterminator='\n');pd.DataFrame([x for _,b in R for x in b]).round(5).to_csv(H+'sectors.csv',index=False,lineterminator='\n')
