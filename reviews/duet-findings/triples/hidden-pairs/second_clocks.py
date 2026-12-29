"""Second eclipse clocks in the light of the hidden pairs R5057-R7660: takes the pair's own eclipses and slow trends out of each star's QLP light (sectors to 98, ten of them at most), runs a box search over 1.5-30 d on what is left, keeps periods seen in two sectors or more, and finds on the pixels where the second set of light goes missing.
python3 second_clocks.py search   some 30 minutes on four cores -> second-clocks-all.csv
python3 second_clocks.py place    pixel places of the ones kept by eye (KEEP) -> second-clocks.csv
Light comes from MAST's public bucket and stays in ~/.cache/duet-unseen."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../../edge-on/unseen')
from common import *;import numba as nb;B=os.path.dirname(os.path.abspath(__file__))+'/'
d=pd.concat([pd.read_csv(F+f'../2026-12-28-{f}/host-stars.csv',low_memory=False) for f in('hidden-pairs','more-hidden-pairs')]).drop_duplicates('tic').set_index('tic')
def light(which):
    q=pd.read_csv(F+f'../2026-12-28-{which}/host-stars.csv',low_memory=False).drop_duplicates('tic').rename(columns={'ra_deg':'ra','dec_deg':'dec'});return qlp(q,{'hidden-pairs':'hidden1-qlp.pkl','more-hidden-pairs':'hidden2-qlp.pkl'}[which])
@nb.njit(cache=True)
def trend(T,y,w,q):
    n=len(T);f=np.empty(n);a=0;b=0
    for i in range(n):
        while T[a]<T[i]-w/2:a+=1
        while b<n and T[b]<T[i]+w/2:b+=1
        f[i]=np.percentile(y[a:b],q)
    return f
@nb.njit(cache=True,fastmath=True)
def bls(t,y,w,F,N):
    out=np.zeros((len(F),3));W=w.sum()
    for q in range(len(F)):
        S=np.zeros(N);V=np.zeros(N);f=F[q]
        for i in range(len(t)):
            p=t[i]*f;k=int((p-np.floor(p))*N);S[k]+=w[i]*y[i];V[k]+=w[i]
        b=0.;bk=0;bn=0
        for L in (2,3,5,8,13):
            if L/N/f>.6: break
            s=0.;v=0.
            for j in range(L): s+=S[j];v+=V[j]
            for k in range(N):
                if v>0 and v<W*.2 and s<0:
                    z=s*s/v/(1-v/W)
                    if z>b: b=z;bk=k;bn=L
                s+=S[(k+L)%N]-S[k];v+=V[(k+L)%N]-V[k]
        out[q,0]=b;out[q,1]=(bk+bn/2)/N;out[q,2]=bn/N
    return out
def resid(t,DD):
    q=d.loc[t];P=q.period_days;T0=q.epoch_btjd;R=[]
    for s,(T,y) in sorted(DD.items()):
        T=np.asarray(T,float);y=np.asarray(y,float);o=np.isfinite(y)&(y>0)&np.isfinite(T);T,y=T[o],y[o]
        if len(T)<200: continue
        y=y/np.median(y);b=np.floor(T*48).astype(np.int64);u,i=np.unique(b,return_inverse=True);n=np.bincount(i);T=np.bincount(i,T)/n;y=np.bincount(i,y)/n
        f=y/trend(T,y,2.,60);h=(q.duration_h if np.isfinite(q.duration_h) else 4)/24*.75+.03;m=np.zeros(len(T),bool)
        for c in(0,q.secondary_phase if np.isfinite(q.secondary_phase) else .5,.5): x=(((T-T0)/P-c+.5)%1-.5)*P;m|=abs(x)<h
        # edges of gaps
        gp=np.r_[99,np.diff(T)];ed=np.zeros(len(T),bool)
        for a in np.flatnonzero(gp>.3): ed|=(T>=T[a]-1e-9)&(T<T[a]+.35);ed|=(T<T[a-1]+1e-9)&(T>T[a-1]-.2) if a else False
        k=~m&~ed&(f<1.03)
        if k.sum()<150: continue
        sc=1.48*np.median(abs(f[k]-np.median(f[k])));
        if sc>.03: continue
        # local out-of-eclipse phase template of the pair
        N=int(np.clip(P*24/1.5,8,40));ph=((T-T0)/P)%1;j=(ph*N).astype(int);tm=np.array([np.median(f[k&(j==z)]) if (k&(j==z)).sum()>8 else 1. for z in range(N)]);g=f/tm[j]
        R.append((np.full(k.sum(),s),T[k],np.clip(g[k]-np.median(g[k]),-.6,.02),np.full(k.sum(),max(sc,3e-4))))
    return [np.concatenate(z) for z in zip(*R)] if R else None
def job(a):
    t,DD=a;ks=sorted(DD);DD={k:DD[k] for k in ks[::max(1,-(-len(ks)//10))]};r=resid(t,DD)
    if r is None or len(r[0])<400: return None
    s,T,g,e=r;w=1/e**2;y=np.clip(g/e,-25,4)*e;y=y-np.average(y,weights=w);sp=T[-1]-T[0]
    B=[]
    for lo,hi,N in((1.5,8.,150),(8.,30.,300)):
        F=np.arange(1/hi,1/lo,.45/N*2/max(sp,30));o=bls(T-T[0],y,w,F,N);k=o[:,0].argmax();B.append((np.sqrt(o[k,0]),1/F[k],o[k,1],o[k,2],o[k,0]/np.median(o[:,0])))
    return (t,len(set(s)),len(T),*max(B,key=lambda z:z[0]*z[4]**.25),T[0])
def vet(D,O):
    r=pd.DataFrame([o for o in O if o],columns='tic sectors points sn period phase width ratio t0'.split());V=[]
    for a in r[r.sn>14].itertuples():
        z=resid(a.tic,D[a.tic])
        if z is None: continue
        s,T,g,e=z;n=np.round((T-a.t0)/a.period-a.phase);p=((T-a.t0)/a.period-a.phase+.5)%1-.5;h=max(a.width/2,.02/a.period);dd=[]
        for k in np.unique(n):
            i=(n==k)&(abs(p)<h);o=(n==k)&(abs(p)>1.3*h)&(abs(p)<4*h+.3/a.period)
            if i.sum()>=2 and o.sum()>=4: dd.append((np.median(g[o])-np.median(g[i]),max(1.25*np.std(g[o])/np.sqrt(i.sum()),1e-5),s[i][0]))
        if len(dd)<3: continue
        dd=np.array(dd);m=np.median(dd[:,0]);hit=(dd[:,0]>.45*m)&(dd[:,0]>2*dd[:,1]);P=d.period_days[a.tic];al=min(abs(a.period/P*i/j-1) for i in range(1,7) for j in range(1,7))
        V.append((d.review_id[a.tic],a.tic,round(P,5),round(a.period,5),round(a.t0+a.phase*a.period,3),round(a.width*a.period*24,1),round(a.sn,1),round(m,4),len(dd),round(hit.mean(),2),round(np.median(dd[:,0]/dd[:,1]),1),len(set(dd[hit,2])),round(al,4)))
    return pd.DataFrame(V,columns='row tic pair_period second_period epoch_btjd hours sn depth cycles share_seen sigma_each sectors_seen from_simple_ratio'.split())
KEEP={371099389:'',463778512:'',231398160:'',274991181:'',446331762:'two pairs, both named by the house',111749206:'',106488276:'',389538191:'',94587471:'',200320624:'',305520560:'',313563485:'',
 407060024:'two pairs, both named by the house',122124665:'',255975310:'two pairs, both named by the house',370274336:'second clock named by the house, not placed',445615892:'',254886077:'second clock suspected by the house, not placed',34488175:'',361694931:'',81715678:'second clock named by the house, not placed'}
def _get(a):
    import psf
    try: psf.star(str(a[0]),a[1],a[2],a[3],30)
    except Exception as e: return a[:2],repr(e)
def spot(*a):
    try: return place(*a)
    except Exception: return np.nan
def places(D,v):
    L=[]
    for t in KEEP:
        a=v.loc[t];s,T,g,e=resid(t,D[t]);n=np.round((T-a.epoch_btjd)/a.second_period);c=a.epoch_btjd+n*a.second_period;h=min(a.hours/48,.1);X=sorted((np.median(g[i]),s[i][0],np.median(c[i])) for i in [(n==k)&(abs(T-c)<h) for k in np.unique(n)] if i.sum()>=3);u=[]
        for z in X:
            if sum(y[1]==z[1] for y in u)<2 and len(u)<5: u.append(z)
        q=d.loc[t];P=q.period_days;s0=int(u[0][1]);m=np.ceil((T[s==s0][0]-q.epoch_btjd)/P)*P+q.epoch_btjd
        L+=[(t,int(z[1]),float(z[2]),float(a.hours),'second') for z in u]+[(t,s0,float(m),float(q.duration_h),'own')]
    with ProcessPoolExecutor(8) as p: print([x for x in p.map(_get,sorted({(t,s,d.ra_deg[t],d.dec_deg[t]) for t,s,*_ in L})) if x])
    r=pd.DataFrame([(t,w,spot(t,s,x,h)) for t,s,x,h,w in L],columns='tic kind px'.split());return r.groupby(['tic','kind']).px.median().unstack()
if __name__=='__main__':
    if sys.argv[1]=='search':
        R=[]
        for f in('hidden-pairs','more-hidden-pairs'):
            D={k:v for k,v in light(f).items() if k in d.index};J=list(D.items());job(J[0])
            with ProcessPoolExecutor(4) as p: O=list(p.map(job,J,chunksize=4))
            R.append(vet(D,O))
        pd.concat(R).sort_values('sn',ascending=False).to_csv(B+'second-clocks-all.csv',index=False)
    else:
        v=pd.read_csv(B+'second-clocks-all.csv').drop_duplicates('tic').set_index('tic');D={**light('hidden-pairs'),**light('more-hidden-pairs')};p=places(D,v)
        o=v.loc[list(KEEP)].join(p.round(2)).reset_index();o['whose']=np.select([o.second.isna(),o.second<.6],['not placed',"the star's own pixels"],'another star');o['house_note']=[KEEP[t] for t in o.tic];o.to_csv(B+'second-clocks.csv',index=False);print(o.to_string())
