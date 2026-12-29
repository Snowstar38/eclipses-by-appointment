"""R10405 (TIC 356014478): the 63 best points of the house's clock (reviews/2026-12-29-fainter-pairs/curves/clock-points.csv, each a half-sector's mean) against two stars and a third under gravity (rebound).
  python3 three.py fit 20 ; python3 three.py polish > polish-output.txt        (4 min on 4 cores)    -> starts.json, solutions.json"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,re,numpy as np,pandas as pd,rebound;from scipy.optimize import least_squares;from multiprocessing import Pool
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
c=pd.read_csv(H+'../../../2026-12-29-fainter-pairs/curves/clock-points.csv');c=c[(c.tic==356014478)&(c.err_min<9)];P,T=4.7656645,2839.28997;n=np.round((c.btjd-T)/P)
d=pd.DataFrame(dict(kind=0,n=n.astype(int),btjd=(T+n*P+c.shift_min/1440).round(5),err=(c.err_min/1440).round(5)))
d=d.sort_values('btjd');T0=2700.;N0=-29
kn=list(zip(d.kind.astype(int),d.btjd));Y=d.btjd.values;S=np.hypot(d.err.values*1.3,.0008);TC=2839.28997+N0*4.7656645
def full(q): # P1,tc,k,h,i1,lnP2,tp,e2,w2,i2,O2,M(pair),qB,mC
    return [q[0],q[1],q[2],q[3],q[4],np.exp(q[5]),q[6],q[7],q[8],q[9],q[10],q[11]/(1+q[12]),q[11]*q[12]/(1+q[12]),q[13]]
def res(q,raw=False):
    try: o=times(full(q),kn,T0)
    except Exception: return np.full(len(Y)+4,50.)
    r=(Y-o[:,0])/S
    if raw: return r,o
    return np.r_[np.sign(r)*np.sqrt(2*16*(np.sqrt(1+r*r/16)-1)),(q[11]-2)/.5,(q[12]-1)/.1,(q[13]-1)/1.5,(q[4]-np.pi/2)/.05]
LO=[4.74,TC-.2,-.05,-.3,1.3,np.log(300),2300,0,-20,.3,-20,.8,.5,.02];HI=[4.79,TC+.2,.05,.3,1.75,np.log(700),3500,.9,20,np.pi-.3,20,4,1.5,6.]
SC=[.001,.005,.003,.03,.02,.003,5,.05,.3,.2,.2,.3,.05,.3]
def one(s):
    g=np.random.default_rng(s);q=[4.76566,TC,g.normal(0,.003),g.normal(0,.03),np.pi/2-.02,np.log((330,660)[s%2]),2700+g.uniform(0,330),g.uniform(.02,.5),g.uniform(-3.1,3.1),np.pi/2+g.uniform(-1.,1.),g.uniform(-1.,1.),2,1,g.uniform(.4,1.5)]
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
def job(a):
    q,v=a;q=np.array(q);fr=[i for i in range(14) if not(v and i in(11,13))]
    if v: q[11]=2.;q[13]=v
    def f(x): y=q.copy();y[fr]=x;return res(y)
    z=least_squares(f,q[fr],x_scale=np.array(SC)[fr],bounds=(np.array(LO)[fr],np.array(HI)[fr]),max_nfev=50);y=q.copy();y[fr]=z.x;return 2*z.cost,y.tolist(),v
def do_polish():
    O=json.load(open(H+'starts.json'));J=[(o[1],0) for o in O[:4]]+[(O[0][1],v) for v in(.8,1.4,2.4,4.)]
    with Pool(4) as p:
        R=[]
        for r in p.imap_unordered(job,J): R.append(r);json.dump(sorted(R,key=lambda r:r[0]),open(H+'solutions.json','w'));q=r[1];c=np.cos(q[4])*np.cos(q[9])+np.sin(q[4])*np.sin(q[9])*np.cos(q[10]);print(r[2],round(r[0],1),'P2 %.1f lean %.1f ratio %.2f'%(np.exp(q[5]),np.degrees(np.arccos(c)),q[13]/q[11]),np.round(q,3).tolist(),flush=True)
if __name__=='__main__': globals()['do_'+sys.argv[1]]()
