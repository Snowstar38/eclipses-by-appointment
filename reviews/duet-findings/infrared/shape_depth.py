"""True depths side by side: both eclipses of each named row fitted with a trapezoid in TESS's QLP light (length, flat share and depth free, smeared over the exposure, a line of its own under every event), then the same shape set on NEOWISE's exposures with only the depths free.
The tables' depths are means over the box that found the eclipse, up to a third shallower than the middle, so a ratio against them overstates the infrared.
Run from the repository root:  python3 reviews/duet-findings/infrared/shape_depth.py [rows]   (default: every row of depth-ratio.csv whose 3.4-um depth is over 1.15 times the tabled one by 1.5 sigma; NEOWISE exposures must be cached; writes shape-depth.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool;from scipy.optimize import least_squares
D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D,D+'/../second-eclipsers',D+'/../long-orbits',D+'/../yield'];import neo_clock as N,qlp
def trap(x,T,f,ex=0):
    if not ex: return np.clip((T/2-np.abs(x))/(T/2*(1-f)+1e-9),0,1)
    o=(np.arange(7)+.5)/7-.5;return np.clip((T/2-np.abs(x[:,None]+o*ex))/(T/2*(1-f)+1e-9),0,1).mean(1)
def spoc(tic,last=7):
    """stars QLP leaves out: SPOC two-minute light (to 10 min) or TESS-SPOC, its crowding taken out by the pipeline"""
    import tess_gaia_fold as F;from astropy.io import fits;import urllib.request;os.makedirs(F.CACHE,exist_ok=True);best={}
    for k in F.keys(tic):
        s=F.sector(k)
        if 'fast' not in k and (s not in best or F.rank(k)<F.rank(best[s])): best[s]=k
    o={}
    for s in sorted(best)[-last:]:
        k=best[s];f=os.path.join(F.CACHE,k.split('/')[-1])
        if not os.path.exists(f): urllib.request.urlretrieve(F.B+k,f)
        d=fits.open(f)[1].data;t=d['TIME'].astype(float);y=d['SAP_FLUX' if 'qlp' in k else 'PDCSAP_FLUX'].astype(float);m=np.isfinite(t)&np.isfinite(y)&(d['QUALITY']==0);o[s]=(t[m],y[m])
    return o
def tess(tic,P,T0,T,S={}):
    """events of every sector, folded: x (days), y (1 = its own line), exposure, sector"""
    if tic not in S: S.clear();S[tic]=qlp.allsec(tic) or spoc(tic)
    X=[];S=S[tic];K=sorted(S,key=lambda s:-s)[:7]
    for s in K:
        t,y=S[s];k=np.isfinite(y);t,y=t[k],y[k]/np.nanmedian(y);ex=.0208 if s<27 else .00694 if s<56 else .00231
        W=min(max(.5*T+.12,1.2*T),.24*P)
        for n in range(int((t[0]-T0)//P),int((t[-1]-T0)//P)+2):
            x=t-(T0+n*P);k=np.abs(x)<W
            if (np.abs(x)<T/2).sum()<max(2,.5*T/ex): continue
            x,v=x[k],y[k];q=np.abs(x)>.55*T
            if (x[q]<0).sum()<2 or (x[q]>0).sum()<2: continue
            c=np.polyfit(x[q],v[q],1);X.append(np.c_[x,v/np.polyval(c,x),np.full(len(x),ex),np.full(len(x),s)])
    return np.concatenate(X) if X else None
def shape(X,T,fix=None):
    b=[]
    for s in np.unique(X[:,3]):
        q=X[X[:,3]==s];ex=q[0,2];w=max(T/40,ex/3);i=np.floor(q[:,0]/w)
        for j in np.unique(i):
            k=i==j
            if k.sum()>1 or len(q)<150: v=q[k];b.append((v[:,0].mean(),np.median(v[:,1]),1/np.sqrt(k.sum()),ex,s))
    b=np.array(b);secs=np.unique(b[:,4]);n=len(secs);out=[]
    for s in secs:
        g=b[b[:,4]==s];o=np.abs(g[:,0])>.6*T;nz=max(1.4826*np.median(np.abs(g[o,1]-1)/g[o,2]),2e-5) if o.sum()>5 else 1e-3;g[:,2]*=nz;b[b[:,4]==s]=g
    def res(p):
        r=[]
        for i,s in enumerate(secs): g=b[b[:,4]==s];r.append((g[:,1]-p[3+n+i]+p[3+i]*trap(g[:,0]-p[2],T*p[0],p[1],g[0,3]))/g[:,2])
        return np.concatenate(r)
    q=None
    for f0 in(.05,.5):
        for z0 in(.8,1.1,1.4):
            m=least_squares(res,[z0,f0,0]+[.03]*n+[1]*n,bounds=([.4,0,-.3*T]+[-.2]*n+[.9]*n,[2.2,.98,.3*T]+[1.]*n+[1.1]*n),loss='soft_l1',x_scale=[.1,.2,.02]+[.01]*n+[.001]*n)
            if q is None or m.cost<q.cost: q=m
    d=q.x[3:3+n];return q.x[0]*T,q.x[1],q.x[2],np.median(d),(np.std(d)/max(1,(n-1))**.5 if n>1 else np.nan),n
def neo(e,P,t0,sh):
    """sh: list of (phase, T, f); depths in W1 and W2 with an offset for each visit"""
    o={}
    for b in('w1','w2'):
        m=e[b+'mpro'].values;s=np.hypot(e[b+'sigmpro'].values,.005);k=np.isfinite(m)&np.isfinite(s);t=e.btjd.values[k];m,s=m[k],s[k]
        if len(t)<50: continue
        y=10**(-.4*(m-np.median(m)));s=s*y/1.0857;A=[-trap((((t-t0)/P-ph+.5)%1-.5)*P,T,f) for ph,T,f in sh];V=np.cumsum(np.r_[True,np.diff(t)>20]);G=[(V==v)*1. for v in np.unique(V)];n=len(A);M=np.array(A+[np.ones(len(t))]+G).T;pr=np.r_[np.full(n,1.),1e-6,np.full(len(G),1/.01**2)];w=1/s**2
        for it in range(6): C=np.linalg.inv((M*w[:,None]).T@M+np.diag(pr));c=C@((M*w[:,None]).T@y);z=y-M@c;sc=max(1.4826*np.median(np.abs(z)),np.median(s));w=1/sc**2/(1+(z/(3*sc))**2)
        for i,a in enumerate('ps'[:n]): o[b+a],o[b+a+'_e'],o[b+a+'_n']=c[i],C[i,i]**.5,int((A[i]<-.5).sum())
    return o
def one(a):
    r,e,x,sp,tic=a
    try:
        T=x.T_h/24;P=x.P;T0=x['T0'];X=tess(tic,P,T0,T)
        if X is None: return dict(row_id=r,note='no TESS events')
        Tp,fp,cp,dp,ep,n=shape(X,T);o=dict(row_id=r,P=P,tab=x.depth,T_p=Tp*24,f_p=fp,dp=dp,dp_e=ep,sectors=n);sh=[(cp/P*0,Tp,fp)]
        if sp==sp and .02<sp<.98:
            X=tess(tic,P,T0+sp*P,T)
            if X is not None: Ts,fs,cs,ds,es,n=shape(X,T);o.update(sp=sp+cs/P,T_s=Ts*24,f_s=fs,ds=ds,ds_e=es);sh.append((sp+cs/P,Ts,fs))
        o.update(neo(e,P,T0+(x.all_min/1440 if abs(x.all_min)<x.T_h*20 else 0),sh))
        for k in 'ps':
            if 'd'+k in o and 'w1'+k in o: o['r'+k],o['r'+k+'_e']=o['w1'+k]/o['d'+k],o['w1'+k+'_e']/o['d'+k]
        return o
    except Exception as ex: return dict(row_id=r,note=repr(ex)[:80])
if __name__=='__main__':
    z=pd.read_csv(D+'/neo-clock.csv').set_index('row_id');C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');d=pd.read_csv(D+'/depth-ratio.csv').set_index('row_id');L=N.load();R=sys.argv[1:] or list(d.index[(d.rp_w1-1.5*d.w1p_e/d.dp>1.15)&d.index.isin(L.row_id)]);L=dict(list(L[L.row_id.isin(R)].groupby('row_id')))
    with Pool(3) as p: O=[o for o in p.imap_unordered(one,[(r,L[r],z.loc[r],d.sp.get(r,np.nan),int(N.num(C.tic[r]))) for r in R if r in L])]
    f=D+'/shape-depth.csv';o=pd.DataFrame(O);w=pd.read_csv(f) if os.path.exists(f) else o[:0];o=pd.concat([w[~w.row_id.isin(o.row_id)],o]).sort_values('row_id');o.round(5).to_csv(f,index=False,lineterminator='\n');print(len(O),'rows');print(pd.DataFrame(O)[lambda t:t.row_id.isin(R)].filter(['row_id','note','tab','dp','dp_e','T_p','ds','w1p','w2p','w1s','rp','rp_e','rs','rs_e']).round(3).to_string(index=False)) if len(O)<60 else None
