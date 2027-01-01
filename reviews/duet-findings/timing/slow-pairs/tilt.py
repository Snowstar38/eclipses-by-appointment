"""Three stars under gravity against the light of a slow pair's eclipses, the wide period stepped.
python3 tilt.py ROW LOW HIGH [STEPS] [GENERATIONS] [STARTS]    -> tilt-ROW.json (best of each step) and a line each (some minutes on 4 cores)
Seventeen numbers: both orbits, the third star's share of the pair's weight, the lean between the orbits, two sizes in units of the pair's separation, the stars' surface ratio, a third light, the pair's own mass ratio (barely felt).
The pair's weight is set to 2.2 Msun, which only sets how late light comes.  Gaia's period and e are asked for softly (gaia.csv); each eclipse may be deeper or shallower by 2%, for other stars in the aperture."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,ctypes,numpy as np,pandas as pd,pull as U
from multiprocessing import Pool
H=U.H;SO=os.path.expanduser('~/.cache/slow/tilt.so');I=ctypes.POINTER(ctypes.c_int);p_=U.p_;cd=ctypes.c_double
if not os.path.exists(SO) or os.path.getmtime(SO)<max(os.path.getmtime(H+f) for f in('tilt.c','pull.c')): os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o {SO} {H}tilt.c -lm')
Lb=ctypes.CDLL(SO);Lb.del_=getattr(Lb,'del');Lb.del_.restype=cd;Lb.chil.restype=cd;dp=U.dp
class Lit(ctypes.Structure): _fields_=[('n',ctypes.c_int),('nw',ctypes.c_int)]+[(v,dp) for v in('t','y','e','ex')]+[('w0',I)]+[(v,cd) for v in 'P Ec off h a eg se Pg sP sd'.split()]+[('ld',dp)]
NM=U.NM+'ci1 lnR1 lnR2 lnJ L3 lnmr'.split()
def light(row):
    """windows of half-hour light round every eclipse kept, from the cache -> light-ROW.csv"""
    f=H+f'light-{row}.csv'
    if os.path.exists(f): return pd.read_csv(f)
    import glob,eclipses as E
    d=pd.read_csv(H+'eclipses.csv');d=d[(d.row==row)&d.use.astype(bool)].sort_values('mid');O=[]
    for w,e in enumerate(d.itertuples()):
        for fn in glob.glob(E.C+'lc*/%d-*.npz'%e.sector):
            Z=np.load(fn)
            if row not in Z.files: continue
            a=E.q.loc[row];y=E.D.light(Z[row].astype(float),Z[row+'|xy'])[0];t=Z['t'];t=t+E.lk.delay(t,a.ra_deg,a.dec_deg)-E.lk.delay(t,*Z['cr']);h=e.width_h/24;i=abs(t-e.mid)<max(1.25*h,.35);o=i&(abs(t-e.mid)>.95*h);y=y/np.median(y[o]);s=max(1.48*np.median(abs(np.diff(y[o])))/2**.5,3e-4);O+=[(w,e.sector,e.kind,e.lap,a_,b_,s) for a_,b_ in zip(t[i],y[i])];break
    L=pd.DataFrame(O,columns='window sector kind lap btjd light err'.split());L.round(6).to_csv(f,index=False);return L
class S:
    def __init__(s,row,drop=()):
        z=pd.read_csv(H+'gaia.csv').set_index('row').loc[row];L=light(row);L=L[~L.sector.isin(drop)].sort_values('btjd').reset_index(drop=True);s.row=row;s.L=L;s.t,s.y=L.btjd.values.copy(),L.light.values.copy();s.ex=np.full(len(L),1/48.);w=L.window.values;s.w0=np.r_[np.flatnonzero(np.r_[True,np.diff(w)!=0]),len(w)].astype(np.int32)
        s.e=np.hypot(L.err.values,.004*np.maximum(0,1-s.y));s.P,s.T0=z.P,z.T0;s.Ec=s.T0+s.P*np.round((np.median(s.t)-s.T0)/s.P);s.off=s.P*(z.phase/2 if z.phase==z.phase else .25);s.ld=np.array([.4,.4,.4]);s.ecs=np.pi/2*(z.phase-.5) if z.phase==z.phase else 9.;s.z=z
        s.d=Lit(len(s.t),len(s.w0)-1,p_(s.t),p_(s.y),p_(s.e),p_(s.ex),s.w0.ctypes.data_as(I),s.P,s.Ec,s.off,s.P*(1-min(z.e,.7))/90,-150.-s.P,z.e,z.err_e,z.P_gaia if z.err_P>0 else 0.,z.err_P if z.err_P>0 else 0.,.02,p_(s.ld))
    def chi(s,x): x=np.ascontiguousarray(x,float);m=np.empty(len(s.t));q=np.zeros(len(s.w0)+1);c=Lb.chil(ctypes.byref(s.d),p_(x),p_(m),p_(q));return c,q,m
    def box(s,lo,hi): return np.array([.985,-.04*s.P,-.85,-.85,-5,np.log(lo),-np.pi,-.8,-.8,-.9,-1.5,-.15,-6.,-6.,-3,0,-.7]),np.array([1.015,.04*s.P,.85,.85,1.2,np.log(hi),np.pi,.8,.8,.9,1.5,.15,-2.5,-2.5,1.5,.8,.3])
def job(a):
    row,lo,hi,seed,N,W,X0=a;s=S(row);L,U_=s.box(lo,hi);x=np.zeros(len(NM));x0=np.ascontiguousarray(X0 if X0 is not None else np.zeros((1,17)),float);c=Lb.del_(ctypes.byref(s.d),p_(L),p_(U_),p_(x0),0 if X0 is None else len(x0),cd(s.ecs),seed,W,N,p_(x));return lo,c,x.tolist()
def scan(row,lo,hi,steps=8,N=1500,starts=2,W=90):
    """first the eclipses' times alone (pull.py), then all their light from there"""
    light(row);E=np.geomspace(lo,hi,steps+1);B=None;f=H+f'tilt-{row}.json'      # a second run starts from the best sizes of the first
    if os.path.exists(f): s=S(row);B=min((np.array(x) for x in json.load(open(f))),key=lambda x:s.chi(x)[0])
    z=pd.read_csv(H+'gaia.csv').set_index('row').loc[row];g=dict(P=z.P,T0=z.T0,ph=z.phase,Pg=z.P_gaia,sP=z.err_P if z.err_P>0 else None,e=z.e,se=z.err_e,ec=np.pi/2*(z.phase-.5) if z.phase==z.phase else None);u=U.S(row,g=g,floor=.003)
    with Pool(4) as p: T=p.map(U.de,[(u,E[i],E[i+1],900+70*k+i,700) for i in range(steps) for k in range(starts*3)],chunksize=1)
    J=[]
    for i in range(steps):
        for k in range(starts): v=sorted(T[i*starts*3+3*k:i*starts*3+3*k+3],key=lambda r:r[1]);X0=np.array([np.r_[r[2],np.full(6,-99.)] for r in v if r[1]<v[0][1]+30]);X0=X0+0.;X0[:,11:]=-99 if B is None else B[11:];J.append((row,E[i],E[i+1],50*k+i,N,W,X0))
    with Pool(4) as p: R=p.map(job,J,chunksize=1)
    return [min((r for r in R if r[0]==E[i]),key=lambda r:r[1]) for i in range(steps)]
def say(s,c,x):
    c,q,m=s.chi(x);e3=np.hypot(x[7],x[8]);a,b=np.array([np.sin(x[10])*np.sqrt(1-x[11]**2),0,0]),0
    i1,i3=np.arccos(x[11]),np.arccos(x[9]);lean=np.degrees(np.arccos(np.clip(np.cos(i1)*np.cos(i3)+np.sin(i1)*np.sin(i3)*np.cos(x[10]),-1,1)))
    return 'P3 %6.0f d chi2 %8.1f (light %.1f of %d) m3/pair %.3f e %.3f w %.0f e3 %.2f w3 %.0f lean %.0f | R1/a %.4f R2/a %.4f J %.2f L3 %.2f | windows %s'%(np.exp(x[5]),c,q[:-2].sum(),len(s.t),np.exp(x[4]),np.hypot(x[2],x[3]),np.degrees(np.arctan2(x[3],x[2])),e3,np.degrees(np.arctan2(x[8],x[7])),lean,np.exp(x[12]),np.exp(x[13]),np.exp(x[14]),x[15],np.round(q[:-2]).astype(int).tolist())
if __name__=='__main__':
    row,lo,hi=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]);A=[int(v) for v in sys.argv[4:]];R=scan(row,lo,hi,*A);s=S(row);print(row,len(s.t),'points in',len(s.w0)-1,'windows')
    for l,c,x in R: print(say(s,c,np.array(x)),flush=True)
    f=H+f'tilt-{row}.json';A=json.load(open(f)) if os.path.exists(f) else [];A=sorted(A+[x for _,_,x in R],key=lambda x:s.chi(np.array(x))[0])[:24];json.dump(A,open(f,'w'))
