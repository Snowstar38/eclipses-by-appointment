"""The firmest vibrating partners again with up to 16 waves each, fitted together sector by sector, and Gaia's orbit drawn from its errors.   LIGHT=cache/ python3 many.py giants-with-pulses.csv many-waves.csv"""
import refine as Q,waves as W,sys,collections,glob,os,numpy as np,pandas as pd
C=W.C;FF=np.arange(W.LO+.08,W.HI-.1,.006 if W.HI<30 else .012)   # a fifth of a sector's resolution, or better
def sect(r,L):
    O=[]
    for fn in L:
        z=np.load(fn);i=list(z['K']).index(r);T,Y=z['T'][i],z['Y'][i].astype(float);s=int(os.path.basename(fn).split('-')[0])
        g=np.r_[0,np.flatnonzero(np.diff(T)>.5)+1,len(T)]
        O.append((s,T,Y))
    return sorted(O,key=lambda x:x[1][0])
def fit(T,Y,fs):   # all the waves of one sector together
    u=2*np.pi*np.outer(T-T.mean(),fs);A=np.c_[np.cos(u),np.sin(u)];N=A.T@A;b=A.T@Y;x=np.linalg.solve(N+1e-9*np.eye(len(N))*len(T),b);r=Y-A@x;s2=r.var()*len(T)/max(len(T)-2*len(fs),10);V=np.linalg.inv(N+1e-9*np.eye(len(N))*len(T))*s2;k=len(fs)
    c=(x[:k]-1j*x[k:])*np.exp(-2j*np.pi*fs*T.mean());e=np.sqrt((np.diag(V)[:k]+np.diag(V)[k:])/2);return c,e,r
def scan(c,e,tm,z,fs,KK):
    span=np.ptp(tm);df=np.arange(-.02,.02,.12/max(span,30));P=np.exp(-2j*np.pi*np.outer(df,tm));tot=np.zeros(len(KK));B=[]
    for j,f0 in enumerate(fs):
        w=1/e[:,j]**2;X=np.exp(-2j*np.pi*f0*np.outer(KK,z));p=abs((X*(c[:,j]*w))@P.T)**2/w.sum();B.append(p.max(1));tot+=p.max(1)
    return tot,np.array(B),((abs(c)/e)**2).sum()
def go(a):
    r,L,N=a;o=W.q.loc[r];S=sect(r,L);fs=np.array([])
    R=[y-y.mean() for _,_,y in S];sp=[np.exp(-2j*np.pi*np.outer(FF,T-T.mean())).astype('c8') for _,T,_ in S]
    for _ in range(N):
        P=np.array([(abs(E@y.astype('f4'))**2)*2/len(y)/y.var() for E,y in zip(sp,R)]);tot=P.sum(0);n2=(P>17).sum(0)   # chi2 of two a sector
        for f in fs: tot[abs(FF-f)<.06]=0
        tot[(n2<2)]=0;j=int(tot.argmax())
        if tot[j]<2*len(S)+6*np.sqrt(4*len(S))+12: break
        fs=np.append(fs,FF[j]);R=[fit(T,y,fs)[2] for _,T,y in S]
    if len(fs)==0: return None
    q=[fit(T,y,fs) for _,T,y in S];c=np.array([x[0] for x in q]);e=np.array([x[1] for x in q]);tm=np.array([T.mean() for _,T,_ in S]);K2=Q.K2;rng=np.random.default_rng(1)
    z=W.z1(tm,o);tot,B,full=scan(c,e,tm,z,fs,K2);i=int(tot.argmax());dof=2*len(S)*len(fs)-3*len(fs)-1;rest=max((full-tot[i])/max(dof,1),1);near=(tot>tot[i]-rest)&(abs(K2-K2[i])<1);e1=max(np.ptp(K2[near])/2,.01);z0=tot[int(abs(K2).argmin())];neg=tot[K2<-.1].max();J=[]
    for s in range(len(S)):
        g=np.arange(len(S))!=s;t=scan(c[g],e[g],tm[g],z[g],fs,K2)[0];J.append(K2[t.argmax()])
    J=np.array(J);m=len(J);ej=np.sqrt((m-1)/m*((J-J.mean())**2).sum());G=[]
    for _ in range(30):   # Gaia's orbit within its errors (omega and periastron date together keep the phase)
        p=o.copy();p['k1']=rng.normal(o.k1,o.k1_error);p['eccentricity']=np.clip(rng.normal(o.eccentricity,o.eccentricity_error),0,.95);p['period']=rng.normal(o.period,o.period_error);d=rng.normal(0,o.arg_periastron_error if o.eccentricity>.05 else 0);p['arg_periastron']=o.arg_periastron+d;p['t_periastron']=o.t_periastron+d/360*o.period+rng.normal(0,o.period/2/np.pi*1.4*o.k1_error/o.k1)+0
        t=scan(c,e,tm,W.z1(tm,p),fs,K2[200:]);G.append((K2[200:][t[0].argmax()],t[0].max()))
    G=np.array(G);eg=G[:,0].std();ee=np.sqrt(max(e1,ej)**2+eg**2);k=K2[i];mp=o.f*(1+k)**2
    return dict(gaia_dr4=r[1:],G=round(o.g,2),orbit_d=round(o.period,2),e=round(o.eccentricity,3),waves=len(fs),sectors=len(S),ratio=k,err=round(ee,3),err_light=round(e1,3),err_sectors=round(ej,3),err_gaia=round(eg,3),partner_msun=round(mp,2),partner_err=round(mp*np.hypot(3*o.k1_error/o.k1,2*ee/(1+k)),2),giant_msun=round(mp*k,2),giant_err=round(mp*k*np.hypot(3*o.k1_error/o.k1,ee*(1/max(k,.1)+2/(1+k))),2),gain_steady=round((tot[i]-z0)/rest,1),gain_wrong_side=round((tot[i]-neg)/rest,1),left=round((full-tot[i])/max(dof,1),2),best_in_gaias_errors=round((G[:,1].max()-tot[i])/rest,1),waves_per_day=' '.join('%.3f'%f for f in fs),each_ratio=' '.join('%.2f'%K2[b.argmax()] for b in B))
if __name__=='__main__':
    d=pd.read_csv(sys.argv[1],dtype={'gaia_dr4':str});d=d[d.kind!='close pair'];G=collections.defaultdict(list)
    for f in glob.glob(C+'wv/*.npz'):
        if 'tmp' not in f:
            for r in np.load(f)['K']: G[r].append(f)
    with W.Pool(int(os.environ.get('CORES',4))) as p: O=[x for x in p.imap_unordered(go,[('G'+g,G['G'+g],16) for g in d.gaia_dr4],chunksize=1) if x]
    o=pd.DataFrame(O).sort_values('gain_steady',ascending=False);o.to_csv(sys.argv[2],index=False);pd.set_option('display.width',260);print(o.drop(columns=['waves_per_day']).head(45).to_string(index=False))
