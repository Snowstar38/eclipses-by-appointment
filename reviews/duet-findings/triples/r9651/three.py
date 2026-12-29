"""R9651 (TIC 235947601): two stars and a third followed by gravity (rebound), on DR4's period and shape for the wide orbit, against eclipses.csv.
  python3 three.py fit 60 -> solutions.json  (3 min) ; python3 three.py seasons > seasons-output.txt     years in which the pair eclipses, 2006-2055"""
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
d=pd.read_csv(H+'eclipses.csv').sort_values('btjd');d=d[(d.derr<.0055)&(d.derr>0)&(d.depth>-.02)];P=18.7682543;T0=1800.;TC=1990.784-11*P
kn=list(zip(d.kind.astype(int),d.btjd));Y=d.btjd.values;S=np.hypot(d.err.values*1.2,.0015);tm=d.err.values<1;D=d.depth.values;DS=np.hypot(d.derr.values,.0015)+0*D;KD=d.kind.values
# P1,tc,k,h,i1,lnP2,tp,e2,w2,i2,O2,M,qB,mC,R1,R2/R1,f1,f2
def full(q): return [q[0],q[1],q[2],q[3],q[4],np.exp(q[5]),q[6],q[7],q[8],q[9],q[10],q[11]/(1+q[12]),q[11]*q[12]/(1+q[12]),q[13]]
def lens(d_,a,b):
    d_=np.maximum(d_,1e-9);o=np.where(d_<=abs(a-b),np.pi*min(a,b)**2,0.);m=(d_>abs(a-b))&(d_<a+b);x=d_[m]
    A=a*a*np.arccos(np.clip((x*x+a*a-b*b)/(2*x*a),-1,1))+b*b*np.arccos(np.clip((x*x+b*b-a*a)/(2*x*b),-1,1))-.5*np.sqrt(np.maximum(0,(-x+a+b)*(x+a-b)*(x-a+b)*(x+a+b)));o[m]=A;return o
def dep(q,sep): L=lens(sep/.00465047,q[14],q[14]*q[15])/np.pi;return np.where(KD==0,q[16],q[17])*L
def res(q,raw=False):
    try: o=times(full(q),kn,T0)
    except Exception: return np.full(tm.sum()+len(D)+10,50.)
    r=((Y-o[:,0])/S)[tm];r=np.sign(r)*np.sqrt(2*16*(np.sqrt(1+r*r/16)-1));z=(D-dep(q,o[:,1]))/DS;z=np.sign(z)*np.sqrt(2*16*(np.sqrt(1+z*z/16)-1))
    if raw: return r,z,o
    return np.r_[r,z,(q[11]-2)/.5,(q[12]-.85)/.12,(q[13]-.8)/1.,(q[14]-1.05)/.15,(q[15]-.85)/.12,(q[14]*(1+q[15])-1.95)/.2,(q[2]-.007)/.006,q[3]/.25,(np.exp(q[5])-301)/3,(q[7]-.11)/.06]
LO=[18.5,TC-.3,-.1,-.4,1.2,np.log(280),1400,0,-20,.2,-20,.8,.4,.02,.5,.4,0,0];HI=[19.0,TC+.3,.1,.4,1.94,np.log(320),2300,.85,20,np.pi-.2,20,4,1.3,5,2.,1.3,.6,.6]
SC=[.003,.01,.005,.03,.01,.01,10,.05,.3,.2,.2,.3,.05,.3,.05,.05,.02,.02]
def run(a):
    s,p2=a;g=np.random.default_rng(s);q=np.array([P,TC,.007,g.normal(0,.1),np.pi/2-g.uniform(0,.05),np.log(p2*g.uniform(.98,1.02)),1650+g.uniform(0,1)*p2,g.uniform(.05,.2),g.uniform(-3.1,3.1),np.pi/2+g.uniform(-1.1,1.1),g.uniform(-1.2,1.2),2,.85,g.uniform(.3,1.4),1.05,.85,.08,.035])
    f=lambda x:res(np.r_[x,q[2:]])
    z=least_squares(f,q[:2],x_scale=SC[:2],max_nfev=6,diff_step=1e-6);q[:2]=np.clip(z.x,np.array(LO[:2])+1e-5,np.array(HI[:2])-1e-5)
    z=least_squares(res,q,x_scale=SC,bounds=(LO,HI),max_nfev=45);return 2*z.cost,z.x.tolist()
def do_fit():
    J=[(i,(301,301,301)[i%3]) for i in range(int(sys.argv[2]))]
    with Pool(4) as p:
        O=[]
        for r in p.imap_unordered(run,J):
            O.append(r);json.dump(sorted(O),open(H+'solutions.json','w'));print(round(r[0]),'P2 %.1f'%np.exp(r[1][5]),np.round(r[1],3).tolist(),flush=True)
def do_seasons():
    O=json.load(open(H+os.environ.get('SOL','solutions.json')));print(len(O),[round(o[0]) for o in O])
    for c,q in O[:60:1]:
        if c>O[0][0]+14: break
        n=np.arange(-250,760);g=[(0,TC+x*P) for x in n];o=times(full(q),g,T0);b=o[:,1]/.00465047;R=q[14]*(1+q[15]);on=b<R;yr=2014.94+(TC+n*P)/365.25
        w=[];st=None
        for i in range(len(n)):
            if on[i] and st is None: st=yr[i]
            if not on[i] and st is not None: w.append((round(float(st),1),round(float(yr[i-1]),1)));st=None
        co=np.cos(q[4])*np.cos(q[9])+np.sin(q[4])*np.sin(q[9])*np.cos(q[10])
        print(round(c,1),'mC/M %.2f lean %.0f i2 %.0f P2 %.1f'%(q[13]/q[11],np.degrees(np.arccos(co)),np.degrees(q[9]),np.exp(q[5])),w)
if __name__=='__main__': globals()['do_'+sys.argv[1]](  )
