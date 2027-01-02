"""Were the giants beside white dwarfs fed, and by which dying stars?  Spread of up-and-down speed W (a clock: old stars move faster) of giants with a white dwarf beside them against ordinary giants of the same weight and place, by period; the two kinds of white dwarf, told apart in the true mass function; and Gaia's giant weights held against the line that the lighter kind must keep.
python3 fed_giants.py [1] [2] [3] > part.txt   (parts run side by side, each under a minute; fed-output.txt is all three, fed.svg from part 1)   numpy, pandas
motions.csv.gz: the house's DR4 export of space motions, FLAME weights (m_rvs from the RVS spectra, m_xp from the XP ones) and RVS metals of share.py's 62,713 giants."""
import os,sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);import share as S
g=S.pick(.25).merge(pd.read_csv(H+'motions.csv.gz'),on='source_id').reset_index(drop=True);rng=np.random.default_rng(1)
# the chance that a giant's partner is a white dwarf: its cell's share and where its log f stands
def chances():
    t,R=S.table(S.pick(.25),n=0);p=np.where(g.e>=.5,0.,np.nan)
    for r in t.itertuples():
        mu,_,s,T=R[(r.P_from,r.P_to)];m=(g.period.between(r.P_from,r.P_to)&(g.e>=r.e_from)&(g.e<r.e_to)).values;_,_,w,k=S.fit(S.hist(g.x[m]),T,mu,s,False);B=T*np.exp(k*(S.c+1));B/=B.sum();G=np.exp(-.5*((S.c-mu)/s)**2);G/=G.sum();i=np.clip(((g.x[m]+3)/.1).astype(int),0,len(S.c)-1);p[m]=w*G[i]/(w*G[i]+(1-w)*B[i])
    return p
g['p']=chances()
# mass function from velocities and from the sky together, the sky's with the zero point of ../../gaia-errors/orbits-sizes
px=g.parallax+.054;fa=(g.semi_major_axis/px)**3/(g.period/365.25)**2;ea=3*np.sqrt((g.semi_major_axis_error/g.semi_major_axis)**2+(g.parallax_error**2+1e-4)/px**2);ev=g.f_e/g.f;g['ef']=1/np.sqrt(1/ev**2+1/ea**2);g['F']=np.exp((np.log(g.f)/ev**2+np.log(fa)/ea**2)*g.ef**2)
def partner(f,M):
    m=.5+0*f
    for _ in range(60): m=(f*(M+m)**2)**(1/3)
    return m
g['m2']=partner(g.F,g.m_rvs);mm=np.linspace(.15,.9,6000);line=lambda P:np.interp(P,1.3e5*mm**6.25/(1+4*mm**4)**1.5,mm)   # Rappaport et al. 1995
def width(w,nu=6):
    w=np.asarray(w,float);s=(w*w).mean()
    for _ in range(50): s=((nu+1)/(nu+w*w/s)*w*w).mean()
    return np.sqrt(s)
GS=width(np.random.default_rng(0).normal(size=200000));sp=lambda w:width(w)/GS;er=lambda w:np.std([sp(rng.choice(w,len(w))) for _ in range(40)])
for c in'UVW': g[c]-=g[c].median()
d=1/px;cb=np.cos(np.radians(g.b));g['Y']=d*cb*np.sin(np.radians(g.l));g['R']=np.hypot(8.2-d*cb*np.cos(np.radians(g.l)),g.Y);g['h']=abs(g.z)
c0=g[(g.e>.4)&g.period.between(300,3000)].reset_index(drop=True)          # ordinary giants: stretched orbits, where white dwarfs are few
def like(z,height=True,col='m_rvs',pool=None):                            # four of them nearest each star in weight, distance from the centre, direction and, if asked, height
    pool=c0 if pool is None else pool;F=lambda q:np.c_[np.log(q[col])/.08,np.log(q.R)/.1,q.Y/.8,np.log(q.h+.1)/(.25 if height else 1e9)];A=F(pool);z=z if len(z)<2000 else z.sample(2000,random_state=1);return pool.iloc[np.array([np.argpartition(((A-q)**2).sum(1),4)[:4] for q in F(z)]).ravel()]
def kinds2(W,p,nu=6):                                                     # widths of white-dwarf giants and of the rest, each star counted by its chance
    t=lambda s:(1+(W/s)**2/nu)**(-(nu+1)/2)/s;a,b=25*GS,16*GS
    for _ in range(150): r=p*t(a);r=r/(r+(1-p)*t(b));u=(nu+1)/(nu+(W/a)**2);a=np.sqrt((r*u*W*W).sum()/r.sum());u=(nu+1)/(nu+(W/b)**2);b=np.sqrt(((1-r)*u*W*W).sum()/(1-r).sum())
    return a/GS,b/GS
PB=[250,350,450,550,650,750,850,950,1050,1150,1300,1500,1800,2300]
def part1():
    z0=g[(g.p>=0)&g.m_rvs.between(.9,2.8)];fig=[];print('1  spread of W (km/s) beside white dwarfs, e < 0.14, by period; the rest at the same periods; ordinary giants like for like (weight, place, height; then without height); ratio to the first; metals of giants with a chance over 0.6')
    for a,b in zip(PB[:-1],PB[1:]):
        z=z0[z0.period.between(a,b)&(z0.e<.14)];W,p=z.W.values,z.p.values;x,y=kinds2(W,p);e=np.std([kinds2(W[i],p[i]) for i in(rng.integers(0,len(W),len(W)) for _ in range(40))],0);q=z[z.p>.6] if (z.p>.6).sum()>100 else z[z.p>z.p.quantile(.6)];l=like(q);o,n=sp(l.W),sp(like(q,False).W);ex=er(l.W.values[::4]);r=x/o;fig.append((a,b,r,r*np.hypot(e[0]/x,ex/o)));print(f'   {a}-{b}: {len(z)} giants, {p.sum():.0f} white dwarfs | {x:.1f}+-{e[0]:.1f} | rest {y:.1f}+-{e[1]:.1f} | like {o:.1f}, {n:.1f} | ratio {r:.2f}+-{fig[-1][3]:.2f} | [M/H] {q.mh.median():.2f}, like {l.mh.median():.2f}')
    print('\n   the same by stretch: ratio (white dwarfs)');EB=(0,.06,.14,.22,.3,.4)
    for a,b in((500,700),(700,900),(900,1100),(1100,1350),(1350,1700)):
        o=[]
        for u,v in zip(EB[:-1],EB[1:]):
            z=z0[z0.period.between(a,b)&z0.e.between(u,v)]
            if z.p.sum()<250: o.append('--');continue
            W,p=z.W.values,z.p.values;x=kinds2(W,p)[0];e=np.std([kinds2(W[i],p[i])[0] for i in(rng.integers(0,len(W),len(W)) for _ in range(25))]);q=z[z.p>.6] if (z.p>.6).sum()>100 else z[z.p>z.p.quantile(.7)];n=sp(like(q).W);o.append(f'{x/n:.2f}+-{e/n:.2f} ({p.sum():.0f})')
        print(f'   {a}-{b}, e {EB}: '+'  '.join(o))
    print('\n   the other two directions, e < 0.14, chance over 0.6: spread of U against like for like; mean lag V behind the Sun\'s circle, both')
    for a,b in((350,550),(550,750),(750,950),(950,1150),(1150,1400),(1400,2000)): q=z0[z0.period.between(a,b)&(z0.e<.14)&(z0.p>.6)];l=like(q);print(f'   {a}-{b}: U {sp(q.U):.1f} {sp(l.U):.1f} ratio {sp(q.U)/sp(l.U):.2f}+-{er(q.U.values)/sp(l.U):.2f} | V {q.V.mean():.1f}+-{q.V.std()/len(q)**.5:.1f} {l.V.mean():.1f}')
    print('\n   does a round orbit alone do it? e < 0.14, 350-1,100 d, partners far above the white dwarfs (chance under 0.03, f over 0.08)');q=z0[z0.period.between(350,1100)&(z0.e<.14)&(z0.p<.03)&(z0.F>.08)];l=like(q);print(f'   {len(q)} giants {sp(q.W):.1f}+-{er(q.W.values):.1f}, like for like {sp(l.W):.1f}')
    print('   with the XP weights in place of the RVS ones, e < 0.14, chance over 0.6:','  '.join(f'{a}-{b} {sp(q.W)/sp(like(q,col="m_xp").W):.2f}' for a,b in((450,700),(700,950),(950,1150),(1150,1400),(1400,2000)) for q in[z0[z0.period.between(a,b)&(z0.e<.14)&(z0.p>.6)]]))
    X=lambda P:80+640*np.log(P/250)/np.log(9.2);Y=lambda r:400-(r-.6)*290;s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 480" font-family="sans-serif"><rect width="780" height="480" fill="white"/><text x="80" y="28" font-size="17" font-weight="bold">Giants beside white dwarfs move like older stars, up to orbits of about 1,100 days</text><text x="80" y="48" font-size="13" fill="#555">Their spread of up-and-down speed over that of ordinary giants of the same weight and place</text>',f'<line x1="80" x2="740" y1="{Y(1):.1f}" y2="{Y(1):.1f}" stroke="#898781" stroke-width="1.5"/><text x="90" y="{Y(1)+17:.0f}" font-size="13" fill="#555">no older than their weight says</text>',f'<rect x="{X(1072):.1f}" y="70" width="{X(1100)-X(1072):.1f}" height="330" fill="#eb6834" opacity=".35"/><text x="{X(1120):.0f}" y="84" font-size="13" fill="#b34514">widest orbit that a giant</text><text x="{X(1120):.0f}" y="101" font-size="13" fill="#b34514">can fill before its helium lights</text>']
    for a,b,r,e in fig: x=X(np.sqrt(a*b));s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{Y(r-e):.1f}" y2="{Y(r+e):.1f}" stroke="#2a78d6" stroke-width="2"/><circle cx="{x:.1f}" cy="{Y(r):.1f}" r="5" fill="#2a78d6"/>')
    for v in(250,500,1000,2000): s.append(f'<text x="{X(v):.0f}" y="422" font-size="13" text-anchor="middle">{v:,}</text>')
    for v in(.6,.8,1,1.2,1.4,1.6): s.append(f'<text x="70" y="{Y(v)+4:.0f}" font-size="13" text-anchor="end">{v:.1f}</text>')
    s.append('<text x="400" y="452" font-size="14" text-anchor="middle">Orbit, days</text></svg>');open(H+'fed.svg','w').write('\n'.join(s))
def part2():
    print('\n2  spread of W by the partner\'s weight (true mass function, FLAME\'s RVS weight for the giant), e < 0.15; in brackets ordinary giants like for like; metals');E=[.3,.35,.39,.43,.47,.51,.55,.6,.66,.74,.86,1.1]
    for a,b in((400,1000),(1200,2500)):
        for u,v in((.9,1.5),(1.5,2.6)):
            r=g[g.period.between(a,b)&(g.e<.15)&(g.ef<.15)&g.m_rvs.between(u,v)];print(f'   {a}-{b} d, giants of {u}-{v}: '+'  '.join(f'{x}-{y} {len(z)} {sp(z.W):.1f}+-{er(z.W.values):.1f} ({sp(like(z).W):.1f}) {z.mh.median():.2f}' for x,y in zip(E[:-1],E[1:]) for z in[r[r.m2.between(x,y)]] if len(z)>50))
def nm(f,x0,st):
    n=len(x0);X=[np.array(x0,float)]+[np.array(x0,float)+np.eye(n)[i]*st[i] for i in range(n)];F=[f(x) for x in X]
    for _ in range(900):
        o=np.argsort(F);X=[X[i] for i in o];F=[F[i] for i in o]
        if F[-1]-F[0]<1e-3: break
        c=np.mean(X[:-1],0);r=2*c-X[-1];fr=f(r)
        if fr<F[0]: e=3*c-2*X[-1];fe=f(e);X[-1],F[-1]=(e,fe) if fe<fr else (r,fr)
        elif fr<F[-2]: X[-1],F[-1]=r,fr
        else:
            k=c+.5*((r if fr<F[-1] else X[-1])-c);fk=f(k)
            if fk<min(fr,F[-1]): X[-1],F[-1]=k,fk
            else: X=[X[0]]+[X[0]+.5*(x-X[0]) for x in X[1:]];F=[F[0]]+[f(x) for x in X[1:]]
    return X[int(np.argmin(F))],min(F)
bb=np.arange(-2.6,.01,.05);bc=(bb[1:]+bb[:-1])/2
def ground(z,y): h=np.histogram(np.log10(z.F),bb)[0]+.2;k=np.exp(-.5*(np.arange(-5,6)/2)**2);h=np.convolve(np.r_[[h[0]]*5,h,[h[-1]]*5],k,'valid');return np.interp(y,bc,h/h.sum()/.05)
def model(col,lo,hi,P0=400,P1=1000,shift=0,seed=None,x0=(0,1,.58,-.9,0,.3),hold=None,one=False):
    """log f of round orbits = lighter kind on the line + heavier kind of one weight + ordinary partners (e > 0.45, same periods and giants).  Giant = 1.5 * 10^A * (FLAME/1.5)^k, with a scatter."""
    q=g[(g.ef<.12)&g.period.between(P0,P1)&g.F.between(10**-2.6,1)];r=q[(q.e<.12)&q[col].between(lo,hi)];o=q[(q.e>.45)&q[col].between(lo*.85,hi*1.15)]
    if seed is not None: r,o=r.sample(frac=1,replace=True,random_state=seed),o.sample(frac=1,replace=True,random_state=seed)
    y,P,l,ye,mh=np.log10(r.F.values),r.period.values,np.log10(r[col].values/1.5),r.ef.values/2.3026,line(r.period.values)+shift;B=np.zeros(len(r))
    for a,b in zip(np.arange(P0,P1,150),np.r_[np.arange(P0,P1,150)[1:],P1+1]): m=(P>=a)&(P<b);B[m]=ground(o[o.period.between(a,b)],y[m])
    def L(x):
        if hold is not None: x=np.r_[hold[:2],x[0],hold[3],x[1:]]
        A,k,mc,ls,u,v=x;M=1.5*10**(A+k*l);s=10**ls
        if not(.5<mc<.75 and .02<s<.4): return 1e9
        w=np.exp([-30 if one else u,v,0]);w/=w.sum();t=w[2]*B
        for w_,m in((w[0],mh),(w[1],mc+0*mh)): mu=3*np.log10(m)-2*np.log10(M+m);sg=np.sqrt(ye**2+(2*M/(M+m)*s)**2+(.02*(1.3/m-.87/(M+m)))**2);t=t+w_*np.exp(-.5*((y-mu)/sg)**2)/sg/2.5066
        return -np.log(t).sum()
    if hold is not None: x0=x0[2:3]+x0[4:] if isinstance(x0,tuple) else x0
    x,F=nm(L,x0,(.05,-.2,.03,.1,.3,-.3) if hold is None else (.03,.3,-.3));w=np.exp([-30 if one else x[-2],x[-1],0]);return x,F,w/w.sum(),len(r)
def part3():
    print('\n3  centre of log f of the pile by FLAME\'s weight, e < 0.14: slope against log(giant + 0.55), which is -2 if the weights are right');M=[.8,1,1.1,1.2,1.3,1.4,1.5,1.6,1.7,1.8,1.9,2,2.2,2.4,2.6]
    for col in('m_rvs','m_xp'):
        for a,b in((500,800),(800,1100),(1100,1500)):
            q=g[g.period.between(a,b)];o=[]
            for u,v in zip(M[:-1],M[1:]):
                z=q[q[col].between(u,v)&(q.e<.14)];T=S.shape(q.x[(q.e>.5)&q[col].between(u*.75,v*1.25)])
                if len(z)>80: h=S.hist(z.x);o.append((z[col].median(),S.fit(h,T,-1.5,.2,True)[0],max(.01,np.std([S.fit(rng.multinomial(int(h.sum()),h/h.sum()).astype(float),T,-1.5,.2,True,120)[0] for _ in range(20)]))))
            o=np.array(o);c,V=np.polyfit(np.log10(o[:,0]+.55),o[:,1],1,w=1/o[:,2],cov='unscaled');print(f'   {col} {a}-{b}: {c[0]:.2f}+-{V[0,0]**.5:.2f}')
    print('   the lighter kind held to its line, 400-1,000 d, e < 0.12; giant = a (FLAME/1.5)^k')
    for col in('m_rvs','m_xp'):
        for sh in((-.015,0,.015) if col=='m_rvs' else (0,)):
            x,F,w,n=model(col,.8,3.,shift=sh);e=np.std([model(col,.8,3.,shift=sh,seed=s,x0=x)[0] for s in range(12)],0) if sh==0 else 0*x;y=model(col,.8,3.,shift=sh,one=True);print(f'   {col}, line moved {sh:+.3f}: {n} giants, a {1.5*10**x[0]:.2f}+-{1.5*10**x[0]*2.3*e[0]:.2f}, k {x[1]:.2f}+-{e[1]:.2f}, scatter {100*(10**10**x[3]-1):.0f}%, heavier kind {x[2]:.3f}+-{e[2]:.3f}; lighter {w[0]:.2f}, heavier {w[1]:.2f}, ordinary {w[2]:.2f}; one kind alone is worse by 2dlnL {2*(y[1]-F):.0f}')
            if sh==0 and col=='m_rvs': X=x
    print('   share of each kind with those giant weights held, by period (one fit each)')
    for a,b in((400,550),(550,700),(700,850),(850,1000),(1000,1150),(1150,1350),(1350,1700)): x,F,w,n=model('m_rvs',.8,3.,a,b,hold=X);e=np.std([model('m_rvs',.8,3.,a,b,hold=X,seed=s,x0=x)[2] for s in range(15)],0);print(f'   {a}-{b}: {n} giants, lighter {w[0]:.2f}+-{e[0]:.2f}, heavier {w[1]:.2f}+-{e[1]:.2f} at {x[0]:.3f}')
if __name__=='__main__':
    for k in sys.argv[1:] or '123': {'1':part1,'2':part2,'3':part3}[k]()
