"""KIC 5620305: the beats' orbit, Gaia DR4's velocities and its sky orbit together -> both weights, with no model of a star.   python3 joint.py   (1 min)"""
from orbit import *
k,sid=K,ID;j=np.load(H+'orbit-errors.npz');p0=j['p'];C=j['C']+j['V'];Ci=np.linalg.inv(C)
t2=pd.read_csv(H+'../../weights/dr4-rows.csv',dtype={'source_id':str});R=t2[t2.source_id==sid];o=R[R.semi_amplitude_primary.notna()].iloc[0]
v=pd.read_csv(H+'../../weights/dr4-velocities.csv.gz',dtype={'source_id':str});v=v[v.source_id==sid];tv,rv,ev=v.btjd.values,v.rv_kms.values,v.err_kms.values;print(len(v),'velocities',np.median(ev))
AU=1.495978707e8;cs=299792.458
def model(x):   # a2 P ec es T K g s
    a,P,ec,es,T,K,g=x[:7];e=np.hypot(ec,es);w=np.arctan2(es,ec);M=2*np.pi*(tv-T)/P-w;E=M+0.
    for _ in range(50): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return g+K*(np.cos(nu+w)+ec)
def lp(x,beats=1,vel=1,sky=0):
    if not(0<np.hypot(x[2],x[3])<.95) or x[7]<0 or x[7]>5: return -1e18
    d=x[:5]-p0;l=-.5*d@Ci@d if beats else -.5*(d[0]/3000)**2
    if vel: s2=ev**2+x[7]**2;l+=(-.5*(rv-model(x))**2/s2-.5*np.log(s2)).sum()
    return l
def mcmc(**kw):
    r=np.random.default_rng(3);n=48;X=np.r_[p0,o.semi_amplitude_primary,o.center_of_mass_velocity,.2]+r.normal(0,1,(n,8))*np.r_[np.sqrt(np.diag(C))*.5,.2,.1,.05];X[:,7]=abs(X[:,7]);L=np.array([lp(x,**kw) for x in X]);O=[]
    for g in range(3000):
        for i in range(n):
            a,b=r.choice(n,2,replace=False);y=X[i]+(1 if g%10==0 else .6)*(X[a]-X[b])+r.normal(0,1e-4,8);l=lp(y,**kw)
            if np.log(r.random())<l-L[i]: X[i],L[i]=y,l
        if g>900 and g%4==0: O.append(X.copy())
    return np.concatenate(O),L.max()
def out(X,l):
    n=len(X);r=np.random.default_rng(1);e2=X[:,2]**2+X[:,3]**2;s=np.sqrt(1-e2);a2=X[:,0]*cs/AU;a1=X[:,5]*X[:,1]*86400*s/2/np.pi/AU;f=lambda q:'%.3f+-%.3f'%(np.median(q),(np.percentile(q,84)-np.percentile(q,16))/2)
    print(l,'P',f(X[:,1]),'e',f(np.sqrt(e2)),'w',f(np.degrees(np.arctan2(X[:,3],X[:,2]))%360),'K1',f(X[:,5]),'jit',f(X[:,7]),'a2 s',f(X[:,0]),'ratio',f(a2/a1),'M1 sin3i',f(a2*(a1+a2)**2/(X[:,1]/365.25)**2),'M2 sin3i',f(a1*(a1+a2)**2/(X[:,1]/365.25)**2))
    for _,q in R[R.inclination.notna()].iterrows():
        i=np.radians(r.normal(q.inclination,q.inclination_error,n));S=np.sin(i);m1=a2*(a1+a2)**2/(X[:,1]/365.25)**2/S**3;m2=m1*a1/a2;a0=r.normal(q.semi_major_axis,q.semi_major_axis_error,n)/r.normal(q.parallax,q.parallax_error,n);b=(a1/S-a0)/(a1+a2)*S
        print('  ',q.solution_type,'i %.2f +- %.2f'%(q.inclination,q.inclination_error),'giant',f(m1),'partner',f(m2),'share of light',f(b),'K2 %s'%f(a2/a1*X[:,5]))
if __name__=='__main__':
    print('Gaia: P %.2f e %.4f w %.2f K1 %.3f+-%.3f'%(o.period,o.eccentricity,o.arg_periastron,o.semi_amplitude_primary,o.semi_amplitude_primary_error))
    from multiprocessing import Pool
    X,L=mcmc();out(X,'beats+velocities');z=X[np.argsort([-lp(x) for x in X[::50]])[0]*50];print('chi2 of the velocities',((rv-model(z))**2/ev**2).sum())
