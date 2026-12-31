"""Does a fourth star bend the clocks of hidden-pair triples?  Each clock, a point a sector and kind of eclipse, against a straight line plus light travel and pull on DR4's wide orbit (sizes free, elements free within their errors), then with a steady change of period added: the mark of a further body moving slowly.
Judged where the third star's pull is under a minute, on six visits or more.  Beside it, how often a fourth star of 0.5 or 1 Msun on a round orbit, seen from a random side, would have bent these very clocks past 3.5 errors.
python3 fourth.py  (40 s) -> fourth.csv, fourth-output.txt"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H]
import numpy as np,pandas as pd,photometry as F
from clock import cols,fit,U
from foretold import times
from concurrent.futures import ProcessPoolExecutor
def one(a):
    r,(R,two)=a;k=np.isfinite(R[:,1:4]).all(1);R,two=R[k],two[k]
    if len(R)<8 or not np.isfinite([r.arg_periastron,r.arg_periastron_error,r.t_periastron_error,r.inclination,r.period_error,r.eccentricity_error]).all(): return
    n,t,e=R[:,1],R[:,2],np.maximum(np.hypot(R[:,3],.4/1440),1e-4)
    T0=t[len(t)//2];n=n-np.round(np.median(n));c=np.polyfit(n,t-T0,1,w=1/e);y=t-T0-np.polyval(c,n);Z=np.c_[np.ones(len(n)),n]
    if two.std()>0: Z=np.c_[Z,two]
    # error inflation from scatter INSIDE sectors, plus 0.7 min shared per sector -> bin per sector and kind
    S=R[:,0]*10+two;c0,co,_,rr=fit(Z,y,e);u=np.unique(S);sd=[]
    for s in u:
        q=S==s
        if q.sum()>2: sd.append(np.median(abs(rr[q]-np.median(rr[q])))*1.48*np.sqrt(q.sum()/(q.sum()-1)))
    s0=max(1,np.median(sd)) if sd else 1.5;e=e*s0;B=[]
    for s in u:
        q=S==s;w=e[q]**-2;yy=y[q];m=np.median(yy)
        for _ in range(5): v=w/(1+((yy-m)/e[q]/2)**2);m=(v*yy).sum()/v.sum()
        B.append((n[q]@w/w.sum(),(t[q]@w)/w.sum(),m,np.hypot(w.sum()**-.5,.7/1440),two[q][0]))
    B=np.array(B);n,t,y,e,tw=B.T;ep=len(np.unique(np.round(t/60)));Z=np.c_[np.ones(len(n)),n]
    if tw.std()>0: Z=np.c_[Z,tw]
    if ep<5: return
    m=Z.shape[1];tt=(t-t.mean())/365.25;qd=tt**2*1/1440;pc=.1592*r.period_days**2/r.period*(1-r.eccentricity**2)**-1.5*1440;g=np.random.default_rng(1)
    O=dict(review_id=r.name,tic=int(r.tic),pair_d=r.period_days,wide_d=r.period,ecc=r.eccentricity,sig=r.significance,G=r.gaia_g_mag,epochs=ep,bins=len(y),span=np.ptp(tt),straight=fit(Z,y,e)[0],line_q=fit(np.c_[Z,qd],y,e)[0],se=s0)
    a0=r.semi_major_axis/r.parallax
    def scan(extra):
        best=(1e9,)
        for i in range(50):
            z=g.normal(size=5)*(i>0);w=np.radians(r.arg_periastron+z[0]*r.arg_periastron_error);Tp=r.t_periastron_btjd+(.9*z[0]+.44*z[1])*r.t_periastron_error;P=r.period+z[2]*r.period_error;ec=float(np.clip(r.eccentricity+z[3]*r.eccentricity_error,0,.95));L,Q=cols(t,P,Tp,ec,w,r.inclination)
            for sg in(1,-1):
                X=np.c_[Z,sg*L];
                if extra: X=np.c_[X,qd]
                for f in((0,.25,.5,.7) if pc*.45*3*max(ec,.1)>.3 else (0,)):
                    q=fit(X,y-Q*f*pc/1440,e)
                    if q[1][m]<0 : continue
                    pr=(z**2).sum()
                    if q[0]+pr<best[0]: best=(q[0]+pr,q[0],sg,q[1][m],f,q[1][-1] if extra else 0,q[2][-1] if extra else 0,(X@q[1]+Q*f*pc/1440-y)*1440)
        return best
    A=scan(0);C=scan(1)
    if len(A)<3 or len(C)<3: return
    O.update(orbit=A[0],orbit_q=C[0],au=A[3],au_q=C[3],a0=a0,sg=C[2],f=C[4],quad=C[5],quad_e=C[6]);return O
if __name__=='__main__':
    Z=times([H+'../pull/times.csv.gz',H+'times-fainter.csv.gz',H+'times-new.csv.gz']);d=F.hosts();d=d.sort_values('significance',ascending=False);d=d[~d.index.duplicated()&(d.solution_type!='SB1')]
    J=[(r,Z[int(r.tic)]) for _,r in d.iterrows() if Z.get(int(r.tic)) is not None and len(Z[int(r.tic)][0])>7]
    with ProcessPoolExecutor(4) as p: x=pd.DataFrame([o for o in p.map(one,J,chunksize=4) if o])
    x.round(4).to_csv(H+'fourth.csv',index=False,lineterminator='\n');L=[];say=lambda *a:(print(*a),L.append(' '.join(map(str,a))))
    x['z']=x.quad/x.quad_e;x['pull']=.1592*x.pair_d**2/x.wide_d*(1-x.ecc**2)**-1.5*1440*.45*3*x.ecc.clip(lower=.1);x['gain']=x.orbit-x.orbit_q
    y=x[(x['pull']<1)&(x.bins>=7)&(x.epochs>=6)&(x.orbit_q<3*(x.bins-3))&(x.quad_e<.6)].copy();s=np.sqrt((y.orbit_q/(y.bins-5).clip(lower=1)).clip(lower=1));y['e']=y.quad_e*s;y['z']=y.quad/y.e
    say(len(y),'pairs; median err',y.e.median(),' z: std',y.z.std(),' robust',1.48*(y.z-y.z.median()).abs().median(),' beyond 3:',(y.z.abs()>3).sum(),'neg',(y.quad<0).sum());say(y[y.z.abs()>3].round(2)[['review_id','pair_d','wide_d','epochs','bins','span','straight','orbit','orbit_q','quad','e','z','au','a0']].to_string())
    # fourth star: 0.5 Msun on a round orbit of size a round a 2.5-Msun triple, random line of sight and place; bend = accel/2c
    g=np.random.default_rng(2);a=np.geomspace(3,60,14)
    for m4 in(.5,1.):
        out=[]
        for r in a:
            P=np.sqrt(r**3/(2.5+m4));fr=[]
            for q,sp in zip(y.e,y.span):
                ph=g.random(400)*2*np.pi;si=np.sqrt(1-g.random(400)**2);amp=r*m4/(2.5+m4)*499.005/60*si;t=np.linspace(-.5,.5,9)*sp
                Y=amp[:,None]*np.sin(2*np.pi*t[None]/P+ph[:,None]);k=np.polyfit(t,Y.T,2)[0];fr.append((abs(k)>3.5*q).mean())
            out.append(np.mean(fr))
        say(m4,' '.join(f'{r:.0f}au:{f:.2f}' for r,f in zip(a,out)))
    open(H+'fourth-output.txt','w').write('\n'.join(L)+'\n')
