"""Do Gaia's third stars turn the hidden pairs' stretched orbits at gravity's rate?  Three-star runs on Gaia's own wide orbit, with the pair's e sin w from its eclipses' shapes, against the slide of the second eclipse (drift.py, shapes.py first).
Pairs over 5 d whose sign of e sin w is sure and whose slide is seen, or would be if flat.  Free inside their priors: e sin w and the third star's share of the mass (0.33, 30% either way).  "flat" is the least lean that Gaia's tilt allows; "mirror" the same run with e sin w the other way about.
python3 reviews/duet-findings/triples/apsides/turn.py          (2 min, 4 cores) -> turn.csv, turn-output.txt, turn-curves.json
python3 reviews/duet-findings/triples/apsides/turn.py leans    (3 min) the leans once more with Gaia's errors on the wide orbit drawn -> leans-output.txt
python3 reviews/duet-findings/triples/apsides/turn.py dates    (3 min) the control: the wide orbits' dates a third and two thirds of a turn wrong -> dates-output.txt
python3 reviews/duet-findings/triples/apsides/turn.py figure   -> apsides.png"""
from common import *;import json,math,a73_photodyn as A
from concurrent.futures import ProcessPoolExecutor
STEP=15;OFF=dict(R9532=(-34,-12),R7063=(-34,-10),R5670=(6,6),R5526=(6,-12),R5776=(6,8),R9054=(-34,-4),R5598=(6,-12),R5646=(6,2),R9198=(6,-8))
def cross(X,h,t0,second):
    """light-travel-corrected times when the pair lines up"""
    d=X[:,1]-X[:,0];s=-1 if second else 1;i=np.flatnonzero((d[1:,0]*d[:-1,0]<0)&(s*d[1:,2]<0));i=i[(i>1)&(i<len(d)-3)];o=[];v=np.arange(-1,3)
    for j in i:
        c=np.polyfit(v,d[j-1:j+3,0],3);u=.5
        for _ in range(8): u-=np.polyval(c,u)/np.polyval(np.polyder(c),u)
        o.append(t0+(j+u)*h+.5*sum(np.polyval(np.polyfit(v,X[j-1:j+3,q,2],3),u) for q in(0,1))/A.CD)
    return np.array(o)
def run(r,o,es,dO,share,TT):
    """the slide of the second eclipse, minutes, at the dates TT"""
    P1,P3,e3=r.P,o['P3'],o['e3'];M12=1.6;m3=share*M12/(1-share);A.T0R=T0=float((TT.min()+TT.max())/2);w3=math.radians(o['w3']+180);nu=1.5*math.pi-w3;E=2*math.atan2(math.sqrt(1-e3)*math.sin(nu/2),math.sqrt(1+e3)*math.cos(nu/2));Tc=o['Tp']+(E-e3*math.sin(E))*P3/2/math.pi;Tc+=P3*round((T0-Tc)/P3);T1=r.T0+P1*round((T0-r.T0)/P1)
    x,v,m=A.state(np.array([P1,T1,-r.ecosw,-es,89.7,P3,Tc,e3*math.cos(w3),e3*math.sin(w3),o['inc'],dO,m3,M12*.55,M12*.45]),False);h=P1/25;f=A.track(x,v,m,h,int((TT.max()-T0+1.6*P1)/h)+8);b=A.track(x,v,m,-h,int((T0-TT.min()+1.6*P1)/h)+8);X=np.r_[b[0][:0:-1],f[0]];t0=T0-h*(len(b[0])-1);p,s=cross(X,h,t0,False),cross(X,h,t0,True);j=np.searchsorted(p,s);k=(j>0)&(j<len(p));return np.interp(TT,s[k],s[k]-.5*(p[j[k]]+p[j[k]-1]))*1440
def lean(o,dO): i=np.radians(o['inc']);j=np.radians(89.7);return np.degrees(np.arccos(np.clip(np.sin(i)*np.cos(np.radians(dO))*np.sin(j)+np.cos(i)*np.cos(j),-1,1)))
def runs(r,o,TT,dO,s0=1.):
    try: return {(sh,k):run(r,o,s0*r.esinw+k*.04,dO,sh,TT) for sh in(.2,.42) for k in(-1,1)}
    except Exception: return {(sh,k):np.full(len(TT),np.nan) for sh in(.2,.42) for k in(-1,1)}
def solve(r,Y,ER,Q):
    """best chi2, e sin w over its error, share, curve: the runs are straight in both to better than the errors"""
    b=(1e9,0,.33,None)
    for u in np.linspace(-3,3,25):
        w=u*r.esinw_err/.08+.5;a,c=[(1-w)*Q[s,-1]+w*Q[s,1] for s in(.2,.42)]
        for z in np.linspace(-2,2,17):
            s=.33*np.exp(.3*z)
            if s>.62: continue
            m=a+(c-a)*(s-.2)/.22;e=(Y-m)/ER;off=(e/ER).sum()/(1/ER**2).sum();x=((e-off/ER)**2).sum()+u*u+z*z
            if x<b[0]: b=(x,u,s,m+off)
    return b
def pairs():
    a,b=hosts();x=pd.read_csv(H+'drift.csv').set_index('tic').join(pd.read_csv(H+'shapes.csv').set_index('tic').drop(columns='row'),how='inner');o=wide();i=pd.read_csv(H+'inner-orbits.csv').set_index('review_id');T=times();J=[]
    for t,r in x.iterrows():
        r=r.copy()
        if t in o.index: z=o.loc[t];n=z.inclination==z.inclination;O=dict(P3=z.period,Tp=z.t_periastron_btjd,e3=z.eccentricity,w3=z.arg_periastron,inc=z.inclination if n else 90.,tilt_known=bool(n),err=[min(z.t_periastron_error,.15*z.period),z.eccentricity_error,min(z.arg_periastron_error,40),z.inclination_error])
        elif t in b.index and b.period2[t]==b.period2[t]: z=b.loc[t];O=dict(P3=z.period2,Tp=z.t_periastron2+936.875,e3=z.eccentricity2,w3=z.arg_periastron2,inc=90.,tilt_known=False,err=None)
        else: continue
        # Gaia's own velocities of the pair, where they have its stretch to 0.03 and do not contradict the shapes
        g=None
        if t in b.index and t not in o.index: z=b.loc[t];g=(z.eccentricity,z.eccentricity_error,z.arg_periastron,z.arg_periastron_error)
        elif r['row'] in i.index: z=i.loc[r['row']];g=(z.e,z.ee,z.w,z.ew)
        if g:
            w=np.radians(g[2]);y=g[0]*np.sin(w);s=np.hypot(g[1]*np.sin(w),g[0]*np.cos(w)*np.radians(g[3]));r['esinw_gaia'],r['esinw_gaia_err']=y,s
            if s<.03 and abs(y-r.esinw)<3*np.hypot(s,r.esinw_err): p,q=1/s**2,1/r.esinw_err**2;r['esinw'],r['esinw_err']=(p*y+q*r.esinw)/(p+q),(p+q)**-.5
        r['esinw']=np.float64(r.esinw or 1e-6);e1=min(.8,np.hypot(r.ecosw,r.esinw));k=-2/np.pi*r.P*1440*(rate(r.P,O['P3'],e1,O['e3'],.33)+rate_gr(r.P,1.6,e1));r['flat_slide']=k*r.esinw;r['turns_in_yr']=2*np.pi/rate(r.P,O['P3'],e1,O['e3'],.33);r['ratio']=r.slide/r.flat_slide;r['ratio_err']=np.hypot(r.slide_err/r.flat_slide,r.ratio*r.esinw_err/r.esinw)
        if not(r.P>5 and O['P3']>12*r.P and r.snr2>12 and r.esinw_err<.1 and not r.at_edge and (r.other_sign>9 or abs(r.esinw)<.03) and (abs(r.flat_slide)>3*r.slide_err or abs(r.slide)>4*r.slide_err)): continue
        g=T[T.tic==t];d=seconds(g,r.P)
        if len(d)<2 or np.ptp(d[:,1])<200: continue
        r['T0']=kinds(g)[0].btjd.iloc[0];J.append((t,r,d,O))
    return J
def one(a):
    t,r,d,o=a;TT,Y=d[:,1],d[:,2];ER=np.hypot(d[:,3],1.5);g=list(range(0,360,STEP));K=[]
    for dO in g: K.append((lean(o,dO),*solve(r,Y,ER,runs(r,o,TT,dO))))
    f=min(range(len(g)),key=lambda i:K[i][0]);b=min(range(len(g)),key=lambda i:K[i][1]);r2=r.copy();r2['esinw']=-r.esinw;m=solve(r2,Y,ER,runs(r2,o,TT,g[f]))[0];w=1/ER**2;still=(((Y-(Y*w).sum()/w.sum())/ER)**2).sum();ok=[k[0] for k in K if k[1]<K[b][1]+6]
    fine=np.linspace(TT.min(),TT.max(),160);q=K[b];cu=[]
    for i in(f,b):
        q=K[i];R=run(r,o,r.esinw+q[2]*r.esinw_err,g[i],q[3],fine);c=np.interp(TT,fine,R);cu.append((R+(w*(Y-c)).sum()/w.sum()).tolist())
    return dict(tic=t,row=r['row'],pair_d=r.P,wide_d=o['P3'],e_wide=o['e3'],gaia_off_edge_on=abs(o['inc']-90) if o['tilt_known'] else np.nan,epochs=len(d),ecosw=r.ecosw,esinw=r.esinw,esinw_err=r.esinw_err,slide=r.slide,slide_err=r.slide_err,flat_slide=r.flat_slide,ratio=r.ratio,ratio_err=r.ratio_err,flat_turn_yr=r.turns_in_yr,still=still,flat=K[f][1],mirror=m,best=K[b][1],best_lean=K[b][0],lean_from=min(ok),lean_to=max(ok)),dict(t=TT.tolist(),y=Y.tolist(),e=ER.tolist(),fine=fine.tolist(),flat=cu[0],best=cu[1])
def draw(a):
    t,r,d,o,seed=a;o=dict(o);g=np.random.default_rng(seed);n=g.normal(size=4)*(seed>0);o.update(Tp=o['Tp']+n[0]*o['err'][0],e3=float(np.clip(o['e3']+n[1]*o['err'][1],0,.9)),w3=o['w3']+n[2]*o['err'][2],inc=o['inc']+n[3]*o['err'][3]);ER=np.hypot(d[:,3],1.5)
    return [(r['row'],seed,lean(o,q),solve(r,d[:,2],ER,runs(r,o,d[:,1],q))[0]) for q in range(0,360,24)]
def late(a):
    t,r,d,o,f=a;o=dict(o);o['Tp']+=f*o['P3'];ER=np.hypot(d[:,3],1.5);g=sorted(range(0,360,30),key=lambda q:lean(o,q));c=[solve(r,d[:,2],ER,runs(r,o,d[:,1],q))[0] for q in g];return r['row'],f,c[0],min(c)
def figure():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;x=pd.read_csv(H+'turn.csv');c=json.load(open(H+'turn-curves.json'));fig=plt.figure(figsize=(13,7.4));gs=fig.add_gridspec(2,4,height_ratios=[1.35,1]);a=fig.add_subplot(gs[0,:]);y=x[x.gaia_off_edge_on.notna()&(x.ratio_err<.5)];a.axhspan(-9,0,color='#fbe9e0',lw=0);a.axhline(1,color='#2a78d6',lw=1.2);a.axhline(0,color='#999',lw=.8);a.text(45.8,1.05,'flat triple',color='#2a78d6',ha='right',fontsize=10);a.text(45.8,-1.48,'turning backwards',color='#c2410c',ha='right',fontsize=10)
    for r in y.itertuples(): q='#c2410c' if r.ratio<0 else '#2a78d6';a.errorbar(r.gaia_off_edge_on,r.ratio,r.ratio_err,fmt='o',color=q,ms=7,lw=1.2);a.annotate(r.row,(r.gaia_off_edge_on,r.ratio),xytext=OFF.get(r.row,(6,5)),textcoords='offset points',fontsize=8,color='#555') if r.gaia_off_edge_on>3 or r.row in('R5694','R5646','R9438','R6051') else None
    a.set_xlim(-.5,46);a.set_ylim(-1.6,1.9);a.set_xlabel("how far Gaia's wide orbit is from edge-on, degrees (the pair is edge-on, so it leans at least this much)");a.set_ylabel('turning of the pair\'s orbit,\nshare of the flat rate')
    for i,(n,l) in enumerate((('R5694','flat: turns forward'),('R9099','flat: turns forward'),('R5677','leans 42°: turns backward'),('R7063','leans 36°: turns backward'))):
        k=c[n];b=fig.add_subplot(gs[1,i]);yr=lambda t:2014.94+np.array(t)/365.25;m=np.average(k['y'],weights=1/np.array(k['e'])**2);b.plot(yr(k['fine']),np.array(k['flat'])-m,color='#2a78d6',lw=1.4,label='least lean');b.plot(yr(k['fine']),np.array(k['best'])-m,color='#c2410c',lw=1.4,label='best lean');b.errorbar(yr(k['t']),np.array(k['y'])-m,k['e'],fmt='o',color='#222',ms=5);b.set_title(f'{n}, {l}',loc='left',fontsize=10)
        if i==0: b.set_ylabel('second eclipse late, minutes')
        if i==2: b.legend(frameon=False,fontsize=8)
        b.spines[['top','right']].set_visible(False)
    a.spines[['top','right']].set_visible(False);fig.tight_layout();fig.savefig(H+'apsides.png',dpi=110)
if __name__=='__main__':
    c=sys.argv[1] if len(sys.argv)>1 else ''
    if c=='figure': figure();sys.exit()
    J=pairs();L=[];say=lambda *z:(print(*z),L.append(' '.join(map(str,z))))
    if c=='dates':
        J=[j for j in J if j[3]['tilt_known']]
        with ProcessPoolExecutor(4) as p: K=pd.DataFrame(p.map(late,[(*j,f) for f in(0,1/3,2/3) for j in J]),columns='row shift flat best'.split())
        n=sum(len(j[2]) for j in J);say(f'{len(J)} pairs with a known tilt, {n} epochs; leans every 30 deg')
        for f,g in K.groupby('shift'): say(f"dates off by {f:.2f} of a turn: chi2 {g.flat.clip(upper=400).sum():.0f} at the least lean, {g.best.clip(upper=400).sum():.0f} at the best (each pair counted to 400 at most)")
        q=K.pivot(index='row',columns='shift',values='best');q.columns=['on','a','b'];say('pairs better on Gaia\'s date than on both wrong ones:',((q.on<q.a)&(q.on<q.b)).sum(),'; by more than 10:',(q[['a','b']].min(axis=1)-q.on>10).sum(),'; worse by more than 10:',(q.on-q[['a','b']].min(axis=1)>10).sum());open(H+'dates-output.txt','w').write('\n'.join(L)+'\n');sys.exit()
    if c=='leans':
        W='R5677 R7063 R9532 R5725 R5508 R5670 R5526 R5807 R5654 R5600 R5507 R5505 R9439 R5710 R5537'.split();J=[j for j in J if j[1]['row'] in W and j[3]['err']]
        with ProcessPoolExecutor(4) as p: K=pd.DataFrame([k for l in p.map(draw,[(*j,s) for s in range(9) for j in J]) for k in l],columns='row draw lean chi2'.split())
        for n,g in K.groupby('row'):
            f=g.loc[g.groupby('draw').lean.idxmin()];m=g.chi2.min();ok=g[g.chi2<m+6].lean;ok=np.minimum(ok,180-ok);say(f"{n}: {len([j for j in J if j[1]['row']==n][0][2])} epochs; least lean Gaia allows, chi2 {f.chi2.min():.0f} at the best of 9 draws, {f.chi2.median():.0f} in the middle; best of all leans {m:.1f}; leans within 6 of it {ok.min():.0f} to {ok.max():.0f} deg from flat, either way round")
        open(H+'leans-output.txt','w').write('\n'.join(L)+'\n');sys.exit()
    with ProcessPoolExecutor(4) as p: K=list(p.map(one,J))
    x=pd.DataFrame([k[0] for k in K]).sort_values('gaia_off_edge_on');x.round(4).to_csv(H+'turn.csv',index=False,lineterminator='\n');n={k[0]['tic']:k[0]['row'] if isinstance(k[0]['row'],str) else 'TIC %d'%k[0]['tic'] for k in K};json.dump({n[k[0]['tic']]:{a:np.round(b,3).tolist() for a,b in k[1].items()} for k in K},open(H+'turn-curves.json','w'));pd.set_option('display.width',260);say(x.drop(columns=['ecosw','e_wide']).round(2).to_string(index=False))
    for nm,g in(('Gaia within 18 deg of edge-on',x[x.gaia_off_edge_on<18]),('further off',x[x.gaia_off_edge_on>=18]),('tilt unknown',x[x.gaia_off_edge_on.isna()])):
        say(f'\n{nm}: {len(g)} pairs, {g.epochs.sum()} epochs; chi2 with no slide {g.still.sum():.0f}, flattest three stars {g.flat.sum():.0f}, the mirror {g.mirror.sum():.0f}, best lean {g.best.sum():.0f}');q=g[g.ratio_err<.4];s=.3;w=1/(q.ratio_err**2+s*s)
        if len(q): say(f'   {len(q)} with the ratio known to 0.4: weighted mean {(w*q.ratio).sum()/w.sum():.2f} +- {w.sum()**-.5:.2f}, middle {q.ratio.median():.2f}, forward {(q.ratio>0).sum()}, backward {(q.ratio<0).sum()} ({(q.ratio<-3*q.ratio_err).sum()} at 3 sigma)')
    open(H+'turn-output.txt','w').write('\n'.join(L)+'\n')
