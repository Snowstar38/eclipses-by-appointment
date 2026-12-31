"""R5081 (TIC 616596998): two like stars, 1.2428 d round, go behind a bigger star once in 191 d.  Geometry only: every length is in radii of the big star, the wave of light that keeps the pair's period may belong to either star of the pair, a floor of nine linear terms a window.
python3 light.py first if light.npz is to be made anew.   python3 passages.py 0 16 > passages-output.txt (12 min on 4 cores)   -> fits.json"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,numpy as np
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';Z=np.load(H+'light.npz');P2=2*.6213766;T0=3184.86252
def load(s,lo,hi,B):
    t,y,ok=(Z[f'{s}{k}'].astype(k!='ok' and float or bool) for k in('t','y','ok'));i=ok&(t>lo)&(t<hi);return t[i],y[i]
def data(B=30):
    D=[]
    for s,tc,wd in((3,1389.75,1.75),(106,4255.86,(1.0,2.2))):
        a,b=(wd,wd) if np.isscalar(wd) else wd;t,y=load(s,tc-a,tc+b,B);D.append([s,t,y,tc])
    for s,lo,hi in((106,4256.6,4262),(107,4266,4271)):
        t,y=load(s,lo,hi,B);D.append([s+.5,t,y,None])
    for d in D:
        d.append(1.48*np.median(abs(np.diff(d[2],2)))/6**.5);t=d[1];w=2*np.pi*t/P2;x=t-t.mean();A=np.c_[np.ones(len(t)),x,x*x,np.sin(w),np.cos(w),np.sin(2*w),np.cos(2*w),x*np.sin(w),x*np.cos(w)];d.append(np.linalg.qr(A)[0])
    return D
def ov(d,r,R):   # share of a disc of radius r hidden by a disc of radius R at distance d
    d=np.maximum(d,1e-9);out=np.zeros_like(d);f=d<=abs(R-r);out[f]=min(1,(R/r)**2);p=(d<R+r)&~f;x=d[p]
    a=np.arccos(np.clip((x*x+r*r-R*R)/(2*x*r),-1,1));b=np.arccos(np.clip((x*x+R*R-r*r)/(2*x*R),-1,1));out[p]=(r*r*(a-np.sin(2*a)/2)+R*R*(b-np.sin(2*b)/2))/(np.pi*r*r);return out
NM='tc3 tc106 v b a cosi node ma ra rb fa fb d3 d106 sh'.split()   # v R1/d, b R1, a inner separation R1, node sky angle of the pair's line of nodes, ma share of the weight in star a, radii, light shares, pair's clock (d) in 2018 and 2026
LO=np.array([1389.5,4255.7,1.2,0,.6,-.45,-3.2,.42,.03,.03,.004,.004,-.03,-.03,0]);HI=np.array([1390.0,4256.1,14,1.3,4,.45,3.2,.58,.6,.6,.02,.02,.03,.03,1])
def drop(p,s,t):
    q=dict(zip(NM,p));early=s<50;f=2*np.pi*(t-T0-(q['d3'] if early else q['d106']))/P2;tc=q['tc3'] if early else q['tc106']
    X=q['a']*np.sin(f);Z=-q['a']*np.cos(f);Y=Z*q['cosi'];d=np.hypot(X,Y)     # b minus a, Z>0 nearer us; at T0 star b is ... behind
    va=1-np.where(Z>0,ov(d,q['ra'],q['rb']),0);vb=1-np.where(Z<0,ov(d,q['rb'],q['ra']),0);c,n=np.cos(q['node']),np.sin(q['node']);x,y=X*c-Y*n,X*n+Y*c
    if s in(3,106):
        xc=q['v']*(t-tc);ma=q['ma'];da=np.hypot(xc-(1-ma)*x,q['b']-(1-ma)*y);db=np.hypot(xc+ma*x,q['b']+ma*y);va=va*(1-ov(da,q['ra'],1.));vb=vb*(1-ov(db,q['rb'],1.))
    return q['fa']*(1-va)+q['fb']*(1-vb),1-va,1-vb
def chi(p,D,full=False):
    c=0;O=[]
    for s,t,y,tc,e,Q in D:
        n=len(t);m,ha,hb=(z.reshape(3,n).mean(0) for z in drop(p,s,np.concatenate([t-.0075,t,t+.0075])));w=2*np.pi*t/P2;x=t-t.mean();g=1-p[14]*ha-(1-p[14])*hb
        A=np.c_[np.ones(n),x*4,x*x*4,np.sin(w)*g,np.cos(w)*g,np.sin(2*w)*g,np.cos(2*w)*g,x*np.sin(w)*g,x*np.cos(w)*g];z=y+m;B=A@np.linalg.solve(A.T@A+1e-9*np.eye(9),A.T@z);r=(z-B)/e;u=abs(r);c+=np.where(u<5,r*r,10*u-25).sum();O.append((s,t,y,B,m,e,(r*r).sum()))
    return (c,O) if full else c
def de(seed,n=60,G=700):
    D=data();r=np.random.default_rng(seed);X=LO+(HI-LO)*r.random((n,len(LO)));C=np.array([chi(x,D) for x in X])
    for g in range(G):
        F=r.uniform(.4,.9)
        for i in range(n):
            a,b=r.choice(n,2,replace=False);u=X[i]+F*(X[C.argmin()]-X[i])*(r.random()<.5)+F*(X[a]-X[b]);u=np.where(r.random(len(u))<.8,u,X[i]);u=np.where((u<LO)|(u>HI),X[i],u);c=chi(u,D)
            if c<C[i]: X[i],C[i]=u,c
        if np.ptp(C)<.5: break
    return C.min(),X[C.argmin()].tolist()
if __name__=='__main__':
    D=data();print([(d[0],len(d[1]),d[4]) for d in D])
    with Pool(4) as p: R=sorted(p.map(de,range(int(sys.argv[1]),int(sys.argv[2])),chunksize=1),key=lambda x:x[0])
    for c,x in R: print(round(c,1),dict(zip(NM,np.round(x,3))))
    json.dump(R,open(H+'fits.json','w'))
