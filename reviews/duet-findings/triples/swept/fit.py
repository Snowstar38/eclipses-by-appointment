"""Three stars under gravity against the eclipses of a close pair whose wide orbit Gaia has seen: ../../timing/slow-pairs/tilt.py with Gaia's wide period and e held.
python3 fit.py TIC [GENERATIONS] [STEPS]   -> light-TIC.csv (once; needs ../../white-dwarfs/shadows/census.py's caches), fit-TIC.json
python3 fit.py TIC show      -> the best solutions, and each eclipse's depth in light and model
python3 fit.py TIC polish    -> the same minimum sought again from four seeds
python3 fit.py TIC foretell  -> the seasons, the next eclipses, weights on the main sequence
python3 fit.py TIC backward  -> backward-TIC.json, the same fit with the third star circling the other way"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../timing/slow-pairs']
import json,ctypes,numpy as np,pandas as pd,tilt as T,pull as U
from multiprocessing import Pool
# pair's period, a main eclipse, a second one, guess of the pair's e and its looseness; Gaia's wide period, error, e, tilt and its error
STAR={366475505:dict(P=35.4122,T0=2880.068,T1=2867.80,e=.3,se=.2,P3=1048.156,sP3=12.89,e3=.2432,i3=91.79,si3=2.17,m1=1.127,m2=.361),394728475:dict(P=31.0079,T0=3043.912,T1=3060.87,e=.3,se=.2,P3=903.92,sP3=5.,e3=.27,i3=90.,si3=2.5,m1=1.1,m2=.419)}
def light(t):
    f=H+f'light-{t}.csv'
    if os.path.exists(f): return pd.read_csv(f)
    sys.path[:0]=[H+'../../white-dwarfs/shadows'];import pairs as P,census as C;z=STAR[t];O=[];w=0
    for s,x,y,e in P.light(f'Q{t}',C.stars().loc[f'Q{t}']):
        for k,t0 in enumerate((z['T0'],z['T1'])):
            for n in range(int(np.ceil((x[0]-t0)/z['P'])),int((x[-1]-t0)/z['P'])+1):
                c=t0+n*z['P'];i=abs(x-c)<.6
                if i.sum()<30 or (abs(x-c)<.12).sum()<8: continue
                j=np.flatnonzero(i);d=np.convolve(1-y[j],np.ones(4)/4,'same');m=x[j[d.argmax()]] if d.max()>3*e else c;j=np.flatnonzero(abs(x-m)<.36);q=np.median(y[j][abs(x[j]-m)>.16]);O+=[(w,s,k,n,a,b/q,e) for a,b in zip(x[j],y[j])];w+=1
    L=pd.DataFrame(O,columns='window sector kind lap btjd light err'.split());L.round(6).to_csv(f,index=False);return L
BASE=T.S
class S(BASE):
    def __init__(s,t,drop=()):
        z=STAR[t];L=light(t);L=L[~L.window.isin(drop)].sort_values('btjd').reset_index(drop=True);s.row=t;s.L=L;s.t,s.y=L.btjd.values.copy(),L.light.values.copy();s.ex=np.full(len(L),1/48.);w=L.window.values;s.w0=np.r_[np.flatnonzero(np.r_[True,np.diff(w)!=0]),len(w)].astype(np.int32)
        s.e=np.hypot(L.err.values,.01*np.maximum(0,1-s.y));s.P,s.T0=z['P'],z['T0'];ph=((z['T1']-z['T0'])/z['P'])%1;s.ph=ph;s.Ec=s.T0+s.P*np.round((np.median(s.t)-s.T0)/s.P);s.off=s.P*ph/2;s.ld=np.array([.4,.4,.4]);s.ecs=np.pi/2*(ph-.5)
        s.d=T.Lit(len(s.t),len(s.w0)-1,T.p_(s.t),T.p_(s.y),T.p_(s.e),T.p_(s.ex),s.w0.ctypes.data_as(T.I),s.P,s.Ec,s.off,s.P*(1-.5)/90,-150.-s.P,z['e'],z['se'],0.,0.,.04,T.p_(s.ld))
        s.z=z
    def box(s,lo,hi): L,U_=BASE.box(s,lo,hi);c=np.cos(np.radians(s.z['i3']));d=2*np.radians(s.z['si3']);L[9],U_[9]=-abs(c)-d,abs(c)+d;r=s.z['e3'];L[7:9]=-r-.1;U_[7:9]=r+.1;L[10],U_[10]=-1.5,1.5;return L,U_
T.S=S
def times(L):
    O=[]
    for w,g in L.groupby('window'):
        y=1-g.light.values;t=g.btjd.values;k=y>.4*np.sort(y)[-3:].mean()
        if np.sort(y)[-3:].mean()>5*g.err.iloc[0]: O.append(('x',g.kind.iloc[0],(t[k]*y[k]).sum()/y[k].sum(),.004,1))
    return pd.DataFrame(O,columns='row kind mid mid_err use'.split())
def run(t,N=900,steps=4):
    z=STAR[t];L=light(t);E=np.linspace(z['P3']-2*z['sP3'],z['P3']+2*z['sP3'],steps+1);s=S(t);g=dict(P=z['P'],T0=z['T0'],ph=s.ph,Pg=None,sP=None,e=z['e'],se=z['se'],ec=s.ecs);u=U.S('x',d=times(L),g=g,floor=.003);f=H+f'fit-{t}.json';old=json.load(open(f)) if os.path.exists(f) else []
    with Pool(4) as p:
        R=p.map(U.de,[(u,E[i],E[i+1],900+70*k+i,900) for i in range(steps) for k in range(4)],chunksize=1);J=[]
        for i in range(steps):
            v=sorted(R[4*i:4*i+4],key=lambda r:r[1]);print('times alone %.0f-%.0f d: chi2 %s of %d'%(E[i],E[i+1],np.round([r[1] for r in v],0),len(u.t)),flush=True)
            for k in range(2):
                X=np.array([np.r_[r[2],np.full(6,-99.)] for r in v[k::2]])
                if old and k: X=np.array(old[:6]);X[:,5]=np.clip(X[:,5],np.log(E[i])+1e-6,np.log(E[i+1])-1e-6)
                J.append((t,E[i],E[i+1],50*k+i+len(old),N,90,X))
        B=p.map(T.job,J,chunksize=1)
    A=sorted(old+[x for _,_,x in B],key=lambda x:s.chi(np.array(x))[0])[:16];json.dump(A,open(f,'w'));show(t,A[:5],s)
def season(s,x,a=1985,b=2075):
    """when the two kinds of eclipse run: the sky distance at each passing, in pair separations over the radii together"""
    u=U.S('x',d=pd.DataFrame(dict(row=['x'],kind=[0],mid=[s.Ec],mid_err=[.01],use=[1])),g=dict(P=s.P,T0=s.T0,ph=s.ph,e=.3,se=.2,ec=s.ecs),floor=.01)
    o=u.passes(np.array(x[:11]),(a-2000)*365.25-5455.5+0.,(b-2000)*365.25-5455.5,1.);return o
def show(t,A,s=None):
    s=s or S(t)
    for x in A: print(T.say(s,0,np.array(x))[:330])
    x=np.array(A[0]);c,q,m=s.chi(x)
    for w,g in s.L.groupby('window',sort=False): i=g.index;print('  s%d kind %d BTJD %.2f depth seen %.1f%% model %.1f%%  chi2 %.0f of %d'%(g.sector.iloc[0],g.kind.iloc[0],g.btjd.mean(),100-100*np.sort(s.y[i])[:3].mean(),100-100*np.sort(m[i])[:3].mean(),(((s.y[i]-m[i])/s.e[i])**2).sum(),len(i)))
def start(t,X,drop=(),N=500,lo=None,hi=None,tag=''):
    """polish from given solutions, or fit again from them with some eclipses kept back"""
    z=STAR[t];lo,hi=lo or z['P3']-3*z['sP3'],hi or z['P3']+3*z['sP3'];J=[(t,lo,hi,900+k,N,80,np.array(X),tuple(drop)) for k in range(4)]
    with Pool(4) as p: B=p.map(again,J,chunksize=1)
    return sorted(B,key=lambda r:r[1])
def again(a):
    t,lo,hi,seed,N,W,X0,drop=a;s=S(t,drop);L,U_=s.box(lo,hi);x=np.zeros(len(T.NM));x0=np.ascontiguousarray(X0,float).copy();r=np.random.default_rng(seed)
    x0=np.clip(np.r_[x0,x0[:1]+r.normal(0,1,(14,17))*(U_-L)*np.r_[2e-4,1e-3,np.full(15,1e-2)]],L+1e-9,U_-1e-9);c=T.Lb.del_(ctypes.byref(s.d),T.p_(L),T.p_(U_),T.p_(x0),len(x0),ctypes.c_double(s.ecs),seed,W,N,T.p_(x));return lo,c,x.tolist()
def foretell(t):
    """when each kind of eclipse begins and ends, the next ones, and the third star's weight and Gaia's wobble for a pair that lies on the main sequence"""
    import datetime;s=S(t);A=json.load(open(H+f'fit-{t}.json'));A=[np.ascontiguousarray(x,float) for x in A];day=lambda b:(datetime.datetime(2027,1,1)+datetime.timedelta(days=b-4406.5)).strftime('%Y-%m-%d %H:%M')
    for x in A[:4]:
        m=np.empty(3);st=np.empty(18);R=np.empty(3);L=np.empty(4);T.Lb.stl_(ctypes.byref(s.d),T.p_(x),T.p_(m),T.p_(st),T.p_(R),T.p_(L));O=[]
        for to in(-45000.,75000.): n=int(abs(to-s.Ec)/s.P*2.6)+50;o=np.empty((n,3));k=T.Lb.passes(T.p_(m),T.p_(st),T.cd(s.Ec+s.off),T.cd(s.d.h),T.cd(to),n,T.p_(o));O.append(o[:k])
        o=np.concatenate(O);o=o[o[:,0].argsort()];b=o[:,1]/R[:2].sum()
        for k in(0,1):
            i=(o[:,2]<0)==(k==0);tt,bb=o[i,0],b[i];e=bb<1;g=np.flatnonzero(np.diff(e.astype(int)));E=[2014.936+tt[j]/365.25 for j in g];nx=[(day(a),round(float(c),2)) for a,c in zip(tt,bb) if 4406.5<a<4406.5+260];near=[y for y in E if 1880<y<2140];c=np.abs(tt-3100).argmin();mn=bb[(tt>1000)&(tt<4400)];print('  ','main  ' if k==0 else 'second','seasons change at',' '.join('%.1f'%y for y in near),'| nearest the middle in',round(2014.936+tt[(tt>1000)&(tt<4400)][mn.argmin()]/365.25,1),'| 2027:',nx[:6])
    x=A[0];MP=2.2
    for _ in range(30): a=(MP*(s.P/365.25)**2)**(1/3)*215.03;R1,R2=np.exp(x[12])*a,np.exp(x[13])*a;M1,M2=R1**1.25,R2**1.25;MP=.5*MP+.5*(M1+M2)          # stars that lie on the main sequence: R = M^0.8
    m3=MP*np.exp(x[4]);print('  on the main sequence the pair weighs %.2f + %.2f Msun (%.2f and %.2f Rsun), the third star %.2f; Gaia\'s wobble, as a dark partner of a star: %.3f AU foretold'%(M1,M2,R1,R2,m3,(m3/(MP+m3))*((MP+m3)*(np.exp(x[5])/365.25)**2)**(1/3)),'; Gaia has %.3f'%(s.z['m2']/(s.z['m1']+s.z['m2'])*((s.z['m1']+s.z['m2'])*(s.z['P3']/365.25)**2)**(1/3)))
if __name__=='__main__':
    t=int(sys.argv[1])
    if sys.argv[2:]==['foretell']: foretell(t);sys.exit()
    if sys.argv[2:]==['polish']:
        f=H+f'fit-{t}.json';A=json.load(open(f));s=S(t);B=start(t,A[:1]);A=sorted([x for _,_,x in B]+A,key=lambda x:s.chi(np.array(x))[0]);A=[x for x in A if s.chi(np.array(x))[0]<s.chi(np.array(A[0]))[0]+60][:8];json.dump(A,open(f,'w'));show(t,A[:5],s);sys.exit()
    if sys.argv[2:]==['backward']:       # the third star the other way round: its node turned by half a circle, both mirror leans, searched as widely as the forward one
        x0=json.load(open(H+f'fit-{t}.json'))[0];box0=S.box
        def box(s,lo,hi): L,U_=box0(s,lo,hi);L[10],U_[10]=np.pi-1.5,np.pi+1.5;return L,U_
        S.box=box;r=np.random.default_rng(5);X=[]
        for k in range(56): x=np.array(x0);x[10]=np.pi+(-1)**k*x[10];x[9]*=(-1)**(k//2);X.append((x+r.normal(0,1,17)*.04*1.07**k*np.r_[3e-4,.02,.03,.03,.3,.01,.5,.1,.1,.03,.5,.003,.03,.03,.3,.05,.1]).tolist())
        B=start(t,X,(),1000);B=start(t,[b[2] for b in B],(),500);json.dump([b[2] for b in B],open(H+f'backward-{t}.json','w'));show(t,[b[2] for b in B]);sys.exit()
    if sys.argv[2:]==['show']: show(t,json.load(open(H+f'fit-{t}.json'))[:6])
    else: run(t,*[int(v) for v in sys.argv[2:]])
