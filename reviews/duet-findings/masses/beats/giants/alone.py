"""The orbit of Gaia DR4 2283713727094226944's vibrating star from its beats alone: period, e, omega, date and size free, nothing of Gaia's.   LIGHT=cache/ python3 alone.py"""
import many as M,waves as W,glob,os,sys,numpy as np,pandas as pd
ID=sys.argv[1] if len(sys.argv)>1 else '2283713727094226944';r='G'+ID;o=W.q.loc[r];L=[f for f in glob.glob(W.C+'wv/*.npz') if 'tmp' not in f and r in np.load(f)['K']];S=M.sect(r,L)
m=pd.read_csv('many-waves.csv',dtype={'gaia_dr4':str}).set_index('gaia_dr4');fs=np.array([float(x) for x in m.waves_per_day[ID].split()]);q=[M.fit(T,y,fs) for _,T,y in S];c=np.array([x[0] for x in q]);e=np.array([x[1] for x in q]);tm=np.array([T.mean() for _,T,_ in S]);full=((abs(c)/e)**2).sum();g=abs(c).mean(0)/e.mean(0);use=np.argsort(-g)[:8]
span=np.ptp(tm);df=np.arange(-.004,.004,.15/span);P_=np.exp(-2j*np.pi*np.outer(df,tm))
def z(p):   # p: period, e, omega of the giant, date with the pulsator farthest... as Gaia has them; size in s of the vibrating star's orbit
    x=o.copy();x['period'],x['eccentricity'],x['arg_periastron'],x['t_periastron'],x['k1']=p[0],p[1],p[2],p[3],1.;s=W.z1(tm,x);return s/(p[0]*86400*np.sqrt(1-p[1]**2)/2/np.pi/299792.458/86400)   # a1 = 1 day of light
def gain(p,J=use):
    s=p[4]/86400*z(p);t=0
    for j in J: w=1/e[:,j]**2;t+=(abs(P_@(c[:,j]*w*np.exp(-2j*np.pi*fs[j]*s)))**2).max()/w.sum()
    return t
rest=max((full-gain([o.period,o.eccentricity,o.arg_periastron,o.t_periastron,o.a1_s*1.18],range(len(fs))))/(2*len(S)*len(fs)-3*len(fs)-5),1);zero=gain([o.period,o.eccentricity,o.arg_periastron,o.t_periastron,0.])
MC=450
def de(seed,N=420,n=36):
    R=np.random.default_rng(seed);lo=np.array([700,0,0,-1500,100]);hi=np.array([3000,.9,360,1500,2500]);X=lo+(hi-lo)*R.random((n,5));C=np.array([gain(x) for x in X])
    for g_ in range(N):
        for i in range(n):
            a,b=R.choice(n,2,replace=False);v=X[i]+R.uniform(.3,.9)*(X[a]-X[b])*(R.random(5)<.8)+(R.random()<.4)*R.uniform(0,.8)*(X[C.argmax()]-X[i]);v[2]%=360;
            if (v[[0,1,4]]<lo[[0,1,4]]).any() or (v[[0,1,4]]>hi[[0,1,4]]).any(): continue
            k=gain(v)
            if k>C[i]: X[i],C[i]=v,k
    b=X[C.argmax()].copy();cb=C.max();O=[]
    X=b+R.normal(0,1,(n,5))*np.array([3,.01,1.5,5,6]);C=np.array([gain(x) for x in X])
    for g_ in range(MC):   # draws, the errors stretched to the scatter
        for i in range(n):
            a,d=R.choice(n,2,replace=False);v=X[i]+(1. if g_%10==0 else .75)*(X[a]-X[d])+R.normal(0,1,5)*np.array([.05,.0002,.03,.05,.1]);k=gain(v) if 0<v[1]<.95 else -1e9
            if np.log(R.random())<(k-C[i])/2/rest: X[i],C[i]=v,k
        if g_>MC//3: O.append(X.copy())
    return b,cb,np.concatenate(O)
def withgaia(seed,N=500,n=24):   # the same draws with Gaia's orbit and errors as the prior (omega and date tied, so their sum is what counts)
    R=np.random.default_rng(seed);m0=np.array([o.period,o.eccentricity,o.arg_periastron,o.t_periastron,o.a1_s*1.2]);sd=np.array([o.period_error,o.eccentricity_error,o.arg_periastron_error,o.t_periastron_error,1e9]);es=o.period/2/np.pi*1.4*o.k1_error/o.k1
    def lp(v):
        d=(v-m0)/sd;rho=(o.period_error*0+1)*.9 if 1 else 0;a,b=d[2],d[3];return gain(v)/2/rest-.5*(d[0]**2+d[1]**2+(a*a-2*rho*a*b+b*b)/(1-rho*rho))
    X=m0+R.normal(0,1,(n,5))*np.r_[sd[:4]*.5,15];C=np.array([lp(x) for x in X]);O=[]
    for g_ in range(N):
        for i in range(n):
            a,d=R.choice(n,2,replace=False);v=X[i]+(1. if g_%10==0 else .7)*(X[a]-X[d])+R.normal(0,1e-3,5)*np.r_[sd[:4],15];k=lp(v)
            if np.log(R.random())<k-C[i]: X[i],C[i]=v,k
        if g_>N//3: O.append(np.c_[X,C])
    return np.concatenate(O)
if __name__=='__main__':
    print('sectors',len(S),'waves',len(use),'scatter over noise %.2f'%rest,'Gaia: P %.1f e %.3f w %.1f tp %.1f a1 %.1f s'%(o.period,o.eccentricity,o.arg_periastron,o.t_periastron,o.a1_s));gg=gain([o.period,o.eccentricity,o.arg_periastron,o.t_periastron,o.a1_s*1.18]);print('gain over no swing, Gaia orbit: %.0f'%((gg-zero)/rest))
    with W.Pool(4) as p: R=p.map(de,range(4))
    for x,v,X in sorted(R,key=lambda a:-a[1]): print('beats alone: P %.1f e %.3f w %.1f tp %.1f (mod P %.1f) size %.1f s, gain %.0f; size over Gaia giant %.3f'%(x[0],x[1],x[2],x[3],(x[3]-o.t_periastron+x[0]/2)%x[0]-x[0]/2,x[4],(v-zero)/rest,x[4]/o.a1_s))
    B=max(v for _,v,_ in R);O=np.concatenate([X for _,v,X in R if v>B-10*rest]);O[:,3]=(O[:,3]-o.t_periastron+O[:,0]/2)%O[:,0]-O[:,0]/2
    for n_,j,gv in(('period (d)',0,'%.1f +- %.1f'%(o.period,o.period_error)),('eccentricity',1,'%.3f +- %.3f'%(o.eccentricity,o.eccentricity_error)),('omega of the giant (deg)',2,'%.1f +- %.1f'%(o.arg_periastron,o.arg_periastron_error)),('periastron, days from Gaia\'s',3,'0 +- %.1f'%o.t_periastron_error),('size of the vibrating star\'s orbit (light seconds)',4,'giant\'s %.0f +- %.0f'%(o.a1_s,o.a1_s*o.k1_error/o.k1))): print('  %-50s beats %.3f +- %.3f    Gaia %s'%(n_,np.median(O[:,j]),O[:,j].std(),gv))
    with W.Pool(4) as p: O=np.concatenate(p.map(withgaia,range(4)))
    k1=o.a1_s*np.sqrt(1-O[:,1]**2)/np.sqrt(1-o.eccentricity**2)*O[:,0]/o.period;k=O[:,4]/(k1*(1+np.random.default_rng(1).normal(0,o.k1_error/o.k1,len(O))));mp=o.f*(1+k)**2
    print('with Gaia as the prior: P %.1f +- %.1f, e %.3f +- %.3f, w %.1f, ratio %.3f +- %.3f, partner at least %.2f +- %.2f, giant %.2f +- %.2f Msun; gain %.0f'%(O[:,0].mean(),O[:,0].std(),O[:,1].mean(),O[:,1].std(),O[:,2].mean(),k.mean(),k.std(),mp.mean(),mp.std(),(mp*k).mean(),(mp*k).std(),(max(gain(x) for x in O[np.argsort(-O[:,5])[:5],:5])-zero)/rest))
