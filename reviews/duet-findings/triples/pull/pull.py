"""Does the star Gaia sees pull on the hidden pair's eclipse clock?  A pair inside a wide orbit runs early and late as the third star swings by: by minutes to hours for the tight ones, far more than light travel makes.
Every pair of R5057-R7660 with a DR4 orbit 3 or more times its own and a pull due: each eclipse timed in QLP light (sectors to 98, 12 at most), then a straight clock against the third star's pull, quadrupole order (Borkovits et al. 2015, round pair),
at every tilt and node, with a quarter or 45% of the mass in the third star and Gaia's own errors on its date and shape.
  fetch     light to ~/.cache/duet-unseen (1 min)          times    the eclipse times (12 min, 4 cores) -> times.csv.gz
  test      the pull on Gaia's date -> pull.csv, and at three wrong dates (a quarter, half and three quarters of an orbit off) -> control.csv (5 min)
  nbody     whole three-body runs of the pairs that keep steady time -> nbody.csv
  show      what follows from the tables -> output.txt
orbits.csv.gz: the house's elements of the wide orbits (Gaia DR4).   python3 reviews/duet-findings/triples/pull/pull.py STEP   (from the repository root)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,math,pickle,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from multiprocessing import Pool
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__))+'/';R_=H+'../../../';QL=os.path.expanduser('~/.cache/duet-unseen/wide-qlp.pkl')
hosts=lambda:pd.concat([pd.read_csv(R_+f'2026-12-28-{f}/host-stars.csv',low_memory=False) for f in('hidden-pairs','more-hidden-pairs')]).drop_duplicates('tic').set_index('tic')
orbits=lambda:pd.read_csv(H+'orbits.csv.gz').sort_values('significance',ascending=False)
def fetch():
    sys.path.insert(0,H+'../../edge-on/unseen');import common as K;c=hosts().rename(columns={'ra_deg':'ra','dec_deg':'dec'}).reset_index();K.qlp(c[c.tic.isin(orbits().tic)][['tic','ra','dec']].reset_index(drop=True),'wide-qlp.pkl')
def light(keep):
    D={}
    for r in pickle.load(open(QL,'rb')):
        if len(r)==4 and r[0] in keep: D.setdefault(r[0],{})[r[1]]=(np.asarray(r[2],float),r[3][0].astype(float))
    return D
def times(DD,P,T0,h,others,ph=0.):
    """others: (P,T0,h,phase) masked. returns sector, cycle, time, err"""
    E=[]
    for s,(T,y) in sorted(DD.items()):
        o=np.isfinite(y)&(y>0);T,y=np.asarray(T)[o],np.asarray(y)[o]/np.median(y[o]);ex=np.median(np.diff(T));ok=np.ones(len(T),bool)
        for p,t0,hh,q in others: ok&=abs((T-t0)/p-q-np.round((T-t0)/p-q))*p>hh
        for k in np.arange(np.ceil((T[0]-T0)/P-ph),(T[-1]-T0)/P-ph):
            x=T0+(k+ph)*P;m=ok&(abs(T-x)<h*2.4)
            if (abs(T[m]-x)<h).sum()<.75*2*h/ex or ((T[m]>x+h).sum()<max(2,.5*h/ex)) or ((T[m]<x-h).sum()<max(2,.5*h/ex)): continue
            E.append((s,k+ph,x,T[m]-x,y[m],ex))
    sg={s:np.median([np.median(abs(np.diff(e[4],2)))/1.65 for e in E if e[0]==s and len(e[4])>5]) for s in {e[0] for e in E}}
    def shp(p,d,ex):
        o=0
        for u in np.linspace(-.42,.42,5)*ex:o=o+np.clip((p[0]/2-abs(d+u))/(p[1]*p[0]/2),0,1)
        return o/5
    def one(p,e,d):
        m=shp(p,e[3]-d,e[5]);V=np.c_[np.ones(len(m)),e[3],-m];c=np.linalg.lstsq(V,e[4],rcond=None)[0];return np.clip((V@c-e[4])/sg[e[0]],-6,6),c[2]
    p=[h*1.7,.5];D=np.zeros(len(E))
    for it in range(3):
        J=E[::max(1,len(E)//40)];dj=D[::max(1,len(E)//40)];p=least_squares(lambda q:np.concatenate([one(q,e,d)[0] for e,d in zip(J,dj)]),p,bounds=([h*.5,.05],[h*2.6,1]),x_scale=[.02,.2]).x
        G=np.linspace(-h*.7,h*.7,57);R=[]
        for i,e in (enumerate(E) if it==2 else zip(range(0,len(E),max(1,len(E)//40)),J)):
            c=np.array([(q[0]**2).sum()+(0 if q[1]>0 else 50) for q in (one(p,e,g) for g in G)]);j=c.argmin();j0=min(max(j,2),len(G)-3);a=np.polyfit(G[j0-2:j0+3],c[j0-2:j0+3],2);D[i]=-a[1]/2/a[0] if a[0]>0 else G[j];R.append((e[0],e[1],e[2]+D[i],1/np.sqrt(max(a[0],1)),one(p,e,D[i])[1],c.min()/max(len(e[3])-4,1)))
    R=np.array(R);R[:,3]*=np.sqrt(np.clip(R[:,5],1,None));return R,p
def timed(a):
    t,DD,q=a;S=q.secondary_phase;P,T0=q.period_days,q.epoch_btjd;h=min(max(q.duration_h,1.)/24*.6,.13*P)
    try: A,_=times(DD,P,T0,h,[]);B=times(DD,P,T0,h,[],S)[0] if S==S and q.secondary_depth_ppt>1.5 else np.empty((0,6))
    except Exception: return None
    Z=[np.c_[np.full(len(x),t),np.full(len(x),i),x] for i,x in enumerate((A,B)) if len(x)];return np.concatenate(Z) if Z else None
def step_times():
    o=orbits();o=o[(o.period_ratio>3)&(o.period_error/o.period<.03)&(o.period<2600)];D=light(set(o.tic));c=hosts();J=sorted([(t,{s:d[s] for s in sorted(d)[::max(1,-(-len(d)//12))]},c.loc[t]) for t,d in D.items() if len(d)>=2],key=lambda j:j[2].period_days,reverse=True)
    with Pool(4) as p: L=[x for x in p.imap_unordered(timed,J,chunksize=2) if x is not None]
    save(np.concatenate(L))
def save(x):
    d=pd.DataFrame(x,columns='tic second sector cycle btjd err_d depth chi2'.split()).astype(dict(tic=int,second=int,sector=int));import clock_faults as CF;d=CF.mend(d);d.sort_values(['tic','second','btjd']).round(dict(cycle=4,btjd=5,err_d=6,depth=5,chi2=2)).to_csv(H+'times.csv.gz',index=False)
def clocks():
    d=pd.read_csv(H+'times.csv.gz');return {t:prep(*(g[g.second==i][['sector','cycle','btjd','err_d','depth','chi2']].values for i in(0,1))) for t,g in d.groupby('tic')}
def kep(t,P,Tp,e):
    M=2*np.pi*(t-Tp)/P;E=M+e*np.sin(M)
    for _ in range(15):E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    v=E+2*np.arctan2(e/(1+np.sqrt(1-e*e))*np.sin(E),1-e/(1+np.sqrt(1-e*e))*np.cos(E));return M,E,v
def terms(t,P,Tp,e,w):
    M,E,v=kep(t,P,Tp,e);return v-M+e*np.sin(v),(1-e*np.cos(E))*np.sin(v+w)*499.005/86400
def rob(X,t,e,it=8):
    w=np.ones(len(t))
    for _ in range(it): W=w/e;c=np.linalg.lstsq(X*W[:,None],t*W,rcond=None)[0];r=(t-X@c)/e;w=1/np.sqrt(1+(r/3)**2)
    return c,r,w
def cost(r): return (2*9*(np.sqrt(1+(r/3)**2)-1)).sum()
def prep(A,B):
    A=A[A[:,4]>0]
    if len(A)<3: return None
    R=[A];d=[np.full(len(A),np.median(A[:,4]))]
    if B is not None and len(B)>3 and np.median(B[:,4])>0: B=B[B[:,4]>0];R.append(B);d.append(np.full(len(B),np.median(B[:,4])))
    two=np.concatenate([np.full(len(r),i) for i,r in enumerate(R)]);R=np.concatenate(R);d=np.concatenate(d);k=(R[:,4]>.5*d)&(R[:,4]<2*d)&(R[:,3]<.025);return R[k],two[k]
def one(a):
    r,z=a;R,two=z;n,t,e=R[:,1],R[:,2],np.hypot(R[:,3],.4/1440);Z=[np.ones(len(n)),n-np.round(n.mean())]+([two] if two.std()>0 else []);Z=np.c_[tuple(Z)].astype(float)
    c,rr,w=rob(Z,t,e);s=max(1,np.sqrt((np.clip(rr,-4,4)**2).sum()/max(len(t)-Z.shape[1],1)));W=1/np.hypot(e*1.,0)/s;Q_,_=np.linalg.qr(Z*W[:,None])
    def chi(y): # soft cost after refitting the line
        v=(t-y)*W;v=v-Q_@(Q_.T@v);u=1/np.sqrt(1+(v/3)**2)
        for _ in range(3):
            q,_=np.linalg.qr(Z*(W*u)[:,None]);x=(t-y)*W*u;x=x-q@(q.T@x);v=x/u;u=1/np.sqrt(1+(v/3)**2)
        return cost(v)
    c0=chi(0*t);U=.2387*r['P1']**2/r['P2']*(1-r['e2']**2)**-1.5;best={}
    for Q in(.25,.45):
        b=(1e9,)
        for dT in np.linspace(-2,2,5)*r['sT']:
            for de in(-1,0,1):
                e2=min(max(r['e2']+de*r['se'],0),.95);U=.2387*r['P1']**2/r['P2']*(1-e2**2)**-1.5;M,E,v=kep(t,r['P2'],r['Tp']+dT,e2);D=v-M+e2*np.sin(v);S=np.sin(2*v)+e2*np.sin(v)+e2/3*np.sin(3*v);C=np.cos(2*v)+e2*np.cos(v)+e2/3*np.cos(3*v)
                for j in np.radians([0,20,35,45,55,65,78,90]):
                    s2=np.sin(j)**2
                    for g in np.arange(0,2*np.pi,np.pi/6) if j>0 else (0,):
                        y=Q*U*((1-1.5*s2)*D+.75*s2*(np.cos(g)*S-np.sin(g)*C));x=chi(y)
                        if x<b[0]: b=(x,np.degrees(j),np.degrees(g),dT/max(r['sT'],1e-9),np.ptp(y)*1440)
        best[Q]=b
    return dict(id=r['id'],tic=r['tic'],type=r['type'],tier=r['tier'],P1=r['P1'],P2=r['P2'],e2=r['e2'],ratio=r['P2']/r['P1'],n=len(t),epochs=len(np.unique(np.floor(t/50))),rms=1440*1.48*np.median(abs(rr*e)),pull=.45*U*1440*np.ptp((lambda q:q[2]-q[0]+r['e2']*np.sin(q[2]))(kep(np.linspace(0,r['P2'],300),r['P2'],0,r['e2']))),c0=c0,c25=best[.25][0],c45=best[.45][0],tilt=best[.25][1],s=s)
def jobs(shift=0.):
    T=clocks();J=[]
    for r in orbits().itertuples():
        z=T.get(r.tic)
        if z is None or len(z[0])<6 or r.period_ratio<3: continue
        sT=np.hypot(r.t_periastron_error,np.median(abs(z[0][:,2]-r.t_periastron_btjd))/r.period*r.period_error);U=.2387*r.period_days**2/r.period*(1-r.eccentricity**2)**-1.5*1440
        if sT>.15*r.period or U*3*max(r.eccentricity,.25)*.45<2: continue
        J.append((dict(id=r.review_id,tic=r.tic,type=r.solution_type,tier=r.outcome,P1=r.period_days,P2=r.period,e2=r.eccentricity,se=min(r.eccentricity_error,.1),Tp=r.t_periastron_btjd+shift*r.period,sT=sT,w=r.arg_periastron),z))
    return J
def step_test():
    O=[]
    for s in(0,.25,.5,.75):
        with Pool(4) as p: w=pd.DataFrame(p.map(one,jobs(s),chunksize=4))
        w['shift']=s;O.append(w)
    w=pd.concat(O).round(3);w[w['shift']==0].drop(columns='shift').to_csv(H+'pull.csv',index=False);w[w['shift']>0].to_csv(H+'control.csv',index=False)
def ecl(P1,T1,P2,Tp,e,w,m3,M12,dO,t):
    """times near t when the pair lines up, star 2 in front"""
    import a73_photodyn as A
    A.T0R=T0=float(np.median(t));w3=math.radians(w+180);nu=1.5*math.pi-w3;E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));Tc=Tp+(E-e*math.sin(E))*P2/2/math.pi;Tc+=P2*round((T0-Tc)/P2);T1=T1+P1*round((T0-T1)/P1)
    p=np.array([P1,T1,0,0,89.9,P2,Tc,e*math.cos(w3),e*math.sin(w3),89.9,dO,m3,M12*.55,M12*.45]);x,v,m=A.state(p,False);h=P1/20
    f=A.track(x,v,m,h,int((t.max()-T0)/h)+60);b=A.track(x,v,m,-h,int((T0-t.min())/h)+60);X=np.r_[b[0][:0:-1],f[0]];tt=T0+h*(np.arange(len(X))-len(b[0])+1);d=X[:,1]-X[:,0];z=np.flatnonzero((d[1:,0]*d[:-1,0]<0)&(d[1:,2]<0))
    o=[]
    for i in z:
        if i<2 or i>len(d)-4: continue
        c=np.polyfit(np.arange(-1,3),d[i-1:i+3,0],3);r=np.roots(c);r=r[abs(r.imag)<1e-6].real;r=r[(r>=-.01)&(r<=1.01)]
        if len(r): u=r[0];cz=(X[i,0,2]*.55+X[i,1,2]*.45);o.append(tt[i]+u*h+cz/A.CD)
    return np.array(o)
def due(a):
    r,(R,two),dO,q=a;R=R[two==0];t=R[:,2];e=np.hypot(R[:,3],.4/1440)
    M12=1.6;m3=q*M12/(1-q)
    try: o=ecl(r['P1'],t[0],r['P2'],r['Tp'],r['e2'],r['w'],m3,M12,dO,t)
    except Exception as x: return r['id'],dO,q,np.nan,np.nan,np.nan
    if len(o)<10 or not np.isfinite(o).all(): return r['id'],dO,q,np.nan,np.nan,np.nan
    # the model's eclipse number for each measured cycle: count from the middle, mean period free
    n=np.round((t-t[0])/r['P1']).astype(int);k=np.arange(len(o));i0=np.argmin(abs(o-t[0]));j=i0+n;ok=(j>=0)&(j<len(o));y=o[j[ok]];c=np.polyfit(n[ok],y,1);sw=np.ptp(y-np.polyval(c,n[ok]))*1440
    c2=np.polyfit(n,t,1,w=1/e);return r['id'],dO,q,sw,np.ptp((t-np.polyval(c2,n))[e<np.median(e)*2])*1440,ok.mean()
def step_nbody():
    sys.path.insert(0,H+'..');w=pd.read_csv(H+'pull.csv');k=set(w[(w.c25-w.c0)>25].id)
    with Pool(4) as p: L=p.map(due,[(r,z,dO,q) for r,z in jobs() if r['id'] in k for dO in(0,40,75) for q in(.25,.4)],chunksize=2)
    pd.DataFrame(L,columns='id tilt share swing_due_min swing_seen_min covered'.split()).round(1).to_csv(H+'nbody.csv',index=False)
def step_show():
    L=[];say=lambda *x:(print(*x),L.append(' '.join(map(str,x))));w=pd.read_csv(H+'pull.csv');c=pd.read_csv(H+'control.csv')
    for q in(w,c): q['worse']=q.c25-q.c0;q['better']=q.c0-q[['c25','c45']].min(axis=1)
    say(w.tic.nunique(),'pairs tested on',len(w),'orbits')
    for g in(15,25,40,60,100): say('straight clock beaten by more than',g,': on Gaia\'s date',w[w.better>g].tic.nunique(),'| at wrong dates',[c[(c['shift']==s)&(c.better>g)].tic.nunique() for s in(.25,.5,.75)])
    b=w.sort_values('better',ascending=False).drop_duplicates('tic').set_index('tic');m=c.groupby('tic').better.max();b['wrong']=m.reindex(b.index);x=b[(b.better>25)&(b.better>b.wrong+10)];say('best on Gaia\'s own date by 10 or more over every wrong date, and over 25:',len(x));C='id type tier P1 P2 e2 n epochs rms pull tilt better wrong'.split();say(x[C].round(2).to_string())
    x=w[w.worse>25].sort_values('worse',ascending=False).drop_duplicates('tic').sort_values('ratio');say('steady clocks that no tilt allows inside the orbit:',len(x));say(x[['id','tic','type','tier','P1','P2','e2','ratio','n','epochs','rms','pull','worse']].round(2).to_string(index=False))
    open(H+'output.txt','w').write('\n'.join(L)+'\n')
if __name__=='__main__': dict(fetch=fetch,times=step_times,test=step_test,nbody=step_nbody,show=step_show)[sys.argv[1]]()
