"""Every wave of a hidden vibrating star fitted together over all of TESS's sectors on one clock, on Gaia's orbit of the giant, with the swing (ratio k, giant over partner) free.
First the light (network, 4 min) and its spectra (1 min), with rows.csv as ../pick.py writes it, for the stars of dr4-rows.csv:
  LIGHT=~/.cache/gw10/ ROWS=~/.cache/gw10/rows.csv STEP=10 FROM=27 python3 ../../../../circumbinary/raw-search/light.py plan new|old, then run new|old        LIGHT=~/.cache/gw10/ BAND='4 70' python3 ../waves.py spectra
  LIGHT=~/.cache/gw30/ ROWS=~/.cache/gw30/rows.csv STEP=30 FROM=1  the same with old, sectors 1-26 kept                                               LIGHT=~/.cache/gw30/ python3 ../waves.py spectra
then  python3 beats.py 25      -> beats.csv (6 min)
ratio: the swing over the giant's own.  gain_steady, gain_wrong, gain_quarter: what a steady clock, the mirrored swing and an orbit a quarter turn off lose with the same waves (chi2 over the scatter).
best_plus, best_minus, best_none: the best of searches begun on either side and with no swing, over the best of all.  err_*: the fit, leaving out each sector, and Gaia's orbit within its errors."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,numpy as np,pandas as pd,collections
H=os.path.dirname(os.path.abspath(__file__))+'/'
def zorb(t,P,tp,e,w,a=1.):   # distance behind the centre of mass over a sin i (giant)
    M=2*np.pi*(t-tp)/P;E=M+0.
    for _ in range(50): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return a*(1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)
DT=.0035
def get():
    D=collections.defaultdict(list)
    for c,tx in(('gw10',10/1440),('gw30',30/1440)):
        for fn in glob.glob(os.path.expanduser('~/.cache/%s/wv/*.npz'%c)):
            if 'tmp' in fn: continue
            z=np.load(fn);s=int(os.path.basename(fn).split('-')[0])
            for i,r in enumerate(z['K']): D[str(r)[1:]].append((s,tx,z['T'][i].astype(float),z['Y'][i].astype(float)))
    return D
def rows(): t=pd.read_csv(H+'dr4-rows.csv',dtype={'source_id':str});return t[t.semi_amplitude_primary.notna()].drop_duplicates('source_id').set_index('source_id')
class Star:
    def __init__(S,L,o):
        L=sorted(L,key=lambda a:a[2][0]);S.t=np.concatenate([l[2] for l in L]);S.y=np.concatenate([l[3]-l[3].mean() for l in L]);S.s=np.concatenate([np.full(len(l[2]),l[0]) for l in L]);S.tx=np.concatenate([np.full(len(l[2]),l[1]) for l in L])
        S.w=np.concatenate([np.full(len(l[2]),1/np.var(l[3])) for l in L]);S.o=o;S.a1=o.semi_amplitude_primary*o.period*86400*np.sqrt(1-o.eccentricity**2)/2/np.pi/299792.458
        S.z=zorb(S.t,o.period,o.t_periastron+936.875,o.eccentricity,np.radians(o.arg_periastron))*S.a1/86400;S.tm=S.t.mean();S.span=np.ptp(S.t);S.slow=(S.tx>.01).mean()>.0
    def A(S,f,k):
        ph=2*np.pi*np.outer(S.t+k*S.z-S.tm,f);att=np.sinc(np.outer(S.tx,f)) if 1 else 1;return np.cos(ph)*att,np.sin(ph)*att
    def solve(S,f,k,m=slice(None),it=0,freek=False):   # weighted; frequencies and k refined it times
        f=np.array(f);n=len(f);w=S.w[m];t,z,tx,y=S.t[m],S.z[m],S.tx[m],S.y[m];att=np.sinc(np.outer(tx,f));V=None
        for q in range(it+1):
            x=t+k*z-S.tm;ph=2*np.pi*np.outer(x,f);C=np.cos(ph)*att;Q=np.sin(ph)*att;B=np.c_[C,Q];WB=B*w[:,None];N=B.T@WB;N[np.diag_indices(2*n)]*=1+1e-9;c=np.linalg.solve(N,WB.T@y);r=y-B@c
            if q==it: break
            g=(-Q*c[:n]+C*c[n:])*2*np.pi;J=np.c_[B,g*x[:,None]]
            if freek: J=np.c_[J,(g*f).sum(1)*z]
            sc=np.sqrt((J*J*w[:,None]).sum(0));J=J/sc;N=J.T@(J*w[:,None]);N[np.diag_indices(len(N))]*=1+1e-8;d=np.linalg.solve(N,J.T@(w*r))/sc;f=f+np.clip(d[2*n:3*n],-.2/S.span,.2/S.span)
            if freek: k=k+np.clip(d[-1],-.3,.3);V=np.linalg.inv(N)[-1,-1]/sc[-1]**2
        return f,k,c,r,(w*r*r).sum(),V
    def extract(S,n,k,hi):
        f=np.array([]);r=S.y.copy();F0=None
        while len(f)<n:
            x=S.t+k*S.z;u=(x-x.min())/DT;i=u.astype(int);d=u-i;N=2**int(np.ceil(np.log2(np.ptp(x)*3/DT)));v=r*S.w*np.sinc(S.tx*15)**0
            P=abs(np.fft.rfft(np.bincount(i,v*(1-d),N)+np.bincount(i+1,v*d,N)))**2/S.w.sum();F=np.fft.rfftfreq(N,DT);m=int(1/F[1]);b=np.array([np.median(P[q:q+m]) for q in range(0,len(P)-m,m)])/.693;ns=np.interp(np.arange(len(P)),(np.arange(len(b))+.5)*m,b)
            Q=np.where((F>4.1)&(F<hi),P/ns,0);S.noise=ns
            new=[]
            for _ in range(1 if len(f)<6 else 3):
                j=int(Q.argmax())
                if Q[j]<13+2: break
                new.append(F[j]);Q[abs(F-F[j])<.15]=0
            if not new: break
            f=np.r_[f,new];f,_,c,r,X,_=S.solve(f,k,it=1)
            o=np.argsort(f);bad=[b_ for a_,b_ in zip(o[:-1],o[1:]) if f[b_]-f[a_]<.6/S.span]
            if bad: f=np.delete(f,bad);f,_,c,r,X,_=S.solve(f,k);break
        return f
def other(o,rng):   # Gaia's orbit drawn within its errors; the periastron's date and its angle go together
    p=o.copy();p['semi_amplitude_primary']=o.semi_amplitude_primary;p['eccentricity']=np.clip(rng.normal(o.eccentricity,o.eccentricity_error),0,.95);p['period']=rng.normal(o.period,o.period_error);x=rng.normal();p['arg_periastron']=o.arg_periastron+x*o.arg_periastron_error;p['t_periastron']=o.t_periastron+x*min(o.t_periastron_error,o.arg_periastron_error/360*o.period)+rng.normal(0,o.period/2/np.pi*1.4*o.semi_amplitude_primary_error/o.semi_amplitude_primary);return p
def run(a):
    g,L,o,k0,n=a;rng=np.random.default_rng(1)
    try:
        S=Star(L,o);sec=np.unique(S.s);hi=70 if (S.tx<.01).any() else 23.8;B=[]
        for st in(k0,1.2,-1.,0.):      # starts on either side; the waves are looked for anew each time
            f=S.extract(8,st,hi)
            if len(f)==0: continue
            f,k,c,r,X,V=S.solve(f,st,it=10,freek=True);B.append((X+6*len(f),k,len(f),st))
        B.sort();red=B[0][0]/len(S.y);sd=lambda t:min([x[0] for x in B if t(x[1])]+[9e9])
        f=S.extract(n,B[0][1],hi);f,k,c,r,X,V=S.solve(f,B[0][1],it=10,freek=True);nf=len(f);red=max(X/(len(S.y)-3*nf),1e-9)
        z0=S.solve(f,0.,it=8)[4];zm=S.solve(f,-abs(k),it=8)[4];zq=[]
        for d in(.25,-.25):
            z_=S.z;S.z=zorb(S.t,o.period,o.t_periastron+936.875+d*o.period,o.eccentricity,np.radians(o.arg_periastron))*S.a1/86400;zq.append(S.solve(f,k,it=8,freek=True)[4]);S.z=z_
        J=np.array([S.solve(f,k,m=S.s!=s,it=3,freek=True)[1] for s in sec]);q=len(J);ej=np.sqrt((q-1)/q*((J-J.mean())**2).sum());G=[]
        for _ in range(12): p=other(o,rng);z_=S.z;S.z=zorb(S.t,p.period,p.t_periastron+936.875,p.eccentricity,np.radians(p.arg_periastron))*S.a1/86400;G.append(S.solve(f,k,it=3,freek=True)[1]);S.z=z_
        am=np.hypot(c[:nf],c[nf:]);o_=np.argsort(-am);fs=f[o_];top=fs[0]
        mult=sum(abs(fs/(top/2)-np.round(fs/(top/2)))*(top/2)<2.5/S.span) if nf>1 else 1
        return dict(gaia_dr4=g,sectors=q,laps=S.span/o.period,waves=nf,ratio=k,err_light=np.sqrt(V*red),err_sectors=ej,err_orbit=np.std(G),gain_steady=(z0-X)/red,gain_wrong=(zm-X)/red,gain_quarter=(min(zq)-X)/red,best_plus=(sd(lambda v:v>.2)-B[0][0])/red,best_minus=(sd(lambda v:v<-.2)-B[0][0])/red,best_none=(sd(lambda v:abs(v)<=.2)-B[0][0])/red,multiples='%d of %d'%(mult,nf),ppt=am[o_[0]]*1e3,waves_per_day=' '.join('%.4f'%x for x in fs[:12]))
    except Exception as e: return dict(gaia_dr4=g,waves=-1,waves_per_day=repr(e)[:80])
if __name__=='__main__':
    from multiprocessing import Pool;import time;t0=time.time()
    n=int(sys.argv[1]);D=get();t=rows()
    p=pd.concat([pd.read_csv(H+'../'+f,dtype={'gaia_dr4':str}) for f in('giants-with-pulses.csv','fast.csv','light-partners.csv')]).sort_values('ratio_err').drop_duplicates('gaia_dr4').set_index('gaia_dr4');ids=[g for g in p.index if g in D and g in t.index]
    with Pool(4) as q: R=list(q.imap_unordered(run,[(g,D[g],t.loc[g],p.ratio[g],n) for g in ids],chunksize=1))
    d=pd.DataFrame(R).set_index('gaia_dr4').reindex(ids);d.insert(0,'G',p.G);d.round(4).to_csv(H+'beats.csv',lineterminator='\n');print(len(d),time.time()-t0)
