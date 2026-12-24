"""R2964 (TIC 62321464) as three stars: REBOUND fit of the 3.698-d pair and Gaia DR4's 99.35-d companion to 23 cube eclipse times (timing/r2964-events.csv), DR4's 25 epoch velocities (r2964-dr4-epoch-rv.csv), DR4's astrometric Orbital elements with their covariance
(r2964-dr4-orbital.csv, compared with a Keplerian through the pair's barycentre over Gaia's window), and QLP light of seven primaries and the extra dip of sector 45. Star 1 is limb-darkened (0.35, 0.2), stars 2 and 3 are dark discs; light-travel time included.
r2964-ztf.csv is ZTF DR23's g, r and i light, season by season on its median.  17 parameters, priors on M1 (1.08 +- 0.10 Msun) and e1.
Run from the repository root:  python3 reviews/duet-findings/triples/r2964_photodyn.py [show|fit|nodip]   (outputs r2964-photodyn-output.txt, r2964-nodip-output.txt; r2964-photodyn.json holds the solutions)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,math,numpy as np,pandas as pd,rebound
from multiprocessing import Pool
from scipy.optimize import least_squares
from astropy.io import fits
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','long-orbits'));import qlp
R0=os.path.join(HERE,'..','')
G=2.9591220828559e-4;RS=.00465047;CD=173.144633
ev=pd.read_csv(R0+'timing/r2964-events.csv');ev=ev[ev.cycle!=15];TO=ev.btjd.values;TE=np.hypot(ev.err_min.values,.3)/1440;NC=ev.cycle.values
v_=pd.read_csv(os.path.join(HERE,'r2964-dr4-epoch-rv.csv'));tv,vv,sv=v_.btjd.values,v_.radial_velocity.values,v_.radial_velocity_error.values
X=pd.read_csv(os.path.join(HERE,'r2964-dr4-orbital.csv')).iloc[0]
C0=np.eye(12);c0=np.array(eval(X.correlations))
for j in range(12):
    for i in range(j): C0[i,j]=C0[j,i]=c0[j*(j-1)//2+i]
K4=[5,6,9,11];GM=np.array([X.period,X.t_periastron+936.875,X.eccentricity,X.arg_periastron]);GS=np.array([X.period_error,X.t_periastron_error,X.eccentricity_error,X.arg_periastron_error]);GI=np.linalg.inv(np.linalg.cholesky(C0[np.ix_(K4,K4)]*np.outer(GS,GS)));A0,SA0=X.semi_major_axis/X.parallax,X.semi_major_axis_error/X.parallax
def light():
    D=fits.open(qlp.get(62321464,45))[1].data;D2=fits.open(qlp.get(62321464,44))[1].data;O=[]
    for D_,a,b in((D,2529.75,2531.3),(D,2526.75,2527.42),(D,2534.14,2534.82),(D,2541.53,2542.22),(D,2545.23,2545.92),(D2,2504.56,2505.24),(D2,2508.26,2508.94),(D2,2519.35,2520.03)):
        t,y,q=D_['TIME'],D_['SAP_FLUX'],D_['QUALITY'];k=(t>a)&(t<b)&np.isfinite(y)&((q&~4096)==0);t,y=t[k],y[k];O.append((t,y/np.median(y)))
    return O
L=light();SL=2.2e-3
rr=(np.arange(20)+.5)/20;pp=np.linspace(0,2*np.pi,40,endpoint=False)+.03;GX=np.outer(rr,np.cos(pp)).ravel();GY=np.outer(rr,np.sin(pp)).ravel();mu=np.sqrt(1-rr**2);GW=np.repeat(rr*(1-.35*(1-mu)-.2*(1-mu)**2),40);GW/=GW.sum()
def lost(x,y,k):
    q=np.sqrt((GX[None]-x[:,None])**2+(GY[None]-y[:,None])**2);return (np.clip((k-q)/.05+.5,0,1)*GW).sum(1)
NM='P1 T1 h1 k1 i1 P2 Tc2 h2 k2 i2 dO m3 M1 M2 R1 r2 r3'.split()
E0=2530.
def build(p):
    P1,T1,h1,k1,i1,P2,Tc2,h2,k2,i2,dO,m3,M1,M2,R1,r2,r3=p;e1=math.hypot(h1,k1);w1=math.atan2(k1,h1);e2=math.hypot(h2,k2);w2=math.atan2(k2,h2)
    def f_at(P,Tc,e,w):   # true anomaly at E0 for an orbit whose body is at nu+w=270 deg (nearest us) at Tc
        nu=1.5*math.pi-w;E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));M=E-e*math.sin(E)+2*math.pi*(E0-Tc)/P;return M
    s=rebound.Simulation();s.G=G;s.add(m=M1);s.add(m=M2,P=P1,e=e1,omega=w1,M=f_at(P1,T1,e1,w1),inc=math.radians(i1),Omega=0.);cm=s.com();s.add(m=m3,P=P2,e=e2,omega=w2,M=f_at(P2,Tc2,e2,w2),inc=math.radians(i2),Omega=math.radians(dO),primary=cm);s.move_to_com();s.integrator='ias15';s.t=E0;return s
def run(p,want_light=True,extra=None):
    """Sample both ways from E0: velocities, eclipse times, light, Gaia-window barycentre."""
    M1,M2,R1=p[12],p[13],p[14]*RS;tg=np.linspace(-120,1960,70);jobs=[]
    for i,t in enumerate(TO): jobs.append((t,'e',i))
    for i,t in enumerate(tv): jobs.append((t,'v',i))
    for i,t in enumerate(tg): jobs.append((t,'g',i))
    lt=[]
    for j,(t,y) in enumerate(L):
        g=np.linspace(t[0]-.02,t[-1]+.02,25);lt.append(g);jobs+=[(v,'l%d'%j,i) for i,v in enumerate(g)]
    te=np.zeros(len(TO));vm=np.zeros(len(tv));B=np.zeros((len(tg),3));LX=[np.zeros((25,12)) for _ in L]
    for sgn in(1,-1):
        s=build(p);J=sorted([j for j in jobs if (j[0]>=E0)==(sgn>0)],key=lambda j:sgn*j[0])
        for t,k,i in J:
            s.integrate(t);a,b,c=s.particles[:3]
            if k=='e':
                tt=t
                for _ in range(4):
                    a,b,_c=s.particles[:3];dx,dy=b.x-a.x,b.y-a.y;vx,vy=b.vx-a.vx,b.vy-a.vy;tt+=np.clip(-(dx*vx+dy*vy)/(vx*vx+vy*vy),-.3,.3);s.integrate(tt)
                te[i]=tt+s.particles[0].z/CD
            elif k=='v': vm[i]=a.vz*1.495978707e8/86400
            elif k=='g': m=M1+M2;B[i]=[(M1*a.x+M2*b.x)/m,(M1*a.y+M2*b.y)/m,(M1*a.z+M2*b.z)/m]
            else:
                LX[int(k[1:])][i]=[a.x,a.y,a.z,b.x,b.y,b.z,c.x,c.y,c.z,a.vx,a.vy,a.vz]
    out=dict(te=te,vm=vm,B=B,tg=tg,LX=LX)
    if want_light:
        lm=[]
        for j,(t,y) in enumerate(L):
            g=lt[j]+LX[j][:,2]/CD;Z=np.array([np.polyval(np.polyfit(g-g.mean(),LX[j][:,k],7),t-g.mean()) for k in range(9)]).T/R1
            m=1-np.where(Z[:,5]<Z[:,2],lost(Z[:,3]-Z[:,0],Z[:,4]-Z[:,1],p[15]),0)-np.where(Z[:,8]<Z[:,2],lost(Z[:,6]-Z[:,0],Z[:,7]-Z[:,1],p[16]),0)
            u=(t-t.mean())/np.ptp(t);A=np.c_[np.ones_like(u),u,u*u][:, :(3 if j==0 else 2)]*m[:,None];c_,*_=np.linalg.lstsq(A,y,rcond=None);lm.append((t,y,A@c_,Z,m))
        out['lm']=lm
    return out
def kepfit(tg,B,x0):
    """Keplerian elements of the pair's barycentre over Gaia's window (Thiele-Innes style linear part)."""
    def A(q):
        P,T,e=q;M=2*np.pi*(tg-T)/P;E=M.copy()
        for _ in range(30): E=M+e*np.sin(E)
        return np.c_[np.cos(E)-e,np.sqrt(1-e*e)*np.sin(E),np.ones_like(E),(tg-1000)/1000]
    def F(q): M=A(q);c,*_=np.linalg.lstsq(M,B,rcond=None);return ((M@c-B)*1e4).ravel()
    q=least_squares(F,x0,bounds=([80,-1e5,0],[120,1e5,.8]),x_scale=[.05,1,.02],max_nfev=25);M=A(q.x);c,*_=np.linalg.lstsq(M,B,rcond=None);a=np.linalg.norm(c[0]);n=np.cross(c[0],c[1]);n/=np.linalg.norm(n);inc=np.degrees(np.arccos(abs(n[2])));w=np.degrees(np.arctan2(c[0][2],c[1][2]/1.))
    return q.x,a,inc,w
def resid(p,parts=False):
    try: o=run(p)
    except ZeroDivisionError as ex: return np.full(len(TO)+len(tv)+sum(len(t) for t,_ in L)+14,50.)
    r1=(TO-o['te'])/TE
    A=np.ones(len(tv))/sv;g=np.sum((vv-o['vm'])/sv**2)/np.sum(1/sv**2);r2=(vv-o['vm']-g)/sv
    r3=np.concatenate([(y-m)/SL for _,y,m,_,_ in o['lm']])
    # Gaia elements
    P2=p[5];h2,k2=p[7],p[8];e2=math.hypot(h2,k2);w=math.degrees(math.atan2(k2,h2));nu=math.radians(270-w);E=2*math.atan2(math.sqrt(1-e2)*math.sin(nu/2),math.sqrt(1+e2)*math.cos(nu/2));Tp=p[6]-P2/2/math.pi*(E-e2*math.sin(E));n=round((Tp-GM[1])/P2)
    q,a,inc,wp=kepfit(o['tg'],o['B'],[99.35,Tp-n*99.35-0*n,max(e2,.05)])
    Tq=q[1]-round((q[1]-GM[1])/q[0])*q[0];wt=(wp-180-GM[3]+180)%360-180
    dv=np.array([q[0]-GM[0],Tq-GM[1],q[2]-GM[2],wt]);r4=GI@dv
    r5=np.array([(a-A0)/SA0,(inc-min(X.inclination,180-X.inclination))/X.inclination_error,(p[12]-1.08)/.1,(p[14]-1.45)/.25,(p[2]-.0055)/.004,p[3]/.05,0,0,0,0])
    if parts: return dict(times=r1,rv=r2,light=r3,gaia=r4,prior=r5,o=o,gam=g,kep=(q,Tq,a,inc,wp),dv=dv)
    return np.concatenate([r1,r2,r3,r4,r5])
LO=[3.690,2530.5,-.1,-.2,82,97,2505,-.7,-.7,80,-60,.02,.8,.2,.9,.15,.1];HI=[3.706,2531.1,.1,.2,98,101.5,2540,.7,.7,100,60,1.2,1.4,.8,1.6,.35,.5]
XS=[1e-4,1e-3,.003,.01,.3,.05,.1,.03,.03,.3,2,.03,.05,.03,.03,.005,.01]
def say(p,file=sys.stdout):
    z=resid(p,True);c={k:float((z[k]**2).sum()) for k in('times','rv','light','gaia','prior')};n=[len(t) for t,_ in L]
    ld=z['light'][:n[0]]
    q,Tq,a,inc,wp=z['kep'];mut=math.degrees(math.acos(math.cos(math.radians(p[4]))*math.cos(math.radians(p[9]))+math.sin(math.radians(p[4]))*math.sin(math.radians(p[9]))*math.cos(math.radians(p[10]))))
    print('total %.1f'%sum(c.values()),{k:round(v,1) for k,v in c.items()},'n',len(TO),len(tv),sum(n),'dip window %.0f/%d'%((ld**2).sum(),n[0]),'mutual %.1f e2 %.3f w3 %.0f Kep P %.2f Tp %.1f e %.3f a %.4f i %.1f'%(mut,math.hypot(p[7],p[8]),math.degrees(math.atan2(p[8],p[7])),q[0],Tq,q[2],a,inc),file=file);print('  ',dict(zip(NM,np.round(p,4))),flush=True,file=file)
    return z
z_=pd.read_csv(os.path.join(HERE,'r2964-ztf.csv'));P0,T0=3.697842,2719.37306;ZT,ZY=z_.btjd.values,z_.flux.values;ph=((ZT-T0)/P0+.5)%1-.5
off=(np.abs(ph*P0)>.12)&(np.abs(np.abs(ph)-.5)*P0>.1);AT,AY=ZT[off],ZY[off];tr=2530.5+99.6*np.arange(-13,12);k=off&(np.abs(ZT[:,None]-tr[None]).min(1)<1.6)&(np.abs(ZY)<.12);ZT,ZY=ZT[k],ZY[k]
def zres(p,full=False):
    """ZTF's points within 1.6 d of a crossing against the model, capped at 4 sigma (0.013)."""
    X_=np.zeros((len(ZT),9))
    for sg in(1,-1):
        s=build(p)
        for i in [i for i in np.argsort(sg*ZT) if (ZT[i]>=E0)==(sg>0)]:
            s.integrate(ZT[i]);s.integrate(ZT[i]-s.particles[0].z/CD);a,b,c=s.particles[:3];X_[i]=[a.x,a.y,a.z,b.x,b.y,b.z,c.x,c.y,c.z]
    Z=X_/RS/p[14];m=-np.where(Z[:,8]<Z[:,2],lost(Z[:,6]-Z[:,0],Z[:,7]-Z[:,1],p[16]),0);r=(ZY-m)/.013;return m if full else np.sign(r)*np.minimum(np.abs(r),4)
def passages(p,t0=1300,t1=4900):
    """Times the third star passes in front of star 1, with the miss distance in its radii."""
    O=[]
    for sg in(1,-1):
        s=build(p)
        for t in (np.arange(E0,t1,.02) if sg>0 else np.arange(E0-.02,t0,-.02)): s.integrate(t);a,b,c=s.particles[:3];O.append((t+a.z/CD,math.hypot(c.x-a.x,c.y-a.y)/RS/p[14],c.z<a.z))
    O.sort();t,d,f=map(np.array,zip(*O));i=np.where((d[1:-1]<d[:-2])&(d[1:-1]<=d[2:])&(d[1:-1]<1.3)&f[1:-1])[0]+1;return t[i],d[i]
def solve(a):
    x,n,ztf=a;F=(lambda p:np.concatenate([resid(p),zres(p)])) if ztf else resid
    q=least_squares(F,np.clip(x,np.array(LO)+1e-6,np.array(HI)-1e-6),bounds=(LO,HI),x_scale=XS,max_nfev=n);J=q.jac;C=np.linalg.pinv(J.T@J)*max(1,2*q.cost/(len(q.fun)-17));return list(q.x),float(2*q.cost),list(np.sqrt(np.diag(C)))
if __name__=='__main__':
    js=os.path.join(HERE,'r2964-photodyn.json');mode=sys.argv[1] if len(sys.argv)>1 else 'show';S=json.load(open(js))
    if mode=='fit':        # go on from the stored solutions
        with Pool(4) as p: S['ztf']=sorted(p.map(solve,[(r[0],15,True) for r in S['ztf']]),key=lambda r:r[1])
        json.dump(S,open(js,'w'))
    if mode=='nodip':      # the light before BTJD 2530.66 taken away, the crossing's time started 9.5 d early to 3 d late
        k=L[0][0]>2530.66;L[0]=(L[0][0][k],L[0][1][k]);J=[]
        for i,d,e in((0,-9.5,1),(1,-5.,2.5),(0,-2.,1),(1,3.,2.5)): x=list(S['ztf'][i][0]);x[6]+=d;x[7]*=e;J.append((x,11,False))
        with Pool(4) as p: Q=sorted(p.map(solve,J),key=lambda r:r[1])
        print('without the dip and without ZTF (starts 9.5 d early to 3 d late):')
        for r in Q: print('  chi2 %.1f: third star in front at BTJD %.1f +- %.1f, m3 %.3f +- %.3f Msun, i2 %.1f +- %.1f'%(r[1],r[0][6],r[2][6],r[0][11],r[2][11],r[0][9],r[2][9]))
        sys.exit()
    print('fits to TESS, Gaia DR4 and not ZTF:')
    for r in S['tess'][:4]: say(r[0])
    print('\nthe TESS-and-Gaia fits against ZTF (chi2 of %d points within 1.6 d of a crossing; %.1f with no crossing):'%(len(ZT),np.sum(np.minimum(np.abs(ZY/.013),4)**2)),', '.join('node %+.0f: %.1f'%(r[0][10],(zres(r[0])**2).sum()) for r in S['tess'][:4]))
    print('\nfits with ZTF:')
    for r in S['ztf']:
        say(r[0]);m=zres(r[0],True);p,e=r[0],r[2];print('   with ZTF %.1f (ZTF %.1f); M1 %.2f+-%.2f M2 %.3f m3 %.3f+-%.3f Msun, R1 %.2f+-%.2f R3 %.3f Rsun, P2 %.2f, i2 %.2f+-%.2f, node %+.1f+-%.1f'%(r[1],(zres(p)**2).sum(),p[12],e[12],p[13],p[11],e[11],p[14],e[14],p[16]*p[14],p[5],p[9],e[9],p[10],e[10]));print('   ZTF faint points (BTJD, seen, model ppt):',[(round(float(a),3),round(-1e3*float(b)),round(-1e3*float(c))) for a,b,c in zip(ZT,ZY,m) if b<-.04])
    from astropy.time import Time
    tt=[passages(r[0]) for r in S['ztf'][:3]];print('\ncrossings in front of the primary (BTJD, spread over the three best fits, miss in R1):')
    for t,d in zip(*tt[0]):
        q=[a[np.argmin(np.abs(a-t))] for a,_ in tt];print('  %.2f (%.2f) %.2f  %s'%(t,max(q)-min(q),d,Time(t+2457000,format='jd').iso[:16]) if t>4380 or abs(t-1735)<1 or abs(t-2231)<1 or abs(t-2530)<1 else '',end='\n' if t>4380 or abs(t-1735)<1 or abs(t-2231)<1 or abs(t-2530)<1 else '')
    C=tt[0][0];sc=lambda s:(lambda i:(int(i.sum()),-1e3*AY[i].mean() if i.sum() else np.nan,len(np.unique(np.floor(AT[i&(AY<-.04)])))))(np.abs(AT[:,None]-(C+s)[None]).min(1)<.13);o=sc(0);N=[sc(s) for s in np.linspace(-49,49,4001) if abs(s)>.35];g=[n for n in N if n[0]>=2]
    print('\nZTF inside the crossings: %d points, mean %.0f ppt, %d nights fainter than 40 ppt; of %d shifted trains with 2 or more points %d are as deep, and %d of %d catch two such nights (%d of %d nights are that faint)'%(*o,len(g),sum(n[1]>=o[1] for n in g),sum(n[2]>=2 for n in N),len(N),len(np.unique(np.floor(AT[AY<-.04]))),len(np.unique(np.floor(AT)))))
