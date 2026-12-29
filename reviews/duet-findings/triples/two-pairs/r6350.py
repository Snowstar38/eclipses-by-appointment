"""TIC 265143271 (R6350, G 12.4): both pairs of this four-star system eclipse.  The extra dips first read as a 2.960-d pair are the two eclipses of the bright star's own 8.879-d orbit, a third of a turn apart (Gaia DR4: SB1SB1, 8.8790 d and 766.5 d; Orbital 779.9 d).
1 the 1.5786-d pair's clock on Gaia's 779.9-d orbit (light travel); 2 its fold divided out, times and depths of the 8.879-d eclipses; 3 three-body runs: do the 8.879-d eclipses move as the other pair's pull asks?  Only the 8.879-d orbit's period, date and shape are free there; the wide orbit is Gaia's, the masses those of step 1.
That the wide companion is the 1.58-d pair was published on 2026-12-28 by M. Brochin (github macrogrants/skydex); the eclipses of the 8.879-d pair are new here.
python3 reviews/duet-findings/triples/two-pairs/r6350.py > reviews/duet-findings/triples/two-pairs/r6350-output.txt   (1 min; QLP light by ../pull/pull.py fetch)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,math,pickle,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'..',H+'../compact',H+'../pull']
import pull,a73_photodyn as A
from pull import times
from scipy.optimize import least_squares
from multiprocessing import Pool
D=pull.light({265143271})[265143271];R_AU=499.005/86400
def delay(t,P,Tp,e,w):
    M=2*np.pi*(t-Tp)/P;E=M+e*np.sin(M)
    for _ in range(12):E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    f=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return (1-e*np.cos(E))*np.sin(f+w)
def judge(R,orb,name,two=None):
    """robust fits; orb=(P,Tp,e,w); two: second kind of eclipse with its own zero"""
    n,t,e=R[:,1],R[:,2],np.hypot(R[:,3],.3/1440);Z=[np.ones(len(n)),n]+([two.astype(float)] if two is not None else []);l=delay(t,*orb)*499.005/86400;w=np.ones(len(n))
    for it in range(6):
        out=[]
        for X in(np.c_[tuple(Z)],np.c_[tuple(Z+[l])]):
            W=w/e;c=np.linalg.lstsq(X*W[:,None],t*W,rcond=None)[0];r=(t-X@c)/e;out.append((c,r,X))
        r=out[1][1];w=1/np.sqrt(1+(r/3)**2)
    s=max(1,1.48*np.median(abs(out[1][1])));C=np.linalg.inv((out[1][2]*(w/e)[:,None]).T@(out[1][2]*(w/e)[:,None]));print(name,len(n),'chi2 line %.0f orbit %.0f'%(((w*out[0][1])**2).sum(),((w*out[1][1])**2).sum()),'a sin i %.3f +- %.3f au'%(out[1][0][-1],s*C[-1,-1]**.5),'P %.7f'%out[1][0][1],'rms %.2f min'%(1440*1.48*np.median(abs(out[1][1]*e))));return out[1][0],s*C[-1,-1]**.5
P1,T1=1.5786424,3114.93109;orb=(779.932,1113.28,.427504,np.radians(229.64));PB,TB=8.8792,3114.6717+2*2.95973
# clean light: pair 1's fold (with its own delay) divided out, eclipses included
C2={}
for s,(T,y) in sorted(D.items()):
    o=np.isfinite(y)&(y>0);T,y=T[o],y[o]/np.median(y[o]);dl=-1.587*499/86400*delay(T,*orb);p=((T-dl-T1)/P1)%1
    q=abs((T-TB)/PB-np.round((T-TB)/PB))*PB<.16;q|=abs((T-TB)/PB+2/3-np.round((T-TB)/PB+2/3))*PB<.16
    pp=(p+.5)%1-.5;b2=(abs(pp)*P1<.08)|(abs(abs(pp)-.5)*P1<.08)
    k=~q&~b2;tr=np.array([np.median(y[k&(abs(T-x)<.4)]) if (k&(abs(T-x)<.4)).sum()>9 else np.nan for x in T]);g=y/tr;g[~np.isfinite(g)]=np.nan
    b=(p*160).astype(int);kk=~q&np.isfinite(g);M=np.array([np.median(g[kk&((np.minimum(abs(b-j),160-abs(b-j)))<=(1 if s<56 else 0))]) if (kk&((np.minimum(abs(b-j),160-abs(b-j)))<=(1 if s<56 else 0))).sum()>2 else np.nan for j in range(160)]);v=np.isfinite(M);M=np.interp(np.arange(160),np.flatnonzero(v),M[v]);z=g/np.interp(p*160-.5,np.arange(-1,161),np.r_[M[-1],M,M[0]]);m=np.isfinite(z);C2[s]=(T[m],z[m])
R,p=times(C2,PB,TB,.085,[]);S,ps=times(C2,PB,TB+PB/3,.085,[])
TB_=TB
T0=2700.;HH=PB/20;A.T0R=T0
obs=np.r_[np.c_[R[:,1],R[:,2],np.hypot(R[:,3],.8/1440),0*R[:,1]],np.c_[S[:,1],S[:,2],np.hypot(S[:,3],.8/1440),0*S[:,1]+1]];SW=0
def conj(p):
    """times when star 1 and 2 line up: (kind0: star 2 in front ; kind1: behind)"""
    x,v,m=A.state(p,False);F=A.track(x,v,m,HH,int(1220/HH)+3);B=A.track(x,v,m,-HH,int(1080/HH)+3);X=np.r_[B[0][:0:-1],F[0]];V=np.r_[B[1][:0:-1],F[1]];t=T0+HH*(np.arange(len(X))-len(B[0])+1);d=X[:,1]-X[:,0];w=V[:,1]-V[:,0];z=np.flatnonzero(d[1:,0]*d[:-1,0]<0);o=[]
    for i in z:
        a,b,va,vb=d[i,0],d[i+1,0],w[i,0]*HH,w[i+1,0]*HH;u=a/(a-b)
        for _ in range(6):
            h=(2*u**3-3*u*u+1)*a+(u**3-2*u*u+u)*va+(3*u*u-2*u**3)*b+(u**3-u*u)*vb;g=(6*u*u-6*u)*(a-b)+(3*u*u-4*u+1)*va+(3*u*u-2*u)*vb;u-=h/g
        zz=d[i,2]*(1-u)+d[i+1,2]*u;c=(X[i,0,2]*m[0]+X[i,1,2]*m[1])/(m[0]+m[1]);o.append((t[i]+u*HH+c/A.CD,0 if zz<0 else 1,abs(((2*u**3-3*u*u+1)*d[i,1]+(3*u*u-2*u**3)*d[i+1,1]+(u**3-2*u*u+u)*w[i,1]*HH+(u**3-u*u)*w[i+1,1]*HH))/A.RS))
    return np.array(o)
def full(q,G):
    # q: P1,T1,h1,k1,i1,dO ; outer fixed G=(P2,Tc2,h2,k2,i2,m3,M1,M2)
    return np.array([q[0],q[1],q[2],q[3],q[4],G[0],G[1],G[2],G[3],G[4],q[5],G[5],G[6],G[7]])
SW=0
def match(o):
    r=np.empty(len(obs))
    for i,(n,t,e,k) in enumerate(obs):
        c=o[o[:,1]==(k if not SW else 1-k)][:,0];r[i]=(c[np.argmin(abs(c-t))]-t)/e
    return np.clip(r,-30,30)

def G_(m3,M1,M2,i=96.56,P=779.93,Tp=1113.28,e=.4275,w=49.64):
    w=math.radians(w);nu=1.5*math.pi-w;E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));M=E-e*math.sin(E);Tc=Tp+M*P/2/math.pi;Tc+=P*round((T0-Tc)/P);return P,Tc,e*math.cos(w),e*math.sin(w),i,m3,M1,M2
def run(a):
    global SW
    SW,m3,M1,M2,dO,i1,fr=a;G=G_(m3,M1,M2);t0=2368.838+PB*37 if SW else 2365.885+PB*38   # deep near T0
    dt=[r for r in R if True];TT=R[np.argmin(abs(R[:,2]-T0))];ST=S[np.argmin(abs(S[:,2]-T0))];Tn=(ST if SW else TT);T1=Tn[2]+PB*round((T0-Tn[2])/PB)
    def f(v):
        try: r=match(conj(full([v[0],v[1],v[2],v[3],i1,dO],G)))
        except Exception: return np.full(len(obs)+2,30.)
        e=math.hypot(v[2],v[3]);return np.r_[r,(e-.281)/.03,((math.degrees(math.atan2(v[3],v[2]))-6.345+180)%360-180)/15]
    b=None
    for dp in(-.012,-.004,.004,.012):
        r=least_squares(f,[PB+dp,T1,.28,.03],x_scale=[.0005,.01,.02,.02],max_nfev=14,diff_step=1e-6)
        if b is None or r.cost<b.cost:b=r
    o=conj(full([*b.x[:4],i1,dO],G));k=lambda q:[round(float(np.median(o[(o[:,1]==q)&(abs(o[:,0]-t)<9)][:,2])),2) for t in(1665,2046,2375,3125,3854)]
    return 2*b.cost,a,b.x.round(5).tolist(),k(0),k(1)
if __name__=='__main__':
    a,_=times(D,P1,T1,.07,[(PB,TB,.11,0),(PB,TB,.11,1/3)]);b,_=times(D,P1,T1,.07,[(PB,TB,.11,0),(PB,TB,.11,1/3)],.5);c,e=judge(np.r_[a,b],orb,'1.579-d pair:',np.r_[np.zeros(len(a)),np.ones(len(b))])
    ap=abs(c[-1])/math.sin(math.radians(96.56));ph=1.39796/1.62407;yr=779.932/365.25;print('orbit of the 1.58-d pair %.3f au, of the light %.3f au: together at least %.2f Msun, the bright star and its partner at least %.2f, the 1.58-d pair at least %.2f'%(ap,ph,(ap+ph)**3/yr**2,ap*(ap+ph)**2/yr**2,ph*(ap+ph)**2/yr**2))
    for n,x in(('deep',R),('shallow',S)): print('8.879 d,',n,'eclipses: sector, BTJD, error min, depth');print(np.c_[x[:,0],x[:,2].round(4),(x[:,3]*1440).round(1),x[:,4].round(4)])
    print('deep eclipses by season:',[(s,round(float(np.average(R[np.isin(R[:,0],s)][:,4])),4)) for s in((13,),(27,),(39,),(66,67),(93,94))])
    judge(R,orb,'8.879 d, deep, light travel only:');judge(S,orb,'8.879 d, shallow, light travel only:')
    print('three-body runs (mass of the 1.58-d pair, of the two of the 8.879-d pair, turn of the node, tilt; 180: turning backwards): chi2 of',len(obs),'times')
    with Pool(4) as p: L=sorted(p.map(run,[(0,m3,M1,M2,dO,88.5,0) for m3,M1,M2 in((.02,1.3,.82),(1.14,1.3,.82),(1.5,1.4,1.0)) for dO in(0,25,180)],chunksize=1),key=lambda z:z[0])
    for l in L: print('  %.1f'%l[0],l[1][1:6],'P T e cos w, e sin w',l[2])
