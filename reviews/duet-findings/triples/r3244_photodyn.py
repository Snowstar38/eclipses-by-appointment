"""R3244 with its third star's transits in the fit: the joint objective of r3244_joint_leaveout.py (22 primary times, four durations, four secondary offsets, Gaia DR4's astrometric elements) plus the light of sector 69's third-star transit
(BTJD 3186.4-3188.1) and sector 95's ingress (3893.5-3894.5), unflagged QLP SAP flux in 15-min bins, each on its own quadratic baseline. The third star is a dark disc of free radius k R1 crossing a limb-darkened primary (0.35, 0.2; R1 0.0841 of the pair's orbit) on the
three-body tracks; the light's errors are the bins' scatter with a 0.8-ppt floor. M1 1.2 Msun as there.  The second fit leaves sector 95's light out and predicts it. --continue starts from the last result (NF sets the evaluations).  Sector 1's transit falls in flagged light and is left as a check.
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_photodyn.py > reviews/duet-findings/triples/r3244-photodyn-output.txt     Writes r3244-photodyn.json."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,math,numpy as np
from multiprocessing import Pool
from scipy.optimize import least_squares
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import r3244_transits as RT
RP,N,B,C,R1A=RT.RP,RT.N,RT.B,RT.C,RT.R1A;JL=RP.JL;U1,U2=.35,.2;NF=int(os.environ.get('NF',60))
rr=(np.arange(24)+.5)/24;pp=np.linspace(0,2*np.pi,48,endpoint=False)+.03;GX=np.outer(rr,np.cos(pp)).ravel();GY=np.outer(rr,np.sin(pp)).ravel();mu=np.sqrt(1-rr**2);GW=np.repeat(rr*(1-U1*(1-mu)-U2*(1-mu)**2),48);GW/=GW.sum()
def lost(x,y,k):
    d=np.sqrt((GX[None]-x[:,None])**2+(GY[None]-y[:,None])**2);return (np.clip((k-d)/.05+.5,0,1)*GW).sum(1)
def bins():
    D=RT.light();O={}
    for s,(a,b) in {69:(3186.4,3188.1),95:(3893.5,3894.5)}.items():
        t,f,q=D[s];i=(q==0)&(t>a)&(t<b);t,f=t[i],f[i];j=np.floor(t*96).astype(int);u=np.unique(j);O[s]=(np.array([t[j==v].mean() for v in u]),np.array([np.median(f[j==v]) for v in u]))
    return O
L=bins();S0=1e-3
def track(q,T):
    A=(N.G*(N.M1+N.M2)*N.P0**2/(4*math.pi**2))**(1/3);R1=R1A*A;sim=B['build'](list(q[:12]));X=[]
    for t in T: sim.integrate(t+.0);a,b,c=sim.particles[:3];X.append(((c.x-a.x)/R1,(c.y-a.y)/R1,(b.x-a.x)/R1,(b.y-a.y)/R1,b.z-a.z,a.z))
    return np.array(X)
def lightres(q,s,full=False):
    t,f=L[s];X=track(q,t);m=1-lost(X[:,0],X[:,1],q[12])-np.where(X[:,4]>0,lost(X[:,2],X[:,3],.0151523/.0841074),0);u=(t-t.mean())/np.ptp(t);M=np.c_[np.ones_like(u),u,u*u]*m[:,None];c,*_=np.linalg.lstsq(M,f,rcond=None);r=(f-M@c)/S0
    return (r,t,f,M@c,X) if full else r
def G(q,use=(69,95)):
    RP.setm(1.2);f=JL.F(list(q[:12]),-1)
    try: g=[lightres(q,s) if s in use else np.zeros(len(L[s][0])) for s in (69,95)]
    except Exception: g=[np.full(len(L[s][0]),30.) for s in (69,95)]
    return np.concatenate([f,*g])
LO=list(N.LO)+[.05];HI=list(N.HI)+[.5];XS=list(N.XS)+[.01]
def job(a):
    x,use=a;q=least_squares(G,np.clip(x,np.array(LO)+1e-9,np.array(HI)-1e-9),args=(use,),bounds=(LO,HI),x_scale=XS,max_nfev=NF);return list(q.x),float((q.fun**2).sum()),use,q.jac
def say(x,use):
    RP.setm(1.2);f=JL.F(x[:12],-1);c=[float((lightres(x,s)**2).sum()) for s in (69,95)];p,_=RT.passages(list(x[:12])+[1.2],t0=1330,t1=4660)
    e2=x[6]**2+x[7]**2;print(f'  times, durations, offsets, astrometry chi2 {np.sum(f**2):.1f} (times {np.sum(f[:22]**2):.1f}/22, T14 {np.sum(f[22:26]**2):.1f}/4, offsets {np.sum(f[26:30]**2):.1f}/4, Gaia {np.sum(f[30:]**2):.1f}/6); light s69 {c[0]:.0f} for {len(L[69][0])}, s95 {c[1]:.0f} for {len(L[95][0])} bins')
    print(f'  P2 {x[5]:.2f} d, e2 {e2:.3f}, omega2 {math.degrees(math.atan2(x[7],x[6]))%360:.0f}, m3 {10**x[9]:.3f} Msun, i2 {x[10]:.2f}, i1 {x[4]:.2f}, node {x[11]:+.2f}, mutual {RP.mutual(x[4],x[10],x[11]):.2f} deg, R3/R1 {x[12]:.3f} (R3 {x[12]*R1A*215.03*(N.G*(N.M1+N.M2)*N.P0**2/(4*math.pi**2))**(1/3):.2f} Rsun)')
    print('  third star in front:',', '.join(f'{t:.3f} ({s:.2f} R1)' for t,s,fr,v in p if fr and (abs(t-1348.9)<3 or abs(t-3187)<3 or abs(t-3894)<3 or t>4380)));print('  third star behind:',', '.join(f'{t:.3f} ({s:.2f} R1)' for t,s,fr,v in p if not fr and (abs(t-2102)<3 or t>4350)),flush=True)
if __name__=='__main__':
    x0=json.load(open(os.path.join(HERE,'r3244-joint-leaveout.json')))['-1']['x'];J=[]
    for use in ((69,95),(69,)):
        for i2,dn in ((90.3,1.1),(89.7,1.1),(90.3,-1.),(89.7,-1.)): x=list(x0)+[.18];x[10]=i2;x[11]=dn;J.append((x,use))
    pj=os.path.join(HERE,'r3244-photodyn.json')
    if '--continue' in sys.argv: J=[(z['x'],tuple(int(v) for v in k.split('+'))) for k,z in json.load(open(pj)).items()]      # go on from the last result
    print('no transit in the fit:');say(x0+[.18],())
    with Pool(4) as p: R=p.map(job,J,chunksize=1)
    out={}
    for use in ((69,95),(69,)):
        r=sorted([q for q in R if q[2]==use],key=lambda q:q[1]);x,c,_,jac=r[0];cov=np.linalg.pinv(jac.T@jac)*max(1,c/(jac.shape[0]-13));e=np.sqrt(np.diag(cov));print(f'\nfit with the light of {" and ".join(map(str,use))}: chi2 {c:.1f}; other starts {", ".join(f"{q[1]:.0f} (i2 {q[0][10]:.2f}, node {q[0][11]:+.1f})" for q in r[1:])}');say(x,use)
        print(f'  errors: P2 {e[5]:.2f}, log m3 {e[9]:.3f}, i2 {e[10]:.2f}, node {e[11]:.2f}, R3/R1 {e[12]:.3f}');out['+'.join(map(str,use))]=dict(x=x,chi2=c,err=list(e))
    json.dump(out,open(os.path.join(HERE,'r3244-photodyn.json'),'w'),indent=1)
