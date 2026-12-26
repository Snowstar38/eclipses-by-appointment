"""R1026 (EPIC 214685721) as three stars: K2's 2015 eclipses (campaign 7) and TESS's of 2025 (sector 92) in one orbit, with triples/switch_photodyn.py's machinery.  Steps, from the repository root:
  python3 reviews/duet-findings/k2/r1026.py scan N S      N starts on K2's times and depths alone, outer period 45-75 d, no Gaia; the outer orbit it finds is then set beside Gaia DR4's
  python3 reviews/duet-findings/k2/r1026.py join N        the best of them carried to 2025 with Gaia's period, then TESS's times, then all of Gaia's orbit
  python3 reviews/duet-findings/k2/r1026.py show          the result"""
import os,sys,json,math,numpy as np,pandas as pd
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(D,'..','triples'));import switch_photodyn as S
from scipy.optimize import least_squares
A=S.A;R='R1026';CK=os.path.expanduser('~/.cache/duet-switch');J=lambda n:os.path.join(CK,'R1026-'+n+'.json')
S.ROWS[R]=dict(tic=155675618,ra=281.689333,dec=-25.885932,P=3.238,E0=316.62,sec=.497,TR=340.,w=.2,MT=6.0,EM=(.4,.4,.6),E3=.2,dmin=.01,gs=.1,DE=.12,quad=False)
S.START[R]=dict(M=(.70,.63),R=(.68,.60,.36),m3=(.1,.8),any=True,h1=-.005,k1=(-.05,.05),LM=(.38,.03))
S.G3[R]=dict(P=58.38261,Tp=936.875-27.74672,e=.32927,w=213.366,i=93.353,sP=.05,se=.035,sw=13.,si=1.92,sT=2.5,a0=.513238/6.567969,sa=.0025)
# DR4 has two solutions for it: AstroSpectroSB1 (these numbers) and OrbitalAlternative (P 58.4207 +- .0467, e .3406, w 188.6 +- 12.8, periastron 963.73 +- 1.85); the errors are widened to hold both
def events():
    e=pd.read_csv(os.path.join(D,'events.csv'));e=e[(e.row_id==R)&e.err_min.notna()&(e.err_min<2)];o=[]
    for (s,k),q in e.groupby(['set','kind']): m=q.depth.median();q=q[(q.depth>.75*m)&(q.depth<1.3*m)];o+=[(7 if s=='k2' else 92,1 if k=='pri' else -1,t,max(u,.3)/1440,d,w) for t,u,d,w in zip(q.btjd,q.err_min,q.depth,q.T14_h)]
    return np.array(sorted(o,key=lambda v:v[2]))
def prep(tess=True,gaia=True):                # with Gaia's orbit the outer inclination stays 1.5 deg off edge-on: star 3 crosses nothing in K2, TESS or ZTF
    f=os.path.join(S.H,'switch-R1026-events.csv')
    if not os.path.exists(f): np.savetxt(f,events(),fmt=['%d','%d','%.5f','%.5f','%.4f','%.3f'],delimiter=',',header='sector,kind,btjd,err_d,depth,t14_h',comments='')
    S.CUT=9e9 if tess else 1000.;S.GAIA=gaia;S.setup(R);S.LO[5],S.HI[5]=40,90;S.LO[9]=91.5 if gaia else 50;S.LO[19],S.HI[19]=-.03,.03
    if gaia: S.LO[18]=.42                   # Gaia's velocities are star 3's and its light centre moves with them, so star 3 gives more of the light than of the mass
    S.XS[19]=.005;S.TE,S.DE=.0003,.12
def one(a):
    seed,P2,g=a;prep(False,g);rng=np.random.default_rng(seed);best=(1e99,None)
    for _ in range(150):
        x=S.start(rng,P2);x[0]=3.2395+rng.normal(0,.003);x[1]=S.C['T1']+rng.normal(0,.01)
        if g: h=S.G3[R];f=h['w']+180*(seed%2);x[5]=58.6+rng.normal(0,.3);x[7]=h['e']*math.cos(math.radians(f));x[8]=h['e']*math.sin(math.radians(f));t=S.conj(h['P'],h['Tp'],h['e'],f);x[6]=t+round((A.T0R-t)/h['P'])*h['P']+rng.normal(0,2)
        c=np.log1p((S.times(x,False)/8)**2).sum()
        if c<best[0]: best=(c,x)
    try: q=S.lsq(best[1],40);q=S.lsq(q.x,40)
    except Exception: return None
    return float(2*q.cost),q.x.tolist()
def rms(x):
    o=[v for v in S.times(np.array(x),full=True) if v[0]];return {s:1440*np.sqrt(np.mean([v[2]**2 for v in o if (v[1]<1000)==(s=='K2')])) for s in('K2','TESS') if any((v[1]<1000)==(s=='K2') for v in o)}
def told(x):                              # the outer orbit at K2's epoch and Gaia's at the same time
    x=np.array(x);g=S.G3[R];e=math.hypot(x[7],x[8]);w=math.degrees(math.atan2(x[8],x[7]))%360;mt=x[11:14].sum();a=(mt*(x[5]/365.25)**2)**(1/3);nu=1.5*math.pi-math.radians(w);E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));Tp=x[6]-x[5]*(E-e*math.sin(E))/2/math.pi;gT=g['Tp']-round((g['Tp']-Tp)/g['P'])*g['P']
    return 'P2 %.2f (58.38) e2 %.3f (.329) w3 %.0f (213 or 33) periastron %.1f (%.1f) i2 %.1f (93.4) tilt %.1f m3 %.2f of %.2f e1 %.3f, pair moves %.3f au (.078)'%(x[5],e,w,Tp,gT,x[9],S.tilt(x),x[11],x[12]+x[13],math.hypot(x[2],x[3]),a*x[11]/mt)
def far(a):                               # to 2025: the pair's and third star's periods in fine steps, then everything
    x0,seed=a;rng=np.random.default_rng(seed);x=np.array(x0);prep(True,True);x[5]=np.clip(x[5],58.2,58.6);best=None
    S.TE,S.DE=.0003,.12
    for k in range(int(os.environ.get('K','6'))):
        y=x+rng.normal(0,1,20)*S.XS*(1 if k else 0);c0=1e99;z=None
        for dP in np.arange(-.004,.0041,.00025):      # the mean clock over ten years is a needle: walk it
            for dQ in np.arange(-.15,.151,.03):
                u=y.copy();u[0]+=dP;u[5]=58.38+dQ;c=np.log1p((S.times(np.clip(u,S.LO+1e-6,S.HI-1e-6),False)/20)**2).sum()
                if c<c0: c0,z=c,u
        try: q=S.lsq(z,30,20.);q=S.lsq(q.x,40)
        except Exception: continue
        if best is None or 2*q.cost<best[0]: best=(float(2*q.cost),q.x.tolist());x=q.x
    return best
def grid(a):                              # one start with the outer plane set by hand
    x0,dO,i2,k=a;prep(True,True);x=np.array(x0);x[10]=dO;x[9]=i2;x[19]=0.;x[4]=k;x[17],x[18]=.13,.58;x[14:17]=.60,.50,.67
    try: q=S.lsq(x,35,8.);q=S.lsq(q.x,25,8.)
    except Exception: return None
    return float(2*q.cost),q.x.tolist()
def shake(a):
    x0,seed=a;rng=np.random.default_rng(seed);prep(True,True);x=np.array(x0);c=1e99
    for k in range(2):
        y=x+rng.normal(0,1,20)*S.XS*rng.choice([.1,.4,1.5])*np.r_[.05,.1,.5,.5,1,.1,.5,.5,.5,1,2,1,1,1,1,1,1,1,1,1];y[19]=0.
        try: q=S.lsq(y,45,8.)
        except Exception: continue
        if 2*q.cost<c: c,x=float(2*q.cost),q.x
    return c,np.asarray(x).tolist()
if __name__=='__main__':
    from multiprocessing import Pool
    m=sys.argv[1];os.makedirs(CK,exist_ok=True)
    if m=='scan':
        prep(False,False);n,s=int(sys.argv[2]),int(sys.argv[3])
        with Pool(4) as p: Q=sorted([q for q in p.imap_unordered(one,[(s+i,v,len(sys.argv)>4) for i,v in enumerate(np.linspace(46,75,n))]) if q])
        json.dump(Q,open(J('scan' if len(sys.argv)<5 else 'gscan'),'w'));[print('%.1f'%c,{k:round(v,2) for k,v in rms(x).items()},told(x)) for c,x in Q[:14]]
    if m=='join':
        Q=sorted(json.load(open(J('scan')))+json.load(open(J('gscan'))));Z=[]
        for q in Q:
            if all(abs(S.tilt(q[1])-S.tilt(z[1]))>4 or abs(q[1][11]-z[1][11])>.08 for z in Z) and abs(q[1][5]-58.4)<3: Z.append(q)
        with Pool(4) as p: W=sorted([w for w in p.map(far,[(q[1],i) for i,q in enumerate(Z[:int(sys.argv[2])])],chunksize=1) if w])
        json.dump(W,open(J('join'),'w'));prep(True,True);[print('%.1f'%c,{k:round(v,2) for k,v in rms(x).items()},told(x)) for c,x in W]
    if m=='grid':                         # the family Gaia's velocities pick (star 3 the bright one), over the outer orbit's node and inclination
        Q=[q for q in json.load(open(J('polish')))+json.load(open(J('join'))) if 90<math.degrees(math.atan2(q[1][8],q[1][7]))%360<270 and rms(prep(True,True) or q[1])['K2']<1.05][:3];print(len(Q),[round(S.tilt(q[1]),1) for q in Q],flush=True)
        jobs=[(q[1],o,i,k) for q in Q[1:2] for o in(-3,0,3) for i in(92.6,94.5) for k in(93.5,92.,88.,86.5)][:int(sys.argv[2])]
        with Pool(4) as p: W=sorted([w for w in p.imap_unordered(grid,jobs,chunksize=1) if w])
        json.dump(W,open(J('grid'),'w'));prep(True,True);[print('%.1f'%c,{k:round(float(v),2) for k,v in rms(x).items()},told(x),flush=True) for c,x in W[:12]]
    if m=='polish':                       # from the best joins: small shakes, refits; the leaders are kept
        Q=[(c,x[:4]+[y]+x[5:9]+[93.5]+[z]+x[11:]) for c,x in json.load(open(J('join')))[:3] for y,z in((x[4],x[10]),(180-x[4],-x[10]))]+(json.load(open(J('polish')))[:6] if os.path.exists(J('polish')) else []);n=int(sys.argv[2])
        with Pool(4) as p: W=sorted([w for w in p.map(shake,[(Q[i%len(Q)][1],100+i) for i in range(n)],chunksize=1) if w])
        json.dump(W,open(J('polish'),'w'));json.dump(dict(names=S.NM,chi2=W[0][0],x=W[0][1]),open(os.path.join(D,'r1026-solution.json'),'w'));prep(True,True);[print('%.1f'%c,{k:round(float(v),2) for k,v in rms(x).items()},told(x),'\n     ',S.line(c,x)) for c,x in W[:6]]
    if m=='show':
        prep(True,True);x=np.array(json.load(open(os.path.join(D,'r1026-solution.json')))['x']);r0=S.times(x);J_=np.array([(S.times(x+np.eye(20)[i]*S.XS*.02)-S.times(x-np.eye(20)[i]*S.XS*.02))/.04 for i in range(20)]).T;V=np.linalg.pinv(J_.T@J_)*np.outer(S.XS,S.XS)*max(1,(r0**2).sum()/(len(r0)-20));print('chi2 %.1f for %d times, as many depths and %d priors; rms (min)'%((r0**2).sum(),len(S.EV),len(S.prior(x))),{k:round(float(v),2) for k,v in rms(x).items()});print(told(x))
        for a,b,c in zip(S.NM,x,np.sqrt(np.diag(V))): print('  %-3s %11.4f +- %.4f'%(a,b,c))
        print('Gaia orbit terms (phase at two dates, e cos w, e sin w, i, size; in sigma):',np.round(S.gaia(x),1));print('eclipses: BTJD, kind, seen less model (min), depth seen, model');[print('  %.4f %+d %+5.1f  %.3f %.3f'%(o[1],o[0],o[2]*1440,o[3],o[4])) for o in S.times(x,full=True)]
        P=3.24044;E=[o for o in S.seasons(x,4380,4700) if o[0]>0];print('primaries to come (UTC):',', '.join(S.iso(o[1]) for o in E[:12]));T0=np.array([o[1] for o in E]);n=np.round((T0-T0[0])/P);print('swing about a straight clock over the next 320 d: %.0f min'%(np.ptp(T0-np.polyval(np.polyfit(n,T0,1),n))*1440),', mean period %.5f d'%np.polyfit(n,T0,1)[0])
        L=[o for o in S.seasons(x,310,3830) if o[0]>0];T0=np.array([o[1] for o in L]);n=np.arange(len(T0));print('mean period 2015-2025: %.6f d over %d primaries; depth %.3f to %.3f'%(np.polyfit(n,T0,1)[0],len(T0),min(o[3] for o in L),max(o[3] for o in L)))
