"""R3559's third star with Gaia DR4's astrometric orbit and epoch velocities added to the eclipses.
DR4's second NSS row (dr4-nss-rows.csv, Orbital, 1085.5 d) is the photocentre's orbit; with a third star too faint to matter it is the pair's own.
On r3559_nbody.py's model (16 eclipse times, 16 lengths): the row gives P2, e2, the mean longitude at J2017.5, cos i and the size
(a0 / parallax = a2 m3 / Mtot), each error taken twice as large (gof 11); the 23 velocities (r3559-dr4-epoch-rv.csv) follow star 1's own
line-of-sight speed plus a free systemic velocity. Velocities remove the 180-deg freedom of the astrometric node.
Modes: rv     DR4's outer orbit alone against the velocities, inner orbit free, scale k: 0, +1, -1, free
       (none) joint fit from nodes all round the circle; writes r3559-joint.json
       held   the eclipses' own r3559-nbody.json solutions against DR4's row
       flip   the joint fit's DR4 terms with the node turned by 180 deg, velocities left out of the chi2: which node do the eclipses take?
       forecast   eclipse times and lengths from the joint solutions within 9 of the best
       future   the inner orbit's inclination and eccentricity over 400 yr, and when its eclipses stop
Run from the repository root:  python3 reviews/duet-findings/long-orbits/r3559_joint.py [mode]      Needs numpy, pandas, scipy, rebound."""
import os,sys,math,json,ast,time,numpy as np,pandas as pd,multiprocessing as mp
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import r3559_nbody as N
r=pd.read_csv(os.path.join(H,'dr4-nss-rows.csv'));r=r[(r.rid=='R3559')&(r.solution_type=='Orbital')].iloc[0]
c=ast.literal_eval(r.correlations);rho=c[11*10//2+6]            # upper triangle by columns: element (6, 11), t_periastron with omega
J175=936.875;n2=360/r.period;LAM=(r.arg_periastron-n2*r.t_periastron)%360
SL=math.sqrt((n2*r.t_periastron_error)**2+r.arg_periastron_error**2-2*rho*n2*r.t_periastron_error*r.arg_periastron_error)
v=pd.read_csv(os.path.join(H,'r3559-dr4-epoch-rv.csv'));tv=v.obs_time_rv.values-1802.5;V=v.radial_velocity.values;SV=np.hypot(v.radial_velocity_error.values,.5)
W=2.;AU=1.495978707e8
def ast_(p):                                            # DR4 row pulls
    q=dict(zip(N.PAR,p));m3=10**q['lm3'];M=N.M1+N.M2+m3;a=((q['P2']/365.25)**2*M)**(1/3)*m3/M
    e=q['a2']**2+q['b2']**2;w=math.atan2(q['b2'],q['a2']);lam=math.degrees(q['l2'])+360/q['P2']*(J175-N.EP)
    dl=(lam-LAM+180)%360-180;w0=math.radians(r.arg_periastron)
    return np.array([(q['P2']-r.period)/r.period_error,dl/SL,(e*math.cos(w)-r.eccentricity*math.cos(w0))/r.eccentricity_error,(e*math.sin(w)-r.eccentricity*math.sin(w0))/r.eccentricity_error,
        (q['ci2']-math.cos(math.radians(r.inclination)))/math.radians(r.inclination_error),(a*r.parallax-r.semi_major_axis)/math.hypot(r.semi_major_axis_error,.03*r.semi_major_axis)])/W
def rvm(p):
    out=np.full(len(tv),np.nan);s=N.sim_(p)
    if s is None: return out
    for i in np.argsort(-tv):
        try: s.integrate(tv[i])
        except Exception: return out
        out[i]=-s.particles[0].vz*AU/86400               # z points at us, so receding is -vz
    return out
def rvr(p):
    m=rvm(p);w=1/SV**2;g=((V-m)*w).sum()/w.sum();return (V-m-g)/SV,g
def parts(p): e=N.res(p);a=ast_(p);x,g=rvr(p);return e,a,np.where(np.isfinite(x),x,60),g
FLIP=len(sys.argv)>1 and sys.argv[1]=='flip';TURN=0
def res(p):
    if FLIP:
        q=np.array(p)
        if TURN: q[8]+=np.pi;q[6:8]*=-1
        return np.r_[N.res(p),ast_(q)]
    e,a,x,g=parts(p);return np.r_[e,a,x]
def start(om,sg,seed):
    b=np.array(N.BEST['p']);b[4]=sg*.012;b[5]=r.period;b[6:8]=.25*math.cos(math.radians(r.arg_periastron)),.25*math.sin(math.radians(r.arg_periastron))
    l=math.radians(LAM+n2*(N.EP-J175));b[8]=(l+np.pi)%(2*np.pi)-np.pi;b[9]=math.cos(math.radians(r.inclination));b[10]=om;b[11]=math.log10(.37);return b
def fit(a):
    global TURN
    om,sg,TURN=a;p=start(*a)
    if TURN: p[8]+=np.pi if p[8]<0 else -np.pi;p[6:8]*=-1
    lo,hi=N.LO.copy(),N.HI.copy()
    try:
        for nf,cut in((10,20000),(20,600),(70,1e9)):
            q=least_squares(res,np.clip(p,lo+1e-6,hi-1e-6),x_scale=N.XS,bounds=(lo,hi),loss='soft_l1',f_scale=3,max_nfev=nf);p=q.x;c=float((res(p)**2).sum())
            if c>cut: break
        return c,p.tolist()
    except Exception: return 1e9,None
def show(c,p):
    e,a,x,g=parts(np.array(p));n=len(N.TT);return f'{N.show((c,p))}  node {math.degrees(p[10]):+.0f}  | times {(e[:n]**2).sum():.1f} T14 {(e[n:2*n]**2).sum():.1f} DR4 row {(a**2).sum():.1f} velocities {(x**2).sum():.1f} gamma {g:.1f}'
def future(z):
    p=np.array(z[1]);o=[]
    for sg in(1,-1):
        s=N.sim_(p);T=np.arange(0,400*365.25,29.6*5)*sg
        for t in T:
            s.integrate(N.EP+t);q=s.particles[1].orbit(primary=s.particles[0]);w=q.omega;f=[q.a*(1-q.e**2)/(1+h*q.e*math.sin(w))*abs(math.cos(q.inc)) for h in(1,-1)];o.append((t/365.25,q.e,math.degrees(q.inc),f[0]/N.RS,f[1]/N.RS))
    o=np.array(sorted(set(o)));R=p[12];y=2000+(N.EP+2457000-2451544.5)/365.25;c=lambda j:(o[:,j]<R)
    def run(j):
        i0=np.argmin(abs(o[:,0]));m=c(j);a=i0
        while a>0 and m[a-1]: a-=1
        b=i0
        while b<len(m)-1 and m[b+1]: b+=1
        return y+o[a,0],y+o[b,0],m.mean()
    A,B=run(3),run(4);return f'chi2 {z[0]:.1f} mutual {N.mj(p):.0f} deg: primary eclipses {A[0]:.0f}-{A[1]:.0f}, secondary {B[0]:.0f}-{B[1]:.0f}, eclipsing {A[2]:.0%} of 800 yr; inclination {o[:,2].min():.0f}-{o[:,2].max():.0f} deg, e {o[:,1].min():.2f}-{o[:,1].max():.2f}'
def kep(t,P,tp,e,w):
    M=2*np.pi*(t-tp)/P;x=M+e*np.sin(M)
    for _ in range(50): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    nu=2*np.arctan2(math.sqrt(1+e)*np.sin(x/2),math.sqrt(1-e)*np.cos(x/2));return np.cos(nu+w)+e*math.cos(w)
def rvtest():
    a=r.semi_major_axis/r.parallax*math.sin(math.radians(r.inclination));K=a*AU*2*np.pi/(r.period*86400)/math.sqrt(1-r.eccentricity**2);o=K*kep(tv,r.period,J175+r.t_periastron,r.eccentricity,math.radians(r.arg_periastron))
    print(f'DR4 photocentre a0 {r.semi_major_axis:.3f}+-{r.semi_major_axis_error:.3f} mas = {a:.3f} au of line-of-sight motion: K {K:.2f} km/s, light travel +-{a*499.005/60:.1f} min; mean longitude at J2017.5 {LAM:.1f}+-{SL:.1f} deg')
    def f(p,k=None):
        kk=p[5] if k is None else k;e=math.hypot(p[2],p[3]);w=math.atan2(p[3],p[2]);nu=math.pi/2-w;E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2))
        return (V-p[0]-p[1]*kep(tv,29.5714,p[4]-29.5714*(E-e*math.sin(E))/2/np.pi,e,w)-kk*o)/SV
    for k in(0,1,-1,None):
        z=min((least_squares(f,[27,22,x,y,1655.947]+([1.] if k is None else []),kwargs=dict(k=k),bounds=([0,0,-.7,-.7,1655.8]+([-9] if k is None else []),[90,60,.7,.7,1656.1]+([9] if k is None else []))) for x,y in((.1,.1),(-.1,.1),(.1,-.1))),key=lambda q:q.cost)
        s=np.sqrt(np.diag(np.linalg.pinv(z.jac.T@z.jac)));print(f'  k {"free" if k is None else k}: chi2 {2*z.cost:.1f} for {len(tv)}, gamma {z.x[0]:.1f} K1 {z.x[1]:.1f}+-{s[1]:.1f} e cos w {z.x[2]:+.3f} e sin w {z.x[3]:+.3f}'+(f' k {z.x[5]:+.2f}+-{s[5]:.2f}' if k is None else ''))
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'joint';JS=os.path.join(H,'r3559-joint.json')
    if mode=='rv': rvtest()
    elif mode=='held':
        for c,p in N.seeds[:15]:
            a=ast_(p);q=np.array(p);q2=q.copy();q2[8]+=np.pi;q2[6:8]*=-1     # DR4's node is mod 180
            print(N.show((c,p))+'  DR4 pulls (P2, longitude, ecosw, esinw, cos i, size; errors x2): '+' '.join(f'{x:+.1f}' for x in a)+f'  longitude mod 180: {((a[1]*SL*W+90)%180-90)/SL/W:+.1f}; velocities {(rvr(q)[0]**2).sum():.1f}')
    elif mode=='future':
        k=[z for z in json.load(open(JS)) if z[0]<json.load(open(JS))[0][0]+9]
        with mp.Pool(4) as pool:
            for l in pool.imap(future,k): print(l,flush=True)
    elif mode=='flip':
        for tn in(0,1):
            jobs=[(om,sg,tn) for om in np.radians(np.arange(-180,180,24)) for sg in(1,-1)]
            with mp.Pool(4) as pool: out=sorted((z for z in pool.imap_unordered(fit,jobs) if z[1]),key=lambda z:z[0])
            print(f'node {"turned by 180 deg" if tn else "as published"}, {len(jobs)} starts, eclipses and DR4 row only:',flush=True)
            for c,p in out[:3]: print(f'  {c:.1f}  '+N.show((c,p)),flush=True)
    elif mode=='joint':
        jobs=[(om,sg,0) for om in np.radians(np.arange(-180,180,12)) for sg in(1,-1)]
        with mp.Pool(4) as pool: out=sorted((z for z in pool.imap_unordered(fit,jobs) if z[1]),key=lambda z:z[0])
        json.dump(out[:30],open(JS,'w'));print(f'{len(jobs)} starts; {2*len(N.TT)} eclipse data, 6 DR4 terms, {len(V)} velocities, 14 free')
        for c,p in out[:16]: print('  '+show(c,p))
    else:
        k=json.load(open(JS));k=[z for z in k if z[0]<k[0][0]+9];print(len(k),'solutions')
        for kind,ph in(('A',0),('B',.594)):
            for n in range(37,75):
                t=3045.8142+29.57143*(n+ph);o=np.array([N.ev(np.array(z[1]),np.array([t]),[kind])[0] for z in k]);o=o[np.isfinite(o[:,0])]
                if len(o): print(f'{kind} cycle {n} linear {t:.3f}  O-C {np.median(o[:,0]-t)*1440:+.0f} ({(o[:,0].min()-t)*1440:+.0f}..{(o[:,0].max()-t)*1440:+.0f}) min  T14 {np.median(o[:,1])*24:.2f} ({o[:,1].min()*24:.2f}-{o[:,1].max()*24:.2f}) h')
