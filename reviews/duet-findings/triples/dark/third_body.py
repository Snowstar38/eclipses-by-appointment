"""The weight and the light of a pair's third body, from the eclipse clock and Gaia's wobble together: R5558 (TIC 260546266), R9004 (TIC 266587259), R5515 (TIC 453317812).
Times: r5558-times.csv and so on, one line shape a star (QLP to sector 98, full-frame cubes 103 and 104 for R5558).  DR4's elements within their errors, the pair's mass (from its light and colour, STARS), the third body's mass and light share;
the clock carries light travel on the pair's own path and the third body's pull, both fixed by the masses (flat orbits, quadrupole); the photocentre must be Gaia's.   python3 third_body.py ROW  -> r5558-output.txt and so on"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H];import photometry as F
from clock import cols
SHIFT=float(os.environ.get('SHIFT','0'))      # SHIFT=0.25: the control, DR4's orbit on a wrong date
STARS=dict(R5558=(8.2815458,3101.44748,2.15,.2,[(103,104),(12,)]),R9004=(5.8334906,3159.46354,1.58,.12,[(95,)]),R5515=(5.8535651,2947.79309,1.95,.15,[]))
K_=sys.argv[1];P1,T0,PM,PE,HOLD=STARS[K_];r=F.hosts().loc[K_];d=pd.read_csv(H+K_.lower()+'-times.csv');n,s,t=d['cycle'].values,d.second.values,d.btjd.values;e=np.hypot(d.err.values,.7/1440);y=t-T0-(n+.5*s)*P1;Z=np.c_[np.ones(len(n)),n+.5*s,s]/e[:,None];Q0,_=np.linalg.qr(Z);proj=lambda v:v-Q0@(Q0.T@v);yr=proj(y/e);out=[]
def say(*a): x=' '.join(map(str,a));out.append(x);print(x)
say('straight clock (epoch, period and the second eclipse\'s phase free): chi2 %.0f for %d times in %d sectors'%((yr**2).sum(),len(t),d.sector.nunique()))
a0=r.semi_major_axis/r.parallax;sa=a0*np.hypot(r.semi_major_axis_error/r.semi_major_axis,.015);g=np.random.default_rng(3)
def run(N,secs=None):
    """Metropolis walk: DR4's errors and the pair's mass as priors; third body 0.3-2.6 Msun, light share 0-0.5, both flat"""
    use=np.ones(len(t),bool) if secs is None else ~d.sector.isin(secs).values;ZZ=Z[use];q_,_=np.linalg.qr(ZZ);pj=lambda v:v-q_@(q_.T@v);yy=pj((y/e)[use]);R=[]
    def f_(p):
        z=p[:4];P=r.period+z[2]*r.period_error;ec=np.clip(r.eccentricity+z[3]*r.eccentricity_error,0,.95);w=np.radians(r.arg_periastron+z[0]*r.arg_periastron_error);Tp=r.t_periastron_btjd+SHIFT*r.period+(.9*z[0]+.44*z[1])*r.t_periastron_error
        M,m,b=p[4:]
        if not(.3<m<2.6 and 0<=b<.5 and M>.5): return 1e9,None,None
        L,Q=cols(t,P,Tp,ec,w,r.inclination);f=m/(M+m);a=((M+m)*(P/365.25)**2)**(1/3);k=f*P1**2/(2*np.pi*P)*(1-ec**2)**-1.5;v=a*f*L+k*Q;c=((yy-pj((v/e)[use]))**2).sum();x=((a*(f-b)-a0)/sa)**2;return c+x+(z**2).sum()+((M-PM)/PE)**2,(c,x,M,m,b,a*f,k*1440),v
    M0=.5*PM
    for ch in range(3):
        p=np.r_[g.normal(size=4)*.3,PM,M0,.02];u=f_(p);S=np.array([.3,.3,.3,.3,.07,.05,.015])
        for i in range(N):
            z=p+S*g.normal(size=7)*g.choice([.3,1.,1.6]);w=f_(z)
            if np.log(g.random())<(u[0]-w[0])/2: p,u=z,w
            if i>N//5 and i%5==0:
                o=list(u[1])
                if secs is not None: co=np.linalg.lstsq(ZZ,((y-u[2])/e)[use],rcond=None)[0];o+=list(((y-u[2])-(Z*e[:,None])@co)[~use]*1440)
                R.append(o)
    return np.array(R)
R=run(30000);q=lambda v,p=(.5,.16,.84,.025,.975):np.quantile(v,p);i=(R[:,0]+R[:,1]).argmin()
say('with the third body on DR4\'s orbit: chi2 %.1f, Gaia\'s wobble %.2f sigma off'%(R[i,0],R[i,1]**.5))
if SHIFT: say('  third body %.2f Msun, light %.2f, total misfit with priors %.1f'%(np.median(R[:,3]),np.median(R[:,4]),(R[:,0]+R[:,1]).min()));sys.exit()
for nm,j in(('pair, Msun (prior %.2f +- %.2f)'%(PM,PE),2),('third body, Msun',3),('its share of the light',4),('the pair\'s own path, au',5),('pull, min per unit',6)): v=q(R[:,j]);say('  %-32s %.3f (%.3f to %.3f; 95%%: %.3f to %.3f)'%(nm,*v))
say('  Gaia\'s wobble %.3f +- %.3f au'%(a0,sa))
import wobble as B
m3=q(R[:,3])[0];MG=float(B.table().set_index('review_id').loc[K_].MG)
say('light an ordinary star of the third body\'s mass would give: %.2f of the total; two like dwarfs of half that mass each: %.3f'%tuple((k*10**(-.4*(B.mag(m)-MG))) for k,m in((1,m3),(2,m3/2))))
ord_=((R[:,4]>.8*10**(-.4*(B.mag(R[:,3])-MG+.35)))).mean();say('share of the draws in which it shines within 0.35 mag + 20%% of an ordinary star: %.4f'%ord_)
for S in HOLD:
    K=run(9000,secs=S);z=K[:,7:];mu=z.mean(0);sd=z.std(0);u=d.sector.isin(S).values;ln=y-(Z*e[:,None])@np.linalg.lstsq(Z[~u],(y/e)[~u],rcond=None)[0]
    say('sectors %s left out and foretold: off by %s min on average (+- %.1f foretold); a straight clock: %.1f min'%(S,round(mu.mean(),1),sd.mean(),ln[u].mean()*1440))
open(H+K_.lower()+'-output.txt','w').write('\n'.join(out)+'\n')
