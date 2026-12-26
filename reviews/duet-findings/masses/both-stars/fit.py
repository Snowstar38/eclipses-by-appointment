"""Masses and radii of both stars of eclipsing pairs with a double-lined Gaia orbit.  Every whole eclipse in QLP's light, folded (old-stars/isofit.py's folds); two quadratically limb-darkened spheres on the Kepler
orbit; Gaia's K1 and K2 set the scale and the masses, its e and omega enter as a prior on e sin w, the interval between the eclipses fixes e cos w.  A partial eclipse leaves the two radii free to trade, so three things that need
no spectrum hold them: Gaia's G and parallax (the two surfaces must give the light), the colour, and that the heavier star of a detached pair is not the smaller.
Two treatments: TREAT=1 one third light for all sectors and Gaia's tabled clock; default one third light per cadence, clock refined.  assemble.py takes their mean and counts half their difference as error.
NOPHOT=1 leaves Gaia's G, parallax and colour out (distance.py checks against it).
Run from the repository root:  [TREAT=1] [NOPHOT=1] python3 reviews/duet-findings/masses/both-stars/fit.py R143,R145,...   (about 2 min per 4 rows on 4 cores; writes ~/.cache/both-stars-1.pkl, -2.pkl)"""
import os;os.environ["OMP_NUM_THREADS"]="1"
import sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../../long-orbits',H+'../../old-stars'];ONE=os.environ.get('TREAT')=='1';NOP=os.environ.get('NOPHOT')=='1'
import numpy as np,pandas as pd,warnings,json,pickle;warnings.filterwarnings('ignore')
import qlp,isofit as IF;from multiprocessing import Pool;from scipy.optimize import minimize,brentq
import clocks;a=clocks.a;sec=clocks.sec;F=pd.read_csv(H+'clocks.csv').set_index('row_id')
def M(nu,e): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return E-e*np.sin(E)
def phi(ec,es): e=np.hypot(ec,es);w=np.arctan2(es,ec);return ((M(-np.pi/2-w,e)-M(np.pi/2-w,e))/2/np.pi)%1
def solve(ph,es):
    l=np.sqrt(max(.93**2-es*es,1e-6))
    try: return brentq(lambda x:phi(x,es)-ph,-l,l)
    except ValueError: return np.nan
def kep(m,e):
    E=m+e*np.sin(m)
    for _ in range(6): E=E-(E-e*np.sin(E)-m)/(1-e*np.cos(E))
    return E
def zsep(t,P,e,w,ci,which):          # projected separation /a at t days from conjunction; which 0: star p (eclipsed in the primary eclipse) behind
    nu0=(np.pi/2 if which==0 else -np.pi/2)-w;m=M(nu0,e)+2*np.pi*t/P;E=kep(m,e);nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));r=1-e*np.cos(E);s=np.sin(nu+w);return r*np.sqrt(np.maximum(1-(1-ci*ci)*s*s,0))
FL=lambda J,T:0
LAM=786e-9;pl=lambda T:1/np.expm1(1.4387769e-2/LAM/T);TG=np.linspace(2500,12000,2000);PG=pl(TG)
def T2of(J,T1): return np.interp(J*pl(T1),PG,TG)
def widths(r):
    """half-lengths of the two eclipses from the fold (first to last bin 4 sigma under the shoulder)"""
    t,f,s=clocks.light(r);x=F.loc[r].copy();o=[]
    Pn,Tn=x.P,x.T0;N0=round((np.median(t)-Tn)/Pn);Tm=Tn+N0*Pn;h=x.W/2;y=np.minimum(f,0)
    for step in(() if ONE else (1.,.25,.08)):
        B=None
        for dP in np.linspace(-1,1,33)*step*x.W/max(np.ptp(t),30)*2*x.P/1.:
            for dT in np.linspace(-1,1,17)*step*x.W:
                d=((t-Tm-dT+(Pn+dP)/2)%(Pn+dP))-(Pn+dP)/2;q=np.sum(y*np.clip(1-np.abs(d)/h,0,1))
                if B is None or q<B[0]: B=(q,dP,dT)
        Pn+=B[1];Tm+=B[2]
    x.P=Pn;x.T0=Tm;t0=((t-x.T0)/x.P+.5)%1-.5
    side=x.side
    for c,W in((0,x.W),(x['ph'+side],x.W)):
        d=((t-x.T0)/x.P-c+.5)%1-.5;d*=x.P;k=np.abs(d)<4*W;b=np.round(d[k]/.02).astype(int);g=pd.Series(f[k]).groupby(b).median();g=g.rolling(3,center=True,min_periods=1).median();lo=x.sg
        if x.P<5: xb=g.index.values*.02;v=(np.abs(xb)>1.1*W)&(np.abs(xb)<2.6*W);D_=lambda u:np.c_[np.abs(u),u,np.ones(len(u))];g=g-D_(xb)@np.linalg.lstsq(D_(xb[v]),g.values[v],rcond=None)[0] if v.sum()>5 else g
        i=(g*(np.abs(g.index.values*.02)<1.5*W)).idxmin()
        for it in range(4):          # the shoulders' own line is taken off first, because tides and spots bend the light of close pairs
            if it: xb=np.abs(g.index.values-(j+q)/2);hb=(j-q+1)/2;v=(xb>1.15*hb)&(xb<max(2*hb,hb+4));g=g-np.polyval(np.polyfit(g.index.values[v],g.values[v],1),g.index.values) if v.sum()>3 else g;i=g.idxmin()
            m=g[i];th=(-.25*abs(m) if it==0 else min(-.04*abs(m),-(1.2 if W>.115 else .5)*lo));j=i
            while j+1 in g.index and g[j+1]<th: j+=1
            q=i
            while q-1 in g.index and g[q-1]<th: q-=1
            c0=c35=i
            while c0-1 in g.index and g[c0-1]<.35*m: c0-=1
            while c35+1 in g.index and g[c35+1]<.35*m: c35+=1
            j=min(j,int(np.ceil((c0+c35)/2+.8*(c35-c0+1))));q=max(q,int(np.floor((c0+c35)/2-.8*(c35-c0+1))))          # a V has its full width at 1.54 times that at 35% depth
            if it==0: j+=max(1,int(.35*(j-q)/2));q-=max(1,int(.35*(j-q)/2))
        o+=[(j+q)/2*.02,(j-q+1)/2*.02+.02]
    return side,x['ph'+side],o,x.P,x.T0
def prep(r):
    side,ph,(c1,h1,c2,h2),P,T0=widths(r);T0=T0+c1;ph=(ph+(c2-c1)/P)%1;S=list(sec[sec.row_id==r].sector)
    for it in range(2): Df=IF.folds(int(a.tic[r]),P,T0,S,h1*1.08,h2*1.08,ph)
    G={}
    for k,(xx,y,e,n) in Df.items():
        g=e<max(4*np.median(e),0 if ONE else .06*(1-np.min(y)));xx,y,e=xx[g],y[g],e[g];h=(h1,h2)[k[0]]
        def res(p): z=np.abs(xx-p[0]);m=np.clip((p[1]-z)/max(p[2],1e-3),0,1);m=m*m*(3-2*m);A=np.c_[m,np.ones(len(m))]/e[:,None];c=np.linalg.lstsq(A,(1-y)/e,rcond=None)[0];return np.sum(((1-y)/e-A@c)**2)
        q=min((minimize(res,[d,h*.9,h*f],method='Nelder-Mead') for d in(-.02,.02) for f in(.4,.9)),key=lambda t:t.fun);G[k]=(xx-q.x[0],y,e,n)
    Df=G
    return dict(r=r,P=P,T0=T0,ph=ph,side=side,h1=h1,h2=h2,D=Df)
class Fit:
    # p: sum, lnk, ci, lnJ, L3, es, d1, d2, du, T1, AGx
    def __init__(s,q):
        s.q=q;x=a.loc[q['r']];s.x=x;s.P=q['P'];s.D=q['D'];s.A=q['side']=='+'          # True: the deep eclipse hides Gaia's primary
        e=x.eccentricity if x.eccentricity==x.eccentricity else 0.;w=np.radians(x.arg_periastron) if x.arg_periastron==x.arg_periastron else np.pi/2;se=x.eccentricity_error if x.eccentricity_error==x.eccentricity_error else .01;sw=np.radians(x.arg_periastron_error) if x.arg_periastron_error==x.arg_periastron_error else 0
        g=1 if s.A else -1;s.es0=g*e*np.sin(w);s.ses=1.3*np.hypot(se*np.sin(w),e*np.cos(w)*sw)+.003
        s.gr=np.linspace(-.85,.85,341);s.ecg=np.array([solve(q['ph'],v) for v in s.gr]);k=np.isfinite(s.ecg);s.gr,s.ecg=s.gr[k],s.ecg[k]
        s.K1,s.K2=(x.semi_amplitude_primary,x.semi_amplitude_secondary);se_=np.hypot(x.semi_amplitude_primary_error,x.semi_amplitude_secondary_error);h=np.sign(s.K2-s.K1) if abs(s.K2-s.K1)>2*se_ else 0;s.hv=-h if s.A else h;s.phot=x.plx==x.plx and x.G==x.G and x.BP==x.BP and not NOP
        if s.phot:
            plx=x.plx+.03;s.MG0=x.G+5*np.log10(plx/100);s.C=x.BP-x.RP;s.A0=x.AG if x.AG==x.AG and x.AG<.9 else .7*(1-np.exp(-1000/plx/1500))*0.35+.03;s.sA=max(.05,.4*s.A0)
        s.N=sum(len(v[0]) for v in s.D.values());s.infl=1.
    def geom(s,p):
        S,lk,ci,lJ,l3,es=p[:6];k=np.exp(lk);r1=S/(1+k);r2=S-r1;ec=np.interp(es,s.gr,s.ecg);e=np.hypot(ec,es);w=np.arctan2(es,ec);return r1,r2,k,ci,np.exp(lJ),l3,e,w
    def model(s,p):
        cads=sorted({k[1] for k in s.D})
        r1,r2,k,ci,J,l3,e,w=s.geom(p);u=(IF.U[0]+p[8],IF.U[1]);f1=1/(1+J*k*k);O={}
        for (wh,cad),(x,y,er,n) in s.D.items():
            t=x;o=np.linspace(-1/3,1/3,3)*cad/86400;tt=(t[:,None]+o).ravel();z=zsep(tt,s.P,e,w,ci,wh)
            g=1-f1*IF.fast(z/r1,k,u) if wh==0 else 1-(1-f1)*IF.fast(z/r2,1/k,u);lx=l3+(p[11] if cad!=cads[0] else 0.);O[wh,cad]=(g*(1-lx)+lx).reshape(len(t),-1).mean(1)
        return O
    def phys(s,p):
        r1,r2,k,ci,J,l3,e,w=s.geom(p);A=(s.K1+s.K2)*np.sqrt(1-e*e)/np.sqrt(1-ci*ci)*s.P*86400/2/np.pi/6.957e5;Mt=(A/215.032)**3/(s.P/365.25)**2;m1=Mt*s.K2/(s.K1+s.K2);m2=Mt-m1
        mp,ms=(m1,m2) if s.A else (m2,m1);T1=p[9]*1e3;T2=T2of(J,T1);return dict(A=A,Mp=mp,Ms=ms,Rp=r1*A,Rs=r2*A,Rsum=(r1+r2)*A,ec=e*np.cos(w),Tp=T1,Ts=T2,e=e,w=np.degrees(w),i=np.degrees(np.arccos(ci)),l=J*k*k,L3=l3)
    def lnp(s,p):
        S,lk,ci,lJ,l3,es,d1,d2,du,T1,xa,l4=p
        if not(.005<S<.7 and abs(lk)<1.6 and 0<=ci<.5 and abs(lJ)<3 and -.2<l3<.8 and s.gr[0]<es<s.gr[-1] and abs(d1)<.06 and abs(d2)<.12 and abs(du)<.28 and 3.5<T1<11 and -1<xa<4): return -np.inf
        try: O=s.model(p)
        except Exception: return -np.inf
        c=(l3/.04)**2+(l4/(1e-5 if ONE else .03))**2+((es-s.es0)/s.ses)**2+(du/.1)**2
        if s.phot:
            f=s.phys(p);L=lambda R,T:R*R*(T/5772.)**4;MG=lambda R,T:4.74-2.5*np.log10(L(R,T))-IF.bc(np.clip(T,3900,8000));m=-2.5*np.log10(10**(-.4*MG(f['Rp'],f['Tp']))+10**(-.4*MG(f['Rs'],f['Ts'])));AG=max(s.A0+xa*s.sA,0);Tm=(f['Tp']+f['l']*f['Ts'])/(1+f['l'])
            c+=((m-(s.MG0-AG))/.07)**2+((Tm-IF.Tcol(s.C-AG/1.9,0.))/130.)**2+xa**2
        else: c+=((T1-6)/.4)**2+xa**2
        dl=lk*s.hv
        if dl<0: c+=(dl/.03)**2          # the heavier star of a detached pair is not the smaller
        c+=s.rs(O)/s.infl**2+(d1**2+d2**2)*1e4
        return -.5*c if np.isfinite(c) else -np.inf
    def shift(s,O,k):
        x,y,e,n=s.D[k];g=-np.gradient(O[k],x);d=np.sum((y-O[k])*g/e**2)/(np.sum(g*g/e**2)+1e-12);return O[k]+np.clip(d,-.01,.01)*g
    def rs(s,O): return sum(np.sum(((s.D[k][1]-s.shift(O,k))/s.D[k][2])**2) for k in s.D)
    def chi(s,p): return s.rs(s.model(p))
def run(r,n=900):
    try:
        q=prep(r);s=Fit(q)
        if not any(k[0]==1 for k in q['D']) or not any(k[0]==0 for k in q['D']): return r,None,dict(note='one eclipse only '+str(list(q['D']))),q
        dep=[max(1-np.min(v[1]) for k,v in q['D'].items() if k[0]==w) for w in(0,1)];es=np.clip(s.es0,s.gr[0]*.95,s.gr[-1]*.95);e=np.hypot(np.interp(es,s.gr,s.ecg),es);v=2*np.pi/s.P*(1+es)/np.sqrt(1-e*e);S0=q['h1']*v*(1-e*e)/(1+es)
        T0=IF.Tcol(s.C,0.)/1e3 if s.phot else 6.;B=[]
        for lk in((.03*s.hv,.25*s.hv,.6*s.hv) if s.hv else (-.3,0.,.3)):
            for ci in(.25,.8):
                p0=np.array([min(S0/np.sqrt(1-ci**2),.6),lk,min(S0/np.sqrt(1-ci**2),.6)*ci,np.log(max(dep[1],.001)/dep[0])*.7,0,es,0,0,0,T0,0,0]);st=np.array([.1*S0,.1,.1*S0,.1,.02,.005,.002,.002,.05,.1,.2,1e-6 if ONE else .01]);z=p0
                for _ in range(3): R=minimize(lambda p:-s.lnp(p) if np.isfinite(s.lnp(p)) else 1e10,z,method='Nelder-Mead',options=dict(maxfev=700,initial_simplex=np.vstack([z]+[z+np.eye(12)[i]*st[i] for i in range(12)]),xatol=1e-6,fatol=.01));z=R.x
                B.append((R.fun,z))
        B.sort(key=lambda t:t[0]);p=B[0][1];c=s.chi(p);s.infl=max(1.,np.sqrt(c/(s.N-9)))
        import emcee;rng=np.random.default_rng(1);np.random.seed(1);d=np.array([.004*p[0],.02,.01*p[0],.01,.005,.002,1e-4,1e-4,.02,.05,.2,1e-6 if ONE else .004]);X=[]
        srcs=[b[1] for b in B if b[0]<B[0][0]+8*max(1,s.infl**2)]
        tr=0
        while len(X)<36:
            tr+=1
            if tr>4000: raise ValueError('no valid walkers, best '+str(B[0][0])+' '+str(np.round(p,4)))
            y=srcs[len(X)%len(srcs)]+d*rng.normal(size=12);y[2]=abs(y[2])
            if np.isfinite(s.lnp(y)): X.append(y)
        E=emcee.EnsembleSampler(36,12,s.lnp,moves=[(emcee.moves.DEMove(),.7),(emcee.moves.DESnookerMove(),.1),(emcee.moves.StretchMove(),.2)]);E.run_mcmc(np.array(X),n);C=E.get_chain(discard=n//2,thin=5,flat=True);lp=E.get_log_prob(discard=n//2,thin=5,flat=True)
        O=[]
        x=s.x
        for y in C:
            s.K1=rng.normal(x.semi_amplitude_primary,x.semi_amplitude_primary_error);s.K2=rng.normal(x.semi_amplitude_secondary,x.semi_amplitude_secondary_error);f=s.phys(y);f['es']=y[5];f['xa']=y[10];O.append(f)
        s.K1,s.K2=x.semi_amplitude_primary,x.semi_amplitude_secondary;O=pd.DataFrame(O);res=dict(chi=c/(s.N-9),N=s.N,side=q['side'],es0=s.es0,ses=s.ses,nstart=len(srcs),P=s.P,T0=q['T0'],ph=q['ph'])
        for c_ in O: a_,b_,c2=np.percentile(O[c_],[16,50,84]);res[c_]=b_;res[c_+'_e']=(c2-a_)/2
        half=[np.median(O[c_][:len(O)//2])-np.median(O[c_][len(O)//2:]) for c_ in('Rp','Rs')];res['drift']=max(abs(half[0])/res['Rp_e'],abs(half[1])/res['Rs_e'])
        return r,C[np.argmax(lp)],res,q
    except Exception as ex:
        import traceback;return r,None,dict(note=repr(ex)+traceback.format_exc()[-300:]),None
if __name__=='__main__':
    R=sys.argv[1].split(',');
    Z=[]
    with Pool(4) as p:
        for z in p.imap_unordered(run,R):
            Z.append(z);pickle.dump(Z,open(os.path.expanduser('~/.cache/both-stars-')+('3' if NOP else '1' if ONE else '2')+'.pkl','wb'));print('done',z[0],z[2].get('note','')[:120] if 'note' in z[2] else [round(float(z[2][c]),3) for c in('chi','Mp','Ms','Rp','Rp_e','Rs','Rs_e','drift')],flush=True)
    out=pd.DataFrame([dict(row_id=r,**d) for r,_,d,_ in Z]).set_index('row_id');pickle.dump(Z,open(os.path.expanduser('~/.cache/both-stars-')+('3' if NOP else '1' if ONE else '2')+'.pkl','wb'));pd.set_option('display.width',250);pd.set_option('display.max_colwidth',400)
    if 'note' in out: print(out.note.dropna().to_string())
    c=[x for x in ['chi','N','side','es','es_e','es0','i','i_e','L3','l','l_e','Mp','Mp_e','Ms','Ms_e','Rp','Rp_e','Rs','Rs_e','Tp','Ts','xa','drift'] if x in out];print(out[c].round(3).to_string())
