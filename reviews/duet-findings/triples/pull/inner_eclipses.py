"""Where Gaia DR4's velocity orbits of 37 hidden pairs (inner-orbits.csv; elements from the house's DR4 extract) put the pairs' two eclipses, against where TESS sees them.
python3 inner_eclipses.py read     up to six sectors a star from the full-frame cubes into ~/.cache/duet-inner/ (5 min, network)
python3 inner_eclipses.py          fold, find both eclipses, compare -> inner-eclipses.csv, inner-eclipses-output.txt"""
import sys,os,glob,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-inner/');D=pd.read_csv(H+'inner-orbits.csv').set_index('review_id')
E0=pd.read_csv(H+'inner-clocks.csv').set_index('review_id')
def read():
    os.environ['LATER']=C;sys.path.insert(0,H+'../dark');import later_light as LL;from concurrent.futures import ProcessPoolExecutor
    f=LL.H+'../../timing/cube_retime.py';sys.argv=['x'];g={'__file__':f};exec(open(f).read().split('rows = []')[0],g);LL.CL,FW=g['cube_lc'],g['FW'];os.makedirs(C,exist_ok=True);J=[]
    for z in D.itertuples(): S=[s for s in range(1,112) if FW.locate(s,z.ra_deg,z.dec_deg)];J+=[(int(z.tic),z.ra_deg,z.dec_deg,s) for s in (S if len(S)<=6 else [S[i] for i in np.linspace(0,len(S)-1,6).round().astype(int)])]
    import multiprocessing as mp
    with ProcessPoolExecutor(16,mp_context=mp.get_context('fork')) as p: print(pd.Series([str(x) for x in p.map(LL._cut,J)]).value_counts().to_dict())
def fold(r):
    q=D.loc[r];P,T0=E0.loc[r,'P'],E0.loc[r,'T0'];T,Y,W=[],[],[]
    for f in sorted(glob.glob(f'{C}{int(q.tic)}-*.npz')):
        z=np.load(f);t,y=z['t'],z['f'].astype(float);k=np.argsort(t);t,y=t[k],y[k];ok=np.isfinite(y)&(y>0);t,y=t[ok],y[ok]
        if len(t)<100: continue
        n=max(1,int(round(1/48/np.median(np.diff(t)))));m=len(t)//n*n;t,y=t[:m].reshape(-1,n).mean(1),y[:m].reshape(-1,n).mean(1);W.append(np.full(len(t),len(W)));T.append(t);Y.append(y/(pd.Series(y).groupby(np.floor(t/1.5)).transform(lambda v:np.percentile(v,75)).values if P<4 else pd.Series(y).rolling(97,center=True,min_periods=24).quantile(.6).values))
    T,Y,W=np.concatenate(T),np.concatenate(Y),np.concatenate(W);ph=((T-T0)/P)%1;w=np.clip(.1/P,.004,.02);g=np.arange(0,1,w/3);d=np.array([np.median(Y[k]) if (k:=abs((ph-x+.5)%1-.5)<w/2).sum()>4 else np.nan for x in g]);b=np.nanmedian(d);nz=1.48*np.nanmedian(abs(d-b));i=np.nanargmin(d);j=np.nanargmin(np.where(abs((g-g[i]+.5)%1-.5)>.08,d,np.nan));k=abs((ph-g[j]+.5)%1-.5)<w/2;two=sum((W[k]==s).sum()>1 and b-np.median(Y[k&(W==s)])>.4*(b-d[j]) for s in np.unique(W[k]))>1;return P,T0,g[i],1e3*(b-d[i]),(g[j]-g[i])%1,1e3*(b-d[j]),1e3*nz,two
def M(nu,e): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return E-e*np.sin(E)
def gaia(q,P,Tm,n=20000):
    """phases (from the deep eclipse) at which Gaia's star is hidden, and its partner; omega and the date of periastron drawn together, so that their sum holds"""
    g=np.random.default_rng(1);e=np.clip(q.eccentricity+q.eccentricity_error*g.normal(size=n),0,.95);dw=np.radians(q.arg_periastron_error)*g.normal(size=n);w=np.radians(q.arg_periastron)+dw;T=q.t_periastron+936.875+dw/2/np.pi*q.period+g.normal(size=n)*q.period*q.semi_amplitude_error/q.semi_amplitude/2/np.pi*1.4;o=[]
    for a in(.5,1.5): z=((T+M(a*np.pi-w,e)/2/np.pi*q.period-Tm)/P)%1;c=np.angle(np.mean(np.exp(2j*np.pi*z)))/2/np.pi;o+=[c%1,1.48*np.median(abs((z-c+.5)%1-.5))]
    return o
wrap=lambda x:(x+.5)%1-.5
if __name__=='__main__':
    if sys.argv[1:]==['read']: read();sys.exit()
    R=[];O=[]
    for r in D.index:
        P,T0,p1,d1,dp,d2,nz,two=fold(r);a,sa,b,sb=gaia(D.loc[r],P,T0+p1*P);real2=two and d2>6*nz and d2>1.5      # a second eclipse counts if two sectors show it
        s=lambda x,y:np.hypot(x,np.hypot(y,.006))
        A=(wrap(a)/s(sa,0),wrap(b-dp)/s(sb,0));B=(wrap(b)/s(sb,0),wrap(a-dp)/s(sa,0));k=(lambda q:abs(q[0]) if not real2 else np.hypot(*q));hid=1 if k(A)<=k(B) else 2;m=A if hid==1 else B
        R.append(dict(review_id=r,P=P,depth_deep=round(d1,1),second_phase=round(dp,3) if real2 else np.nan,depth_second=round(d2,1) if real2 else np.nan,noise=round(nz,2),e=round(D.eccentricity[r],3),e_err=round(D.eccentricity_error[r],3),gaia_star_hidden=round(a,3),err1=round(sa,3),partner_hidden=round(b,3),err2=round(sb,3),deep_hides='Gaia star' if hid==1 else 'partner',miss_deep_sigma=round(m[0],1),miss_second_sigma=round(m[1],1) if real2 else np.nan))
    d=pd.DataFrame(R);d.to_csv(H+'inner-eclipses.csv',index=False);say=lambda x:(print(x),O.append(x));say(d.to_string(index=False));z=np.hypot(d.miss_deep_sigma,d.miss_second_sigma.fillna(0));t=d.second_phase.notna()
    say(f'{len(d)} pairs, {t.sum()} with both eclipses; deep eclipse within 3 sigma of one of the two dates: {(abs(d.miss_deep_sigma)<3).sum()}; both within 3 sigma: {((abs(d.miss_deep_sigma)<3)&(abs(d.miss_second_sigma)<3)&t).sum()} of {t.sum()}; deep hides Gaia\'s star in {(d.deep_hides=="Gaia star").sum()}')
    open(H+'inner-eclipses-output.txt','w').write('\n'.join(O)+'\n')
