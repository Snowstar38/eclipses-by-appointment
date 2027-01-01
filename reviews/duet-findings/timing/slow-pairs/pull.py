"""What third star would pull a slow pair's eclipses off their line: three stars under gravity (../../triples/tipping/gravity.c) against the eclipses' times alone, the wide period stepped.
python3 pull.py ROW [LOW HIGH] [GENERATIONS]      -> best chi2 in each step of the wide period, pull-ROW.csv   (eclipses.csv; 1-3 min a star on 4 cores)
Gaia's mean period of 2014-20 and its e are asked for softly (gaia.csv: err_P, err_e).  The pair weighs 2.2 Msun, shared 1.2 + 1.0, which only sets the size of light's delay; the rest goes as the ratio m3/pair."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,ctypes,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';SO=os.path.expanduser('~/.cache/slow/pull.so')
if not os.path.exists(SO) or os.path.getmtime(SO)<os.path.getmtime(H+'pull.c'): os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o {SO} {H}pull.c -lm')
class Dat(ctypes.Structure): _fields_=[('n',ctypes.c_int),('t',ctypes.POINTER(ctypes.c_double)),('e',ctypes.POINTER(ctypes.c_double)),('k',ctypes.POINTER(ctypes.c_int))]+[(v,ctypes.c_double) for v in 'P Ec h a b eg se Pg sP off'.split()]
Lb=ctypes.CDLL(SO);Lb.de.restype=ctypes.c_double;Lb.chi.restype=ctypes.c_double;dp=ctypes.POINTER(ctypes.c_double);p_=lambda a:a.ctypes.data_as(dp);cd=ctypes.c_double;G=2.959122082855911e-4
def kep(M,e):
    M=(M+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M)
    for _ in range(15): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def body(P,M,e,w,ci,Om,mt):
    a=(G*mt*P*P/4/np.pi**2)**(1/3);nu=kep(M,e);r=a*(1-e*e)/(1+e*np.cos(nu));q=2*np.pi*a/P/np.sqrt(1-e*e);u=nu+w;vr=q*e*np.sin(nu);vt=q*(1+e*np.cos(nu));si=np.sqrt(1-ci*ci);cO,sO=np.cos(Om),np.sin(Om)
    A=np.array([cO*np.cos(u)-sO*np.sin(u)*ci,sO*np.cos(u)+cO*np.sin(u)*ci,-np.sin(u)*si]);B=np.array([-cO*np.sin(u)-sO*np.cos(u)*ci,-sO*np.sin(u)+cO*np.cos(u)*ci,-np.cos(u)*si]);return r*A,vr*A+vt*B
def mean_at_conj(e,w): nu=np.pi/2-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return E-e*np.sin(E)
MP=2.2;M1,M2=1.2,1.
NM='P1 T1 ec es lnq lnP3 M3 ec3 es3 ci3 node'.split()      # P1 in units of the mean period; T1 its conjunction's offset in days; M3 the wide orbit's phase at the middle
class S:
    def __init__(s,row,d=None,g=None,floor=.01):
        d=pd.read_csv(H+'eclipses.csv') if d is None else d;d=d[(d.row==row)&d.use.astype(bool)] if 'use' in d else d[d.row==row];s.t,s.k,s.e=d.mid.values,d.kind.values,np.hypot(d.mid_err.values,floor);s.row=row;s.P=g['P'];s.g=g;s.T0=g['T0'];s.Ec=s.T0+s.P*np.round((np.median(s.t)-s.T0)/s.P);s.h=s.P*(1-min(g['e'],.7))/90;s.off=s.P*(g['ph']/2 if g.get('ph')==g.get('ph') and g.get('ph') else .25);s.a,s.b=min(s.t.min(),-150 if g.get('sP') else 1e9)-s.P,s.t.max()+s.P
    def st(s,x):
        P1,T1,ec,es,lq,lP,M3,ec3,es3,ci3,node=x;P=P1*s.P;e,w=np.hypot(ec,es),np.arctan2(es,ec);m3=MP*np.exp(lq);mt=MP+m3;r,v=body(P,mean_at_conj(e,w)+2*np.pi*(s.off-T1)/P,e,w,0.,node,MP);R,V=body(np.exp(lP),M3,np.hypot(ec3,es3),np.arctan2(es3,ec3),ci3,0.,mt)
        C,c=R*m3/mt,V*m3/mt;return np.array([M1,M2,m3]),np.concatenate([C+r*M2/MP,C-r*M1/MP,-R*MP/mt,c+v*M2/MP,c-v*M1/MP,-V*MP/mt])
    def passes(s,x,a=None,b=None,f=1.):
        m,st=s.st(x);O=[]
        for q in(s.a if a is None else a,s.b if b is None else b):
            n=int(abs(q-s.Ec)/s.P*2.6)+20;o=np.empty((n,3));k=Lb.passes(p_(m),p_(st),cd(s.Ec+s.off),cd(s.h*f),cd(q),n,p_(o));O.append(o[:k])
        o=np.concatenate(O);return o[o[:,0].argsort()]
    def match(s,o):
        r=np.full(len(s.t),s.P/3)
        for k in(0,1):
            j=(o[:,2]<0) if k==0 else (o[:,2]>0);z=o[j,0];i=s.k==k
            if i.any() and len(z)>1: n=np.clip(np.searchsorted(z,s.t[i]),1,len(z)-1);d=np.c_[s.t[i]-z[n-1],s.t[i]-z[n]];r[i]=d[np.arange(len(d)),abs(d).argmin(1)]
        return r
    def chi(s,x,full=False):
        e,e3=np.hypot(x[2],x[3]),np.hypot(x[7],x[8])
        if e>.85 or e3>.85 or abs(x[9])>.99: return 1e9
        q=np.exp(x[4]);P3=np.exp(x[5]);ratio=(P3*P3/s.P**2*(1+q))**(1/3)*(1-e3)          # rough edge of stability (Mardling and Aarseth)
        if ratio<2.8*((1+q)*(1+e3))**.4*(1-e3)**-.2*(1-e3)*.9: return 1e8
        o=s.passes(x)
        if len(o)<4 or not np.isfinite(o).all(): return 1e9
        r=s.match(o);c=(r*r/s.e**2).sum() if full else (np.minimum((r/s.e)**2,1e5)).sum();g=s.g;p=(x[4]/1.)**2*.25+(max(0,e3-.4)/.15)**2+(x[9]/.25)**2+(x[10]/.25)**2+((e-g['e'])/g['se'])**2
        if g.get('sP'): z=o[(o[:,2]<0)&(o[:,0]<1870)&(o[:,0]>-170)][:,0];p+=((np.polyfit(np.arange(len(z)),z,1)[0]-g['Pg'])/g['sP'])**2 if len(z)>4 else 0
        return (c,p,r,o) if full else c+p
def dat(s): s._k=np.ascontiguousarray(s.k,dtype=np.int32);s.t=np.ascontiguousarray(s.t,float);s.e=np.ascontiguousarray(s.e,float);g=s.g;return Dat(len(s.t),p_(s.t),p_(s.e),s._k.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),s.P,s.Ec,s.h,s.a,s.b,g['e'],g['se'],g.get('Pg') or 0,g.get('sP') or 0,s.off)
def de(a):
    s,lo,hi,seed,N=a;L=np.array([.985,-.04*s.P,-.8,-.8,-3.5,np.log(lo),-np.pi,-.8,-.8,-.7,-.8]);U=np.array([1.015,.04*s.P,.8,.8,1.2,np.log(hi),np.pi,.8,.8,.7,.8]);x=np.zeros(11);d=dat(s);c=Lb.de(ctypes.byref(d),p_(L),p_(U),cd(s.g['ec'] if s.g.get('ec') is not None else 9.),seed,70,N,p_(x));return (lo*hi)**.5,c,x
def scan(s,lo,hi,N=1500,bins=12,seeds=2):
    E=np.geomspace(lo,hi,bins+1);J=[(s,E[i],E[i+1],100*j+i,N) for i in range(bins) for j in range(seeds)]
    with Pool(4) as p: R=p.map(de,J,chunksize=1)
    O=[]
    for i in range(bins): v=min((R[i*seeds+j] for j in range(seeds)),key=lambda z:z[1]);O.append(v)
    return O
def line(s):      # one steady clock for both kinds
    k=s.k==1;n=np.round((s.t-s.T0)/s.P-np.where(k,s.g['ph'],0));A=np.c_[~k,k,n].astype(float);A=A[:,A.any(0)]/s.e[:,None];r=s.t/s.e-A@np.linalg.lstsq(A,s.t/s.e,rcond=None)[0];return (r*r).sum(),len(r)-np.linalg.matrix_rank(A),r*s.e*24
if __name__=='__main__':
    row=sys.argv[1];z=pd.read_csv(H+'gaia.csv').set_index('row').loc[row];g=dict(P=z.P,T0=z.T0,ph=z.phase,Pg=z.P_gaia,sP=z.err_P if z.err_P>0 else None,e=z.e,se=z.err_e,ec=np.pi/2*(z.phase-.5) if z.phase==z.phase else None);s=S(row,g=g,floor=float(os.environ.get('FLOOR',.01)));lo,hi=(float(sys.argv[2]),float(sys.argv[3])) if len(sys.argv)>3 else (5*z.P,60*z.P);N=int(sys.argv[4]) if len(sys.argv)>4 else 1500
    c,nd,r=line(s);print(row,'steady clock: chi2 %.1f for %d free; left over (h)'%(c,nd),np.round(r,2).tolist());O=scan(s,lo,hi,N);D=[]
    for P3,c,x in O: f=s.chi(x,True);print('%6.0f d  chi2 %8.1f (times %.1f)  P3 %.0f m3/pair %.2f e %.3f w %.0f e3 %.2f lean %.0f | left (h) %s'%(P3,c,f[0],np.exp(x[5]),np.exp(x[4]),np.hypot(x[2],x[3]),np.degrees(np.arctan2(x[3],x[2])),np.hypot(x[7],x[8]),np.degrees(np.arccos(np.cos(x[10])*np.sqrt(1-x[9]**2))),np.round(f[2]*24,2).tolist()),flush=True);D.append([P3,c,f[0],*x])
    pd.DataFrame(D,columns=['step','chi2','chi2_times']+NM).round(6).to_csv(H+f'pull-{row}.csv',index=False)
