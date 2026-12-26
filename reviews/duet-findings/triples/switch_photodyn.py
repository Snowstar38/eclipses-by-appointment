"""The switching or fast-changing pairs R1337, R1857, R776, R755, R1341, R2502, R2916, R3227, R2776, R1296 and R3333 as three stars, with a73_photodyn.py's machinery: every eclipse's time and depth and every season without eclipses, then all the light at once.
Gaia's outer orbit, where there is one, is not used in the fit unless a step says so.
Steps (search files go to ~/.cache/duet-switch; the results are switch-<row>.json):
  <row> data             QLP light in 30-min bins, sector clocks corrected, slow changes taken off; the eclipses' times and depths; the empty seasons
  <row> scan LO HI N S   N starts at outer periods LO to HI d (even in log)
  <row> dr4 N            N starts on Gaia DR4's outer orbit instead (with GAIA=1; TILT=lo,hi keeps them to those tilts); ST sets the steps per inner orbit (16; 10 is enough for R2916, R755 needs 32)
  <row> hop K S          perturb and refit the best ones;  <row> light: all the light at once;  <row> show: the result;  <row> families: the other solutions and their eclipse seasons
Run from the repository root:  python3 reviews/duet-findings/triples/switch_photodyn.py <row> <step>   (needs numba, SciPy, Astropy, tess-point)"""
import os;os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
import sys,json,math,glob,time,numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import CubicSpline
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import a73_photodyn as A
CDIR=os.path.expanduser(os.environ.get('CACHE','~/.cache/duet-switch'));os.makedirs(CDIR,exist_ok=True);NM=A.NM+['q']
# tic, ra, dec, first and last sector, clock P, E0, secondary's phase, reference time; half window for the search of an eclipse (d); the system's TESS-band absolute magnitude and how far each star may sit from the main sequence (mag); smallest depth that is an eclipse
ROWS={'R1337':dict(tic=366409032,ra=126.450806,dec=8.481920,P=9.5595,E0=2505.85,sec=.367,TR=2700.,w=.35,MT=5.4,EM=(.35,.35,99.),dmin=.006,quad=True),
 'R1857':dict(tic=95816910,ra=161.254171,dec=19.735763,P=9.5099,E0=1908.45,sec=.514,TR=2300.,w=.3,MT=2.6,EM=(.35,.35,.6),E3=.25,dmin=.006,quad=False),
 'R776':dict(tic=378411251,ra=155.383486,dec=-62.117478,P=3.1885,E0=3027.30,sec=.5,TR=3040.,w=.12,MT=.0,EM=(.5,.5,3.),E3=.6,thin=3,M3=(2.5,.4),dmin=.008,quad=False),
 'R755':dict(tic=271053559,ra=132.190533,dec=-43.368671,P=24.655,E0=3735.576,sec=.4287,TR=3730.,w=.45,fh=.33,K1=(30.08,1.),extra=[(0,4351.95,.3,0.,0.),(0,4362.52,.3,0.,0.),(0,4376.61,.3,0.,0.)],MT=2.2,EM=(.35,.5,.5),M1=(1.88,.15),dmin=.01,quad=False,med=3.),
 'R2502':dict(tic=334486349,ra=330.877318,dec=64.113807,P=13.80138,E0=2861.51,sec=.4467,TR=2900.,w=.45,fh=.33,med=3.,K1=(49.9,5.5),MT=.4,EM=(3.,.6,99.),E3=.2,M1=(1.8,.25),R1=(3.1,.5),dmin=.012,quad=False),
 'R2916':dict(tic=409899510,ra=126.926248,dec=-17.161463,P=3.276627,E0=3718.5208,sec=.4998,TR=3700.,w=.12,fh=.12,cov=.55,cube='r2916-cube-lc.npz',gs=.12,MT=3.55,EM=(.4,.4,99.),M1=(1.05,.12),dmin=.006,quad=False),
 'R1692':dict(tic=397355417,ra=70.685208,dec=20.504194,P=42.711,E0=2523.9437,sec=.5045,TR=2900.,w=.5,fh=.35,med=3.,cov=.6,MT=5.1,EM=(.4,.4,99.),dmin=.01,quad=False),
 'R1296':dict(tic=282651115,ra=312.21622,dec=27.417571,P=7.88373,E0=2423.26393,sec=.4903,TR=2430.,w=.32,fh=.22,med=3.,cov=.6,MT=3.6,EM=(.5,.5,99.),dmin=.008,quad=False),
 'R2776':dict(tic=224292846,ra=184.052864,dec=55.463508,P=10.6939,E0=1856.4548,sec=.628,TR=1900.,w=.32,fh=.2,med=3.,cov=.6,MT=4.25,EM=(.4,.4,99.),dmin=.008,quad=False),
 'R3333':dict(tic=207581780,ra=206.644151,dec=-57.427982,P=10.214292,E0=2650.8706,sec=.4989,TR=2700.,w=.3,fh=.2,med=3.,cov=.55,cube='r3333-cube-lc.npz',gs=.08,MT=2.5,EM=(.5,.5,99.),dmin=.006,quad=False),
 'R4726':dict(tic=352566383,ra=326.3744241,dec=-76.6094899,P=6.9702,E0=3141.80,sec=.5,TR=3140.,w=.3,fh=.2,med=3.,cov=.55,MT=3.43,EM=(.4,.5,.5),E3=.1,M1=(1.08,.1),R1=(1.38,.12),dmin=.0045,quad=False),   # triply eclipsing: r4726_photodyn.py fits it
 'R4162':dict(tic=307438724,ra=125.8312584,dec=-67.219455,P=11.129,E0=1525.791,sec=.514,TR=1530.,w=.42,fh=.2,med=3.,cov=.6,MT=4.1,EM=(.4,.4,.5),dmin=.01,quad=False,OP=(199.74,2.,.353,.04,90.01,1.)),
 'R4152':dict(tic=81613361,ra=123.5628735,dec=-47.3276166,P=9.1861,E0=2231.965,sec=.5,TR=2255.,w=.3,fh=.15,med=3.,cov=.6,MT=3.09,EM=(.5,.5,.5),dmin=.009,quad=False,OP=(87.504,1.,.186,.04,88.53,2.)),   # four grazing eclipses in 2021, 87.5-d outer orbit
 'R1003':dict(tic=436693263,ra=193.786609,dec=-65.53488,P=2.8787,E0=4079.9782,sec=.1903,TR=4080.,w=.2,fh=.2,MT=6.71,EM=(.4,.4,.4),E3=.2,dmin=.006,gs=.1,quad=False,iso=((.1,.2,.3,.4,.5,.6,.7,.8,1.,1.2),(9.9,8.95,8.35,7.9,7.45,7.0,6.6,6.2,5.5,4.7),(.37,.50,.60,.67,.73,.80,.88,.95,1.1,1.25))),   # iso: masses, TESS-band magnitudes and radii near 15 Myr
 'R2912':dict(tic=319440860,ra=328.2180417,dec=3.8748889,P=6.836162,E0=3367.1758,sec=.4950,TR=3180.,w=.35,fh=.2,med=3.,cov=.6,MT=2.5,EM=(.5,.5,2.),E3=.6,dmin=.01,gs=.25,DE=.25,quad=False),   # r2912_photodyn.py fits it: a neighbour as bright, 14" off, dilutes TESS's depths by an unknown share in each sector
 'R3227':dict(tic=24083469,ra=314.061423,dec=-6.764263,P=8.17778,E0=3689.6287,sec=.36906,TR=3500.,w=.2,fh=.2,K1=(40.98,.5),MT=2.0,EM=(.4,.6,99.),E3=.2,M1=(1.95,.2),R1=(1.6,.2),dmin=.0025,quad=False),
 'R1341':dict(tic=376686809,ra=340.687564,dec=71.735643,P=4.02963,E0=2724.246,sec=.456,TR=2900.,w=.36,fh=.16,MT=1.6,EM=(3.,.5,99.),E3=.2,M1=(1.5,.2),R1=(2.5,.5),dmin=.004,quad=True)}
def fetch(r,c):
    """The row's QLP light curves (sectors 1-98) from MAST's public bucket."""
    import io,urllib.request,urllib.error
    from astropy.io import fits
    from tess_stars2px import tess_stars2px_function_entry as X
    D={};t='%016d'%c['tic']
    for sec in sorted({int(v) for v in X(0,c['ra'],c['dec'])[3] if 1<=v<=98}):
        for v in('v01','v02'):
            try: b=urllib.request.urlopen(f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{sec:04d}/{t[:4]}/{t[4:8]}/{t[8:12]}/{t[12:]}/hlsp_qlp_tess_ffi_s{sec:04d}-{t}_tess_{v}_llc.fits',timeout=60).read()
            except urllib.error.HTTPError: continue
            d=fits.open(io.BytesIO(b))[1].data;D[r,sec]={k:np.array(d[k],float) for k in('TIME','SAP_FLUX','QUALITY')};break
    return D
def data(r,c):
    sys.path[:0]=[os.path.join(H,'..','timing'),os.path.join(H,'..','second-eclipsers')];import time_offsets as TO,search as S
    D={(r,int(k[1:])):dict(TIME=v[0].astype(float),SAP_FLUX=v[1].astype(float),QUALITY=np.zeros(v.shape[1])) for k,v in np.load(os.path.join(H,c['cube'])).items()} if 'cube' in c else fetch(r,c);O=[];E=[]
    f0=lambda q,t:1-q[1]*np.clip((q[2]/2-np.abs(t-q[0]))/(q[2]/2*q[3]),0,1)
    for (row,s),d in sorted(D.items(),key=lambda x:x[0][1]):
        if row!=r: continue
        t,f=d['TIME'],d['SAP_FLUX'];k=np.isfinite(t)&np.isfinite(f)&((d['QUALITY'].astype(int)&~4096)==0);t,f=t[k],f[k]/np.nanmedian(f[k]);b=np.floor(t*48).astype(int);b-=b[0];n=np.bincount(b);g=n>0;t,f=np.bincount(b,t)[g]/n[g],np.bincount(b,f)[g]/n[g]
        ph=((t-c['E0'])/c['P'])%1;m=(np.abs((ph+.5)%1-.5)*c['P']<c['w'])|(np.abs(ph-c['sec'])*c['P']<c['w']);win=c.get('med',1.5)
        y=f/S.rmed(t,f,~m,win);g=np.diff(t)>.25;ed=np.r_[t[0],t[1:][g],t[:-1][g],t[-1]];ok=np.isfinite(y)&(np.min(np.abs(t[:,None]-ed[None]),1)>.1);tt=t-np.ravel(TO.correction_min(s,t,c['ra'],c['dec'],tic=c['tic']))/1440*('cube' not in c)   # the cubes keep their own good clock
        if 'cube' in c:   # eclipse windows only: a straight line through each one's shoulders
            j=np.r_[0,np.where(g)[0]+1,len(t)];m=(np.abs((ph+.5)%1-.5)*c['P']<.065)|(np.abs(ph-c['sec'])*c['P']<.065);y=f*np.nan;ok[:]=True
            for a,b in zip(j[:-1],j[1:]):
                k=np.arange(a,b);o=k[~m[k]]
                if (t[o]<t[k].mean()).sum()>1 and (t[o]>t[k].mean()).sum()>1: y[k]=f[k]/np.polyval(np.polyfit(t[o]-t[a],f[o],1),t[k]-t[a])
            ok=np.isfinite(y)
        q=ok&~m;sd=1.4826*np.median(np.abs(np.diff(y[q])))/1.414;loc=np.array([np.std(y[max(0,i-12):i+13]) for i in range(len(y))]);ok&=~(q&((np.abs(y-1)>6*sd)|(loc>(99. if 'cube' in c else 3.5)*sd)));O+=[(s,a,b,sd) for a,b in zip(tt[ok],y[ok])]
        T,Y=tt[ok],y[ok]
        for ph0,kd in((0.,1),(c['sec'],-1)):
            for n in range(int((T[0]-c['E0'])/c['P'])-2,int((T[-1]-c['E0'])/c['P'])+3):
                x=c['E0']+(n+ph0)*c['P'];k=np.abs(T-x)<c['w']
                if k.sum()<c['w']*96*c.get('cov',.7): continue
                a,z=T[k],1-Y[k];sm=np.convolve(z,np.ones(3)/3,'same')
                if sm[1:-1].max()<c['dmin']*.7: E.append((s,0,x,.05,max(0.,float(np.mean(z[np.abs(a-x)<.1])) if (np.abs(a-x)<.1).any() else 0.),0.));continue
                j=1+sm[1:-1].argmax();x=a[j];h=c.get('fh',.2);k=np.abs(T-x)<h;a,z=T[k],Y[k]
                if (a<x-.04).sum()<3 or (a>x+.04).sum()<3 or (np.abs(a-x)<.04).sum()<2: continue
                q=least_squares(lambda q:(f0(q,a)-z)/sd,[x,1-z.min(),.17,.7],bounds=([x-.1,.002,.05,.2],[x+.1,.9,2*h,1]),x_scale=[.01,.01,.02,.1]);J=np.linalg.pinv(q.jac.T@q.jac)*max(1,2*q.cost/max(1,len(a)-4))
                E.append((s,kd,q.x[0],max(float(np.sqrt(J[0,0])),5e-4),1-float(z.min()),q.x[2]*24))
    np.savetxt(os.path.join(H,f'switch-{r}-light.csv'),O,fmt=['%d','%.5f','%.6f','%.6f'],delimiter=',',header='sector,btjd,flux,sigma',comments='');np.savetxt(os.path.join(H,f'switch-{r}-events.csv'),sorted(E,key=lambda o:o[2]),fmt=['%d','%d','%.5f','%.5f','%.4f','%.3f'],delimiter=',',header='sector,kind,btjd,err_d,depth,t14_h',comments='')
# starting values M1 M2 R1 R2 R3 m3 range, (h1,k1), bounds on P1, outer period
START={'R1337':dict(M=(.55,.52),R=(.55,.53,.75),m3=(.1,1.2),h1=.21,k1=(-.1,.1),LM=(.1,.79)),'R1857':dict(M=(1.08,.72),R=(1.1,.68,1.4),m3=(.8,1.6),h1=.02,k1=(-.1,.1),LM=(.04,.6)),
 'R776':dict(M=(1.2,.8),R=(1.25,.8,3.5),m3=(2.,3.),h1=0.,k1=(-.03,.03),LM=(.01,.9)),'R755':dict(M=(1.88,.82),R=(1.45,.77,.6),m3=(.5,1.1),h1=-.112,k1=(-.03,.06),LM=(.05,.01)),
 'R2502':dict(M=(1.8,1.45),R=(3.1,1.6,.9),m3=(.2,1.4),h1=-.08,k1=(.09,.15),LM=(.18,.33)),
 'R2916':dict(M=(1.05,1.),R=(1.1,1.05,.5),m3=(.3,1.3),any=True,h1=0.,k1=(-.03,.03),LM=(.46,.02)),
 'R1692':dict(M=(.78,.76),R=(.75,.73,.4),m3=(.2,.8),any=True,h1=.007,k1=(-.1,.1),LM=(.44,.02)),
 'R1296':dict(M=(1.12,.68),R=(1.2,.66,.4),m3=(.08,1.),any=True,h1=-.015,k1=(-.15,.15),LM=(.06,.02)),
 'R2776':dict(M=(.98,.65),R=(1.,.63,.45),m3=(.2,.9),any=True,h1=.2,k1=(-.25,.25),LM=(.12,.02)),
 'R3333':dict(M=(1.3,1.1),R=(1.6,1.2,.7),m3=(.3,1.2),any=True,h1=0.,k1=(-.2,.2),LM=(.35,.03)),
 'R4726':dict(M=(1.08,.42),R=(1.38,.41,.54),m3=(.35,.8),any=True,h1=0.,k1=(-.08,.08),LM=(.009,.024)),
 'R4162':dict(M=(.93,.91),R=(.92,.9,.5),m3=(.15,.9),any=True,h1=.02,k1=(-.2,.2),LM=(.46,.02)),
 'R4152':dict(M=(.9,.8),R=(.95,.8,1.4),m3=(.5,1.5),any=True,h1=0.,k1=(-.2,.2),LM=(.1,.7)),
 'R1003':dict(M=(.45,.38),R=(.70,.65,.65),m3=(.1,.9),any=True,h1=.488,k1=(-.25,.25),LM=(.28,.35)),
 'R2912':dict(M=(.95,.95),R=(1.,1.,1.8),m3=(1.,2.2),any=True,h1=-.008,k1=(-.1,.1),LM=(.12,.76)),
 'R3227':dict(M=(1.95,.65),R=(1.6,.63,.6),m3=(.4,1.),any=True,h1=.206,k1=(-.1,.1),LM=(.01,.01)),
 'R1341':dict(M=(1.5,.75),R=(2.3,.78,.6),m3=(.2,1.4),h1=.08,k1=(-.08,.05),LM=(.017,.45))}
CUT=float(os.environ.get('CUT',9e9))   # leave out every eclipse after this BTJD
SINCE=float(os.environ.get('SINCE',0))   # leave out everything before this BTJD (searches only)
BAD={'R4152':((3705.8,3706.4),),'R4162':((2098.5,2099.8),(2193.3,2193.7),(2271.,2272.4),(2988.8,2990.2)),'R1296':((1709.2,1710.3),(1736.8,1738.),(2816.9,2818.),(2821.,2821.7)),'R2776':((1899.,1900.),),'R2502':((1791.,1792.2),(1799.19,1799.21),(1812.,1813.)),'R1341':((2003.,2003.5),(2724.2,2724.7),(2889.1,2889.8),(2903.1,2903.7)),'R755':((2255.,2256.6),),'R3227':((2817.4,2817.8),),'R1337':((2228.,2229.2),(2247.5,2248.5),(2565.9,2567.3)),'R776':((1569.,1571.3),(1578.9,1586.),(1596.,1600.1),(1610.5,1614.6),(2280.,2282.),(2293.5,2295.),(2307.,2309.),(2312.9,2313.2),(3774.,3776.))}
def setup(r):
    """Row r's events, bounds and scales; the parameters are a73_photodyn's 19 and q, a slow change of the clock (min/yr^2)."""
    global EV,LO,HI,XS,C,ROW,FWD,BACK,HH
    ROW=r;C=ROWS[r];A.T0R=C['TR'];EV=np.loadtxt(os.path.join(H,f'switch-{r}-events.csv'),delimiter=',',skiprows=1)[:,1:];b=np.zeros(len(EV),bool)
    for a,z in BAD.get(r,()): b|=(EV[:,1]>a)&(EV[:,1]<z)
    EV=EV[~b&(EV[:,1]<CUT)&(EV[:,1]>SINCE)];EV=np.vstack([EV]+[C[k] for k in('extra','more') if k in C]);m=START[r];P=C['P'];FWD=EV[:,1].max()-C['TR']+30;BACK=C['TR']-EV[:,1].min()+30;HH=P/int(os.environ.get("ST",16))
    T1=C['E0']+P*round((C['TR']-C['E0'])/P);C['T1']=T1;M1,M2=m['M'];R1,R2,R3=m['R']
    LO=[P-.25,T1-.6,-.6,-.6,70,20,C['TR']-1300,-.8,-.8,50,-200,.05,.45*M1,.4*M2,.45*R1,.45*R2,.3*R3,0,0,-15];HI=[P+.25,T1+.6,.6,.6,110,1900,C['TR']+1300,.8,.8,130,200,3.5,1.8*M1,1.8*M2,1.8*R1,1.8*R2,2.5*R3,.49,.985,15]
    XS=np.array([.003,.01,.01,.02,.3,.3,.5,.05,.05,.3,1,.05,.05,.05,.04,.03,.05,.01,.01,.5]);LO,HI=np.array(LO,float),np.array(HI,float)
MS=lambda M:M**.9 if M<1.05 else M**1.25
MM=np.array([.15,.23,.37,.44,.50,.57,.63,.70,.73,.82,.88,.94,1.02,1.08,1.33,1.61,1.9,2.5]);MT=np.array([12.1,11.,9.6,8.7,8.05,7.4,7.05,6.3,6.,5.45,5.05,4.7,4.1,3.9,3.,2.35,1.6,.5])   # main-sequence masses and TESS-band absolute magnitudes (Pecaut & Mamajek's sequence, rounded)
RV=bool(os.environ.get('RV'))   # RV=1: Gaia DR4's epoch velocities join the fit (star 1's in R2502, star 3's in R776 and R1857)
TILT=[float(v) for v in os.environ.get('TILT','0,180').split(',')]   # dr4 starts only between these tilts, deg
GAIA=bool(os.environ.get('GAIA'))   # GAIA=1: Gaia DR4's outer orbit joins the fit
G3={'R1857':dict(P=259.12,Tp=936.875-120.403,e=.1706,w=221.82,i=84.563,sP=1.5,se=.028,sw=9.3,si=1.,sT=3.,a0=.8744/3.0068,sa=.012),
 'R776':dict(P=58.99,Tp=936.875-5.479,e=.2822,w=149.07,i=85.97,sP=.15,se=.013,sw=3.3,si=9.2,sT=.7,a0=.1323/.9016,sa=.028,K=38.5),
 'R2912':dict(P=131.430,Tp=936.875+22.326,e=.3434,w=96.135,i=90.,sP=.3,se=.045,sw=9.3,si=20.,sT=2.8,a0=.1,sa=1.,K=33.53,sK=4.),   # no astrometric size at hand; K runs low, as the pair's own lines blend with star 3's
 'R2916':dict(P=124.52,Tp=936.875-6.670,e=0.418,w=54.22,i=107.97,sP=.3,se=.15,sw=16.,si=5.2,sT=5.3,a0=.122,sa=.0145),
 'R1692':dict(P=1581.44,Tp=936.875+363.07,e=.3179,w=30.72,i=64.617,sP=22.4,se=.03,sw=5.1,si=.7,sT=16.,a0=2.67037/4.05555,sa=.01),
 'R1296':dict(P=758.8,Tp=936.875-102.870,e=.4707,w=60.36,i=110.77,sP=16.8,se=.24,sw=20.,si=6.1,sT=39.,a0=.1211/1.3606,sa=.018),
 'R2776':dict(P=509.184,Tp=936.875-190.224,e=.155,w=53.24,i=85.302,sP=.94,se=.031,sw=10.,si=.6,sT=13.9,a0=.93042/2.54734,sa=.006),
 'R3333':dict(P=550.72,Tp=924.943,e=.1166,w=122.35,i=105.35,sP=3.,se=.05,sw=25.,si=2.,sT=30.,a0=.5317/1.9492,sa=.012),
 'R1003':dict(P=205.591,Tp=936.875-76.331,e=.483,w=97.80,i=65.965,sP=.3,se=.037,sw=4.1,si=1.4,sT=2.4,a0=.80306/8.96839,sa=.003),
 'R3227':dict(P=786.27,Tp=980.59,e=.3693,w=81.16,i=83.28,sP=8.,se=.05,sw=10.,si=2.,sT=20.,a0=.41849,sa=.02),
 'R755':dict(P=290.73,Tp=936.875+125.567,e=.0877,w=209.43,i=69.45,sP=2.,se=.08,sw=53.,si=2.6,sT=10.,a0=.5246/2.3519,sa=.012)}   # Gaia DR4's Orbital solutions (periastron counted from J2017.5)
def outer(p):
    """Outer orbit's light centre: semi-major axis (au), and star 3's argument of periastron (deg)."""
    a=(sum(p[11:14])*(p[5]/365.25)**2)**(1/3);return a*(p[18]-p[11]/sum(p[11:14])),math.degrees(math.atan2(p[8],p[7]))
def conj(P,Tp,e,w):
    nu=1.5*math.pi-math.radians(w);E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));return Tp+P*(E-e*math.sin(E))/2/math.pi
EPOCHS=(400.,1500.)   # two dates inside Gaia DR4's span
def elements(X,V,m):
    """Star 3's orbit about the pair at one instant: e cos w, e sin w, mean longitude from the sky plane (deg)."""
    mu=A.G*m.sum();r=X[2]-(m[0]*X[0]+m[1]*X[1])/(m[0]+m[1]);v=V[2]-(m[0]*V[0]+m[1]*V[1])/(m[0]+m[1]);h=np.cross(r,v);n=np.array([-h[1],h[0],0.]);n/=np.linalg.norm(n);q=np.cross(h,n);q/=np.linalg.norm(q);R=np.linalg.norm(r);ev=np.cross(v,h)/mu-r/R;e=np.linalg.norm(ev);w=math.atan2(ev@q,ev@n);nu=math.atan2(r@q,r@n)-w;E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));return ev@n,ev@q,math.degrees(E-e*math.sin(E)+w)
def gaia(p):
    """The model run back to two dates in Gaia's span: where star 3 is on its orbit, its eccentricity and periastron, the inclination, the light centre's (and star 3's velocity) amplitude."""
    g=G3[ROW];a,w=outer(p);O=[];S=[]
    if RV: return [(p[9]-g['i'])/g['si'],(abs(a)-g['a0'])/(2*g['sa']+.02)]   # the velocities themselves give the rest
    if math.hypot(p[7],p[8])>.9 or math.hypot(p[2],p[3])>.75: return [30.]*(6+('K' in g))
    x,v,m=A.state(p,False)
    try:
        for t in EPOCHS: n=max(1,int(abs(t-A.T0R)/HH)+1);X,V=A.track(x,v,m,(t-A.T0R)/n,n);S.append(elements(X[-1],V[-1],m))
    except ValueError: return [30.]*(6+('K' in g))   # the triple came apart
    for flip in(0,)if'K' in g else(0,180):   # astrometry alone cannot tell the ascending node; velocities can
        gw=g['w']+flip;z=[((q[2]-gw-360*(t-g['Tp'])/g['P']+180)%360-180)/360*g['P']/g['sT'] for q,t in zip(S,EPOCHS)];O.append(z+[(np.mean([q[0] for q in S])-g['e']*math.cos(math.radians(gw)))/max(.03,g['se']),(np.mean([q[1] for q in S])-g['e']*math.sin(math.radians(gw)))/max(.03,g['se'])])
    O=min(O,key=lambda z:sum(v*v for v in z));return O+[(p[9]-g['i'])/g['si'],(abs(a)-g['a0'])/(2*g['sa']+.02)]+([(29.7847*(sum(p[11:14])*(p[5]/365.25)**2)**(1/3)*(p[12]+p[13])/sum(p[11:14])*math.sin(math.radians(p[9]))/(p[5]/365.25)/math.sqrt(max(.05,1-p[7]**2-p[8]**2))-g['K'])/g.get('sK',1.)] if 'K' in g else [])
def prior(p):
    """Each star's share of the system's TESS-band light against its mass on the main sequence, main-sequence radii, a small outer eccentricity; star 1's own mass and radius where known."""
    L=[1-p[17]-p[18],p[17],p[18]];M=[p[12],p[13],p[11]];c=C;mm,mt,mr=c.get('iso',(MM,MT,None));ms=(lambda m:float(np.interp(m,mm,mr))) if mr else MS;z=[(c['MT']-2.5*math.log10(max(l,1e-6))-np.interp(m,mm,mt))/e for l,m,e in zip(L,M,c['EM'])]
    z+=[(p[14]-ms(M[0]))/(.1*p[14]) if 'R1' not in c else (p[14]-c['R1'][0])/c['R1'][1],(p[15]-ms(M[1]))/(.1*p[15])]+[(p[16]-ms(M[2]))/(c.get('E3',.12)*p[16]),p[7]/.35,p[8]/.35,p[19]/(4. if c['quad'] else .01)]
    if GAIA and ROW in G3: z+=gaia(p)
    if 'K1' in c: z+=[(29.7847*((p[12]+p[13])*(p[0]/365.25)**2)**(1/3)*p[13]/(p[12]+p[13])/(p[0]/365.25)/math.sqrt(max(.05,1-p[2]**2-p[3]**2))-c['K1'][0])/c['K1'][1]]   # Gaia's velocity orbit of star 1
    if 'OP' in c and GAIA: o=c['OP'];z+=[(p[5]-o[0])/o[1],(math.hypot(p[7],p[8])-o[2])/o[3],(p[9]-o[4])/o[5]]   # Gaia's outer period, eccentricity and inclination, where nothing more of its orbit is at hand
    if 'M3' in c: z+=[(p[11]-c['M3'][0])/c['M3'][1]]
    if 'M1' in c: z+=[(p[12]-c['M1'][0])/c['M1'][1]]
    return np.array(z,float)
TE,DE=.004,.08
def tracks(p):
    x,v,m=A.state(p,False);Xp,Vp=A.track(x,v,m,HH,int(FWD/HH));Xm,Vm=A.track(x,v,m,-HH,int(BACK/HH));return Xp,Vp,Xm,Vm
def times(p,pr=True,full=False):
    nv=len(velocities(ROW)[0]) if RV else 0
    if math.hypot(p[7],p[8])>.9 or math.hypot(p[2],p[3])>.75: return np.full(2*len(EV)+nv+(len(prior(p)) if pr else 0),50.)
    K=tracks(p);r=[];L=[1-p[17]-p[18],p[17]];R=p[14:16];O=[]
    for kd,t,e,d,_ in EV:
        tc,s,k=A.meet(t,A.T0R,*K,HH);tc+=p[19]*((t-A.T0R)/365.25)**2/1440;s/=A.RS;i=0 if k>0 else 1;dm=L[i]*A.lost(s/R[i],R[1-i]/R[i]);DE=C.get('DE',globals()['DE'])
        if full: O.append((kd,t,t-tc,d,dm,k,s/(R[0]+R[1])))
        # a grazing miss is penalised by its distance so that the search has a slope
        r+=[(t-tc)/math.hypot(TE,e),((dm-d)/math.hypot(DE*d,.0015) if s<R[0]+R[1] else -d/math.hypot(DE*d,.0015)-(s-R[0]-R[1])*3) if k==kd else 20.] if kd else [0.,min(dm/.0015,10+dm/.01)]
    if full: return O
    if RV: r=np.r_[r,speeds(p)]
    r=np.nan_to_num(np.clip(r,-1e4,1e4),nan=50.)
    return np.r_[r,prior(p)] if pr else np.array(r)
def start(rng,P2):
    m=START[ROW];d=rng.uniform(0,60) if rng.random()<.8 else rng.uniform(120,180)
    if m.get('any'): d=rng.uniform(0,180)
    return np.clip([C['P']+rng.normal(0,.01),C['T1']+rng.normal(0,.03),m['h1']+rng.normal(0,.02),rng.uniform(*m['k1']),90+rng.uniform(-4,4),P2,A.T0R+rng.uniform(-.5,.5)*P2,rng.normal(0,.2),rng.normal(0,.2),90+rng.normal(0,8),rng.choice([-1,1])*d,rng.uniform(*m['m3']),*m['M'],*m['R'],*m['LM'],0.],LO+1e-6,HI-1e-6)
def lsq(x,n,f=4.,**k): return least_squares(times,np.clip(x,LO+1e-6,HI-1e-6),bounds=(LO,HI),x_scale=XS,loss='soft_l1',f_scale=f,max_nfev=n)
def dr4(a):
    """One start on Gaia DR4's outer orbit (either node), fitted to times and depths, loose then tight."""
    global TE,DE
    r,seed=a;setup(r);rng=np.random.default_rng(seed);g=G3[r];best=(1e99,None);f=180*(seed%2);TE,DE=.004,.08
    for _ in range(int(os.environ.get('ND',40))*(1 if TILT==[0,180] else 8)):
        x=start(rng,g['P']);x[5]=g['P']+rng.normal(0,.15 if RV else 1);x[7]=g['e']*math.cos(math.radians(g['w']+f));x[8]=g['e']*math.sin(math.radians(g['w']+f));t=conj(g['P'],g['Tp'],g['e'],g['w']+f);x[6]=t+round((A.T0R-t)/g['P'])*g['P']+rng.normal(0,3);x[9]=g['i']
        if not TILT[0]<=tilt(x)<=TILT[1]: continue
        c=np.log1p((times(x,False)/8)**2).sum()
        if c<best[0]: best=(c,x)
    q=lsq(best[1],25);TE,DE=.0006,.02;q=lsq(q.x,30);return float(2*q.cost),[float(v) for v in q.x]
def job(a):
    r,seed,P2,nd=a;setup(r);rng=np.random.default_rng(seed);best=(1e99,None)
    for _ in range(nd):
        x=start(rng,P2*rng.uniform(.99,1.01));c=np.log1p((times(x,False)/8)**2).sum()
        if c<best[0]: best=(c,x)
    try: q=lsq(best[1],30);q=lsq(q.x,25)
    except Exception: return None
    return float(2*q.cost),[float(v) for v in q.x],P2
def hop(a):
    r,x,seed,n=a;setup(r);rng=np.random.default_rng(seed);x=np.array(x);c=1e99
    for k in range(n):
        y=x+(0 if k==0 else 1)*rng.normal(0,1,20)*XS*rng.choice([.5,2,6,15])
        try: q=lsq(y,40)
        except Exception: continue
        if 2*q.cost<c: c,x=float(2*q.cost),q.x
    return c,[float(v) for v in x]
def line(c,x): return '%.1f '%c+' '.join('%s %.4g'%(a,b) for a,b in zip(NM,x))
def use(r,thin=None):
    """The light: every eclipse window of the pair (seasons without eclipses included) ;  `thin` adds every so many points elsewhere."""
    global T,Y,SG,SS
    thin=thin or ROWS[r].get('thin',10**9);d=np.loadtxt(os.path.join(H,f'switch-{r}-light.csv'),delimiter=',',skiprows=1);c=ROWS[r];b=d[:,1]>CUT
    for a,z in BAD.get(r,()): b|=(d[:,1]>a)&(d[:,1]<z)
    d=d[~b];ph=((d[:,1]-c['E0'])/c['P'])%1;k=(np.abs((ph+.5)%1-.5)*c['P']<c['w'])|(np.abs(ph-c['sec'])*c['P']<c['w'])|(np.arange(1,len(d)+1)%thin==0);d=d[k];SEC,T,Y,SG=d.T;SS=[SEC==s for s in np.unique(SEC)]
def flux(p,t):
    K=tracks(p);t=t-p[19]*((t-A.T0R)/365.25)**2/1440;L=np.array([1-p[17]-p[18],p[17],p[18]]);return A.light(t,K[0],K[1],A.T0R,HH,K[2],K[3],np.array(p[14:17])*A.RS,L)
def fitted(p):
    """Model at the data, with each sector's own depth factor (neighbours' light, prior 1 +- 0.04) and a straight baseline under each eclipse window."""
    o=flux(p,T)-1;g=[];w=1/SG**2;gs=C.get('gs',.04)
    for k in SS:
        a=o[k];z=Y[k]-1;u=w[k];c=T[k];f=1.
        for _ in range(2):
            y=z-f*a;j=np.r_[0,np.where(np.diff(c)>.1)[0]+1,len(c)];B=np.zeros(len(c))
            for l,n in zip(j[:-1],j[1:]):
                q=slice(l,n)
                if n-l>8: v=u[q];t=c[q]-c[q].mean();B[q]=np.sum(v*y[q])/v.sum()+t*np.sum(v*t*(y[q]-np.sum(v*y[q])/v.sum()))/max(np.sum(v*t*t),1e-9)
            f=(np.sum(u*a*(z-B))+1/gs**2)/(np.sum(u*a*a)+1/gs**2)
        o[k]=1+f*a+B;g.append(f)
    return o,np.array(g)
FAB=os.path.join(H,'..','..','2026-12-25-fable51-rv-batch2')
def velocities(r):
    """Gaia DR4's epoch velocities: BTJD, km/s, error."""
    if r=='R2502': return np.loadtxt(os.path.join(H,'r2502-dr4-epoch-rv.csv'),delimiter=',',skiprows=1).T
    import csv
    return np.array(sorted((float(q['obs_time_rv'])-1802.5,float(q['radial_velocity']),float(q['radial_velocity_error'])) for q in csv.DictReader(open(os.path.join(FAB,r+'.csv'))) if q['rv_validity_flag']=='true' and q['radial_velocity'])).T
BL=[]   # R1857: share and width (km/s) of star 1's pull on the blended line, refitted at every call
def lines(p,t0):
    """The three stars' velocities along the line of sight (km/s, away from us positive) at the times t0."""
    x,v,m=A.state(p,False);n=int((A.T0R-t0.min()+30)/HH);U=A.track(x,v,m,-HH,n)[1][:,:,2];t=A.T0R-HH*np.arange(n+1);return list(1731.4568*CubicSpline(t[::-1],U[::-1])(t0).T)
def pull(v1,v3,s=45.): d=v1-v3;return d*np.exp(-d*d/2/s/s)
def speeds(p):
    """The velocities less the model's, a Student t of 4 degrees of freedom, the systemic velocity (and, in R1857, star 1's pull on the blended line) fitted."""
    global VEL
    if 'VEL' not in globals() or VEL[0]!=ROW: VEL=(ROW,velocities(ROW))
    d=VEL[1];v=lines(p,d[0]);r=d[1]-v[0 if ROW=='R2502' else 2];e=np.hypot(d[2],3. if ROW=='R2502' else 1.5);M=np.ones((len(r),1))
    if ROW=='R1857': M=np.c_[M,pull(v[0],v[2])]
    g=np.linalg.lstsq(M/e[:,None],r/e,rcond=None)[0]
    for _ in range(25): w=np.sqrt(5/(4+((r-M@g)/e)**2))/e;g=np.linalg.lstsq(M*w[:,None],r*w,rcond=None)[0]
    BL[:]=[float(a) for a in g];z=(r-M@g)/e;return np.sign(z)*np.sqrt(5*np.log1p(z*z/4))
def later(p):
    """Eclipses due but absent in the full-frame sectors after QLP's last (110 and 111): the model's depth there, in units of 2 ppt."""
    if RV: return speeds(p)
    if 'extra' not in C: return []
    K=tracks(p);O=[];R=p[14:16];L=[1-p[17]-p[18],p[17]]
    for e in C['extra']: tc,s,k=A.meet(e[1],A.T0R,*K,HH);i=0 if k>0 else 1;O.append(min(30.,L[i]*A.lost(s/A.RS/R[i],R[1-i]/R[i])/.002))
    return O
def resid(p,clip=4.):
    if math.hypot(p[7],p[8])>.9 or math.hypot(p[2],p[3])>.75: return np.full(len(T)+len(SS)+len(prior(p))+(len(velocities(ROW)[0]) if RV else len(C.get('extra',()))),50.)
    m,g=fitted(p);r=(Y-m)/np.hypot(np.hypot(SG,3e-4),.01*np.abs(1-m));r=np.sign(r)*np.where(np.abs(r)>clip,np.sqrt(np.maximum(2*clip*np.abs(r)-clip**2,0)),np.abs(r));return np.r_[r,(g-1)/C.get('gs',.04),prior(p),later(p)]
def full(a):
    r,x,S=a;setup(r);use(r);x=np.array(x)
    for cl,k in S: x=least_squares(lambda p:resid(p,cl),np.clip(x,LO+1e-6,HI-1e-6),bounds=(LO,HI),x_scale=XS,max_nfev=k).x
    return float((resid(x,4)**2).sum()),[float(v) for v in x]
def bent(a):
    """hop() with the errors of times and depths tightened to 1.5 min and 3%."""
    global TE,DE
    TE,DE=.001,.03;return hop(a)
def tilt(x):
    i1,i2,d=(math.radians(x[k]) for k in(4,9,10));return math.degrees(math.acos(math.cos(i1)*math.cos(i2)+math.sin(i1)*math.sin(i2)*math.cos(d)))
def seasons(x,t0,t1,tol=1.):
    """Conjunctions of the pair between two BTJDs: kind (star in front), time, impact over R1 + R2, model depth."""
    global FWD,BACK
    f,b=FWD,BACK;FWD,BACK=max(t1-A.T0R,0)+20,max(A.T0R-t0,0)+20;K=tracks(x);FWD,BACK=f,b;O=[];L=[1-x[17]-x[18],x[17]];R=x[14:16];t=t0;last=-1e9
    while t<t1:
        tc,s,k=A.meet(t,A.T0R,*K,HH)
        for _ in range(8):   # meet() moves 5.4 d at most: go on until it has arrived
            u=tc;tc,s,k=A.meet(u,A.T0R,*K,HH)
            if abs(tc-u)<.01: break
        if tc-last>.03*C['P']: i=0 if k>0 else 1;O.append((int(k),tc+x[19]*((tc-A.T0R)/365.25)**2/1440,s/A.RS/(R[0]+R[1]),L[i]*A.lost(s/A.RS/R[i],R[1-i]/R[i])));last=tc
        t+=.1*C['P']
    return O
def held(r,Q):
    """How the solutions that never saw the eclipses after CUT foretell them."""
    global CUT
    CUT=9e9;setup(r)
    for c,x in Q:
        O=[o for o in times(np.array(x),full=True) if o[1]>float(os.environ['CUT'])];print('outer period %.1f d, chi2 of the light before the cut %.1f; seen minus foretold'%(x[5],c));print('   '+'; '.join('%.2f %+.0f min, depth %.0f (foretold %.0f)'%(o[1],o[2]*1440,1e3*o[3],1e3*o[4]) if o[0] else '%.2f none (foretold %.0f)'%(o[1],1e3*o[4]) for o in O))
def iso(t):
    from astropy.time import Time
    return Time(t+2457000,format='jd').iso[:16]
def errors(x):
    r0=resid(x,4);n=len(T);J=np.array([(resid(x+np.eye(20)[i]*XS*.02,4)-resid(x-np.eye(20)[i]*XS*.02,4))/.04 for i in range(20)]).T;J[:n]/=1.3*max(1,math.sqrt((r0[:n]**2).mean()));return np.linalg.pinv(J.T@J)*np.outer(XS,XS)
def show(r):
    q=json.load(open(os.path.join(H,f'switch-{r}.json')));setup(r);globals().update(GAIA=q.get('gaia',False),RV=q.get('rv',False) or RV);use(r);x=np.array(q['x']);V=errors(x);e=np.sqrt(np.diag(V));m,g=fitted(x);print(r,'chi2 %.1f for %d points'%((resid(x)**2).sum(),len(T)))
    for a,b,c in zip(NM,x,e): print('  %-3s %10.4f +- %.4f'%(a,b,c))
    k=flux(x,T)<.999;ms=lambda z:1e3*1.4826*np.median(np.abs(z));mt=sum(x[11:14]);rng=np.random.default_rng(0);Z=np.clip(rng.multivariate_normal(x,V,60),LO+1e-6,HI-1e-6)
    print('  scatter about the model %.2f ppt in eclipse, %.2f outside; sector depth factors %s'%(ms((T*0+Y-m)[k]),ms((Y-m)[~k]),np.round(g,2)))
    print('  tilt between the orbits %.1f +- %.1f deg, e1 %.3f, e2 %.3f, outer axis %.3f au'%(tilt(x),np.std([tilt(z) for z in Z]),math.hypot(x[2],x[3]),math.hypot(x[7],x[8]),(mt*(x[5]/365.25)**2)**(1/3)))
    def sn(z):
        E=[o[1] for o in seasons(z,1000,16500) if o[3]>.002];b=np.where(np.diff(E)>120)[0];return list(zip(np.r_[E[0],np.array(E)[b+1]],np.r_[np.array(E)[b],E[-1]]))
    print('  eclipse seasons deeper than 2 ppt, 2017-2060:','; '.join('%s to %s'%(iso(a)[:7],iso(b)[:7]) for a,b in sn(x)));N=[min([a for a,b in sn(z) if a>4400],default=np.nan) for z in Z[:30]];
    if np.isnan(N).all(): print('  never out of eclipse for long, or no season ahead');return
    N=[2000+(v+2457000-2451544.5)/365.25 for v in N];print('  next season begins (30 draws): median %.1f, 5-95%% %.1f to %.1f'%(np.nanmedian(N),*np.nanpercentile(N,[5,95])),' none by 2060 in',int(np.isnan(N).sum()))
    if len(sys.argv)>3:
        for o in seasons(x,float(sys.argv[3]),float(sys.argv[4])): print('   %+d BTJD %.3f %s  impact %.2f  depth %.1f ppt'%(o[0],o[1],iso(o[1]),o[2],1e3*o[3]))
if __name__=='__main__':
    from multiprocessing import Pool
    r=sys.argv[1];c=ROWS[r];m=sys.argv[2]
    if m=='data': data(r,c);print(open(os.path.join(H,f'switch-{r}-events.csv')).read())
    if m=='scan':
        a,b,n,s=float(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]);P=np.exp(np.linspace(math.log(a),math.log(b),n));f=f'{CDIR}/{r}-scan-{s}.json';R=[];t0=time.time()
        with Pool(4) as p:
            for q in p.imap_unordered(job,[(r,s+i,float(P[i]),int(os.environ.get('ND',100))) for i in np.random.default_rng(s).permutation(n)]):
                if q: R.append(q);json.dump(sorted(R),open(f,'w'))
        print(r,'%d starts, %.0f s'%(n,time.time()-t0));[print(line(q[0],q[1])) for q in sorted(R)[:10]]
    if m=='hop':
        f=f'{CDIR}/{r}-hop.json';R=[[q[0],q[1]] for g in glob.glob(f'{CDIR}/{r}-scan-*.json') for q in json.load(open(g))]+(json.load(open(f)) if os.path.exists(f) else []);R=sorted(R);Z=[]
        for q in R:
            if all(abs(q[1][5]/z[1][5]-1)>.01 or abs(q[1][10]-z[1][10])>12 for z in Z): Z.append(q)
        with Pool(4) as p: Q=sorted(p.map(hop,[(r,q[1],int(sys.argv[4])+i,int(sys.argv[3])) for i,q in enumerate(Z[:int(os.environ.get('NH',12))])],chunksize=1))
        json.dump(Q,open(f,'w'));[print(line(*q)) for q in Q]
    if m=='dr4':
        with Pool(4) as p: Q=sorted(p.imap_unordered(dr4,[(r,i) for i in range(int(os.environ.get('SEED0',0)),int(os.environ.get('SEED0',0))+int(sys.argv[3]))]))
        Z=[]
        for q in Q:
            if all(abs(tilt(q[1])-tilt(z[1]))>1.5 or q[1][10]*z[1][10]<0 for z in Z): Z.append(q)
        json.dump(Z,open(f'{CDIR}/{r}-hop.json','w'));[print(line(*q),'tilt %.1f'%tilt(q[1])) for q in Z[:12]]
    if m=='events':
        setup(r)
        for cc,x in json.load(open(f'{CDIR}/{r}-hop.json'))[:int(sys.argv[3])]:
            print(line(cc,x))
            for o in times(np.array(x),full=True):
                if o[0] or o[4]>1e-4: print('   %+d %.3f  O-C %+6.1f min  depth %.4f model %.4f  %+d s %.2f'%(o[0],o[1],o[2]*1440,*o[3:]))
    if m=='light':
        R=json.load(open(f'{CDIR}/{r}-hop.json'))[:int(sys.argv[3])];n0=time.time()
        with Pool(4) as p: Z=p.map(bent,[(r,q[1],7+i,2) for i,q in enumerate(R)],chunksize=1);Q=sorted(p.map(full,[(r,z[1],[(60,10),(12,10),(4,12)]) for z in Z],chunksize=1))
        json.dump(Q,open(f'{CDIR}/{r}-light.json','w'));setup(r);use(r);print('%d points, %.0f s; chi2 of times and depths at 1.5 min and 3%%:'%(len(T),time.time()-n0),[(round(z[1][5],1),round(z[0],1)) for z in Z])
        for q in Q: print(line(*q),'tilt %.1f'%tilt(q[1]))
        if CUT<9e9: held(r,Q);sys.exit()
        json.dump(dict(names=NM,x=Q[0][1],chi2=Q[0][0],points=len(T),gaia=GAIA,rv=RV),open(os.path.join(H,f'switch-{r}.json'),'w'))
    if m=='show': show(r)
    if m=='depths':   # the result's primary depth by year
        setup(r);O=seasons(np.array(json.load(open(os.path.join(H,f'switch-{r}.json')))['x']),1000,16500);yr=lambda t:2000+(t+2457000-2451544.5)/365.25;print(r,'mean depth of the primary, ppt, by year:',' '.join('%d %.0f'%(a,1e3*np.mean([o[3] for o in O if o[0]>0 and a<=yr(o[1])<a+1])) for a in range(2018,2060)))
    if m=='families':
        setup(r);print(r,'solutions of the light: chi2, outer period, tilt, masses 1 2 3, seasons deeper than 2 ppt to 2060')
        for q,x in json.load(open(f'{CDIR}/{r}-light.json'))[:8]:
            O=seasons(np.array(x),1000,16500);E=[o[1] for o in O if o[3]>.002];b=np.where(np.diff(E)>60)[0];print('  %.1f  %.1f d  %.1f deg  %.2f %.2f %.2f  '%(q,x[5],tilt(x),x[12],x[13],x[11])+', '.join('%s to %s'%(iso(a)[:7],iso(z)[:7]) for a,z in zip(np.r_[E[0],np.array(E)[b+1]],np.r_[np.array(E)[b],E[-1]])))
