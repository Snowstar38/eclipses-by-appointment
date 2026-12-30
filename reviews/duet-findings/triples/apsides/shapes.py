"""Which end of its orbit does each pair eclipse at?  The eclipse nearer the far end lasts longer: both eclipses, all events laid over each other, are fitted as limb-darkened discs crossing, at every e sin w from -0.4 to 0.4 (e cos w comes from the times).
python3 reviews/duet-findings/triples/apsides/shapes.py light   QLP or TGLC light of the pairs over 5 d whose second eclipse is off centre or slides -> $APSIDES or ~/.cache/duet-apsides (20 s)
python3 reviews/duet-findings/triples/apsides/shapes.py         (6 min, 4 cores) -> shapes.csv: e sin w, its error, and how much worse the best fit of the other sign is"""
from common import *;import pickle
from numba import njit;from scipy.optimize import least_squares;from concurrent.futures import ProcessPoolExecutor;import a73_photodyn as A
C=os.path.expanduser(os.environ.get('APSIDES','~/.cache/duet-apsides'))+'/'
def table():
    x=pd.read_csv(H+'drift.csv').set_index('tic');return x[(x.P>5)&((abs(x.phase2-.5)>.004)|(abs(x.slide/x.slide_err)>3))]
def light():
    import sweep as W;a,b=hosts();os.makedirs(C,exist_ok=True);h=pd.DataFrame([dict(tic=t,ra_deg=a.ra_deg[t],dec_deg=a.dec_deg[t],g=int(a.gaia_dr3[t])) if t in a.index else dict(tic=t,ra_deg=b.ra[t],dec_deg=b.dec[t],g=int(b.source_id[t])) for t in table().index]);J=W.looks(h)
    with ProcessPoolExecutor(4) as p: D={t:v for t,w,v in p.map(W.star,[(int(r.tic),r.g,J.get(int(r.tic),[])) for r in h.itertuples()],chunksize=4)}
    pickle.dump(D,open(C+'light.pkl','wb'));print(len(D),sum(map(bool,D.values())))
def trap(w,q,d,ex):
    o=0
    for u in np.linspace(-.42,.42,5)*ex: o=o+np.clip((w/2-abs(d+u))/(q*w/2),0,1)
    return o/5
def width(R,q,P):
    """days from first to last contact, trapezoid; and depth over its error"""
    lim=min(.6,.17*P);E=[]
    for z in q.itertuples():
        if z.sector in R:
            t,f=R[z.sector];m=abs(t-z.btjd)<lim
            if m.sum()>7: E.append((t[m]-z.btjd,f[m].astype(float),np.median(np.diff(t))))
    if len(E)<2: return
    E=E[::len(E)//41+1];sg=np.array([np.median(abs(np.diff(e[1],2)))/1.65 for e in E]);sg=np.maximum(sg,.3*np.median(sg));b=None
    def res(p,out=False):
        o=[];dp=[]
        for (d,f,ex),g in zip(E,sg):
            V=np.c_[np.ones(len(d)),d,d*d,-trap(p[0],p[1],d-p[2],ex)];K=np.linalg.pinv(V.T@V);c=K@(V.T@f);o.append(np.clip((V@c-f)/g,-8,8));dp.append((c[3],K[3,3]*g*g))
        return np.array(dp) if out else np.concatenate(o)
    for w0 in np.array([.08,.15,.3,.5])*min(1.,P/6):
        try: r=least_squares(res,[min(w0,lim*1.5),.6,0],bounds=([.03,.05,-.05],[min(1.,.3*P),1,.05]),x_scale=[.02,.2,.01],loss='soft_l1',f_scale=2)
        except Exception: continue
        if b is None or r.cost<b.cost: b=r
    if b is None: return
    d=res(b.x,True);return b.x[0],(d[:,0]/d[:,1]).sum()/np.sqrt((1/d[:,1]).sum())/np.sqrt(max(1,2*b.cost/len(b.fun)))
def binned(R,q,w):
    X=[];Y=[]
    for z in q.itertuples():
        if z.sector not in R: continue
        t,f=R[z.sector];k=abs(t-z.btjd)<1.35*w;d=t[k]-z.btjd;y=f[k].astype(float);o=abs(d)>.56*w
        if o.sum()<6 or (d[o]<0).sum()<2 or (d[o]>0).sum()<2: continue
        X.append(d);Y.append(y/np.polyval(np.polyfit(d[o],y[o],1),d)-1)
    if not X: return
    ex=np.median([np.median(np.diff(d)) for d in X]);X=np.concatenate(X);Y=np.concatenate(Y);e=np.linspace(-1.35*w,1.35*w,62);i=np.digitize(X,e);O=[]
    for j in range(1,62):
        y=Y[i==j]
        if len(y)>1: m=np.median(y);s=1.48*np.median(abs(y-m));y=y[abs(y-m)<=4*s+1e-9];O.append((X[i==j].mean(),y.mean(),len(y)))
    if len(O)<25: return
    O=np.array(O);u=abs(O[:,0])>.6*w;s0=np.std(O[u,1]*np.sqrt(O[u,2]));return O[:,0],O[:,1],np.maximum(s0/np.sqrt(O[:,2]),.004*abs(np.percentile(O[:,1],3))),ex
@njit(cache=True)
def losts(d,k):
    o=np.empty(len(d))
    for i in range(len(d)): o[i]=A.lost(d[i],k)
    return o
def model(p,es,ec,P,x,kind,ex):
    """radii sum and ratio, tilt, light of each star, two small shifts"""
    s,k,b,f1,f2,t0,t1=p;r1=s/(1+k);r2=s-r1;f=1-es*es-ec*ec;sg=1-2*kind;sep=f/(1+sg*es);h=sep*b*s/f;o=0
    for u in(-.36,-.12,.12,.36):
        a=(x+u*ex-(t1 if kind else t0))*2*np.pi/P*(1+sg*es)**2/f**1.5;d=np.sqrt((sep*np.sin(a))**2+(h*np.cos(a))**2);o=o+(losts(d/r2,r1/r2) if kind else losts(d/r1,r2/r1))
    return -(f2 if kind else f1)*o/4
def fitat(D,es,ec,P,st):
    lo=np.array([.01,.1,0,.001,.001,-.05,-.05]);hi=np.array([.6,8,1.6,1.,1.,.05,.05]);b=(1e12,None);res=lambda p:np.r_[np.concatenate([(model(p,es,ec,P,x,i,ex)-y)/e for i,(x,y,e,ex) in enumerate(D)]),50*max(0,p[3]+p[4]-1)]
    for p in st:
        try: q=least_squares(res,np.clip(p,lo*1.01,hi*.99),bounds=(lo,hi),x_scale=[.02,.1,.1,.05,.05,.005,.005],max_nfev=40)
        except Exception: continue
        if 2*q.cost<b[0]: b=(2*q.cost,q.x)
    return b
def one(a):
    t,r,R,g=a;q=kinds(g);W=[width(R,u,r.P) for u in q]
    if None in W: return
    D=[]
    for u,(w,_) in zip(q,W):
        u=u[(u.depth>.6*u.depth.median())&(u.depth<1.6*u.depth.median())].sort_values('err_d').head(60);b=binned(R,u,w)
        if b is None: return
        D.append(b)
    ec=np.pi/2*(r.phase2-.5);s=np.pi/r.P*.5*(W[0][0]+W[1][0]);dp=[max(-np.percentile(d[1],4),.001) for d in D];O=[];pr=[]
    for es in np.linspace(-.4,.4,33):
        if es*es+ec*ec>.7: continue
        c,p=fitat(D,es,ec,r.P,pr+[np.array([s*c,k,b,min(.6,dp[0]*m),min(.35,dp[1]*m),0,0]) for c,k,b,m in((1.1,.6,.3,3),(1.3,.8,.7,3),(1.6,.9,.9,5),(1.05,.35,.4,6),(1.2,1.8,.5,4))])
        if p is not None: pr=[p];O.append((es,c,p[0]))
    y,c,sr=np.array(O).T;n=sum(len(d[0]) for d in D);m=c.min();c=(c-m)/max(1,m/n);w=np.exp(-.5*np.clip(c,0,80));w/=w.sum();mu=(w*y).sum();o=y*mu<0
    return dict(tic=t,row=r.row,hours1=W[0][0]*24,hours2=W[1][0]*24,snr2=W[1][1],ecosw=ec,esinw=mu,esinw_err=np.sqrt((w*(y-mu)**2).sum()+.0156**2),other_sign=c[o].min() if o.any() else 99,at_edge=abs(y[c.argmin()])>.38,radii=(w*sr).sum(),red_chi2=m/n)
if __name__=='__main__':
    if sys.argv[1:]==['light']: light();sys.exit()
    D=pickle.load(open(C+'light.pkl','rb'));x=table();G={t:g for t,g in times().groupby('tic')};J=[(t,r,D[t],G[t]) for t,r in x.iterrows() if D.get(t)]
    with ProcessPoolExecutor(4) as p: d=pd.DataFrame([r for r in p.map(one,J,chunksize=2) if r])
    d.round(4).to_csv(H+'shapes.csv',index=False,lineterminator='\n');print(len(J),len(d))
