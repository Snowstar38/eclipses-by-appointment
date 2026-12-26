"""Both eclipses of eccentric pairs, sector by sector, with light-travel/fit.py's templates and shifts.  The second eclipse is looked for at every phase: the light over a running median, folded,
a box of 0.5 to 2 primary lengths; then timed with a length, ingress and curvature of its own.  Reads sample.csv; writes stars.csv (phase and length of the second eclipse, its strength against the
fold's own noise) and sectors.csv (shift of each sector's primaries and secondaries against the row's line, seconds; phase0 = the reference phase of the secondary).
Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/fit_ecc.py [n]   (after download.py; every n-th row; about 9 min on 4 cores)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../light-travel')
from fit import *
H=os.path.dirname(os.path.abspath(__file__))+'/'
def primary(r,L):
    P,T0=r.P,r['T0'];W=(r.T14/24 if r.T14==r.T14 and r.T14<.2*P*24 else .06*P**.6);W=np.clip(W,.05,.15*P);ev=events(L,P,T0,0,W*1.6)
    if len(ev)<2: return 'few primaries'
    p=(W,.25,.2);sh={}
    for s,g in group(ev).items():
        b=None
        for d in np.linspace(-.45*W,.45*W,7):
            z=secfit(g,*p,d,False)
            if z and z[2]>0 and (b is None or z[4]<b[4]): b=z
        if b and b[2]/b[3]>5: sh[s]=b[0]
    if not sh: return 'no primary'
    for k in range(2):
        p=foldfit(ev,sh,p);ev=events(L,P,T0,0,p[0]*1.05);sh={}
        for s,g in group(ev).items():
            z=secfit(g,*p,np.median(list(sh.values())) if sh else 0)
            if z and z[2]>0 and z[2]/z[3]>5: sh[s]=z[0]
        if not sh: return 'lost'
    pri={}
    for s,g in group(ev).items():
        if s in sh:
            z=secfit(g,*p,sh[s])
            if z: pri[s]=z+(len(g),np.mean([e[5] for e in g]))
    if not pri: return 'lost'
    if len(pri)>1:
        t=np.array([v[6] for v in pri.values()]);d=np.array([v[0] for v in pri.values()]);w=1/np.array([np.hypot(v[1],3e-4) for v in pri.values()]);q=np.polyfit(t-T0,d,1,w=w)
    else: q=[0,pri[list(pri)[0]][0]]
    return p,pri,q
def find(L,P,T0,W):
    X=[];Y=[];V=[];N=[]
    for s,t,f,ex in L:
        ph=((t-T0)/P+.5)%1-.5;use=np.abs(ph)*P>.65*W;w=max(3.2*W,.8);g=np.arange(t[0],t[-1],w/6);tu,fu=t[use],f[use]
        if len(tu)<100: continue
        i0=np.searchsorted(tu,g-w/2);i1=np.searchsorted(tu,g+w/2);m=np.array([np.median(fu[a:b]) if b-a>10 else np.nan for a,b in zip(i0,i1)]);k=np.isfinite(m)
        if k.sum()<3: continue
        y=f/np.interp(t,g[k],m[k])-1;s0=1.4826*np.median(np.abs(y[use]-np.median(y[use])))+1e-7;gap=np.r_[1,np.diff(t)]>.2;ed=np.zeros(len(t),bool)
        for a in t[gap]: ed|=np.abs(t-a)<.12
        k=use&~ed&(y<6*s0);X.append(((t[k]-T0)/P)%1);Y.append(y[k]);V.append(np.full(k.sum(),s0**2));N.append(np.floor((t[k]-T0)/P))
    if not X: return None
    x,y,v=map(np.concatenate,(X,Y,V));nb=int(min(4000,max(200,8*P/W)));b=(x*nb).astype(int)%nb;wt=np.bincount(b,1/v,nb);sm=np.bincount(b,y/v,nb);best=None
    for fw in(.5,.75,1.1,1.5,2.):
        k=max(2,int(round(fw*W/P*nb*.8)));ker=np.ones(k);S=np.convolve(np.r_[sm,sm[:k]],ker,'valid')[:nb];Q=np.convolve(np.r_[wt,wt[:k]],ker,'valid')[:nb];dep=np.where(Q>0,-S/np.maximum(Q,1e-9),0);c=((np.arange(nb)+k/2)/nb)%1
        sn=dep*np.sqrt(Q);far=np.minimum(c,1-c)*P>.65*W+k/nb*P/2;sn[~far]=0;red=max(1.,1.4826*np.median(np.abs(sn[far]-np.median(sn[far]))));sn/=red;i=sn.argmax()
        if best is None or sn[i]>best[0]: best=(sn[i],c[i],fw*W,dep[i])
    return best
def job(r):
    L=load(int(r.tic));o=dict(row_id=r.row_id)
    if not L: return o,[]
    try: q=primary(r,L)
    except Exception as x: q='err '+str(x)[:30]
    if isinstance(q,str): return dict(o,note=q),[]
    p,pri,ln=q;P=r.P*(1+ln[0]);T0=r['T0']+ln[1];o.update(P=P,T0=T0,W=p[0],tau=p[1],c=p[2],d_pri=np.median([v[2] for v in pri.values()]));line=lambda t:np.polyval(ln,t-r['T0'])
    b=find(L,P,T0,p[0])
    if b is None or b[0]<8: return dict(o,note='no second eclipse',sn=b[0] if b else 0),[]
    ph,w2=b[1],b[2];o.update(sn=b[0])
    try:
        ev=events(L,P,T0,ph,w2*1.7);z=None;w0=w2
        if not ev: ev=events(L,P,T0,ph,w2*1.1)
        for wt in(.6,1.,1.6):
            for d in np.linspace(-.35,.35,7)*w0:
                a=secfit(ev,w0*wt,.3,.2,d,False)
                if a and a[2]>0 and (z is None or a[4]<z[4]): z=a;w2=w0*wt
        if z is None: return dict(o,note='second not fitted'),[]
        ph+=z[0]/P;p2=(w2,.3,.2)
        for k in range(3):
            ev=events(L,P,T0,ph,p2[0]*1.1);z=secfit(ev,*p2,0.) or z;sh={s:z[0] if k else 0. for s in group(ev)}
            if k: 
                for s,g in group(ev).items():
                    a=secfit(g,*p2,z[0])
                    if a and a[2]/a[3]>8: sh[s]=a[0]
            p2=foldfit(ev,sh,p2)
        z=secfit(ev,*p2,z[0])
        if not z or z[2]/z[3]<6 or z[2]<0: return dict(o,note='weak second eclipse'),[]
    except Exception as x: return dict(o,note='second: '+str(x)[:30]),[]
    o.update(phase=ph+z[0]/P,W2=p2[0],tau2=p2[1],c2=p2[2],d_sec=z[2],sn2=z[2]/z[3],n_sec=len(ev));out=[]
    for s,g in group(ev).items():
        y=secfit(g,*p2,z[0]);v=pri.get(s)
        if v and y and y[2]>0 and y[2]/y[3]>3: out.append(dict(row_id=r.row_id,sector=s,t=v[6],np=v[5],ns=len(g),dp=(v[0]-line(v[6]))*86400,dp_e=v[1]*86400,ds=y[0]*86400,ds_e=y[1]*86400,Dp=v[2],Ds=y[2],phase0=ph))
    return o,out
if __name__=='__main__':
    d=pd.read_csv(H+'sample.csv');a=sys.argv[1:]
    if a: d=d.iloc[::int(a[0])]
    with Pool(4) as p: R=p.map(job,[r for _,r in d.iterrows()],chunksize=4)
    pd.DataFrame([a for a,_ in R]).round(7).to_csv(H+'stars.csv',index=False,lineterminator='\n');pd.DataFrame([x for _,b in R for x in b]).round(6).to_csv(H+'sectors.csv',index=False,lineterminator='\n')
