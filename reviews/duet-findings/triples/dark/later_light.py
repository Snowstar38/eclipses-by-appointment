"""The hidden pairs far from the ecliptic whose clocks stop in 2021 or before for want of light, timed again on every full-frame cube to sector 111 and set against Gaia's wide orbits.
later_light.py read    cut the cubes (25 min, 8 readers, network) into ~/.cache/duet-later/
later_light.py times   each half sector timed on the star's own folded light: later-times.csv (minutes late on btjd0 + period n; one clock throughout, no QLP and no TGLC in it)
later_light.py fit     straight clock, a round orbit of any period, Gaia's orbit within its errors, and the same on wrong dates: later-fits.csv, later-output.txt
later_light.py weigh   the path each clock shows against the path that the star's light and Gaia's wobble ask of an ordinary triple, and of one with a dark third body: later-paths.csv, later-paths-output.txt"""
import os,sys,re,glob,time,types,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser(os.environ.get('LATER','~/.cache/duet-later/'))
SOUTH=[*range(1,14),*range(27,40),*range(61,70),*range(87,112)];NORTH=[*range(14,27),40,41,*range(47,61),*range(73,87)]
def light_times():
    t=pd.concat([pd.read_csv(H+'../pull/times.csv.gz'),pd.read_csv(H+'times-fainter.csv.gz')]);return t[np.isfinite(t.btjd)]
def stars():
    t=light_times();h=pd.concat([pd.read_csv(H+'../pull/orbits.csv.gz'),pd.read_csv(H+'../pull/orbits-fainter.csv.gz')]);o=pd.read_csv(H+'odds.csv')[['review_id','ra_deg','dec_deg']].merge(pd.read_csv(H+'clock.csv')[['review_id','depth_ppt']],on='review_id',how='left')
    g=t.groupby('tic');h['last']=h.tic.map(g.sector.max());h['err']=h.tic.map(g.err_d.median()*1440);h=h.merge(o,on='review_id');a,d=np.radians(h.ra_deg),np.radians(h.dec_deg);h['beta']=np.degrees(np.arcsin(np.sin(d)*np.cos(.4091)-np.cos(d)*np.sin(.4091)*np.sin(a)))
    h['reach']=h.semi_major_axis/h.parallax*16.6/h.err*np.sqrt(26/h.period_days);return h[(h['last']<=60)&h.period.between(200,2600)&(abs(h.beta)>45)&(h.depth_ppt>20)].sort_values('reach',ascending=False).drop_duplicates('tic')
def _cut(j):
    tic,ra,de,s=j;fn=f'{C}{tic}-{s}.npz'
    if os.path.exists(fn): return 0
    for _ in range(2):
        try:
            z=CL(s,ra,de)
            if z is None: return 0
            np.savez(fn,t=z[0],f=z[1].astype('f4'));return 1
        except Exception as e: r=repr(e)[:60]
    return r
def read():
    global CL
    f=H+'../../timing/cube_retime.py';sys.argv=['x'];g={'__file__':f};exec(open(f).read().split('rows = []')[0],g);CL,FW=g['cube_lc'],g['FW'];os.makedirs(C,exist_ok=True);q=stars();J=[(int(r.tic),r.ra_deg,r.dec_deg,s) for r in q.itertuples() for s in (SOUTH if r.beta<0 else NORTH) if FW.locate(s,r.ra_deg,r.dec_deg)];print(len(q),'stars',len(J),'cutouts',flush=True)
    with ProcessPoolExecutor(8) as p: print(pd.Series([str(x) for x in p.map(_cut,J)]).value_counts().to_dict())
def ephem(t):
    """period and a main eclipse from the times at hand"""
    q=t[(t.second==0)&(t.err_d<3*t.err_d.median())];n,y,w=q.cycle.values,q.btjd.values,1/q.err_d.values
    for _ in range(6): c=np.polyfit(n,y,1,w=w);r=(y-np.polyval(c,n))/q.err_d.values;w=1/q.err_d.values/np.sqrt(1+(r/3)**2)
    k=round(np.median(n));return c[0],np.polyval(c,k)
def star(a):
    tic,P,T0=a;S=[];nb=int(np.clip(P*1440/18,60,600));half=min(.75*P,.8);sg=[]
    for f in glob.glob(f'{C}{tic}-*.npz'):
        s=int(re.search(r'-(\d+)\.npz',f)[1]);z=np.load(f);t,y=z['t'],z['f'].astype(float);o=np.argsort(t);t,y=t[o],y[o]
        if len(t)>5000: k=len(t)//3*3;t,y=t[:k].reshape(-1,3).mean(1),y[:k].reshape(-1,3).mean(1)
        if len(t)<200: continue
        u=[v for v in np.arange(t[0],t[-1]+.3,.2) if (abs(t-v)<half).sum()>20];b=np.interp(t,u,[np.percentile(y[abs(t-v)<half],65) for v in u]);y=y/b-1;d=np.diff(y);m0=1.4826*np.median(abs(d-np.median(d)))/2**.5;ok=(y<6*m0+.02)&(y>-.7);c=np.argmax(np.diff(t))
        for h in(0,1):
            m=((np.arange(len(t))<=c)==(h==0))&ok
            if m.sum()>100: S.append((s,h,t[m],y[m]));sg.append(m0)
    if len(S)<4: return tic,None
    I=sorted(range(len(S)),key=lambda i:S[i][0]*2+S[i][1]);S=[S[i] for i in I];sg=np.array(sg)[I];ph=np.arange(-nb,2*nb)/nb+.5/nb;gr=np.arange(-60,60.1,1.)/1440
    def shape(sh,gn):
        x=np.concatenate([((t-T0-d)/P)%1 for(_,_,t,_),d in zip(S,sh)]);y=np.concatenate([f/a for(_,_,_,f),a in zip(S,gn)]);w=np.concatenate([np.full(len(v[2]),a/s) for v,a,s in zip(S,gn,sg)]);j=(x*nb).astype(int);m=np.zeros(nb);o=np.argsort(j,kind='stable');e=np.r_[0,np.cumsum(np.bincount(j,minlength=nb))]
        for i in range(nb):
            q=o[e[i]:e[i+1]]
            if len(q): v=y[q];med=np.median(v);k=abs(v-med)<=4*1.48*np.median(abs(v-med))+1e-9;m[i]=(v[k]*w[q][k]**2).sum()/(w[q][k]**2).sum()
        return m
    def tm(t,f,m,fine=True):
        mm=np.r_[m,m,m];b=[];y=f-f.mean();x0=((t-T0)/P)%1
        for d in gr: q=np.interp((x0-d/P)%1,ph,mm);q=q-q.mean();a=(q@y)/(q@q);r=y-a*q;b.append((r,a))
        s=1.48*np.median(abs(b[len(b)//2][0]));z=np.array([np.minimum(r*r,16*s*s).sum() for r,_ in b]);j=int(np.clip(z.argmin(),4,len(gr)-5));c=np.polyfit(gr[j-4:j+5]-gr[j],z[j-4:j+5],2);return gr[j]+(np.clip(-c[1]/2/c[0],-.004,.004) if c[0]>0 else 0),b[j][1]
    sh=np.zeros(len(S));gn=np.ones(len(S))
    for _ in range(4): m=shape(sh,np.clip(gn,.2,5));sh,gn=np.array([tm(t,f,m) for _,_,t,f in S]).T;sh=sh-np.median(sh)*(_<3)
    g=np.random.default_rng(0);O=[]
    for(s,h,t,f),d,a in zip(S,sh,gn):
        n=np.floor((t-T0)/P*2+.25).astype(int);I=[np.flatnonzero(n==u) for u in np.unique(n)];e=np.std([tm(t[q],f[q],m)[0] for q in(np.concatenate([I[i] for i in g.integers(0,len(I),len(I))]) for _ in range(10))]);O.append((tic,round(P,8),round(T0,5),s,h,round(t.mean(),3),round(d*1440,2),round(e*1440,2),round(a,3)))
    return tic,O
def times():
    q=stars();t=light_times();J=[(int(k),*ephem(t[t.tic==k])) for k in q.tic if len(glob.glob(f'{C}{k}-*.npz'))>1]
    if len(sys.argv)>2: J=[j for j in J if str(j[0]) in sys.argv[2:]]
    with ProcessPoolExecutor(4) as p: R=[x for _,o in p.map(star,J,chunksize=1) if o for x in o]
    d=pd.DataFrame(R,columns='tic period btjd0 sector half t late err gain'.split());d.to_csv(H+'later-times.csv' if len(sys.argv)<3 else '/tmp/later-try.csv',index=False);print(d.tic.nunique(),'stars',len(d),'half sectors')
def kep(t,P,Tp,e):
    m=2*np.pi*(((t-Tp)/P+.5)%1-.5);E=m+e*np.sin(m)
    for _ in range(60): E=E-(E-e*np.sin(E)-m)/(1-e*np.cos(E))
    return m,E,2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def one(a):
    r,x=a;x=x[(x.err<5)&x.gain.between(.25,8)&(x.late.abs()<58)]
    ep=1+int((np.diff(np.sort(x.t))>45).sum());O=dict(review_id=r.review_id,tic=int(r.tic),pair_d=r.period_days,gaia_d=r.period,gaia_err=r.period_error,times=len(x),visits=ep)
    if len(x)<7 or ep<4 or not np.isfinite([r.arg_periastron,r.arg_periastron_error,r.t_periastron_error,r.inclination,r.eccentricity_error]).all(): return O
    t,y=x.t.values,x.late.values;e=np.hypot(x.err.values,.8);Z=np.c_[np.ones(len(t)),(t-3000)/1000]
    def lin(X): A=X/e[:,None];c=np.linalg.lstsq(A,y/e,rcond=None)[0];return y/e-A@c,c,A
    def cost(u): return (9*np.log1p(u*u/9)).sum()      # a stray visit counts for little
    def rob(X):
        w=np.ones(len(t))
        for _ in range(12): A=X/e[:,None];c=np.linalg.lstsq(A*w[:,None],y/e*w,rcond=None)[0];u=y/e-A@c;w=1/np.sqrt(1+u*u/9)
        return u,c,A*w[:,None]
    O['straight']=cost(rob(Z)[0]);G=np.geomspace(150,6000,900);q=np.array([cost(rob(np.c_[Z,np.cos(2*np.pi*t/P),np.sin(2*np.pi*t/P)])[0]) for P in G]);j=q.argmin();k=G[q<q[j]+4];O.update(round=q[j],round_d=G[j],round_lo=k.min(),round_hi=k.max())
    s=np.array([r.period_error,r.t_periastron_error,max(r.eccentricity_error,.005),np.radians(r.arg_periastron_error)]);x0=np.array([r.period,r.t_periastron_btjd,r.eccentricity,np.radians(r.arg_periastron)]);rho=.95 if r.eccentricity<.2 else .85;V=np.eye(5);V[1,3]=V[3,1]=rho;W=np.linalg.cholesky(np.linalg.inv(V)).T;au=8.3168*np.sin(np.radians(r.inclination));sg=[1,-1]
    def model(z,sh):
        P,Tp,ec,w=x0+z[:4]*s;ec=np.clip(ec,0,.95);m,E,v=kep(t,P,Tp+sh*P,ec);L=((np.cos(E)-ec)*np.sin(w)+np.sqrt(1-ec*ec)*np.sin(E)*np.cos(w))*au
        pull=.1592*r.period_days**2/P*(1-ec*ec)**-1.5*1440*(v-m+ec*np.sin(v))*np.clip(.35+.12*z[4],0,.8);return L,pull      # the third star's pull on a flat triple, its share of the mass .35 +- .12
    def best(sh,n):
        def res(z):
            nonlocal y;L,p=model(z,sh);y0=y;y=y0-p;u=rob(np.c_[Z,L])[0];y=y0;return np.r_[np.sign(u)*np.sqrt(9*np.log1p(u*u/9)),W@z]
        return min((least_squares(res,z0,max_nfev=60) for z0 in np.r_[np.zeros((1,5)),np.random.default_rng(1).normal(size=(n,5))]),key=lambda b:b.cost)
    b=best(0,7);O['gaia']=2*b.cost;O['terms']=((W@b.x)**2).sum();c1=[2*best(h,4).cost for h in(.25,.37)];O['wrong_date']=min(c1);O['wrong_quarter']=c1[0]
    def path(z):
        nonlocal y;L,p=model(z,0);y0=y;y=y0-p;u,c,A=rob(np.c_[Z,L]);y=y0;return c[2],np.linalg.inv(A.T@A)[2,2]
    Lb,pb=model(b.x,0);y0=y;y=y0-pb;ub,cb,Ab=rob(np.c_[Z,Lb,Z[:,1]**2]);y=y0;U=(365.25/1000)**2;O.update(bend=cb[3]*U,bend_err=U*(np.linalg.pinv(Ab.T@Ab)[3,3]*max(1,cost(ub)/max(len(t)-4,1)))**.5)      # what a further star would leave: min/yr^2
    c,v=path(b.x);d=[path(z)[0] for z in np.random.default_rng(2).multivariate_normal(b.x,np.linalg.pinv(b.jac.T@b.jac),150)];O.update(path_au=c,path_err=np.hypot(np.std(d),v**.5*max(1,(2*b.cost/len(t))**.5)),fit_d=x0[0]+b.x[0]*s[0],fit_tp=x0[1]+b.x[1]*s[1],fit_e=float(np.clip(x0[2]+b.x[2]*s[2],0,.95)),fit_w=x0[3]+b.x[3]*s[3],pull_min=np.ptp(model(b.x*0,0)[1]),swing_min=np.ptp(model(b.x,0)[0]*c),gaia_au=r.semi_major_axis/r.parallax);return O
def fit():
    q=stars();d=pd.read_csv(H+'later-times.csv' if len(sys.argv)<3 else sys.argv[2]);g=dict(list(d.groupby('tic')));J=[(types.SimpleNamespace(**r._asdict()),g[r.tic]) for r in q.itertuples() if r.tic in g]
    with ProcessPoolExecutor(4) as p: o=pd.DataFrame(list(p.map(one,J)))
    dof=o.times-3;ok=o.gaia.notna();o['reading']=np.where(~ok,'too few visits','open');gain=o.straight-o.gaia
    o.loc[ok&(o.straight/(o.times-2)<1.6)&(gain<12),'reading']='steady';o.loc[ok&(gain>25)&(o.gaia<2.5*dof+6)&(o.wrong_date-o.gaia>10),'reading']='follows Gaia';o.loc[ok&(gain<.5*(o.straight-o['round']))&(o.straight-o['round']>40)&(o.gaia>4*dof),'reading']='another clock';o.loc[ok&(o.gaia-o['round']>20)&((o.round_lo>1.1*o.fit_d)|(o.round_hi<.9*o.fit_d))&(o.straight-o['round']>40),'reading']='another clock'
    k=(o.reading.isin(['follows Gaia','steady']))&(o.visits>=5)&(o.bend_err<.3)&(o.pull_min<3);B=o[k];ben='a steady bend beside Gaia\'s orbit, %d clocks of five visits or more: scatter %.2f of the errors, middle error %.2f min/yr^2, past 3 errors: %s'%(len(B),1.4826*(B.bend/B.bend_err).abs().median(),B.bend_err.median(),', '.join('%s %.2f +- %.2f'%v for v in B[(B.bend/B.bend_err).abs()>3][['review_id','bend','bend_err']].values) or 'none')
    if len(sys.argv)<3: o.round(3).to_csv(H+'later-fits.csv',index=False)
    pd.set_option('display.width',300);L=[o.reading.value_counts().to_string(),ben];x=o[ok]
    L.append('Gaia\'s date against one a quarter turn off (either sign of the swing allowed), stars that gain over 25: right date better by 10 in %d, wrong date better by 10 in %d'%(((x.straight-x[['gaia','wrong_quarter']].min(axis=1)>25)&(x.wrong_quarter-x.gaia>10)).sum(),((x.straight-x[['gaia','wrong_quarter']].min(axis=1)>25)&(x.gaia-x.wrong_quarter>10)).sum()))
    z=x[(x.straight-x['round']>40)&(x['round']<2.5*(x.times-5)+6)];L.append('stars whose clock fits a round orbit of its own choice: %d; its period within 15%% of Gaia\'s in %d'%(len(z),(abs(np.log(z.round_d/z.gaia_d))<.14).sum()));L.append(o.drop(columns=['fit_tp','fit_e','fit_w']).sort_values(['reading','straight'],ascending=[True,False]).round(2).to_string(index=False));open(H+'later-output.txt','w').write('\n\n'.join(L)+'\n') if len(sys.argv)<3 else print('\n\n'.join(L))
def weigh():
    """odds.py's made-up triples (a third star that shines as it weighs; a dark one), held to the star's light, colour and wobble as there; each foretells the pair's own path, which the clock then measures"""
    sys.path.insert(0,H);import odds as O
    f=pd.read_csv(H+'later-fits.csv').set_index('review_id');d=O.table().sort_values('significance',ascending=False).drop_duplicates('review_id').set_index('review_id',drop=False);B={'lit':O.lib(False),'dark':O.lib(True)};R=[]
    for i,x in f[f.path_err.notna()].iterrows():
        if i not in d.index: continue
        r=d.loc[i];o=dict(review_id=i,tic=int(x.tic),reading=x.reading,times=x.times,MG=r.MG0,path_au=abs(x.path_au),path_err=x.path_err)
        for n,L in B.items():
            w,l,s=O.weigh(L,r)
            if w.sum()<30 or not (w*l).sum()>0: continue
            m3,mp=L['m3'][s],L['mp'][s];p=(m3+mp)**(1/3)*(r.period/365.25)**(2/3)*m3/(m3+mp);u=w*l;k=np.argsort(p);cs=np.cumsum(u[k]);q=np.interp(np.array([.16,.5,.84])*cs[-1],cs,p[k]);e=np.hypot(x.path_err,.03*p);v=u*np.exp(-.5*((p-abs(x.path_au))/e)**2)/e;o.update({n+'_path':q[1],n+'_lo':q[0],n+'_hi':q[2],n+'_like':v.sum()/w.sum(),n+'_before':u.sum()/w.sum()})
            if v.sum()>0: a=lambda y:(v*y).sum()/v.sum();o.update({n+'_m3':a(m3),n+'_m3_err':a(m3**2)**.5 and max(a(m3**2)-a(m3)**2,0)**.5,n+'_pair':a(mp),n+'_light':1-a(L['pair'][s])})
        R.append(o)
    o=pd.DataFrame(R);o['odds_before']=o.dark_before/o.lit_before;o['odds']=o.dark_like/o.lit_like;o=o.drop(columns=[c for c in o if c.endswith(('_like','_before')) and c!='odds_before']);o.round(3).to_csv(H+'later-paths.csv',index=False)
    pd.set_option('display.width',300);y=o[(o.reading=='follows Gaia')&(o.path_au>4*o.path_err)&o.lit_path.notna()];z=np.log(y.path_au/y.lit_path);e=np.hypot(y.path_err/y.path_au,(y.lit_hi-y.lit_lo)/2/y.lit_path)
    L=['%d clocks that follow Gaia, path known to 4 errors: middle of path seen over path foretold for ordinary stars %.2f, scatter %.0f%% (half of them within), %.2f of the errors'%(len(y),np.exp(z.median()),100*(np.exp(1.4826*abs(z-z.median()).median())-1),1.4826*(abs(z)/e).median())]
    k=o[o.lit_path.notna()&(o.path_au+3*o.path_err<.6*o.lit_lo)];L.append('pairs that move far less than any ordinary triple would ask (path + 3 errors under 0.6 of the least): '+', '.join('%s %.2f +- %.2f for %.2f'%v for v in zip(k.review_id,k.path_au,k.path_err,k.lit_path)))
    L.append(o.sort_values(['reading','odds'],ascending=[True,False]).round(2).to_string(index=False));open(H+'later-paths-output.txt','w').write('\n\n'.join(L)+'\n')
if __name__=='__main__': {'read':read,'times':times,'fit':fit,'weigh':weigh}[sys.argv[1]]()
