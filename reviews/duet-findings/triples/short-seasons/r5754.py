"""R5754 (TIC 339166307): its light with the big star's vibrations taken out, and three stars under gravity (seasons.py's model) fitted to it.
r5754-light.npz: half-hour light round the 22 eclipses and three-hour light between them, vibrations out (rows: BTJD, light, error, sector); beats of the 4.14-a-day wave in two-day sums.
python3 r5754.py          what the solutions in r5754.json say -> r5754-output.txt, r5754.png (1 min)
python3 r5754.py light    makes the light again from ../hidden-pairs/ended-light.npz (1 min)
python3 r5754.py fit SEC  polishes every solution for SEC seconds (4 processes);  held SEC: the same on the light to 2023 only (r5754-held.json)"""
import sys,os,json,time;D5=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[D5]
import numpy as np,seasons as S
from concurrent.futures import ProcessPoolExecutor
EVT=np.array([e[0] for e in S.EV['5754']]);L5=D5+'r5754-light.npz';C=173.1446;K=1/215.03
def white():
    """sines fitted outside the eclipses, a stretch of neighbouring sectors at a time"""
    Z=np.load(D5+'../hidden-pairs/ended-light.npz');P=18.78858;O=[];BT=[]
    for G in ((11,),(37,38),(64,65),(99,100,101)):
        X=[];
        for s in G: x,f=Z[f'339166307_{s}_t'].astype(float),Z[f'339166307_{s}_y'].astype(float);k=np.isfinite(x+f);X.append((x[k],f[k]/np.median(f[k]),np.full(k.sum(),s)))
        x,f,sec=map(np.concatenate,zip(*X));good=abs(((x[:,None]-np.array([2357.953,2348.3704]))/P+.5)%1-.5).min(1)*P>.30;seg=np.cumsum(np.r_[0,np.diff(x)>.5]);wave=np.zeros(len(x))
        def base(z):
            g=np.full(len(x),np.nan)
            for a in np.unique(seg):
                i=seg==a;x0=x[i][0]
                for j in np.unique(np.floor((x[i]-x0)/.1)):
                    c=x0+(j+.5)*.1;m=i&good&(abs(x-c)<1.)
                    if m.sum()>30: q=i&(np.floor((x-x0)/.1)==j);g[q]=np.polyval(np.polyfit(x[m]-c,z[m],2 if (x[m]>c).sum()>20 and (x[m]<c).sum()>20 else 1),x[q]-c)
            return g
        sc=lambda F,t: np.concatenate([[np.sin(2*np.pi*q*t),np.cos(2*np.pi*q*t)] for q in F]).T
        for it in range(3):
            r=f/base(f/(1+wave))-1;ok=good&np.isfinite(r);sd=1.48*np.median(abs((r-wave)[ok]));good&=~(np.isfinite(r)&(abs(r-wave)>6*sd));ok=good&np.isfinite(r);F=[];fr=np.arange(1.2,12,.15/np.ptp(x));z=r[ok];t=x[ok]
            for n in range(3+5*it):
                A=np.concatenate([abs(np.exp(-2j*np.pi*np.outer(q,t[::3]))@z[::3]) for q in np.array_split(fr,40)]);F.append(fr[A.argmax()])
                for _ in range(2):
                    M=sc(F,t);c=np.linalg.lstsq(M,r[ok],rcond=None)[0];J=np.array([2*np.pi*(t-t.mean())*(c[2*i]*np.cos(2*np.pi*q*t)-c[2*i+1]*np.sin(2*np.pi*q*t)) for i,q in enumerate(F)]).T;d=np.linalg.lstsq(np.c_[M,J],r[ok]-M@c,rcond=None)[0][2*len(F):];F=list(np.array(F)+np.clip(d,-.3/np.ptp(x),.3/np.ptp(x)))
                M=sc(F,t);c=np.linalg.lstsq(M,r[ok],rcond=None)[0];z=r[ok]-M@c
            wave=sc(F,x)@c
        w=f/(1+wave);y=w/base(w);print(G,'scatter %.2f -> %.2f ppt;'%(r[ok].std()*1e3,z.std()*1e3),' '.join(f'{q:.3f}:{a:.2f}' for a,q in sorted(zip(np.hypot(c[::2],c[1::2])*1e3,F),reverse=True)))
        for e in EVT:
            k=(abs(x-e)<.8)&np.isfinite(w)
            if k.sum()<20: continue
            o=k&(abs(x-e)>.27);p=np.polyfit(x[o]-e,w[o],1 if min((o&(x<e)).sum(),(o&(x>e)).sum())>=8 else 0);v=w[k]/np.polyval(p,x[k]-e);n=1.48*np.median(abs(w[o]/np.polyval(p,x[o]-e)-1));b=np.round(x[k]*48)
            for u in np.unique(b): i=b==u;O.append((x[k][i].mean(),v[i].mean(),max(n,.0012)/np.sqrt(min(3,i.sum()))*1.3,sec[k][0]))
        k=(np.min(abs(x[:,None]-EVT),1)>.8)&np.isfinite(y)
        for u in np.unique(np.floor(x[k]*8)): i=k&(np.floor(x*8)==u);O.append((x[i].mean(),np.median(y[i]),.003,sec[i][0]))
        k=good&np.isfinite(y);t,z=x[k],y[k]*(1+wave[k])-1;k=abs(z)<.03;t,z=t[k],z[k];F=np.array([4.1415,4.0472,4.0090,3.9095,3.8803,1.9641,1.9790,1.9120,1.7315,1.6285,1.8250,2.0550,2.2170]);F=np.delete(F,1) if G==(11,) else F;M=np.c_[sc(F,t),np.ones(len(t))];c=np.linalg.lstsq(M,z,rcond=None)[0];sd=(z-M@c).std()*1.5;c[:2]=0;z=z-M@c;b=np.floor(t*.5)
        for u in np.unique(b):
            i=b==u
            if i.sum()>60: q=(z[i]*np.exp(-2j*np.pi*4.1412*(t[i]-3000))).sum()/sd**2;BT.append((t[i].mean(),q.real,q.imag,i.sum()/2/sd**2))
    O=np.array(O);O=O[O[:,0].argsort()].T;np.savez_compressed(L5,light=O,beats=np.array(BT).T)
class Star(S.Star):
    """last: use the light before this date only"""
    def __init__(s,last=9e9):
        super().__init__('5754');t,f,e,q=np.load(L5)['light'];k=t<last;s.T,s.F,s.E,q=t[k],f[k],e[k],q[k];s.n=len(s.T);s.S,s.sec=np.unique(q,return_inverse=True);s.sf=.10;s.sfg=np.full(len(s.S),.10);s.span=(350.,4135.);s.E=np.hypot(s.E,np.where(np.min(abs(s.T[:,None]-EVT),1)<.3,.015*(1-s.F).clip(0),0))
def beats(q):
    """2 ln L that one steady 4.14-a-day wave gains if the third star carries it, if the pair does, and with no orbit"""
    t,a,b,n=np.load(L5)['beats'];W=S.path(q,2800.,350.,4135.,.09);R=[S.M.at(*W,.09,x) for x in t];D=np.exp(-2j*np.pi*np.outer(np.arange(-.0012,.0012,4e-5),t-3000));o=[]
    for z in ([r[0,2] for r in R],[(q[1]*r[1,2]+q[2]*r[2,2])/(q[1]+q[2]) for r in R],[0]*len(t)): o.append((abs(D@((a+1j*b)*np.exp(-2j*np.pi*4.1412*np.array(z)*K/C)))**2).max()/n.sum()/2)
    return np.array(o)-o[2]
def polish(a):
    n,q,sd,TL,last=a;X=Star(last);g=np.random.default_rng(sd);q=np.array(q);t0=time.time();b=(X.cost(q),q)
    for f,k in((4.,6),(1.,8)): x=X.fit(b[1],f,k);c=X.cost(x);b=(c,x) if c<b[0] else b
    while time.time()-t0<TL:
        x=X.fit(b[1]+X.sc*g.normal(size=20)*g.choice([.3,1,3]),1.,8);c=X.cost(x);b=(c,x) if c<b[0] else b
    return n,[round(b[0],1),np.round(b[1],7).tolist()]
def day(t):
    from datetime import datetime,timedelta
    return (datetime(2014,12,8,12)+timedelta(days=float(t))).strftime('%Y-%m-%d %H:%M')
def main():
    s=json.load(open(D5+'r5754.json'));h=json.load(open(D5+'r5754-held.json'));L=[];say=lambda *z:(print(*z,flush=True),L.append(' '.join(map(str,z))));X=Star();say('%d points; with no eclipse at all chi2 %.0f'%(len(X.T),X.flat()));G={};old=np.load(D5+'light.npz')['5754_tess'].shape[1]
    for n,(c,q) in sorted(s.items(),key=lambda z:z[1][0]):
        q=np.array(q);r,m=X.res(q,parts=True);G[n]=m;b=beats(q);say(f"\n{n}: chi2 {c:.0f}, lean {S.lean(q):.0f} deg; masses {q[0]:.1f} (third star) {q[1]:.1f} {q[2]:.1f}, radii {q[3]:.1f} {q[4]:.1f} {q[5]:.1f}, light {1-q[6]*(1+q[7]):.2f} {q[6]:.2f} {q[6]*q[7]:.2f}, share of the measured light {q[8]:.2f}; priors {(r[-1]**2).sum():.0f}")
        say('   sectors '+' '.join(f'{int(a)}:{v:.2f}' for a,v in zip(X.S,X.scale))+f'; the 4.14-a-day wave gains {b[0]:.0f} if the third star carries it, {b[1]:.0f} if the pair does')
        c2,q2=h[n];q2=np.array(q2);r2=X.res(q2,parts=True);k=X.T>4000;m2,W=X.light(q2);say('   fitted to 2023 only (chi2 %.0f): 2026, unseen, %.0f for %d points with a factor of its own for each sector, eclipses late by '%(c2,(r2[0][0][k]**2).sum(),k.sum())+' '.join('%.0f'%((e-S.sep(*W,X.h,e,1.,60)[0])*1440) for e in EVT[EVT>4000])+' min')
        Y=Star();E=S.eclipses(Y,q,4400,4480);say('   next: '+', '.join(f'{day(a)} ({b_*q[8]*100:.0f}%)' for a,b_,_ in E))
        o=[]
        for a,b_ in((2801-24000,2801.),(2801.1,2801+42000)): o+=[(x,d) for x,d,_ in S.eclipses(Y,q,a,b_)]
        o=np.array(o);yr=2014.94+o[:,0]/365.25;d=o[:,1]*q[8]*100;w=yr[d>1];v=np.split(w,np.flatnonzero(np.diff(w)>4)+1);say('   eclipses over 1%: '+', '.join(f'{u[0]:.0f}-{u[-1]:.0f}' for u in v)+f'; deepest {d.max():.0f}% in {yr[d.argmax()]:.0f}; '+' '.join(f'{y}: {d[abs(yr-y)<.6].max() if (abs(yr-y)<.6).any() else 0:.0f}%' for y in(1950,1980,2000,2010,2015,2030,2040,2060)))
    open(D5+'r5754-output.txt','w').write('\n'.join(L)+'\n')
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    fig,ax=plt.subplots(2,4,figsize=(17,7.4),sharey=True);best=min(s,key=lambda n:s[n][0])
    for a,e in zip(ax.flat,(1615.6144,2310.8090,2357.9488,3053.1386,3081.1277,4048.8061,4095.6004,4114.3878)):
        k=abs(X.T-e)<.5;a.errorbar((X.T[k]-e)*24,X.F[k]*100,X.E[k]*100,fmt='o',ms=3.5,lw=.7,color='#2a78d6');a.plot((X.T[k]-e)*24,G[best][k]*100,color='#222',lw=1.3);a.set_title(day(e)[:10],fontsize=10);a.set_xlabel('hours from the middle');a.spines[['top','right']].set_visible(False)
    for a in ax[:,0]: a.set_ylabel('light (%)')
    fig.suptitle("R5754's eclipses, 2019 to 2026, with the big star's vibrations taken out; line: three stars under gravity",fontsize=11);plt.tight_layout();plt.savefig(D5+'r5754.png',dpi=90)
if __name__=='__main__':
    c=sys.argv[1] if len(sys.argv)>1 else ''
    if c=='light': white()
    elif c in('fit','held'):
        s=json.load(open(D5+'r5754.json'));T=float(sys.argv[2])
        with ProcessPoolExecutor(4) as ex: o=dict(ex.map(polish,[(n,q,i,T,3200. if c=='held' else 9e9) for i,(n,(x,q)) in enumerate(s.items())]))
        json.dump(o if c=='held' else {n:min(o[n],s[n],key=lambda z:z[0]) for n in s},open(D5+('r5754-held.json' if c=='held' else 'r5754.json'),'w'),indent=0)
    else: main()
