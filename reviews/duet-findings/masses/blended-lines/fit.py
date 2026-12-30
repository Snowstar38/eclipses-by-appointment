"""Both stars of an eclipsing pair weighed without its velocities, to see what Gaia's one-line K1 should have been.
QLP's light round both eclipses is folded; two limb-darkened stars on one set of evolutionary tracks (Hurley et al. 2000, ../../old-stars/) at one age are fitted to it with Gaia's G, colour and parallax.  Free: both masses, age,
metals, tilt, e cos w, e sin w, dust, third light and small slack in radii, surface brightness and limb darkening; Gaia's e is a loose guide (0.1).  Where Gaia's orbit has w and a date, it says which eclipse hides the brighter star.
python3 fit.py [rows]  ->  fits.csv (7 min on 4 cores, network);  python3 fit.py hold  ->  held.csv: the fits with a companion share over 0.15 again, held at Gaia's K1 to 1%"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../old-stars',H+'../../long-orbits']
import isofit as IF,qlp
from scipy.optimize import least_squares
from multiprocessing import Pool
q=pd.read_csv(H+'sample.csv').set_index('row_id');HOLD=sys.argv[1:]==['hold']
def segs(r):
    D={s:(x[f>0],f[f>0]) for s,(x,f) in qlp.allsec(int(q.tic[r])).items()};S={s:v for s,v in D.items() if len(v[0])>200 and s not in(80,85)}
    new={s:v for s,v in S.items() if s>=27};S=new if len(new)>=1 else S;O=[]
    for s,(t,f) in sorted(S.items()):
        k=np.r_[0,np.flatnonzero(np.diff(t)>.5)+1,len(t)]
        for a,b in zip(k[:-1],k[1:]):
            if b-a>60: O.append((s,t[a:b],f[a:b]/np.median(f)))
    return O
def medfold(O,T,P,c,w,bw):
    """median profile (level by shoulders between w and 2w) around phase time c"""
    X=[]
    for s,t,f in O:
        n=np.round((t-T-c)/P);d=t-T-c-n*P
        for m in np.unique(n[abs(d)<2*w]):
            k=(n==m)&(abs(d)<2*w);o=k&(abs(d)>1.05*w)
            if (d[o]<0).sum()<3 or (d[o]>0).sum()<3: continue
            p=np.polyfit(d[o],f[o],1);X.append(np.c_[d[k],f[k]/np.polyval(p,d[k]),np.full(k.sum(),s),np.full(k.sum(),m)])
    return np.vstack(X) if X else None
def binned(X,bw,w):
    b=np.round(X[:,0]/bw).astype(int);g=pd.Series(X[:,1]).groupby(b);return g.median()
def hwidth(X,w):
    bw=max(w/40,.007);g=binned(X,bw,w);x=g.index.values*bw;y=g.rolling(3,center=True,min_periods=1).median().values;i=np.where(abs(x)<w,y,9).argmin();m=1-y[i];th=1-max(.07*m,2.5*1.48*np.median(abs(y[abs(x)>1.1*w]-1)));j=k=i
    while k+1<len(y) and y[k+1]<th: k+=1
    while j-1>=0 and y[j-1]<th: j-=1
    return (x[j]+x[k])/2,(x[k]-x[j])/2+bw,m
def refine(O,P,T,dur):
    """period and date that deepen the folded eclipse most"""
    t=np.concatenate([a[1] for a in O]);f=np.concatenate([a[2]/pd.Series(a[2]).rolling(max(9,int(5*dur/np.median(np.diff(a[1])))),center=True,min_periods=5).quantile(.7).to_numpy() for a in O]);N=(t-T)/P;nm=max(abs(N).max(),1);st=dur*.12/nm;T0=T;y=np.minimum(f,1.003)-1;B=(-1e9,P,T)
    sp=min(max(3*2e-4*1,0.6*dur/nm*1.),.02*P)
    for dP in np.arange(-sp,sp+st,max(st,2*sp/160)):
        p=P+dP;d=(t-T+p/2)%p-p/2;k=abs(d)<1.3*dur;dd,yy=d[k],y[k]
        for dT in np.linspace(-.5,.5,11)*dur:
            j=abs(dd-dT)<.35*dur
            if j.sum()>8:
                v=-np.median(yy[j])*min(1,1.)
                if v>B[0]+1e-6: B=(v,p,T+dT)
    return B[1],B[2]
def prepare(r):
    z=q.loc[r];P,T=z.P,z['T'];O=segs(r);dur=(z.duration_h if z.duration_h==z.duration_h else 5.)/24
    P,T=refine(O,P,T,dur)
    X=medfold(O,T,P,0,1.6*dur,.01);
    if X is None: return 'no primary'
    c1,h1,m1=hwidth(X,1.6*dur)
    if not .3*z.d1<1e3*m1<2.5*z.d1: return f'primary depth {1e3*m1:.0f} against {z.d1:.0f}'
    T=T+c1
    # second eclipse
    B=[]
    cs=[z.phase2*P] if z.phase2==z.phase2 and 0.02<abs(z.phase2)<.98 else list(np.arange(2.2*h1,P-2.2*h1,h1*.7))
    for c in cs:
        num=[]
        for s,t,f in O:
            n=np.round((t-T-c)/P);d=t-T-c-n*P;k=abs(d)<.5*h1;o=(abs(d)>1.8*h1)&(abs(d)<3.2*h1)
            for m in np.unique(n[k]):
                a,b=f[k&(n==m)],f[o&(n==m)&(d<0)];b2=f[o&(n==m)&(d>0)]
                if len(a)>2 and len(b)>2 and len(b2)>2: num.append(.5*(np.median(b)+np.median(b2))-np.median(a))
        if num: B.append((np.median(num),c,len(num)))
    if not B: return 'no second look'
    d2,c,n=max(B)
    if d2*1e3<.3*z.d2: return f'second {1e3*d2:.0f} against {z.d2:.0f}'
    X2=medfold(O,T,P,c,2.6*h1,.01)
    if X2 is None: return 'no second fold'
    c2,h2,m2=hwidth(X2,2.6*h1);c=c+c2
    F={}
    for w,(cc,h) in enumerate(((0,h1),(c,h2))):
        Y=medfold(O,T,P,cc,1.25*h,.01)
        if Y is None: return 'no fold'
        cad=1/48 if np.median([np.median(np.diff(t)) for _,t,_ in O])>.015 else 1/144
        b=np.floor(Y[:,0]/(h/22)).astype(int);x=[];y=[];e=[]
        so=np.std(Y[abs(Y[:,0])>1.1*h,1]);sig=1.48*np.median(abs(Y[abs(Y[:,0])>1.1*h,1]-1))
        ne=len(np.unique(Y[:,3]));med=pd.Series(Y[:,1]).groupby(b).median()
        for i in np.unique(b):
            k=b==i
            if abs(Y[k,0].mean())>2*h: continue
            v=Y[k,1];x.append(Y[k,0].mean());y.append(np.median(v));e.append(max(1.25*max(sig,1.48*np.median(abs(v-np.median(v))) if k.sum()>4 else sig)/np.sqrt(k.sum()),3e-4,.004*max(m1,m2)))
        F[w]=(np.array(x),np.array(y),np.array(e),cad,ne)
    return dict(P=P,T=T,c=c,h=(h1,h2),F=F,m=(m1,m2))
def phase2(ec,es):
    e=np.hypot(ec,es);w=np.arctan2(es,ec);M=[]
    for nu in(np.pi/2-w,-np.pi/2-w): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));M.append(E-e*np.sin(E))
    return ((M[1]-M[0])/2/np.pi)%1
def predict(p,d,full=True):
    """p: M1 (star behind at the first eclipse), M2, age, mh, ci, ec, es, xA, l3, q1, q2, lj, du, dt1, dt2"""
    M1,M2,a,mh,ci,ec,es,xa,l3,q1,q2,lj,du,t1,t2=p;P=d['P'];z=np.log10(.014)+mh;R1,L1,T1=IF.star(M1,a,z);R2,L2,T2=IF.star(M2,a,z);R1*=np.exp(q1);R2*=np.exp(q2);A=4.2083*(M1+M2)**(1/3)*P**(2/3);pl=lambda T:1/np.expm1(1.4387769e-2/IF.LAM/T);J=pl(T2)/pl(T1)*np.exp(lj);k=R2/R1;l=J*k*k;f1=1/(1+l);u=(IF.U[0]+du,IF.U[1])
    mg=lambda L,T:4.74-2.5*np.log10(L)-IF.bc(T);G1,G2=mg(L1,T1),mg(L2,T2);bG=1/(1+10**(-.4*(G1-G2)));e2=ec*ec+es*es
    O=dict(R1=R1,R2=R2,T1=T1,T2=T2,A=A,bG=bG,MG=-2.5*np.log10(10**(-.4*G1)+10**(-.4*G2)),T=(L1*T1+L2*T2)/(L1+L2),ph=phase2(ec,es))
    if not full: return O
    Y={}
    for w,(x,y,e,cad,n) in d['F'].items():
        s=1+es if w==0 else 1-es;D=A*(1-e2)/s;v=2*np.pi*A/P*s/np.sqrt(1-e2);t=x-(t1,t2)[w];o=np.array([-1/3,0,1/3])*cad;tt=(t[:,None]+o).ravel();zz=np.sqrt((v*tt)**2+(D*ci)**2)
        g=1-f1*IF.fast(zz/R1,k,u) if w==0 else 1-(1-f1)*IF.fast(zz/R2,1/k,u);Y[w]=(g*(1-l3)+l3).reshape(len(t),-1).mean(1)
    return O,Y
lo=np.array([.35,.12,.1,-1.,0,-.9,-.9,-3,-.05,-.12,-.3,-.6,-.28,-.05,-.05]);hi=np.array([1.59,1.59,13.7,.19,.3,.9,.9,3,.5,.12,.3,.6,.28,.05,.05])
FK={}
if HOLD: FK=q.K1.to_dict()
def kout(p,O,d):
    M1,M2=p[0],p[1];f=212.91*d['P']**(-1/3)*np.sqrt(1-p[4]**2)/np.sqrt(1-p[5]**2-p[6]**2)/(M1+M2)**(2/3);return f*(M2 if O['bG']<.5 else M1)
def side(r,T,c,P):
    """1: the brighter star (Gaia's) is behind at the first eclipse, 2: at the second, 0: not known, -1: Gaia's dates fit neither"""
    z=q.loc[r]
    if z.gaia_omega!=z.gaia_omega: return 0
    e,w=z.gaia_e,np.radians(z.gaia_omega);X=[]
    for nu in(np.pi/2-w,-np.pi/2-w): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));X.append(z.gaia_periastron_btjd+z.gaia_period*(E-e*np.sin(E))/2/np.pi)
    f=lambda a,b:abs((a-b+P/2)%P-P/2)/P;A,B=f(X[0],T)+f(X[1],T+c),f(X[0],T+c)+f(X[1],T)
    return 1 if A<.12 and B>2.5*A+.05 else 2 if B<.12 and A>2.5*B+.05 else -1 if min(A,B)>.12 else 0
SD={}
EV=((1.2,.95,5.),(1.3,.9,3.5),(1.45,1.1,2.2),(1.5,1.2,2.),(1.05,.8,8.))
def fit(r):
    try:
        IF.setup();z=q.loc[r];d=prepare(r)
        if isinstance(d,str): return r,d
        sd=side(r,d['T'],d['c'],d['P'])
        if sd>0: SD[r]=sd
        MG=z.G+5*np.log10((z.parallax+.03)/100);A0=z.AG if z.AG==z.AG and z.AG<1.5 else .7*(1-np.exp(-1000/z.parallax/1500))*.35+.03;A0=max(A0,.03);sM=np.hypot(.05,2.17*(z.parallax_error if z.parallax_error==z.parallax_error else .03)/z.parallax);ph=d['c']/d['P'];mh0=0. if z.mh!=z.mh else np.clip(.5*z.mh,-.8,.1);eg=z.e_gaia if z.e_gaia==z.e_gaia else 0.
        def pri(p,O):
            w=np.clip((.75-min(p[0],p[1]))/.1,0,1);AG=A0*np.exp(p[7]);return [(O['MG']-MG+AG)/sM,(O['T']-IF.Tcol(z.bp_rp-AG/1.9,min(p[3],0)*1.2))/130.,p[7]/.8,(p[3]-mh0)/.25,p[8]/.02,p[9]/.03,p[10]/(.03+.1*w),p[11]/(.05+.5*w),p[12]/.1,p[13]/.02,p[14]/.02,(((O['ph']-ph+.5)%1)-.5)/2e-4,(np.hypot(p[5],p[6])-eg)/.1,(max(0,(O['bG']-.5)*(1 if SD.get(r)==1 else -1))/.01 if r in SD else 0.)]+([(kout(p,O,d)-FK[r])/(.01*FK[r])] if r in FK else [])
        def res(p,inf=1.):
            try:
                O,Y=predict(p,d);v=[np.clip((d['F'][w][1]-Y[w])/(d['F'][w][2]*inf),-30,30) for w in(0,1)]+[np.array(pri(p,O))];v=np.concatenate(v);return np.where(np.isfinite(v),v,30.)
            except Exception: return np.full(sum(len(d['F'][w][0]) for w in(0,1))+14+(r in FK),30.)
        from scipy.optimize import brentq
        def ec0(es):
            c=np.linspace(-.85,.85,171);v=np.array([((phase2(x,es)-ph+.5)%1)-.5 if np.hypot(x,es)<.95 else np.nan for x in c]);i=[k for k in range(170) if v[k]*v[k+1]<=0 and abs(v[k]-v[k+1])<.3];return c[i[0]] if i else 0.
        S=[];st=np.array([.05,.05,.5,.1,.005,.01,.02,.3,.01,.02,.03,.05,.05,.003,.003]);es_=[0.] if eg<.03 else [s*np.sqrt(max(eg*eg-ec0(0)**2,1e-4)) for s in(1,-1)]
        for es in es_:
            for m1,m2,a in((1.1,.95,4.),(1.35,1.1,2.5),(.9,.8,6.),(1.2,.75,4.),(1.0,1.05,5.),(1.0,.98,5.),(1.3,.9,3.),(1.45,.7,1.5),(1.2,1.15,4.),*(EV if SD.get(r)==1 else [(b,a,c) for a,b,c in EV])):
                p0=np.array([m1,m2,a,mh0,.01,ec0(es),es,0,0,0,0,0,0,0,0],float)
                try: o=least_squares(res,p0,bounds=(lo,hi),x_scale=st,diff_step=1e-3,max_nfev=14,loss='soft_l1');S.append((o.cost,o.x))
                except Exception: pass
        S.sort(key=lambda v:v[0]);S=[(o.cost,o.x,o) for o in [least_squares(res,np.clip(x,lo+1e-4,hi-1e-4),bounds=(lo,hi),x_scale=st,diff_step=1e-3,max_nfev=40,loss='soft_l1') for _,x in S[:3]]];S.sort(key=lambda v:v[0]);c,p,o=S[0]
        rr=res(p);nl=len(rr)-14-(r in FK);chi=(rr[:nl]**2).sum()/nl;inf=max(1,np.sqrt(chi));J=o.jac.copy();J[:nl]/=inf;C=np.linalg.pinv(J.T@J);O,Y=predict(p,d)
        def out(p):
            O=predict(p,d,False);M1,M2=p[0],p[1];bg=O['bG'];si=np.sqrt(1-p[4]**2);f=212.91*d['P']**(-1/3)*si/np.sqrt(1-p[5]**2-p[6]**2)/(M1+M2)**(2/3);Kb,Kf=(M2*f,M1*f) if bg<.5 else (M1*f,M2*f);return np.array([Kb,Kf,min(bg,1-bg),M1,M2,O['R1'],O['R2'],O['T1'],O['T2'],np.hypot(p[5],p[6]),p[6]])
        b=out(p);rg=np.random.default_rng(1);w_,V=np.linalg.eigh((C+C.T)/2);s=p+(rg.normal(size=(150,15))*np.sqrt(np.clip(w_,0,.3)))@V.T;s=np.clip(s,lo,hi);Q=np.array([out(x) for x in s]);Q=Q[np.isfinite(Q).all(1)]
        alt=max([abs(out(x)[0]/b[0]-1) for a_,x,_ in S[1:] if a_-c<4] or [0]);sdv=1.48*np.median(abs(Q-np.median(Q,0)),0);br=kout(p,O,d);w=np.arctan2(p[6],p[5])+(0 if O['bG']<.5 else np.pi);l=(b[6]/b[5])**2*np.expm1(1.4387769e-2/860e-9/b[7])/np.expm1(1.4387769e-2/860e-9/b[8]);sh=l/(1+l)
        return r,dict(P=d['P'],T=d['T'],second=d['c'],chi=chi,cost=c,side=sd,K_true=b[0],eK=sdv[0],K_other=b[1],K_gaia=z.K1,share_G=b[2],e_share=sdv[2],share_rvs=min(sh,1-sh),M1=b[3],M2=b[4],R1=b[5],R2=b[6],T1=b[7],T2=b[8],e=b[9],e_gaia=eg if z.e_gaia==z.e_gaia else np.nan,omega_bright=np.degrees(w)%360,tilt=np.degrees(np.arccos(p[4])),alt=alt)
    except Exception as e: return r,'error '+repr(e)
if __name__=='__main__':
    if HOLD: g=pd.read_csv(H+'fits.csv').set_index('row_id');k=list(g[g.share_rvs>.15].index)
    else: k=sys.argv[1].split(',') if len(sys.argv)>1 else list(q.index)
    X=[]
    with Pool(4) as P:
        for r,o in P.imap_unordered(fit,k,chunksize=1):
            if isinstance(o,str): print(r,o,flush=True)
            else: X.append(dict(row_id=r,**o))
    x=pd.DataFrame(X).set_index('row_id');x=x.loc[[r for r in q.index if r in x.index]].round(5)
    if len(sys.argv)<2 or HOLD: x.to_csv(H+('held.csv' if HOLD else 'fits.csv'),lineterminator='\n')
    print(x[['P','chi','side','K_true','eK','K_gaia','share_rvs','M1','M2','alt']].to_string() if len(x)<20 else len(x))
