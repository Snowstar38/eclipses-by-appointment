"""The tide at periastron in the ringing giants on eccentric orbits (e > 0.35), against the size their oscillations and K1 predict with nothing fitted.
Kumar et al. (1995) shape at sin i = 1, with Morris's (1985) ellipsoidal coefficient (u 0.5, gravity darkening 0.4).  The one free angle is nu, the companion's place on the orbit at the tabled eclipse (it sets both the shape and the time of periastron); e is Gaia's.  'factor' is the fitted size over the predicted one.
Every stretch of light without a gap over 0.6 d gets its own quadratic; eclipses at both conjunctions are cut out; errors resample the stretches.  'wrong' gives the factors' mean and spread with the best angle's shape set at seven wrong phases of the orbit (0.15-0.85 on).  'factor_DR4': the factor with DR4's omega in place of the fitted angle, where the repository has it (the tide is the same for both conjunctions).
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/heartbeats.py > reviews/duet-findings/masses/oscillations/heartbeats-output.txt   (writes heartbeats.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd,osc
from multiprocessing import Pool
H=osc.H;w=pd.read_csv(H+'/weighed.csv');g=pd.read_csv(H+'/giants.csv').set_index('row_id');AL=.15*(15+.5)*(1+.4)/(3-.5);n4=pd.concat([pd.read_csv(H+'/../../long-orbits/dr4-nss-rows.csv'),pd.read_csv(H+'/../../long-orbits/stacked/dr4-nss-rows.csv').rename(columns={'row_id':'rid'})]);n4=n4[n4.solution_type.isin(['SB1','SB2','AstroSpectroSB1'])]
def ma(nu,e): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return E-e*np.sin(E)
def tr(M,e):
    M=(M+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M)/(1-np.sin(M+e)+np.sin(M))
    for _ in range(25): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2)),1-e*np.cos(E)
def shape(M,nu0,e,A): nu,r=tr(M,e);return A*(1-3*np.cos(nu-nu0)**2)/r**3
def light(tic):
    O=[]
    for s,cam,dt,t,f in osc.lights('giants')[tic]:
        b=np.floor(t*8).astype(int);b-=b[0];n=np.bincount(b);k=n>1;f=f.astype(float);t,f=np.bincount(b,t)[k]/n[k],np.bincount(b,f)[k]/n[k]
        for q in np.split(np.arange(len(t)),np.flatnonzero(np.diff(t)>.6)+1):
            if len(q)>30: O.append((t[q],f[q]/np.median(f[q])*1e3))
    return O
def prep(O,r,nu0,sh=0.):
    dp=(ma((nu0+np.pi+np.pi)%(2*np.pi)-np.pi,r.e)-ma(nu0,r.e))/2/np.pi;Y=[]
    for t,f in O:
        p=(t-r['T0'])/r.P;h=.75*max(r.dur,20)/24/r.P;ec=(np.abs((p+.5)%1-.5)<h)|(np.abs((p-dp+.5)%1-.5)<max(h,.75*r.Tm/24/r.P));k=~ec
        if k.sum()<25: continue
        M=2*np.pi*(p+sh)+ma(nu0,r.e);x=(t-t.mean())/6;B=np.c_[np.ones(len(t)),x,x*x][k];m=shape(M[k],nu0,r.e,r.A);Q,_=np.linalg.qr(B);y=f[k]-Q@(Q.T@f[k]);z=m-Q@(Q.T@m);c=1.4826*np.median(np.abs(y));y=np.clip(y,-6*c,6*c);v=max(c,.05)**2;Y.append((z@y/v,z@z/v,y@y/v))
    return np.array(Y)
def fac(Y): return Y[:,0].sum()/Y[:,1].sum()
NU=np.radians(np.arange(-180,180,6))
def go(i):
    r=S.loc[i];O=L[i];best=None
    for nu in NU:
        Y=prep(O,r,nu);s=fac(Y);gain=Y[:,0].sum()**2/Y[:,1].sum() if s>0 else 0
        if best is None or gain>best[0]: best=(gain,nu,s,Y)
    gain,nu,s,Y=best;rng=np.random.default_rng(1);bs=[fac(Y[rng.integers(0,len(Y),len(Y))]) for _ in range(300)];W=[fac(prep(O,r,nu,h)) for h in np.linspace(.15,.85,7)];f4='';e4='';nd=''
    x=n4[(n4.rid==i)&n4.arg_periastron.notna()]
    if len(x): x=x.sort_values('period_error').iloc[0];v=[(k-x.arg_periastron+180)%360-180 for k in(90,270)];nd='%.0f or %.0f'%tuple(v);p0=(r['T0']-936.875-x.t_periastron)/r.P;q=min(v,key=lambda u:abs((ma(np.radians(u),r.e)/2/np.pi-p0+.5)%1-.5));y4=prep(O,r,np.radians(q));f4='%.3f'%fac(y4);e4='%.3f'%np.std([fac(y4[rng.integers(0,len(y4),len(y4))]) for _ in range(300)]);nd='%.0f'%q
    M=np.linspace(-np.pi,np.pi,2000);y=shape(M,nu,r.e,r.A);return i,r.P,r.e,r.R_over_a/(1-r.e),np.ptp(y),np.degrees(nu),nd,s,np.std(bs),np.mean(W),np.std(W),f4,e4,len(Y)
S=w[(w.e>.35)&w.M2.notna()].set_index('row_id').join(g[['T0','dur']]);S=S[S['T0'].notna()&S.dur.notna()].copy();S['aR']=1/S.R_over_a;S['A']=2/3*AL*S.M2/S.M*S.R_over_a**3*1e3;S['Tm']=S.P*24/np.pi*S.R_over_a*1.1
L={i:light(int(S.tic[i])) for i in S.index}
if __name__=='__main__':
    with Pool(4) as p: R=p.map(go,S.index,chunksize=1)
    d=pd.DataFrame(R,columns='row P e R_over_peri predicted_ptp_ppt nu_ecl nu_DR4 factor err wrong_mean wrong_sd factor_DR4 err_DR4 stretches'.split()).round(3).sort_values('predicted_ptp_ppt',ascending=False);d.to_csv(H+'/heartbeats.csv',index=False);print(d.to_string(index=False))
    k=d[d.predicted_ptp_ppt>1.2];q=1/np.maximum(k.err,.1)**2;m=(k.factor*q).sum()/q.sum();print('the %d with a predicted range over 1.2 ppt: weighted mean factor %.2f +- %.2f (chi2 %.1f), range %.2f-%.2f'%(len(k),m,q.sum()**-.5,(q*(k.factor-m)**2).sum(),k.factor.min(),k.factor.max()))
    j=k[k.factor_DR4.astype(str)!=''].copy();j['a']=j.factor_DR4.astype(float);j['b']=np.maximum(j.err_DR4.astype(float),.1);q=j.b**-2;m=(j.a*q).sum()/q.sum();print('on DR4\'s own angle, only the size free: %d stars, weighted mean factor %.2f +- %.2f (chi2 %.1f); '%(len(j),m,q.sum()**-.5,(q*(j.a-m)**2).sum())+', '.join(f'{x.row} {x.a:.2f}+-{float(x.err_DR4):.2f}' for x in j.itertuples()))
