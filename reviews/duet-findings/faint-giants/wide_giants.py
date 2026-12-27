"""Eclipses of Gaia DR4's giants on Gaia's own dates, in ZTF: the 9,117 giants of Fable 5.1's export (G 12.5-15) that giant_appointments.py's 2,000 likeliest leave out, to orbits of 2,000 d, with those 2,000 again as the yardstick.
Taken: a chance of eclipse over 3.4% with a hidden companion worth 1.5% of the green light, or over 2% beyond 100 d with one worth 2% at G < 14.6; under 60 Rsun by the light.
Search: nightly means a band, less a running median (15 d or three eclipse lengths a side) and two harmonics of the orbit; every period within 3 sigma of Gaia's and every mid-eclipse within Gaia's error of a conjunction, three box lengths; the same at up to 24 other places in the orbit gives the star's own noise.
Rule: 9 sigma, 1.5 times the star's own noise, 3 cycles or more with the dip and over three times as many as without.
Steps, from the repository root (python3 reviews/duet-findings/faint-giants/wide_giants.py <step>):
  pool     wide-giants-pool.csv.gz, the stars and what is foretold of them
  fetch    ZTF's light (ztf/ztf_fast.py), 50 min
  search [shift]   wide-giants-search.csv.gz; with shift the dates are moved a quarter of an orbit: wide-giants-shifted.csv.gz
  fit      a trapezoid with a depth a band on every point, and the other star's eclipse at any phase: wide-giants-fits.csv
  tess     QLP's light where the clock puts an eclipse in a TESS sector: wide-giants-tess.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,time,numpy as np,pandas as pd,numba;from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor;from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-ztf-giants/')
def pool():
    import giant_appointments as A;d=A.sizes();o=pd.read_csv(H+'giant-targets.csv');d['old']=d.source_id.isin(o.source_id)
    d=d[((d.R1<60)&(d.period<2000)&(d.fill<3)&(((d.p>.034)&(d.depB>.015))|((d.p>.02)&(d.period>100)&(d.depB>.02)&(d.g<14.6)))&~d.solution_type.str.startswith('Pulsation'))|d.old].sort_values('p',ascending=False).drop_duplicates('source_id')
    d[['source_id','ra','dec','g','bp_rp','parallax','solution_type','period','period_error','t_periastron','t_periastron_error','eccentricity','eccentricity_error','arg_periastron','arg_periastron_error','k1','k1_error','R1','M2','R2','a','pA','pB','p','depA','depB','durA_h','old']].round(6).to_csv(H+'wide-giants-pool.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print(len(d),'stars,',(~d.old).sum(),'new')
def table(): return pd.read_csv(H+'wide-giants-pool.csv.gz').set_index('source_id',drop=False)
def shards(): return sorted(glob.glob(C+'g*.parquet'))
def phase(e,w,k):
    nu=(np.pi/2 if k=='A' else 1.5*np.pi)-np.radians(w);E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return ((E-e*np.sin(E))/2/np.pi)%1
@numba.njit(cache=True)
def runmed(t,f,W):
    o=np.empty(len(t));a=b=0
    for i in range(len(t)):
        while t[a]<t[i]-W: a+=1
        while b<len(t) and t[b]<=t[i]+W: b+=1
        o[i]=np.median(f[a:b])
    return o
def light(q,W):
    """nightly means a band: BTJD, share of light missing (>0 is fainter), error, band"""
    O=[]
    for (_,b),g in q.groupby(['obj','band']):
        if b not in 'gr' or len(g)<30: continue
        g=g.sort_values('t');t=g.t.values;f=1-10**(-.4*(g.mag.values.astype(float)-np.median(g.mag)));f=f-runmed(t,f,W);s=1.4826*np.median(np.abs(f-np.median(f)));s=max(s,.004);n=np.floor(t-.2)
        u,i=np.unique(n,return_inverse=True);k=np.bincount(i);m=np.array([np.median(f[i==j]) for j in range(len(u))]);O.append(np.c_[np.bincount(i,t)/k,m,np.hypot(s/np.sqrt(k),.6*s),np.full(len(u),b=='g')])
    return np.concatenate(O) if O else np.empty((0,4))
def smooth(L,P,T):
    """less two harmonics of the orbit (tides, reflection), fitted a band at a time without the low points"""
    for b in (0,1):
        k=L[:,3]==b
        if k.sum()<25: L[k,2]=np.inf;continue
        ph=2*np.pi*(L[k,0]-T)/P;X=np.c_[np.ones(k.sum()),np.sin(ph),np.cos(ph),np.sin(2*ph),np.cos(2*ph)];y=L[k,1];u=np.ones(len(y),bool)
        for _ in range(4): c=np.linalg.lstsq(X[u],y[u],rcond=None)[0];r=y-X@c;s=1.4826*np.median(np.abs(r[u]));u=(r<2.5*s)&(r>-4*s)
        L[k,1]=r;L[k,2]*=np.clip(s/np.median(L[k,2]),.7,5)
    return L[np.isfinite(L[:,2])]
@numba.njit(cache=True)
def scan(t,f,w,P0,sP,T0,R,hs,ref):
    """best box: z, P, T (mid-eclipse next to ref), half-length, depth, points"""
    best=(0.,P0,T0,hs[0],0.,0);n=len(t);span=max(t.max()-ref,ref-t.min())
    for h in hs:
        dP=h*P0/span/2;m=int(np.ceil(3*sP/dP));m=min(m,1500);dP=3*sP/m if m else 0.
        for i in range(-m,m+1):
            P=P0+i*dP;x=t-T0;x=x-np.round(x/P)*P;k=np.flatnonzero(np.abs(x)<R+h)
            if len(k)<3: continue
            k=k[np.argsort(x[k])];y=x[k];cw=np.zeros(len(k)+1);cf=np.zeros(len(k)+1)
            for j in range(len(k)): cw[j+1]=cw[j]+w[k[j]];cf[j+1]=cf[j]+w[k[j]]*f[k[j]]
            a=b=0;c=-R
            while c<=R:
                while a<len(y) and y[a]<c-h: a+=1
                while b<len(y) and y[b]<=c+h: b+=1
                if b-a>=3:
                    W=cw[b]-cw[a];z=(cf[b]-cf[a])/np.sqrt(W)
                    if z>best[0]: best=(z,P,T0+c,h,(cf[b]-cf[a])/W,b-a)
                c+=h/2.5
    return best
def cycles(L,P,T,h,d):
    n=np.round((L[:,0]-T)/P);x=np.abs(L[:,0]-T-n*P);hit=miss=0
    for v in np.unique(n[x<.75*h]):
        k=(x<.75*h)&(n==v);w=1/L[k,2]**2;m=np.sum(w*L[k,1])/w.sum();e=w.sum()**-.5
        if d>2.5*e: hit+=m>.5*d and m>2.5*e;miss+=m<.3*d
    return int(hit),int(miss)
@numba.njit(cache=True)
def caught(t,w,P,T,h,d):
    n=np.round((t-T)/P);k=np.abs(t-T-n*P)<h;c=0;W=0.
    if not k.any(): return False
    for v in np.unique(n[k]):
        m=w[k&(n==v)].sum();W+=m
        if d*np.sqrt(m)>2.5: c+=1
    return c>=3 and d*np.sqrt(W)>9
def solve(a):
    r,q,shift=a;P,e,w=r['period'],min(np.nan_to_num(r['eccentricity']),.95),r['arg_periastron'] if r['arg_periastron']==r['arg_periastron'] else 90.
    dA=r['durA_h']/24;s=np.sin(np.radians(w));dB=dA*(1+e*s)/(1-e*s);o=dict(source_id=r['source_id']);T=r['t_periastron']+936.875
    if not np.isfinite(dA): return o
    L=light(q,max(15.,3*max(dA,dB)));o['n']=len(L)
    if len(L)<40: return o
    L=smooth(L,P,T)
    if len(L)<40: return o
    t,f,v=L[:,0],np.clip(L[:,1],-9,9),1/L[:,2]**2;f=np.where(np.abs(f)<8*L[:,2]+.02,f,np.sign(f)*(8*L[:,2]+.02)) if False else f
    ee,ew=np.nan_to_num(r['eccentricity_error']),np.nan_to_num(r['arg_periastron_error']);kr=r['k1_error']/r['k1'] if r['k1_error']==r['k1_error'] else .1;hl=lambda z:((z+.5)%1)-.5
    ref=T+np.round((2000-T)/P)*P;sP=r['period_error']
    for k,d in (('A',dA),('B',dB)):
        c=phase(e,w,k);sg=1.3*kr/2/np.pi*P;sg=np.hypot(sg,sP*abs(ref-T)/P*0);R=min(max(3.5*sg,.6*d),.12*P);hs=np.array([max(x*d/2,.06) for x in(.45,.8,1.3)]);T0=ref+(hl(c)+shift)*P
        # the mid-eclipse near ref carries Gaia's period error since T_p as well
        R=min(np.hypot(R,3*sP*abs(ref-T)/P),.15*P);b=scan(t,f,v,P,sP,T0,R,hs,ref);o.update({f'{k}_z':b[0],f'{k}_P':b[1],f'{k}_T':b[2],f'{k}_h':b[3],f'{k}_dep':b[4],f'{k}_n':b[5],f'{k}_R':R,f'{k}_dur':d})
        # the chance that an eclipse of the size foretold would have been caught, over 40 places in the orbit
        dep=r['depA'] if k=='A' else r['depB'];o[f'{k}_pdet']=np.mean([caught(t,v,P,ref+u*P,.4*d,.8*dep) for u in np.linspace(0,1,40,endpoint=False)])
        if b[0]>5:
            o[f'{k}_hit'],o[f'{k}_miss']=cycles(L,b[1],b[2],b[3],b[4]);N=[]
            oth=phase(e,w,'B' if k=='A' else 'A')
            for u in np.linspace(0,1,26)[1:-1]:
                if abs(hl(c+u-oth))*P<R+2*d+.03*P or abs(hl(u))*P<2*R+d or True and abs(hl(u))*P<R+2*d: continue
                N.append(scan(t,f,v,P,sP,T0+u*P,R,hs,ref)[0])
            N=np.array(N);o[f'{k}_null']=N.max() if len(N) else np.nan;o[f'{k}_nullmed']=np.median(N) if len(N) else np.nan;o[f'{k}_nn']=len(N)
            for nm,i in(('g',1),('r',0)):
                m=(L[:,3]==i)&(np.abs(t-b[2]-np.round((t-b[2])/b[1])*b[1])<b[3])
                if m.sum(): o[f'{k}_{nm}']=np.sum(v[m]*f[m])/v[m].sum();o[f'{k}_z{nm}']=o[f'{k}_{nm}']*np.sqrt(v[m].sum())
    return o
def search(shift):
    D=table();O=[]
    for f in shards():
        q=pd.read_parquet(f);J=[(D.loc[i].to_dict(),g,shift) for i,g in q.groupby('source_id') if i in D.index]
        with ProcessPoolExecutor(4) as ex: O+=list(ex.map(solve,J,chunksize=8))
        print(f,len(O),flush=True)
    pd.DataFrame(O).drop_duplicates('source_id').round(5).to_csv(H+('wide-giants-shifted.csv.gz' if shift else 'wide-giants-search.csv.gz'),index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0))
def passed(z,s=9,r=1.5,h=3):
    z=z.copy()
    for k in 'AB': z[k+'ok']=(z[k+'_z']>s)&(z[k+'_z']>r*z[k+'_null'].fillna(0))&(z[k+'_hit']>=h)&(z[k+'_hit']>3*z[k+'_miss'])
    z=z[z.Aok|z.Bok];return z.assign(kind=np.where(z.Bok&~(z.Aok&(z.A_z>z.B_z)),'B','A'))
def points(q,W,P,T,wins,Tref):
    """every point: BTJD, share missing, error, band; the slow drift is a running median that skips the eclipses; two harmonics taken out"""
    O=[]
    for (_,b),g in q.groupby(['obj','band']):
        if b not in 'gr' or len(g)<30: continue
        g=g.sort_values('t');t=g.t.values;f=1-10**(-.4*(g.mag.values.astype(float)-np.median(g.mag)));out=np.ones(len(t),bool)
        for T0,h in wins: out&=np.abs(((t-T0)/P+.5)%1-.5)*P>h
        if out.sum()<25: continue
        to,fo=t[out],f[out];n=np.arange(len(to));tr=np.array([np.median(fo[a:b]) if b-a>4 else np.median(fo[np.argsort(np.abs(to-c))[:9]]) for c,a,b in zip(t,np.searchsorted(to,t-W),np.searchsorted(to,t+W))]);f=f-tr
        ph=2*np.pi*(t-Tref)/P;M=np.c_[np.ones(len(t)),np.sin(ph),np.cos(ph),np.sin(2*ph),np.cos(2*ph)];u=out.copy()
        for _ in range(4): c=np.linalg.lstsq(M[u],f[u],rcond=None)[0];r=f-M@c;s=1.4826*np.median(np.abs(r[u]));u=out&(np.abs(r)<3.5*s)
        O.append(np.c_[t,r,np.full(len(t),max(s,.006)),np.full(len(t),b=='g')])
    return np.concatenate(O) if O else np.empty((0,4))
def trap(x,D,fr): return np.clip((D/2-np.abs(x))/(D*fr/2+1e-6),0,1)
def one(a):
    r,s,q=a;k=r['kind'];P,T,h,d=r[k+'_P'],r[k+'_T'],r[k+'_h'],r[k+'_dep'];o=dict(source_id=r['source_id'],kind=k);best=None;other='B' if k=='A' else 'A'
    D0=2*max(h,.1);W=max(20,2.5*D0)
    for it in range(3):
        L=points(q,W,P,T,[(T,.75*D0+.1)],s['t_periastron']+936.875)
        if len(L)<40: return o
        t,y,e,b=L.T;nc=np.round((t-T)/P);x=np.abs(t-T-nc*P)<max(3*D0,2);t,y,e,b,nc=t[x],y[x],e[x],b[x],nc[x];ref=np.round(np.average(nc,weights=1/e**2));T=T+ref*P;nc=nc-ref
        g_,r_=b==1,b==0
        def res(p):
            m=trap(t-p[1]-nc*(P+p[0]/200),np.exp(p[2]),1/(1+np.exp(-p[3])));return (y-m*np.where(b==1,p[4],p[5]))/e
        c=None
        for D in (D0*.8,D0*1.3,D0*2.2):
            for fr in (-1.5,1.5):
                try: z=least_squares(res,[0,T,np.log(D),fr,d*1.1,d*.9],loss='soft_l1',x_scale=[1,.1,.2,1,.02,.02],bounds=([-3e3,T-2*D0-1,np.log(.05),-3,-.2,-.2],[3e3,T+2*D0+1,np.log(max(8*D0,.5)),4,1,1]))
                except Exception: continue
                if c is None or z.cost<c.cost: c=z
        if c is None: return o
        P,T,D0=P+c.x[0]/200,c.x[1],float(np.exp(c.x[2]))
    J=c.jac;cv=np.linalg.pinv(J.T@J);s2=max(1,2*c.cost/max(len(t)-6,1));se=np.sqrt(np.diag(cv)*s2);o.update(P=P,P_err=se[0]/200,T=T,T_err=se[1],T14_d=D0,T14_err=se[2]*D0,ingress=1/(1+np.exp(-c.x[3])),dg=c.x[4],dg_err=se[4],dr=c.x[5],dr_err=se[5],chi=2*c.cost/max(len(t)-6,1),W=W)
    # cycles seen, one by one
    H=[];I=np.abs(t-T-nc*P)<.4*D0;m=trap(t-T-nc*P,D0,o['ingress'])*np.where(b==1,c.x[4],c.x[5])
    for v in np.unique(nc[I]):
        w=I&(nc==v);u=1/(e[w]**2+(.004)**2);G=np.sum(u*m[w])/u.sum();Y=np.sum(u*y[w])/u.sum();E=np.sqrt(1/u.sum()+(.25*np.median(e[w]))**2);H.append((int(v),Y/G if G>0 else np.nan,E/G if G>0 else np.nan))
    H=[z for z in H if z[2]<.35];o['cycles']=len(H);o['hits']=sum(z[1]>.5 for z in H);o['misses']=sum(z[1]<.3 for z in H);o['which']=' '.join(f'{z[0]}:{z[1]:.2f}' for z in H)
    # the other eclipse, at any phase
    L=points(q,W,P,T,[(T,.6*D0+.1)],T);t,y,e,b=L.T;v=1/np.hypot(e,.5*e)**2;ph=((t-T)/P)%1;B=[];night=np.floor(t)
    for hh in (.35*D0/P,.6*D0/P):
        for c0 in np.arange(1.1*D0/P,1-1.1*D0/P,hh/3):
            w=np.abs(ph-c0)<hh
            if w.sum()<4 or len(np.unique(night[w]))<3: continue
            de=np.sum(v[w]*np.clip(y[w],-.5,3*np.median(np.abs(y[w]))+.05))/v[w].sum();sc=de*np.sqrt(v[w].sum()/1.6);nn=len(np.unique(np.round((t[w]-T)/P-c0)));B.append((sc,c0,hh,de,nn,np.sum((v*y)[w&(b==1)])/max(v[w&(b==1)].sum(),1e-9),np.sum((v*y)[w&(b==0)])/max(v[w&(b==0)].sum(),1e-9)))
    if B:
        B=np.array(B);i=B[:,0].argmax();far=np.abs(B[:,1]-B[i,1])>2.5*D0/P;e_,w_=min(np.nan_to_num(s['eccentricity']),.95),np.nan_to_num(s['arg_periastron']);g=(phase(e_,w_,other)-phase(e_,w_,k))%1
        o.update(o_z=B[i,0],o_ph=B[i,1],o_dep=B[i,3],o_n=B[i,4],o_g=B[i,5],o_r=B[i,6],o_next=B[far,0].max() if far.any() else np.nan,o_gaia=g)
    return o
def fits():
    z=passed(pd.read_csv(H+'wide-giants-search.csv.gz'),7,1.3,2);D=table();q=pd.concat([d[d.source_id.isin(z.source_id)] for d in map(pd.read_parquet,shards())]);G=dict(list(q.groupby('source_id')))
    with ProcessPoolExecutor(4) as ex: f=pd.DataFrame(list(ex.map(one,[(r,D.loc[r['source_id']].to_dict(),G[r['source_id']]) for r in z.to_dict('records')],chunksize=2)))
    y=passed(z.drop(columns='kind')).source_id;f['rule']=f.source_id.isin(y);f.join(D[['ra','dec','g','period','period_error','eccentricity','p','old','R1','M2']],on='source_id').round(6).to_csv(H+'wide-giants-fits.csv',index=False,lineterminator='\n');print(len(f),f.rule.sum())
def tics(E):
    import giant_tess as T
    fn=H+'wide-giants-tic.csv';old=pd.read_csv(fn) if os.path.exists(fn) else pd.DataFrame(columns=['source_id','tic','sep_arcsec','Tmag','tic_gaia']);n=E[~E.source_id.isin(old.source_id)]
    def f(r):
        try: return T.tic_ids(pd.DataFrame([r]),C+f'tmp-{r["source_id"]}.csv')
        except Exception as e: return None
    with ThreadPoolExecutor(12) as ex: L=[v for v in ex.map(f,[dict(source_id=int(r.source_id),ra=r.ra,dec=r.dec) for r in n.itertuples()]) if v is not None and len(v)]
    for r in n.source_id:
        try: os.remove(C+f'tmp-{r}.csv')
        except OSError: pass
    t=pd.concat([old]+L).drop_duplicates('source_id');t.to_csv(fn,index=False);return t.set_index('source_id')
def tone(r):
    import gaia_only_periods as G
    try: L=G.light(int(r['tic']),r['ra'],r['dec'])
    except Exception as e: return []
    O=[];Th=r['T14_d'];P=r['P'];lim=min(Th,12)
    for s,t,y in L:
        for n in range(int(np.floor((t[0]-r['T']-Th)/P)),int(np.ceil((t[-1]-r['T']+Th)/P))+1):
            c=r['T']+n*P;err=np.hypot(r['T_err'],n*r['P_err']);x=np.abs(t-c)
            if (x<.35*Th).sum()<6: continue
            o=(x>.55*Th)&(x<.55*Th+max(1.,.8*Th))
            if o.sum()<10: O.append(dict(source_id=r['source_id'],tic=r['tic'],sector=s,cycle=n,foretold=c,err=err,state='no baseline',n=int((x<.35*Th).sum())));continue
            l,q=(o&(t<c)).sum(),(o&(t>c)).sum();base=np.interp(t,[np.median(t[o&(t<c)]),np.median(t[o&(t>c)])],[np.median(y[o&(t<c)]),np.median(y[o&(t>c)])]) if min(l,q)>4 else np.full(len(t),np.median(y[o]))
            d=1-np.median((y/base)[x<.35*Th]);sd=1.4826*np.median(np.abs((y/base)[o]-1));O.append(dict(source_id=r['source_id'],tic=r['tic'],sector=s,cycle=n,foretold=c,err=err,state='both' if min(l,q)>4 else 'one side',n=int((x<.35*Th).sum()),dip=d,ztf=r['dr'],ratio=d/r['dr'],sd=sd))
    return O
def tess():
    os.environ['X']='';sys.argv=['x'];sys.path[:0]=[H+'../'+q for q in('host-table','long-orbits','timing','ffi-pixels','novelty','triples')];import gaia_only_periods
    f=pd.read_csv(H+'wide-giants-fits.csv');f=f[(f.hits>=2)&(f.T14_d<13)];t=tics(f);f['tic']=f.source_id.map(t.tic);f=f[f.tic.notna()]
    with ProcessPoolExecutor(4) as ex: R=pd.DataFrame([x for v in ex.map(tone,f.to_dict('records'),chunksize=2) for x in v])
    R.round(5).to_csv(H+'wide-giants-tess.csv',index=False,lineterminator='\n');print(len(f),'stars',R.source_id.nunique(),'with light',(R.state!='no baseline').sum(),'eclipses due')
if __name__=='__main__':
    sys.path[:0]=[H,H+'../ztf'];k=sys.argv[1]
    if k=='pool': pool()
    elif k=='fetch': import ztf_fast;ztf_fast.fetch(table(),'g0')
    elif k=='search': search(.25 if 'shift' in sys.argv else 0.)
    elif k=='fit': fits()
    elif k=='tess': tess()
