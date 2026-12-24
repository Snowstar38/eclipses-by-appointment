"""Do Gaia DR4's velocities of R2964 carry its 99.35-d astrometric companion?  25 epochs (r2964-dr4-epoch-rv.csv) fitted with the pair's circular orbit on TESS's clock plus k times the reflex DR4's Orbital solution implies (r2964-dr4-orbital.csv: a0 over parallax, a dark companion),
with DR4's element errors marginalised, and a blind scan of circular outer periods.  k < 0 is the other node: Gaia's astrometry leaves omega open by 180 deg.
Run from the repository root:  python3 reviews/duet-findings/triples/r2964_velocity_test.py > reviews/duet-findings/triples/r2964-velocity-test-output.txt"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));x=pd.read_csv(os.path.join(H,'r2964-dr4-orbital.csv')).iloc[0];V=pd.read_csv(os.path.join(H,'r2964-dr4-epoch-rv.csv'))
t,v,s=V.btjd.values,V.radial_velocity.values,V.radial_velocity_error.values;P1=3.697842;T0=2719.37306
def kep(t,P,T,e,w):
    M=2*np.pi*(t-T)/P;E=M.copy()
    for _ in range(60): E=M+e*np.sin(E)
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return np.cos(nu+w)+e*np.cos(w)
a=x.semi_major_axis/x.parallax
def fit(cols):
    A=np.array(cols).T;C=np.linalg.inv((A/s[:,None]**2).T@A);p=C@((A/s[:,None]**2).T@v);r=(v-A@p)/s;return p,np.sqrt(np.diag(C)),(r**2).sum(),r
ph=2*np.pi*(t-T0)/P1;b=[np.ones_like(t),-np.sin(ph)]
print('a_phot %.4f AU, K_out %.2f km/s'%(a,2*np.pi*a*1.495979e8/(x.period*86400)*np.sin(np.radians(x.inclination))/np.sqrt(1-x.eccentricity**2)))
p,e,c,r=fit(b);print('inner only',p.round(2),e.round(2),'chi2 %.1f/23'%c);p,e,c,r=fit(b+[np.cos(ph)]);print('inner+cos',p.round(2),c)
Ko=lambda P,e,i:2*np.pi*a*1.495979e8/(P*86400)*np.sin(np.radians(i))/np.sqrt(1-e*e)
def run(P,T,e,w): return fit(b+[Ko(P,e,x.inclination)*kep(t,P,T,e,w)])
p,e,c,r=run(x.period,x.t_periastron+936.875,x.eccentricity,np.radians(x.arg_periastron));print('DR4 orbit k',p.round(2),e.round(2),'chi2 %.1f/22'%c)
# marginal over Gaia errors, and shifted-phase null
R=np.eye(12);c0=np.array(eval(x.correlations))
for j in range(12):
    for i in range(j): R[i,j]=R[j,i]=c0[j*(j-1)//2+i]
k=[5,6,9,11];S=np.array([x.period_error,x.t_periastron_error,x.eccentricity_error,x.arg_periastron_error]);C=R[np.ix_(k,k)]*np.outer(S,S)
g=np.random.default_rng(1).multivariate_normal([x.period,x.t_periastron+936.875,x.eccentricity,x.arg_periastron],C,20000);g=g[(g[:,2]>0)&(g[:,2]<.8)]
Q=np.array([(lambda z:(z[0][2],z[2]))(run(q[0],q[1],q[2],np.radians(q[3]))) for q in g])
for sg in(-1,):
    m=Q[:,0]*sg>0;w=np.exp(-.5*(Q[m,1]-Q[m,1].min()));ks=Q[m,0];i=np.argmin(Q[m,1]);print('sign',sg,'best chi2 %.1f k %.2f orbit %s; weighted k %.2f +- %.2f'%(Q[m,1].min(),ks[i],g[m][i].round(3),np.average(ks,weights=w),np.sqrt(np.cov(ks,aweights=w))))
nul=np.array([run(x.period,x.t_periastron+936.875+z,x.eccentricity,np.radians(x.arg_periastron))[2] for z in np.linspace(0,x.period,200)]);print('phase scan chi2 min %.1f at shift %.1f; max %.1f'%(nul.min(),np.linspace(0,x.period,200)[nul.argmin()],nul.max()))

def conj(P,T,e,w,nu0):
    nu=np.radians(nu0-w);E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return T+P/2/np.pi*(E-e*np.sin(E))
q=conj(*g.T,270);o=q+np.round((2521-conj(x.period,x.t_periastron+936.875,x.eccentricity,x.arg_periastron,270))/x.period)*g[:,0]
w=np.exp(-.5*(Q[:,1]-Q[:,1].min()));m=np.average(o,weights=w);sd=np.sqrt(np.cov(o,aweights=w));print('crossing in front, Gaia astrometry alone %.1f +- %.1f; with velocities %.1f +- %.1f; Neff %.0f'%(o.mean(),o.std(),m,sd,w.sum()**2/(w**2).sum()))
near=np.abs(o-2530.478)<1;print('draws within 1 d of the dip: %.3f prior, %.3f weighted; best chi2 there %.1f, k %.2f'%(near.mean(),w[near].sum()/w.sum(),Q[near,1].min(),Q[near][Q[near,1].argmin(),0]))
# velocities alone, outer period free
from scipy.optimize import least_squares
def F(p,full=False):
    P,T,e,w,K=p;y=K*kep(t,P,T,e,w);A=np.array(b).T/s[:,None];c,*_=np.linalg.lstsq(A,(v-y)/s,rcond=None);return A@c-(v-y)/s
R=[]
for P in np.exp(np.linspace(np.log(20),np.log(1500),700)):
    A=np.array(b+[np.cos(2*np.pi*t/P),np.sin(2*np.pi*t/P)]);R.append((fit(list(A))[2],P))
R.sort();print('circular outer, velocities alone: best',[(round(float(a),1),round(float(p),1)) for a,p in R[:12]])
print('at 99.35:',fit(b+[np.cos(2*np.pi*t/99.354),np.sin(2*np.pi*t/99.354)])[2],'share of periods as good',np.mean([a<fit(b+[np.cos(2*np.pi*t/99.354),np.sin(2*np.pi*t/99.354)])[2] for a,p in R]))
sc=np.array([run(x.period,x.t_periastron+936.875+z,x.eccentricity,np.radians(x.arg_periastron)) [2] for z in np.linspace(0,x.period,200)]);sk=np.array([run(x.period,x.t_periastron+936.875+z,x.eccentricity,np.radians(x.arg_periastron))[0][2] for z in np.linspace(0,x.period,200)])
print('share of shifted phases with chi2 <= DR4s:',np.mean(sc<=15.4))
# other periods, same orbit shape
z=[]
rng=np.random.default_rng(3)
for i in range(4000):
    P=np.exp(rng.uniform(np.log(30),np.log(400)));z.append(run(P,rng.uniform(0,P),x.eccentricity,np.radians(x.arg_periastron))[2])
print('random periods and phases as good:',np.mean(np.array(z)<=15.4))
