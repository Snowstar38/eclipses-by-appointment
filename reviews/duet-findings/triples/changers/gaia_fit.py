"""fit3.py's three stars with Gaia DR4's G light of 2014-2019 held in the fit as well, and with readings that drive the pair to touch, or that no such triple could live in, ruled out.
gaia-points.csv: transits read one by one by the house (4 ppt), and, for stars whose Gaia light stands still throughout (chi2 against a flat line under 1.12 a transit), every transit at zero (6 ppt).
python3 gaia_fit.py check                 the readings of solutions.json against those transits
python3 gaia_fit.py ROW SECONDS SEED      starts from them and blind ones -> gsol/ROW.json in the cache (4 processes)"""
import os,sys,json,time,numpy as np,pandas as pd,fit3 as F
from concurrent.futures import ProcessPoolExecutor
P=pd.read_csv(F.H+'gaia-points.csv').sort_values('btjd');SOL=F.C+'gsol/';os.makedirs(SOL,exist_ok=True);READ=json.load(open(F.H+'solutions.json'))
def apart(s,x):
    """periastron of the third star over the least a lasting triple allows (Mardling & Aarseth 2001)"""
    m=np.exp(x[:3]);e3=min(np.hypot(x[14],x[15]),.97);q=m[2]/(m[0]+m[1]);r=(m.sum()/(m[0]+m[1])*(x[12]/s.P)**2)**(1/3);return r*(1-e3)/(2.8*((1+q)*(1+e3)/np.sqrt(1-e3))**.4*(1-.3*F.lean(x)/180))
def swing(s,x,y0=2000,y1=2045,n=260):
    """the pair's stretch over the years and its closest approach in units of the two radii added"""
    m,R,L,st=s.st(x);A=[]
    for a in(y0,y1): T=np.linspace(s.E0,F.T_(a),n);o=np.empty((n,18));F.Lb.states(F.p_(m),F.p_(st),F.cd(s.E0),F.cd(s.h),F.p_(T),n,F.p_(o));A.append(o)
    o=np.concatenate(A);r=o[:,3:6]-o[:,:3];v=o[:,12:15]-o[:,9:12];mu=F.G*(m[0]+m[1]);d=np.sqrt((r*r).sum(1));a=1/(2/d-(v*v).sum(1)/mu);h=np.cross(r,v);e=np.sqrt(np.clip(1-(h*h).sum(1)/mu/a,0,9));rp=a*(1-e)*F.RS/(R[0]+R[1]);return e.max(),np.nanmin(np.where(a>0,rp,0))
class S(F.S):
    def __init__(s,row,flip=0,drop=()):
        super().__init__(row,flip,drop);g=P[P.row==row];s.gt=np.ascontiguousarray(g.btjd.values,float);s.gy=g.ppt.values/1e3;s.ge=g.err.values/1e3;s.gx=np.full(len(g),5e-4)
    def gaia(s,x):
        if not len(s.gt): return np.zeros(0)
        o=1-s.model(x,s.gt,s.gx);w=1/s.ge;k=(o@(-s.gy*w*w)+1/.15**2)/((o*w)@(o*w)+1/.15**2);return np.r_[(-k*o-s.gy)*w,(k-1)/.15]
    def r2(s,x):
        r=super().r2(x)
        try: g=np.nan_to_num(s.gaia(x),nan=50.)
        except Exception: g=np.full(len(s.gt)+1,50.)
        lim=[max(0,1.05-apart(s,x))*20]
        if 55<F.lean(x)<125: e,rp=swing(s,x);lim.append(max(0,1.3-np.nan_to_num(rp))*10)
        else: lim.append(0.)
        return np.r_[r,s.clip(np.r_[g,lim])]
def run(a):
    row,sec,seed=a;g=np.random.default_rng(seed);t0=time.time();O=[];Q=[(f,x) for c,f,x in READ.get(row,[])];fn=SOL+row+'.json'
    if os.path.exists(fn): Q=[(f,x) for c,f,x in json.load(open(fn))]+Q
    k=0
    while time.time()-t0<sec:
        if Q and (k==0 or g.random()<.35): f,x=Q[(seed+k)%len(Q)];x=np.array(x)+(g.normal(size=18)*0 if k==0 else 0);j=1. if k else 0.
        else: f=int(g.integers(2));x=None;j=0.
        s=S(row,f);lo,hi=s.bounds()
        if x is None:
            x=np.clip(s.firstP(s.start(g)),lo+1e-6,hi-1e-6);c,x=F.lm(s.r1,x,s.sg,lo,hi,6,5.)
            if O and c>400+8*O[0][3]: k+=1;continue
            c1,x=F.lm(s.r1,x,s.sg,lo,hi,20,.5)
        else: x=np.clip(x+g.normal(size=18)*s.sg*j,lo+1e-6,hi-1e-6);r=s.r1(x);c1=r@r
        c,x=F.lm(s.r2,x,s.sg,lo,hi,10,2.)
        if not O or c<O[0][0]*1.15+60: c,x=F.lm(s.r2,x,s.sg,lo,hi,25,.5)
        O.append((c,f,x.tolist(),c1));O.sort(key=lambda o:o[0]);k+=1
    return k,[o[:3] for o in O]
def merge(row,new):
    fn=SOL+row+'.json';old=json.load(open(fn)) if os.path.exists(fn) else [];A=[]
    for c,f,x in old+new: r=S(row,f).r2(np.array(x));A.append([float(r@r),f,list(x)])      # scored anew: the transits' errors may have changed
    A.sort(key=lambda o:o[0]);U=[]
    for o in A:
        if o[0]<A[0][0]+300 and all(o[1]!=u[1] or abs(F.lean(np.array(o[2]))-F.lean(np.array(u[2])))>4 or abs(abs(o[2][16])-abs(u[2][16]))>.1 for u in U): U.append(o)
    json.dump(U[:10],open(fn,'w'));return U[:10]
def show(row,U):
    for c,f,x in U[:6]:
        x=np.array(x);s=S(row,f);z=s.gaia(x);e,rp=swing(s,x);print('  flip',f,F.summary(s,c,x),f'| Gaia {z@z:.0f}/{len(z)} room {apart(s,x):.2f} e1 to {e:.2f} touch {rp:.1f}',flush=True)
if __name__=='__main__':
    if sys.argv[1]=='check':
        for row in P.row.unique():
            print(row,len(P[P.row==row]))
            for i,(c,f,x) in enumerate(READ[row][:8]):
                if c<READ[row][0][0]+60: x=np.array(x);s=S(row,f);z=s.gaia(x);print(f'   {i} chi2 +{c-READ[row][0][0]:.0f} lean {F.lean(x):.0f} Gaia {z@z:.0f} room {apart(s,x):.2f}')
        sys.exit()
    row,sec,seed=sys.argv[1],float(sys.argv[2]),int(sys.argv[3])
    with ProcessPoolExecutor(4) as p: R=list(p.map(run,[(row,sec,seed+i) for i in range(4)]))
    U=merge(row,[o for r in R for o in r[1]]);print(row,[r[0] for r in R],'starts');show(row,U)
