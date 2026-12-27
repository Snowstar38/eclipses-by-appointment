"""The tide of a stretched giant at 3.4 and 4.6 um against the same tide in green and red: does the partner shine?
A star hotter than the giant adds a larger share of the visible light than of the infrared, so its steady light shrinks the visible tide more.  Giants with light partners (mass function under 0.2 Msun, no eclipse) say what a lone giant's
ratio is at each temperature; giants that hide their partners say what a known light does to it.
Steps, from the repository root (python3 reviews/duet-findings/faint-giants/infrared_tides.py <step>):
  list     the giants with a tide over 0.03 mag in red, locked to Gaia's conjunctions, and the eclipsers over 0.015: infrared-tides-list.csv
  light    NEOWISE's single exposures (1.7 s a star), ZTF's light, 2MASS and WISE magnitudes: ~/.cache/duet-ztf-giants
  waves    two waves an orbit in g, r, W1, W2 on one period, refined on all the light together: infrared-tides.csv
  hotdiscs  the giants crossed by a disc whose hot star is seen too (light also of stars outside the list, fetched as in light): hot-discs.csv, hot-discs.png
  show     infrared-tides.png
  read     the lone giants' ratio, the known partners, the heavy ones: infrared-tides-read.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,time,glob,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor,as_completed
import dark_partners as D
H=D.H;C=D.C;L=H+'infrared-tides-list.csv';WI=C+'tide-wise.csv';TI=C+'tide-tic.csv'
_R=None
UL=dict(g=(.98,.80),r=(.83,.66),w1=(.26,.20),w2=(.24,.18))      # linear limb darkening at 3,800 and 5,000 K, giants
def limb(b,T): return np.interp(T,(3800,5000),UL[b])
def response(b,T,beta=.08,feh=-.25,logg=1.5):
    """d ln(surface brightness) / d ln(gravity) in band b for a giant whose temperature goes as gravity to the power beta: MARCS atmospheres (Casagrande & VandenBerg 2014, 2018) in giant-response.csv; PanSTARRS g, r and JWST F335M, F444W stand for ZTF and WISE"""
    global _R
    if _R is None: _R={k:g for k,g in pd.read_csv(H+'giant-response.csv').groupby(['feh','logg'])}
    k=_R[(feh,logg)];return beta*np.interp(T,k.teff,k['dT_'+b])+np.interp(T,k.teff,k['dg_'+b])
def lone(b,T,beta=.08,feh=-.25):
    """the size of the tide in band b over that at 3.4 um for a giant alone (first order in the stretching; ellc's Roche shapes agree to 2%, whatever the mass ratio, tilt and fill)"""
    f=lambda b:(15+limb(b,T))*(1+response(b,T,beta,feh))/(3-limb(b,T));return f(b)/f('w1')
def eclipsers():
    f=pd.concat([pd.read_csv(H+'wide-giants-found.csv').query("conjunction=='B' and grade=='solid'").rename(columns=dict(mid_btjd='T')),pd.read_csv(H+'close-giants-eclipsers.csv')]).drop_duplicates('source_id').set_index('source_id');return f[['P','P_err','T','T14_d','ingress','dg','dg_err','dr','dr_err']]
def pool():
    p=pd.concat([pd.read_csv(H+x) for x in('wide-giants-pool.csv.gz','close-giants-pool.csv.gz')]).drop_duplicates('source_id').set_index('source_id');p['fm']=1.0361e-7*(1-p.eccentricity.fillna(0)**2)**1.5*p.k1**3*p.period;return p
def list_():
    t=pd.concat([D.table(pd.read_csv(H+x)) for x in('tides.csv.gz','close-giants-tides.csv.gz')]);t=t[~t.index.duplicated()].join(pool()[['ra','dec','g','period','fm']]);e=t.index.isin(eclipsers().index)
    q=t[((t['size']>.03)&(t.s>4)&(t.angle.abs()<30))|(e&(t['size']>.015)&(t.angle.abs()<40))][['ra','dec','g','period','fm','size']].copy();q['hides']=q.index.isin(eclipsers().index);q.round(6).to_csv(L,lineterminator='\n');print(len(q),q.hides.sum())
def job(x):
    import neowise as N
    try: return N.fetch(list(x.index),12,x),None
    except Exception as e: return None,repr(e)[:200]
def light():
    import healpy as hp,ztf_fast as F;q=pd.read_csv(L);ids=WI+'.ids';done=set(map(int,open(ids))) if os.path.exists(ids) else set();x=q[~q.source_id.isin(done)];p=hp.ang2pix(32,x.ra.values,x.dec.values,nest=True,lonlat=True)
    x=x[['ra','dec']].rename(columns=dict(ra='ra_deg',dec='dec_deg')).set_axis(x.source_id.astype(str)).assign(p=p).sort_values('p');J=[x.iloc[k:k+3] for k in range(0,len(x),3)]
    with ProcessPoolExecutor(4) as ex:
        R={ex.submit(job,b):b for b in J}
        for k,f in enumerate(as_completed(R)):
            r,e=f.result()
            if e: print(e);continue
            r.to_csv(WI,mode='a',index=False,header=not os.path.exists(WI));open(ids,'a').write(''.join(i+'\n' for i in R[f].index))
            if k%20==0: print(3*k,len(x),flush=True)
    have=set().union(*[set(pd.read_parquet(z,columns=['source_id']).source_id) for z in glob.glob(C+'g*.parquet')]);F.fetch(q[~q.source_id.isin(have)][['source_id','ra','dec']],'gt')
    with ThreadPoolExecutor(24) as ex: pd.concat([z for z in ex.map(D.tic_try,q[['source_id','ra','dec','g']].itertuples(index=False,name=None)) if z is not None]).to_csv(TI,index=False)
def series(q,w):
    B={b:(t,y) for b,t,y,_ in D.bands(q,None)} if q is not None else {}
    if w is not None:
        for b in('w1','w2'):
            x=w[w[b+'mpro'].notna()];g=x.groupby(np.floor(x.btjd/2)).agg(t=('btjd','mean'),m=(b+'mpro','median'),n=('btjd','size'));g=g[g.n>=5]
            if len(g)>=12: B[b]=(g.t.values,10**(-.4*(g.m-g.m.median())).values)
    return B
def design(t,P,T,slow):
    a=2*np.pi*(t-T)/P;X=[np.cos(2*a),np.sin(2*a),np.cos(a),np.sin(a)]
    if slow: X+=[np.ones(len(t)),(t-t.mean())/1000]
    else: s=np.r_[0,np.cumsum(np.diff(t)>60)];X+=[(s==k)*1. for k in range(s[-1]+1)]
    return np.array(X).T
def fit(t,y,P,T,slow,n=4):
    X=design(t,P,T,slow);u=np.ones(len(t),bool)
    for _ in range(n):
        c=np.linalg.lstsq(X[u],y[u],rcond=None)[0];r=y-X@c;s=1.4826*np.median(np.abs(r[u]))*np.sqrt(u.sum()/max(u.sum()-np.linalg.matrix_rank(X[u]),1));v=np.abs(r)<4*s;u=v if v.sum()>X.shape[1]+3 else u
    return c,np.sqrt(np.diag(np.linalg.pinv(X[u].T@X[u])))*s,s,u,r
def star(a):
    try: return star_(a)
    except np.linalg.LinAlgError: print(a[0],'no fit')
def star_(a):
    i,r,e,q,w=a;B=series(q,w);P,T=D.clock(r);dP=max(r['period_error'],2e-5*P);DUR=0
    if e is not None:
        P,T,dP=e['P'],e['T'],max(e['P_err'],1e-5*e['P']);DUR=e['T14_d'];B={b:(t[k],y[k]) for b,(t,y) in B.items() for k in[(np.abs((t-T+P/2)%P-P/2)>.55*DUR)&(np.abs((t-T)%P-P/2)>.55*DUR)]}
    B={b:v for b,v in B.items() if len(v[0])>=(12 if b[0]=='w' else 40) and np.isfinite(v[1]).all() and np.std(v[1])>0}
    if 'w1' not in B or 'r' not in B: return None
    slow=lambda b:b[0]=='w' or P>150;t0=np.mean(np.r_[B['r'][0],B['w1'][0]]);T+=round((t0-T)/P)*P;S={b:fit(*v,P,T,slow(b))[2] for b,v in B.items()}
    def cost(p):
        o=0;V=np.zeros(2)
        for b,(t,y) in B.items(): c,_,_,_,x=fit(t,y,p,T,slow(b),1);o+=np.sum(np.minimum((x/S[b])**2,16))
        return o
    G=P+dP*np.linspace(-4,4,81);k=[cost(p) for p in G];P=G[int(np.argmin(k))];o=dict(source_id=i,P=P,P_shift=(P-(r['period'] if e is None else e['P']))/dP)
    ph=None
    for b in('g','r','w1','w2'):
        if b not in B: continue
        t,y=B[b];c,ec,s,u,x=fit(t,y,P,T,slow(b))
        # correlated scatter: the spread of the double wave fitted at other periods
        N=[np.hypot(*fit(t,y,P*f,T,slow(b))[0][:2])/np.sqrt(2) for f in np.r_[np.geomspace(1/1.7,1/1.15,10),np.geomspace(1.15,1.7,10)]] if b[0]!='w' else [0]
        if b=='r': ph=np.arctan2(c[1],c[0])
        o.update({'c2_'+b:c[0],'s2_'+b:c[1],'e2_'+b:np.hypot(ec[0],1.05*np.median(N)),'c1_'+b:c[2],'s1_'+b:c[3],'sc_'+b:s,'n_'+b:int(u.sum()),'med_'+b:0})
    # the wave of every band along the red one's phase
    for b in('g','r','w1','w2'):
        if 'c2_'+b in o: o['A_'+b]=o['c2_'+b]*np.cos(ph)+o['s2_'+b]*np.sin(ph);o['Q_'+b]=-o['c2_'+b]*np.sin(ph)+o['s2_'+b]*np.cos(ph)
    o['angle']=np.degrees(np.arctan2(-o['s2_r'],-o['c2_r']))/2;return o
def waves():
    q=pd.read_csv(L).set_index('source_id');p=pool().loc[q.index];E=eclipsers();z=pd.concat([x[x.source_id.isin(q.index)] for x in map(pd.read_parquet,sorted(glob.glob(C+'g*.parquet')))]).drop_duplicates(['source_id','band','t','mag']);w=pd.read_csv(WI,dtype=dict(row_id='int64')).drop_duplicates(['row_id','btjd']);Z=dict(list(z.groupby('source_id')));W=dict(list(w.groupby('row_id')))
    with ProcessPoolExecutor(4) as ex: o=pd.DataFrame([x for x in ex.map(star,[(i,p.loc[i].to_dict(),E.loc[i].to_dict() if i in E.index else None,Z.get(i),W.get(i)) for i in q.index],chunksize=8) if x]).set_index('source_id')
    o=o.drop(columns=[c for c in o if c[:4]=='med_']);m=w.groupby('row_id')[['w1mpro','w2mpro']].median();o['w1'],o['w2']=m.w1mpro,m.w2mpro;o.round(6).to_csv(H+'infrared-tides.csv',lineterminator='\n');print(len(q),'asked',len(o),'with waves')
def table():
    o=pd.read_csv(H+'infrared-tides.csv').set_index('source_id').join(pool()[['ra','dec','g','period','eccentricity','k1','fm','parallax']].drop(columns=[]));t=pd.read_csv(TI).drop_duplicates('source_id').set_index('source_id');o=o.join(t);o['AK']=(.918*(o.Hmag-o.w2mag-.05)).clip(lower=0);o['T']=np.interp(o.Jmag-o.Kmag-1.5*o.AK,D.JK[::-1],D.TG[::-1])
    v1,v2=1/o.e2_w1**2,1/o.e2_w2**2;v2=v2.where(o.A_w2.notna(),0);o['A_ir']=(o.A_w1*v1+o.A_w2.fillna(0)*v2)/(v1+v2);o['e_ir']=np.sqrt(1/(v1+v2)+((o.A_w1-o.A_w2).abs()/np.sqrt(2)*((o.A_w1-o.A_w2).abs()>2*np.hypot(o.e2_w1,o.e2_w2))).fillna(0)**2)
    for b in 'gr': o['L'+b]=np.log(o['A_'+b]/o.A_ir);o['eL'+b]=np.hypot(o['e2_'+b]/o['A_'+b],o.e_ir/o.A_ir)
    return o.join(eclipsers()[['T14_d','ingress','dg','dr']])
def good(o,e=.15): return o[(o.eLr<e)&(o.A_ir>0)&(o.A_r>0)&(o.A_g>0)&o['T'].notna()]
def alone(o): return o[(o.fm<.2)&o.dg.isna()&(o.eccentricity.fillna(0)<.15)]
def beta(l,feh=-.25,dT=0,du=0,edges=(3700,3860,4000,4150,4300,4500,4700,5000,5500)):
    """gravity darkening exponent of lone giants in bins of temperature, from red/infrared and green/infrared apart"""
    global UL
    keep=UL;UL={b:(u[0]+(du if b in 'gr' else 0),u[1]+(du if b in 'gr' else 0)) for b,u in UL.items()};O=[];x=np.linspace(-.02,.3,161)
    for a,b in zip(edges[:-1],edges[1:]):
        k=l[(l['T']>=a)&(l['T']<b)];q=dict(lo=a,hi=b,n=len(k),T=k['T'].median())
        if len(k)<5: continue
        for c in 'rg':
            m=k['L'+c].median();e=1.2533*1.4826*np.median(np.abs(k['L'+c]-m))/np.sqrt(len(k));y=np.log([lone(c,q['T']+dT,v,feh) for v in x]);q['ratio_'+c]=np.exp(m);q['e_'+c]=e*np.exp(m);q['beta_'+c]=np.interp(m,y,x);q['ebeta_'+c]=(np.interp(m+e,y,x)-np.interp(m-e,y,x))/2
        q['gr']=np.exp((k.Lg-k.Lr).median());O.append(q)
    UL=keep;return pd.DataFrame(O)
def share(o,B):
    """what is left of the tide in g and r once a lone giant's is allowed for: one minus the partner's share of the light, over the same at 3.4 um"""
    w=[(1/B['ebeta_'+c]**2) for c in 'rg'];v=(B.beta_r*w[0]+B.beta_g*w[1])/(w[0]+w[1]);f=lambda T:np.interp(T,B['T'],v)
    o=o.copy()
    for c in 'gr': o['k'+c]=np.exp(o['L'+c]-np.log([lone(c,t,f(t)) for t in o['T']]))
    return o,f
def read():
    pd.set_option('display.width',250);import warnings;warnings.filterwarnings('ignore');w=table();o=good(w);l=alone(o);B=beta(l);o,f=share(o,B);l=o.loc[l.index];S={c:1.4826*np.median(np.abs(np.log(l['k'+c])-np.log(l['k'+c]).median())) for c in 'gr'};own={c:np.sqrt(max(S[c]**2-np.median(l['eL'+c])**2,0)) for c in 'gr'}
    print(len(w),'giants with waves in every band,',len(o),'with the ratio to 15%;',len(l),'alone (mass function under 0.2, no eclipse, e under 0.15)');print(B.round(3).to_string());b=pd.DataFrame({n:beta(**k).set_index('lo').eval('(beta_r+beta_g)/2') for n,k in(('mass function < 0.1',dict(l=l[l.fm<.1])),('100 K warmer',dict(l=l,dT=100)),('100 K cooler',dict(l=l,dT=-100)),('[Fe/H] -1',dict(l=l,feh=-1.)),('[Fe/H] 0',dict(l=l,feh=0.)),('limb +0.05',dict(l=l,du=.05)),('limb -0.05',dict(l=l,du=-.05)),('W1 > 8.5',dict(l=l[l.w1>8.5])))});print('mean of both colours by bin:');print(b.T.round(3).to_string())
    print('scatter of the lone ones about it',{c:round(v,3) for c,v in S.items()},'beyond the errors',{c:round(v,3) for c,v in own.items()})
    for c in 'gr': o['z'+c]=-np.log(o['k'+c])/np.hypot(o['eL'+c],own[c])
    o['light']=1-o.kg;h=pd.read_csv(H+'heavy-partners.csv').set_index('source_id').verdict;o['heavy']=h;d=pd.concat([pd.read_csv(H+x).set_index('source_id').grade for x in('discs.csv','close-giants-discs.csv')]);o['disc']=d[~d.index.duplicated()].reindex(o.index).where(lambda x:x!='tide alone')
    q=o[['period','eccentricity','fm','T','w1','A_g','A_r','A_ir','e_ir','Lg','eLg','Lr','eLr','kg','zg','kr','zr','light','T14_d','ingress','dg','dr','heavy','disc']];q.round(4).to_csv(H+'infrared-tides-read.csv',lineterminator='\n')
    e=q[q.dg.notna()&(q['T']<5600)];print(len(e),'giants under 5,600 K seen hiding their partner: what the tide leaves in green against what the eclipse leaves');print(e.assign(left=1-e.dg)[['period','fm','T','ingress','left','kg','eLg','zg']].sort_values('left').round(3).to_string())
    for n,k in(('all',e),('flat-floored (ingress under half)',e[e.ingress<.5])): x=1-k.dg;print(n,len(k),'rank correlation',round(k.kg.corr(x,method='spearman'),2),'; tide over eclipse',np.percentile(k.kg/x,[16,50,84]).round(2),'; over 2 sigma of light',int((k.zg>2).sum()))
    print('lone giants over 2 sigma of light',int((o.loc[l.index].zg>2).sum()),'under -2',int((o.loc[l.index].zg<-2).sum()))
    k=q[(q.fm>.5)&q.dg.isna()&(q['T']<5600)];print(len(k),'giants with a mass function over 0.5 and no eclipse; partner light over 2 sigma in',int((k.zg>2).sum()));print(k.sort_values('fm',ascending=False)[['period','eccentricity','fm','T','A_r','kg','eLg','zg','kr','zr','heavy','disc']].round(3).to_string())
HOT=[3108893802131131264,1868949353806970112,204353276932174080,2186099321001439488]
def _three(a):
    import discs as X;return X.three(a)
def hotdiscs():
    """giants that lose light both when the partner is hidden and when it crosses: what is missing beside a Roche giant (discs.py's fit) in g, r, W1, W2 at each: hot-discs.csv, hot-discs.png"""
    import discs as X,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    p=pool().loc[HOT];p['source_id']=p.index;z=pd.concat([x[x.source_id.isin(HOT)] for x in map(pd.read_parquet,sorted(glob.glob(C+'g*.parquet')))]).drop_duplicates(['source_id','band','t','mag']);z['mag']=z.mag-z.groupby(['source_id','band','obj']).mag.transform('median')+z.groupby(['source_id','band']).mag.transform('median')
    with ProcessPoolExecutor(4) as ex: F=pd.DataFrame(list(ex.map(_three,[(i,p.loc[i],z[z.source_id==i]) for i in HOT]))).set_index('source_id');E=pd.DataFrame(list(ex.map(D.fit1,[(p.loc[i].to_dict(),z[z.source_id==i],0.) for i in HOT]))).set_index('source_id')
    W=pd.read_csv(WI,dtype=dict(row_id='int64')).drop_duplicates(['row_id','btjd']);f,ax=plt.subplots(1,3,figsize=(15,5.4),sharey=True)
    for k,(i,x) in enumerate(F.iterrows()):
        r=p.loc[i];T,A,B=X.places(r);w=W[W.row_id==i];ph=((w.btjd-T-B*r.period)/r.period-x['shift'])%1;v=np.floor(w.btjd/3)
        for b in('w1','w2'):
            q=w[b+'mpro'].notna();e=pd.DataFrame(dict(v=v[q],p=ph[q],m=w[b+'mpro'][q])).groupby('v').agg(p=('p','median'),m=('m','median'),n=('m','size'));e=e[e.n>3]
            if len(e)<10: continue
            y=10**(-.4*(e.m-e.m.median()));g=y/X.giant(e.p.values,min(x.lobe,1),x.inc,x.q,.10,.23);a=(e.p-.5).abs()<.045;c=((e.p+.5)%1-.5).abs()<.03;u=((e.p-.5).abs()>.13)&(((e.p+.5)%1-.5).abs()>.06);n=g[u].median()
            if u.sum()<6: continue
            F.loc[i,['A_'+b,'nA_'+b,'B_'+b,'nB_'+b,'s_'+b]]=[1-g[a].median()/n,a.sum(),1-g[c].median()/n,c.sum(),1.4826*np.median(np.abs(g[u]/n-1))]
            if b=='w2' and k<3: h=(e.p+.25)%1-.25;ax[k].plot(h,y/n-.9,'o',c='#6b4ea0',ms=6,mec='white',mew=.6)
        for b,c,dy in(('g','#2a7f4f',0),('r','#b5352c',.45)):
            if k<3: n=np.load(C+f'disc-{i}-{b}.npz');h=(n['p']+.25)%1-.25;j=np.argsort(h);ax[k].plot(h,n['f']*n['m']-dy,'.',c=c,ms=3);ax[k].plot(h[j],n['m'][j]-dy,'k-',lw=1)
        if k<3:
            h=np.linspace(-.25,.75,200);ax[k].plot(h,X.giant(h%1,min(x.lobe,1),x.inc,x.q,.10,.23)-.9,'k-',lw=1);ax[k].set_title(f'Gaia {i}\n{r.period:.1f} d, mass function {r.fm:.2f}',loc='left',fontsize=11);ax[k].set_xlabel('phase (0 = giant in front, 0.5 = partner in front)');ax[k].spines[['top','right','left']].set_visible(False);ax[k].set_yticks([])
    for y,t in((1.13,'green'),(.7,'red'),(.2,'4.6 μm')): ax[0].text(-.24,y,t,fontsize=10)
    f.tight_layout();f.savefig(H+'hot-discs.png',dpi=95);F=F.join(p[['ra','dec','g','k1','k1_error','fm']]).join(E[['P','P_err','T','T_err','T14_d','ingress','dg','dr','hits','misses']].add_prefix('ecl_'));n=np.ceil((4402.5-F.ecl_T)/F.ecl_P);F['next_btjd']=F.ecl_T+n*F.ecl_P;F['next_err']=np.hypot(F.ecl_T_err,n*F.ecl_P_err);F.round(4).to_csv(H+'hot-discs.csv',lineterminator='\n');print(F.round(3).T.to_string())
def show():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;plt.rcParams.update({'font.size':11});q=pd.read_csv(H+'infrared-tides-read.csv').set_index('source_id');l=alone(q);B=beta(l);o,_=share(q,B);C=dict(r='#b5352c',g='#2a7f4f');N=dict(r='red',g='green');T=np.linspace(3720,5400,60)
    f,ax=plt.subplots(1,3,figsize=(16,5.2),gridspec_kw=dict(width_ratios=[1,1,1.05]))
    for a,c in zip(ax,'rg'):
        a.plot(l['T'],np.exp(l['L'+c]),'o',c=C[c],ms=4,alpha=.28,mew=0)
        a.errorbar(B['T'],B['ratio_'+c],B['e_'+c],fmt='o',c=C[c],ms=9,mec='white',mew=1.2,elinewidth=2)
        for b,st in((.055,'-'),(.08,'--')): y=[lone(c,t,b) for t in T];a.plot(T,y,'k'+st,lw=1.6);a.text(3690,y[0],f'β = {b:g}',va='center',fontsize=10)
        a.set_xlim(5600,3420);a.set_ylim(.9,3.6);a.set_xlabel('temperature of the giant (K)');a.set_title(f'Tide in {N[c]} over tide at 3.4–4.6 μm, giants alone',loc='left',fontsize=11.5)
    a=ax[2];e=o[o.dg.notna()&(o['T']<5600)];h=o[(o.fm>.5)&o.dg.isna()&(o['T']<5600)];x=1-e.dg;a.plot([.15,1.1],[.15,1.1],'-',c='#888',lw=1.2);a.errorbar(x,e.kg,e.eLg*e.kg,fmt='o',c='#3b6fb6',ms=7,mec='white',mew=.8,elinewidth=.9);a.set_xlim(.15,1.32);a.set_ylim(.1,1.68)
    j=np.random.default_rng(1).uniform(-.035,.035,len(h));a.errorbar(1.22+j,h.kg,h.eLg*h.kg,fmt='D',c='#8a5a00',ms=5.5,mec='white',mew=.7,elinewidth=.7);a.axvline(1.12,c='#ccc',lw=1);a.set_xticks([.2,.4,.6,.8,1.]);a.text(1.22,1.66,'heavy partner,\nno eclipse',ha='center',va='top',fontsize=9.5);a.text(.2,1.66,'partner seen in eclipse',va='top',fontsize=9.5)
    a.set_xlabel("giant's share of the green light, from the eclipse");a.set_ylabel("giant's share, from the tides");a.set_title('The tides find the partners\' light',loc='left',fontsize=11.5)
    for a in ax: a.spines[['top','right']].set_visible(False);a.grid(alpha=.18)
    f.tight_layout();f.savefig(H+'infrared-tides.png',dpi=100)
def verdicts():
    """what read and hotdiscs add to heavy-partners.csv"""
    h=pd.read_csv(H+'heavy-partners.csv');q=pd.read_csv(H+'infrared-tides-read.csv').set_index('source_id');k=h.source_id.isin(q.index[q.zg>2])&(h.verdict=='tide, open');h.loc[k,'verdict']="partner's light in the infrared tide";h.loc[h.source_id.isin(HOT),'verdict']='dark disc with a hot star in it';h.to_csv(H+'heavy-partners.csv',index=False,lineterminator='\n');print(h.verdict.value_counts().to_dict())
if __name__=='__main__': globals()[{'list':'list_'}.get(sys.argv[1],sys.argv[1])]()
