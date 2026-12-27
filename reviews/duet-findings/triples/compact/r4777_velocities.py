"""Gaia DR4's epoch velocities (from the house) against the three-star orbit that the eclipse times alone give (clock.py, solutions.json): the model fixes when each star comes and goes, only the sizes are fitted.
v = gamma + a (pair's own motion of the star seen) + b (the pair's motion round the third star); a = b = 1 for the masses in clock.py's PAIR.  Control: the same with the pair's or the outer phase shifted.
Run from the repository root:  python3 reviews/duet-findings/triples/compact/r4777_velocities.py > reviews/duet-findings/triples/compact/r4777-velocities-output.txt   (20 s)"""
from clock import *
def track(r):
    F=Fit(r,fl=.7);c,y=json.load(open(D+'solutions.json'))[r+':0'];y=np.array(y);F.cal(y);print(desc(F,c,y));h1,k1,P2,Tp,ec,es,m3=y;P1=F.Pm*(1+F.kap*m3);S=setup(P1,F.T1,h1,k1,P2,Tp,math.hypot(ec,es),math.atan2(es,ec),m3*F.M,F.M,F.q)
    m,R,V=S;R=R.copy();V=V.copy();dt=-P1/200;n=int((F.T1+400)/-dt);T=np.empty(n);W=np.empty((n,3))
    for i in range(n): step(m,R,V,dt);T[i]=F.T1+(i+1)*dt;W[i]=V[:,2]
    return F,m,T[::-1],-W[::-1]*1731.457            # z is towards us: recession is -vz, km/s
def go(r,sh=0.,so=0.,star=0,q=None,pr=True):
    F,m,T,W=q;d=pd.read_csv(D+f'{r.lower()}-dr4-epoch-rv.csv');d=d[(d.rv_validity_flag.astype(str)=='True')&d.radial_velocity.notna()];t=d.obs_time_rv.values-1802.5;v=d.radial_velocity.values;e=d.radial_velocity_error.values
    M=m[0]+m[1];cm=(m[0]*W[:,0]+m[1]*W[:,1])/M;inn=np.interp(t+sh,T,W[:,star]-cm);out=np.interp(t+so,T,cm);A=np.c_[np.ones(len(t)),inn,out];k=np.ones(len(t),bool);ej=3.
    for _ in range(4): w=1/np.hypot(e,ej);b=np.linalg.lstsq(A[k]*w[k,None],v[k]*w[k],rcond=None)[0];z=(v-A@b)*w;k=np.abs(z)<4
    C=np.linalg.inv((A[k]*w[k,None]).T@(A[k]*w[k,None]));c=(z[k]**2).sum();b0=np.average(v,weights=w**2);return c,b,np.sqrt(np.diag(C)*max(1,c/(k.sum()-3))),k.sum(),((v-b0)**2*w**2).sum(),t,v,e,inn,out
def both(q,r='R4777',sh=0.,so=0.,ej=3.,idx=None,still=False,start=((1,1),(.8,1.2),(1.2,.8))):
    """every epoch follows one star or the other, whichever its velocity is nearer (Gaia's single-star pipeline locks on to one set of lines); fitted: gamma, the scale of each star's own motion, the scale of the pair's"""
    F,m,T,W=q;d=pd.read_csv(D+f'{r.lower()}-dr4-epoch-rv.csv');d=d[(d.rv_validity_flag.astype(str)=='True')&d.radial_velocity.notna()];d=d if idx is None else d.iloc[idx];t=d.obs_time_rv.values-1802.5;v=d.radial_velocity.values;w=1/np.hypot(d.radial_velocity_error.values,ej)
    M=m[0]+m[1];cm=(m[0]*W[:,0]+m[1]*W[:,1])/M;u=[np.interp(t+sh,T,W[:,i]-cm) for i in(0,1)];o_=np.interp(t+so,T,cm)*(not still);best=None;I=np.ones(len(t))
    for a in start:
        p=np.array([-21,a[0],a[1],1.])
        for _ in range(30):
            P=[p[0]+p[1]*u[0]+p[3]*o_,p[0]+p[2]*u[1]+p[3]*o_];one=np.abs(v-P[0])<np.abs(v-P[1]);A=np.c_[I,np.where(one,u[0],0),np.where(one,0,u[1]),o_]
            n=np.linalg.lstsq(A*w[:,None],v*w,rcond=None)[0]
            if np.allclose(n,p): break
            p=n
        c=(((v-A@p)*w)**2).sum()
        if best is None or c<best[0]: best=(c,p,one,A,w,t,v)
    return best
if __name__=='__main__':
    r='R4777';q=track(r);F,m,T,W=q;P=F.Pm;M=m[0]+m[1];cm=(m[0]*W[:,0]+m[1]*W[:,1])/M;K=[np.ptp(W[:,i]-cm)/2 for i in(0,1)]+[np.ptp(cm)/2]
    for s in(0,1): c,b,e,n,c0,*_=go(r,star=s,q=q);print(f'one star only, star {s+1} (star 1 is the one hidden in the deep eclipse): chi2 {c0:.0f} (constant) -> {c:.0f}, {n} epochs kept; scale of its motion {b[1]:+.2f} +- {e[1]:.2f}, of the pair\'s {b[2]:+.2f} +- {e[2]:.2f}')
    c,p,one,A,w,t,v=both(q);n=len(t);rng=np.random.default_rng(1);B=np.array([both(q,idx=rng.integers(0,n,n),start=((p[1],p[2]),))[1] for _ in range(1000)]);sd=B.std(0)
    c0=(((v-np.average(v,weights=w**2))*w)**2).sum();print(f'both stars: chi2 {c:.0f} for {n} epochs and 4 numbers (one steady velocity {c0:.0f}); {one.sum()} epochs follow star 1, {n-one.sum()} star 2; gamma {p[0]:.1f} +- {sd[0]:.1f}')
    k=np.c_[B[:,1]*K[0],B[:,2]*K[1],B[:,3]*K[2]];k0=np.array([p[1]*K[0],p[2]*K[1],p[3]*K[2]]);print('K1 %.1f +- %.1f  K2 %.1f +- %.1f  pair round the third star %.1f +- %.1f km/s'%tuple(x for z in zip(k0,k.std(0)) for x in z))
    f=lambda a,b:(1.0361e-7*(a+b)**2*b*P,1.0361e-7*(a+b)**2*a*P);ms=np.array([f(*x[:2]) for x in k]);m0=f(*k0[:2]);y=json.load(open(D+'solutions.json'))['R4777:0'][1];S=ms.sum(1);print('masses (edge-on): star 1 %.2f +- %.2f, star 2 %.2f +- %.2f, sum %.2f +- %.2f, third %.2f +- %.2f Msun'%(m0[0],ms[:,0].std(),m0[1],ms[:,1].std(),sum(m0),S.std(),y[6]*sum(m0),y[6]*S.std()))
    print('pair round the third star expected from that sum: %.1f +- %.1f km/s'%(K[2]*(sum(m0)/M)**(1/3),K[2]*(S/M).std()/3))
    print('inner phase shifted (d): chi2',' '.join('%d:%.0f'%(s,both(q,sh=s)[0]) for s in range(-8,9,2)));print('outer phase shifted (d): chi2',' '.join('%d:%.0f'%(s,both(q,so=s)[0]) for s in range(-90,91,20)));print('no motion round the third star: chi2 %.0f'%both(q,still=True)[0])
    print('  BTJD    v   err  model star');[print('%7.1f %6.1f %5.1f %6.1f  %d'%(a,b_,1/g,h,2-i)) for a,b_,g,h,i in zip(t,v,w,A@p,one)]
