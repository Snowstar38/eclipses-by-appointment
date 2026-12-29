"""R8974 (TIC 277981491): two stars and a third followed by gravity (rebound), against 266 eclipse times (times.csv).
  python3 three.py fit N      N random starts -> starts.json          (24: 5 min on 4 cores)
  python3 three.py polish     the best of them carried on -> solutions.json
  python3 three.py profile    the third star's weight held at five values; and fits that saw only 2018-2021 -> profile.json, profile-output.txt
  python3 three.py forecast   winter 2026/27 -> forecast-output.txt"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,numpy as np,pandas as pd,rebound;from scipy.optimize import least_squares;from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/'
G=2.959122082855911e-4;CC=173.1446
def times(p,kn,t0):
    """p: P1,tc,ecosw,esinw,i1,P2,tp2,e2,w2,i2,O2,MA,MB,MC ; kn list of (kind,guess time) sorted; returns times (light time in), sky separation /AU"""
    P1,tc,k,h,i1,P2,tp,e2,w2,i2,O2,MA,MB,MC=p;e=np.hypot(k,h);w=np.arctan2(h,k)
    # star B relative to A; w of A's orbit; primary (A behind) at true anomaly pi/2-w
    v=np.pi/2-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2));tp1=tc-(E-e*np.sin(E))*P1/2/np.pi
    M=MA+MB;a=(G*M*P1**2/4/np.pi**2)**(1/3);a2=(G*(M+MC)*P2**2/4/np.pi**2)**(1/3);o=np.empty((len(kn),2))
    for sg in(-1,1):
        s=rebound.Simulation();s.G=G;s.add(m=MA);s.add(m=MB,a=a,e=e,omega=w+np.pi,inc=i1,Omega=0,M=2*np.pi*(t0-tp1)/P1);s.add(m=MC,a=a2,e=e2,omega=w2+np.pi,inc=i2,Omega=O2,M=2*np.pi*(t0-tp)/P2);s.move_to_com();s.t=t0
        idx=[j for j in range(len(kn)) if (kn[j][1]>t0)==(sg>0)];idx.sort(key=lambda j:sg*kn[j][1])
        for j in idx:
            kd,g=kn[j];s.integrate(g);q=s.copy();t=g
            for it in range(4):
                A,B=q.particles[0],q.particles[1];x,y,vx,vy=B.x-A.x,B.y-A.y,B.vx-A.vx,B.vy-A.vy;d=-(x*vx+y*vy)/(vx*vx+vy*vy)
                d=np.clip(d,-.3,.3);t+=d
                if abs(d)<1e-6: break
                q.integrate(t)
            A,B=q.particles[0],q.particles[1];L=A if A.z>B.z else B    # z away from us: the hidden star
            o[j]=t+L.z/CC,np.hypot(A.x-B.x,A.y-B.y)
    return o
d=pd.read_csv(H+'times.csv').sort_values('btjd');T0=2300.;N0=114
kn=list(zip(d.kind.astype(int),d.btjd));Y=d.btjd.values;S=np.hypot(d.err.values*1.3,.0008);TC=1657.16513+N0*5.6193694
def full(q): # P1,tc,k,h,i1,lnP2,tp,e2,w2,i2,O2,M(pair),qB,mC
    return [q[0],q[1],q[2],q[3],q[4],np.exp(q[5]),q[6],q[7],q[8],q[9],q[10],q[11]/(1+q[12]),q[11]*q[12]/(1+q[12]),q[13]]
def res(q,raw=False):
    try: o=times(full(q),kn,T0)
    except Exception: return np.full(len(Y)+4,50.)
    r=(Y-o[:,0])/S
    if raw: return r,o
    return np.r_[np.sign(r)*np.sqrt(2*16*(np.sqrt(1+r*r/16)-1)),(q[11]-2)/.5,(q[12]-1)/.1,(q[13]-1)/1.5,(q[4]-np.pi/2)/.05]
LO=[5.60,TC-.2,-.05,-.3,1.3,np.log(224),2100,0,-20,.3,-20,.8,.5,.02];HI=[5.64,TC+.2,.05,.3,1.75,np.log(237),2600,.9,20,np.pi-.3,20,4,1.5,6.]
SC=[.001,.005,.003,.03,.02,.003,5,.05,.3,.2,.2,.3,.05,.3]
def one(s):
    g=np.random.default_rng(s);q=[5.6194,TC,g.normal(0,.003),g.normal(0,.03),np.pi/2-.02,np.log(230.5),2340+g.uniform(-15,15),g.uniform(.3,.6),g.uniform(-3.1,3.1),np.pi/2+g.uniform(-.7,.7),g.uniform(-.7,.7),2,1,g.uniform(.4,1.5)]
    if s%4==3: q[10]+=np.pi
    # linear part first: let P1,tc settle
    f=lambda x:res(np.r_[x,q[2:]]);z=least_squares(f,q[:2],x_scale=SC[:2],max_nfev=8,diff_step=1e-6);q[:2]=z.x
    z=least_squares(res,np.clip(q,np.array(LO)+1e-6,np.array(HI)-1e-6),x_scale=SC,bounds=(LO,HI),max_nfev=40);return 2*z.cost,z.x.tolist()
def do_fit():
    n=int(sys.argv[2])
    with Pool(4) as p:
        O=[]
        for r in p.imap_unordered(one,range(n)):
            O.append(r);json.dump(sorted(O),open(H+'starts.json','w'));print(round(r[0]),np.round(r[1],3).tolist(),flush=True)
def pol(a):
    q,fixi=a;q=np.array(q);fr=[i for i in range(14) if not(fixi is not None and i==9)]
    if fixi is not None: q[9]=fixi
    def f(x): y=q.copy();y[fr]=x;return res(y)
    z=least_squares(f,q[fr],x_scale=np.array(SC)[fr],bounds=(np.array(LO)[fr],np.array(HI)[fr]),max_nfev=70);y=q.copy();y[fr]=z.x;return 2*z.cost,y.tolist()
def do_polish():
    O=json.load(open(H+'starts.json'));q=O[0][1];J=[(o[1],None) for o in O[:8]]
    with Pool(4) as p:
        R=[]
        for r in p.imap_unordered(pol,J): R.append(r);json.dump(sorted(R),open(H+'solutions.json','w'));print(round(r[0],1),np.round(r[1],4).tolist(),flush=True)
def job(a):
    global kn,Y,S
    KK,YY,SS=kn,Y,S
    kind,q,mc=a;q=np.array(q);fr=[i for i in range(14) if not(kind=='mc' and i in(11,13))]
    if kind=='mc': q[13]=mc;q[11]=2.
    if kind=='hold':
        u=d.btjd.values<2500;kn=[k for k,v in zip(kn,u) if v];Y=Y[u];S=S[u]
    def f(x): y=q.copy();y[fr]=x;return res(y)
    z=least_squares(f,q[fr],x_scale=np.array(SC)[fr],bounds=(np.array(LO)[fr],np.array(HI)[fr]),max_nfev=45);y=q.copy();y[fr]=z.x;ex=None
    if kind=='hold':
        kn,Y,S=KK,YY,SS;r,o=res(y,True);m=(Y-o[:,0])[~u]*1440;ex=[float(np.median(m)),float(np.std(m)),float((r[~u]**2).sum()),int((~u).sum())]
    return kind,mc,2*z.cost,y.tolist(),ex
def do_profile():
    P0=json.load(open(H+'solutions.json'))
    g=np.random.default_rng(1);F=json.load(open(H+'starts.json'));J=[('hold',o[1],0) for o in F[3:7]]+[('mc',o[1],m) for o in P0[:3] for m in(.7,.95,1.2,1.5,1.9)]
    with Pool(4) as p:
        R=[]
        for r in p.imap_unordered(job,J): R.append(r);json.dump(R,open(H+'profile.json','w'));print(r[0],r[1],round(r[2],1),np.round(r[3],3).tolist(),r[4],flush=True)
def do_forecast():
    from astropy.time import Time
    R=[r for r in json.load(open(H+'profile.json')) if r[0]=='mc' and r[2]<226];Q=[r[3] for r in R]+[r[1] for r in json.load(open(H+'solutions.json')) if r[0]<229]
    t0=4370.;K=[]
    for q in Q:
        n0=int((t0-TC)/5.6193694)*1;g=[(k,TC+(n+k/2)*5.6193694) for n in range(n0,n0+14) for k in(0,1)];o=times(full(q),g,T0)[:,0];K.append((o-[x[1] for x in g])*1440)
    K=np.array(K);
    for j,(k,x) in enumerate(g): 
        t=x+K[:,j].mean()/1440;print('primary' if k==0 else 'secondary',Time(t+2457000,format='jd').iso[:16],'BTJD %.3f'%t,'off the straight clock %+.0f min, spread %.0f..%.0f'%(K[:,j].mean(),K[:,j].min(),K[:,j].max()))
    print(len(Q),'solutions; next close passes BTJD',[round(q[6]+9*np.exp(q[5]),1) for q in Q])
if __name__=='__main__': globals()['do_'+sys.argv[1]]()
