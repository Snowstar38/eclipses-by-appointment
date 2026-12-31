"""The same three-star fit for stars whose wide orbit Gaia does not give: its period is stepped from 50 to 3,000 d, its shape, tilt and dates are left open, and the eclipses' times and depths choose.
python3 free.py ROW SECONDS [LOW HIGH]   -> best chi2 by period (needs prep.py ROW), free-ROW.json in the cache"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,time,numpy as np,fit3 as F
from concurrent.futures import ProcessPoolExecutor
class Free(F.S):
    def __init__(s,row,P3,width):
        F.orb.loc[row,['period','period_error','eccentricity','eccentricity_error','arg_periastron','arg_periastron_error','inclination','inclination_error','t_periastron_btjd','t_periastron_error','semi_major_axis','semi_major_axis_error','parallax','significance']]=[P3,width*P3,.25,.25,0,90,np.nan,np.nan,2500.,P3,np.nan,np.nan,np.nan,.3]
        super().__init__(row,0);s.g.update(sw=1e3,sT=P3,si=.35,ci=0.);s.sTc=1e4;s.kc=0;s.Tc=s.E0;s.W3=width;s.sg[13]=.02*P3;s.sg[12]=.004*P3
    def bounds(s): lo,hi=super().bounds();P=s.g['P'];lo[12],hi[12]=P*(1-2.5*s.W3),P*(1+2.5*s.W3);lo[13],hi[13]=-.75*P,.75*P;return lo,hi
    def start(s,g): x=super().start(g);w=g.uniform(-np.pi,np.pi);e=abs(g.normal()*.25);x[13]=g.uniform(-.5,.5)*s.g['P'];x[12]=s.g['P']*(1+g.normal()*s.W3*.6);x[14],x[15]=e*np.cos(w),e*np.sin(w);x[16]=g.normal()*.3;return x
    def prior(s,x): z=super().prior(x);e=np.hypot(x[14],x[15]);z[0]=0.;z[1]=max(0,e-.3)/.25;z[2]=0.;z[3]=0.;z[5]=0.;return z
def one(a):
    row,P3,w,sec,seed=a;s=Free(row,P3,w);g=np.random.default_rng(seed);lo,hi=s.bounds();t0=time.time();B=[]
    while time.time()-t0<sec*.6:
        x=np.clip(s.firstP(s.start(g)),lo+1e-6,hi-1e-6);c,x=F.lm(s.r1,x,s.sg,lo,hi,7,5.)
        if not B or c<4*min(b[0] for b in B)+200: c,x=F.lm(s.r1,x,s.sg,lo,hi,25,.3)
        B.append((c,x))
    B.sort(key=lambda b:b[0]);O=[]
    for c,x in B[:6]:
        if time.time()-t0>sec: break
        c2,y=F.lm(s.r2,x,s.sg,lo,hi,25,1.);O.append((c2,y))
    c,x=min(O,key=lambda o:o[0]);r=s.light(x,True)[0];return P3,len(B),round(B[0][0],1),round(c,1),round(float(r@r)),len(r),x.tolist()
if __name__=='__main__':
    row,sec=sys.argv[1],float(sys.argv[2]);a,b=(float(v) for v in sys.argv[3:5]) if len(sys.argv)>4 else (50.,3000.);n=int(sys.argv[5]) if len(sys.argv)>5 else 28;P=np.geomspace(a,b,n);w=float(np.log(P[1]/P[0]))/2
    with ProcessPoolExecutor(4) as p: R=list(p.map(one,[(row,v,w,sec,i) for i,v in enumerate(P)]))
    json.dump(R,open(F.C+f'free-{row}.json','w'));print(row,'points',R[0][5]);print('  '+'  '.join(f'{r[0]:.0f}d:{r[3]:.0f}' for r in R))
    for r in sorted(R,key=lambda r:r[3])[:4]: x=np.array(r[6]);m=np.exp(x[:3]);print(f'  P3 {x[12]:.1f} chi2 {r[3]:.0f} (light {r[4]}/{r[5]}) lean {F.lean(x):.0f} masses {m[0]:.2f} {m[1]:.2f} {m[2]:.2f} e3 {np.hypot(x[14],x[15]):.2f} e1 {np.hypot(x[9],x[10]):.3f} share {np.exp(x[6]):.2f}')
