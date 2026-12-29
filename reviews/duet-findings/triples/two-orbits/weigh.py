"""Light's delay and the third star's pull together, for the pairs whose clocks clocks.py can judge.  The delay's size is Gaia's; the pull's is m3/M (Borkovits et al. 2015, quadrupole order, round pair), which Gaia's K2 gives too once the pair's mass is guessed and the wide orbit is taken as edge-on.
  fit    models: straight; Gaia as printed (delay + pull, flat, nothing free); Gaia's elements free within their errors, flat; the same with the pull's size and the tilt free; the same two with the orbit half a turn off -> weigh.csv
  python3 reviews/duet-findings/triples/two-orbits/weigh.py fit"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
import clocks as C;Q=C.Q;J0=C.J0
from multiprocessing import Pool
from scipy.optimize import least_squares,brentq
def share(f2,M): m=brentq(lambda m:m**3/(M+m)**2-f2,1e-4,500);return m/(M+m)
def pull(t,P,T,e,w,P1,j,g):
    M,E,v=Q.kep(t,P,T,e);U=.2387*P1**2/P*(1-e*e)**-1.5;D=v-M+e*np.sin(v)
    if j==0: return U*D
    S=np.sin(2*v)+e*np.sin(v)+e/3*np.sin(3*v);K=np.cos(2*v)+e*np.cos(v)+e/3*np.cos(3*v);s2=np.sin(j)**2;return U*((1-1.5*s2)*D+.75*s2*(np.cos(g)*S-np.sin(g)*K))
class Star:
    def __init__(s,r,g):
        s.r=r;n,t,e,Z=C.data(g);s.n,s.t,s.Z=n,t,Z;c,rr,w=Q.rob(Z,t,e);sec=np.floor(t/27).astype(int);s2=[]
        for u in np.unique(sec):
            k=sec==u
            if k.sum()>3: q=rr[k]-np.median(rr[k]);s2+=list((q*np.sqrt(k.sum()/(k.sum()-1)))**2)
        s.s=max(1,np.sqrt(np.median(s2)/.4549)) if len(s2)>5 else 1.;s.e=e*s.s
        P=r['period2'];K=r['semi_amplitude_primary2'];E=lambda c,d,m:max(float(np.nan_to_num(r[c],nan=d)),m)
        s.P,s.T,s.ec,s.w,s.K=P,r['t_periastron2']+J0,r['eccentricity2'],np.radians(r['arg_periastron2']),K
        s.sP,s.sT,s.se,s.sw,s.sK=E('period2_error',.02*P,1e-4*P),E('t_periastron2_error',.2*P,.002*P),E('eccentricity2_error',.1,.01),np.radians(E('arg_periastron2_error',90,1)),E('semi_amplitude_primary2_error',.2*K,.02*K)
        s.M=r['Mp'];s.f2=1.0361e-7*K**3*P*(1-s.ec**2)**1.5;s.q=share(s.f2,s.M)
    def model(s,p,q,j,g,off=0.):
        P=s.P+p[0]*s.sP;e=float(np.clip(s.ec+p[1]*s.se,0,.93));w=s.w+p[2]*s.sw;T=s.T+off*s.P+p[2]*s.sw/2/np.pi*P+p[3]*max(.35*s.sT,.015*P);K=max(s.K+p[4]*s.sK,0);return C.orbit(s.t,P,T,e,w,K)+q*pull(s.t,P,T,e,w,s.r['P1'],j,g)
    def res(s,y): c,rr,w=Q.rob(s.Z,s.t-y,s.e,8);return np.sign(rr)*np.sqrt(18*(np.sqrt(1+(rr/3)**2)-1))
    def flat(s,off=0.,starts=(0,1,-1)):
        b=None
        for x in starts:
            z=least_squares(lambda p:np.r_[s.res(s.model(p,s.q*(1+p[4]*s.sK/s.K),0,0,off)),p],[0,0,x,0,0],max_nfev=25,diff_step=1e-3)
            if b is None or z.cost<b.cost: b=z
        return b
    def tilt(s,x0,off=0.):
        """tilt and the pull's size free; the share of mass is Gaia's over sin i2, up to 1.8 times"""
        lim=max(s.q,.02);b=None
        for j in(8,25,40,60,80):
            for g in np.radians([0,90,180,270]):
                z=least_squares(lambda p:np.r_[s.res(s.model(p,p[5],p[6],p[7],off)),p[:5],(np.log(max(p[5],1e-3)/lim)-.1)/.25],np.r_[np.clip(x0,-4.9,4.9),lim,np.radians(j),g],bounds=([-5]*5+[.3*lim,0,-10],[5]*5+[min(2.2*lim,.95),np.pi/2,10]),max_nfev=14,diff_step=1e-3)
                if b is None or z.cost<b.cost: b=z
        return least_squares(lambda p:np.r_[s.res(s.model(p,p[5],p[6],p[7],off)),p[:5],(np.log(max(p[5],1e-3)/lim)-.1)/.25],b.x,bounds=([-5]*5+[.3*lim,0,-12],[5]*5+[min(2.2*lim,.95),np.pi/2,12]),max_nfev=60,diff_step=1e-4)
def one(a):
    r,g=a;s=Star(r,g);z0=np.zeros(5);o=dict(tic=r['tic'],source_id=r['source_id'],type=r['solution_type'],g_mag=r['g'],P1=r['P1'],P2=s.P,sP2=s.sP,e2=s.ec,K2=s.K,sK2=s.sK,sig=r['significance'],Mpair=s.M,f2=s.f2,share=s.q,n=len(s.t),epochs=len(np.unique(np.floor(s.t/50))),scale=s.s)
    o['straight']=(s.res(0*s.t)**2).sum()
    for q in(0,25,50,75): y=s.model(z0,s.q,0,0,q/100);o[f'asis_{q}']=(s.res(y)**2).sum()
    y=s.model(z0,s.q,0,0);yl=y-s.Z@np.linalg.lstsq(s.Z/s.e[:,None],y/s.e,rcond=None)[0];o['swing']=np.ptp(yl)*1440;o['due']=np.sqrt(((yl/s.e)**2).sum());y=s.q*pull(s.t,s.P,s.T,s.ec,s.w,r['P1'],0,0);yl=y-s.Z@np.linalg.lstsq(s.Z/s.e[:,None],y/s.e,rcond=None)[0];o['swing_pull']=np.ptp(yl)*1440
    f=s.flat();o['flat']=2*f.cost;o['pr_flat']=(f.x**2).sum();o['flat_50']=2*s.flat(.5).cost
    k=s.tilt(f.x);o['tilt']=2*k.cost;o['share_fit']=k.x[5];o['j']=np.degrees(k.x[6]);o['node']=np.degrees(k.x[7])%360;o.update({f'p{i}':v for i,v in enumerate(k.x[:5])},pull_u=.2387*r['P1']**2/s.P*(1-s.ec**2)**-1.5*1440)
    return o
def step_fit():
    d=pd.read_csv(C.H+'times.csv.gz');G={t:g for t,g in d.groupby('tic')};x=C.rows();c=pd.read_csv(C.H+'clocks.csv').set_index('tic');x=x[x.tic.isin(c.index)]
    # the pair: a main-sequence primary from colour and light, and the partner its K1 (or both K's) asks for at 90 deg
    f1=1.0361e-7*x.semi_amplitude_primary**3*x.period*(1-x.eccentricity**2)**1.5;m1=np.interp(x.bp_rp.fillna(.7),[-.1,.1,.3,.5,.65,.82,1.,1.3,1.6],[3,2.2,1.75,1.4,1.2,1.,.85,.7,.6]);Mp=[]
    for f,m,ka,kb,P,e in zip(f1,m1,x.semi_amplitude_primary,x.semi_amplitude_secondary,x.period,x.eccentricity):
        if kb==kb: Mp.append(1.0361e-7*(ka+kb)**3*P*(1-e*e)**1.5)
        else: q=brentq(lambda y:y**3/(m+y)**2-f,1e-4,50);Mp.append(m+q)
    x['Mp']=Mp;J=[(r,G[r['tic']]) for r in x.to_dict('records')];J.sort(key=lambda j:-len(j[1]))
    with Pool(4) as p: o=pd.DataFrame([y for y in p.imap_unordered(one,J)])
    o.sort_values('due',ascending=False).to_csv(C.H+'weigh.csv',index=False,float_format='%.5g');print(len(o))
if __name__=='__main__': globals()['step_'+sys.argv[1]]()
