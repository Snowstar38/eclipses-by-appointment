"""R1511 (TIC 452919476, 11.0907 d, e cos w 0.155): a coplanar three-body fit of its 25 QLP eclipse times (timing/r1511-events.csv) by etv_nbody.py's model, blind to Gaia, against Gaia DR4's astrometric outer orbit
(OrbitalPoorlyConstrained: P 2,934 +- 1,740 d, e 0.613 +- 0.153, omega 274.7 +- 3.0 deg or 180 deg on, periastron BTJD 958.4 +- 14.1).
r1511-nbody-best.json holds the 12 best of 72 random starts (`starts`, 5 min; P2 1,000-4,400 d, e2 0.3-0.65, every orientation, m3 0.8 or 1.4).  Here: a continuation over P2 from those, a free polish, the third star's omega and periastron, and each stretch of sectors left out and predicted.
Run from the repository root:  python3 reviews/duet-findings/triples/r1511_dr4.py > reviews/duet-findings/triples/r1511-dr4-output.txt   (rebound; about 5 minutes; `joint` skips the blind fit)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,math,numpy as np,multiprocessing as mp
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);_a,sys.argv=sys.argv,['x','R1511']
import etv_nbody as E
sys.argv=_a
def outer(x):
    """P2, e2, omega of the pair's own motion (the photocentre's; etv_nbody.py's observer sits at +z, which turns the third star's model angle into it), the periastron nearest DR4's, and the pair's orbit in au"""
    s=E.build(x);p=s.particles;o=p[2].orbit(primary=s.com(last=2));T=o.T+round((958.4-o.T)/o.P)*o.P;return o.P,o.e,math.degrees(o.omega)%360,T,o.a*x_m(x)
def x_m(x): m=10**x[8];return m/(m+E.M1+E.M2)
def one(a): P,x=a;c,y=E.fit(x,fixP2=P,nfev=25);return P,c,y
PR=((2934.4,1740.5),(.6134,.153),(274.72,2.97),(958.39,14.12))      # DR4: P, e, omega, periastron
def joint_r(x,flip=0):
    o=outer(x);w=(o[2]-PR[2][0]-180*flip+180)%360-180;return np.r_[E.resid(x),(o[0]-PR[0][0])/PR[0][1],(o[1]-PR[1][0])/PR[1][1],w/PR[2][1],(o[3]-PR[3][0])/PR[3][1]]
def joint(a):
    x,P2,fl=a;x=list(x);x[4]=P2;e=.55;w=math.radians(PR[2][0]+180*fl);x[5],x[6]=math.sqrt(e)*math.cos(w),math.sqrt(e)*math.sin(w);M=2*math.pi*(E.EP-PR[3][0])/P2;x[7]=(M+w+math.pi)%(2*math.pi)-math.pi
    lo,hi=np.array(E.LO)+1e-9,np.array(E.HI)-1e-9;hi[7]=40;r=E.least_squares(joint_r,np.clip(x,lo,hi),bounds=(E.LO,E.HI),x_scale=E.XS,max_nfev=35,args=(fl,));return 2*r.cost,list(r.x),fl
def held(a):
    x,P2=a;x=np.array(x);x[7]+=2*math.pi*(E.EP-PR[3][0])*(1/P2-1/x[4]);x[7]=(x[7]+math.pi)%(2*math.pi)-math.pi;q=np.delete(x,4);D=lambda v:np.delete(np.array(v,float),4);g=lambda q:joint_r(np.insert(q,4,P2));r=E.least_squares(g,np.clip(q,D(E.LO)+1e-9,D(E.HI)-1e-9),bounds=(D(E.LO),D(E.HI)),x_scale=D(E.XS),max_nfev=60);return 2*r.cost,np.insert(r.x,4,P2),P2
def walk(a):
    x,G=a;o=[]
    for P in G: c,x,_=held((x,P));o.append((c,x,P))
    return o
def free(x): return E.fit(x,nfev=50)
def leave(a):
    ss,x=a;k=~np.isin(E.SEC,ss);c,y=E.fit(x,nfev=35,tob=E.TOB[k],kind=E.KIND[k],err=E.ERR[k]);m=E.model(y,E.TOB[~k]);return ss,c,y,[f'{q}{s} {(t-min((z for z in m if z[1]==q),key=lambda z:abs(z[0]-t))[0])*1440:+.1f}' for t,q,s in zip(E.TOB[~k],E.KIND[~k],E.SEC[~k])]
def start(a):
    P,x=a
    try: c,y=E.fit(x,fixP2=P,nfev=45);return P,c,y
    except Exception: return P,1e9,x
if __name__=='__main__' and 'starts' in sys.argv:
    c2,x2=E.two_body();g=np.random.default_rng(5);T=[]
    for P in(1000,1300,1600,1900,2200,2600,3000,3600,4400):
        for i in range(8): e=g.uniform(.3,.65);w=2*math.pi*(i+g.uniform())/8;T.append((float(P),list(x2[:4])+[P,math.sqrt(e)*math.cos(w),math.sqrt(e)*math.sin(w),g.uniform(-math.pi,math.pi),math.log10(g.choice([.8,1.4]))]))
    with mp.Pool(4) as p: R=p.map(start,T,chunksize=1)
    json.dump(dict(two_body=c2,starts=sorted([(a,b,list(map(float,c))) for a,b,c in R],key=lambda r:r[1])[:12]),open(os.path.join(H,'r1511-nbody-best.json'),'w'));sys.exit()
def show(c,x,n,l): o=outer(x);print(f'{l}: chi2 {c:.1f} for {n} dof; P2 {o[0]:.0f} d, e2 {o[1]:.2f}, omega {o[2]:.0f} deg, periastron BTJD {o[3]:.0f} and {o[3]+o[0]:.0f}, m3 {10**x[8]:.2f} Msun, a12 {o[4]:.2f} au; pair e {x[1]**2+x[2]**2:.3f}')
if __name__=='__main__':
    B=json.load(open(os.path.join(H,'r1511-nbody-best.json')));S=sorted(B['starts'],key=lambda r:r[1]);n=len(E.TOB)-9;print(f'{len(E.TOB)} eclipse times; two bodies chi2 {B["two_body"]:.0f}')
    with mp.Pool(4) as p:
        if not {'joint','range'}&set(sys.argv):
            G=(1500,1600,1700,1800,1900,2000,2150,2300,2500,2800,3200);R=p.map(one,[(P,x) for P in G for _,_,x in sorted(S[:6],key=lambda r:abs(math.log(r[0]/P)))[:2]],chunksize=1);prof={P:min((r for r in R if r[0]==P),key=lambda r:r[1]) for P in G};top=sorted(prof.values(),key=lambda r:r[1])[:4]
            F=min(p.map(free,[r[2] for r in top],chunksize=1),key=lambda r:r[0]);show(F[0],F[1],n,'times alone, best');[show(prof[P][1],prof[P][2],n+1,f'   P2 {P}') for P in G];B['p'],B['chi2']=list(map(float,F[1])),float(F[0])
        J=[(float((joint_r(B['joint'],0)**2).sum()),B['joint'],0)]*2 if 'range' in sys.argv else p.map(joint,[(S[0][2],P,f) for f in(0,1) for P in(1900,2150,2320,2500)],chunksize=1)
        for f in(0,1)[:1+('range' not in sys.argv)]: c,x,_=min((j for j in J if j[2]==f),key=lambda j:j[0]);show(c,x,n+4,f'times and DR4, omega {"as published" if not f else "+180"}');r=joint_r(x,f);print('   DR4 pulls (P, e, omega, periastron):',r[-4:].round(1),'; times',round(float((r[:-4]**2).sum()),1)+0);K=(c,x) if not f else K
        r=E.resid(K[1]);print('   residuals (min):',' '.join(f'{k}{s} {v*q*1440:+.1f}' for k,s,v,q in zip(E.KIND,E.SEC,r,E.ERR)));B['joint']=list(map(float,K[1]))
    with mp.Pool(2) as p: V=sum(p.map(walk,[(K[1],(2030,1990,1950,1910,1870)),(K[1],(2110,2150,2190,2230,2270))]),[])
    print('times and DR4 with P2 held, walked out from the best:');[show(c,x,n+5,f'   P2 {P}') for c,x,P in sorted(V,key=lambda v:v[2])]
    from astropy.time import Time
    print('forecast (times and DR4):','; '.join(f'{k} {Time(t+2457000,format="jd").iso[:16]}' for t,k,_ in E.conj(E.build(K[1]),4400.,4445.)));json.dump(B,open(os.path.join(H,'r1511-nbody-best.json'),'w'))
