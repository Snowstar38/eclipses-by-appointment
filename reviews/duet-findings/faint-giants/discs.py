"""Giants crossed by something large that hardly shines: the light of Gaia DR4's giants (wide_giants.py fetch) read on Gaia's own dates.
Steps, from the repository root (python3 reviews/duet-findings/faint-giants/discs.py <step>):
  survey   the median light at conjunction A (partner in front) and B (partner hidden) against the quadratures, a band: discs-survey.csv.gz
  fit      for the giants 0.1 mag or more fainter at A than at B, in both bands: a tide-stretched giant alone (ellc's Roche shape; lobe share, inclination, mass ratio, gravity darkening) on the light outside the two
           conjunctions, and what is missing at each of them: discs.csv
  wise     the same crossings in NEOWISE's 3.4 and 4.6 um, visit by visit, against the tide (discs-wise.csv, read with infrared/neowise.py): columns ir_w1, ir_w2 of discs.csv (share covered) and visits; a star whose dip there is under half the red one is graded tentative
  show     discs.png"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,wide_giants as W;from concurrent.futures import ProcessPoolExecutor;from scipy.optimize import least_squares
H=W.H;FM=1.0361e-7
def load(ids=None):
    return pd.concat([x if ids is None else x[x.source_id.isin(ids)] for x in map(pd.read_parquet,W.shards()[::-1])]).drop_duplicates(['source_id','band','t'])
def places(r):
    e,w=np.nan_to_num(r.eccentricity),np.nan_to_num(r.arg_periastron);return r.t_periastron+936.875,W.phase(e,w,'A'),W.phase(e,w,'B')
def survey():
    d=W.table();O=[]
    for i,q in load(d.index).groupby('source_id'):
        r=d.loc[i];T,A,B=places(r);o=[i]
        for bd in 'gr':
            x=q[q.band==bd];p=((x.t.values-T)/r.period)%1;m=x.mag.values;near=lambda c,h:np.abs((p-c+.5)%1-.5)<h
            a,b,u=near(A,.035),near(B,.035),near((A+B)/2,.06)|near((A+B)/2+.5,.06)
            if min(a.sum(),b.sum(),u.sum())<6 or len(m)<60: o+=[np.nan]*4;continue
            Q=np.median(m[u]);mad=lambda y:1.4826*np.median(np.abs(y-np.median(y)));o+=[np.median(m[a])-Q,np.median(m[b])-Q,mad(m[u]),mad(m[a])]
        O.append(o)
    o=pd.DataFrame(O,columns='source_id A_g B_g sq_g sa_g A_r B_r sq_r sa_r'.split()).set_index('source_id').join(d[['period','eccentricity','k1','k1_error']]);o['fm']=FM*o.k1**3*o.period*(1-o.eccentricity.fillna(0)**2)**1.5
    o.round(4).to_csv(H+'discs-survey.csv.gz',lineterminator='\n',compression=dict(method='gzip',mtime=0));return o
def picked():
    o=pd.read_csv(H+'discs-survey.csv.gz').set_index('source_id');x,g=o.A_r-o.B_r,o.A_g-o.B_g
    return o[(x>.1)&(g>.1)&(g<1.6*x)&(g>.5*x)&(o.sa_r<.4*x+.03)&(o.sq_r<.35*x+.02)&(o.fm>5*FM)&(o.k1>8)&(o.B_r>-.02)&(o.period<1000)].assign(x=x).sort_values('x',ascending=False)
def giant(ph,lobe,inc,q,y,u,n=60):
    """light of a giant alone, 1 at quadrature; ph 0 = the giant in front; q = partner's mass over the giant's"""
    import ellc
    Q=1/q;rl=.49*Q**(2/3)/(.6*Q**(2/3)+np.log(1+Q**(1/3)));g=np.linspace(0,.5,26)
    f=ellc.lc(g+.5,radius_1=max(1e-3,.999*rl*lobe),radius_2=1e-3,sbratio=0,incl=inc,q=q,gdc_1=y,ld_1='lin',ldc_1=u,shape_1='roche',shape_2='sphere',grid_1='default',grid_2='very_sparse',verbose=0)
    p=np.abs((ph+.5)%1-.5);return np.interp(p,g,f/f[13])
def one(a,s0=.08,yg=.55,yr=.42):
    i,r,z=a;T,A,B=places(r);P=r.period;D=[]
    for b,g in z.groupby('band'):
        if b not in 'gr': continue
        g=g.sort_values('t').assign(n=lambda x:np.floor(x.t-.2)).groupby('n').agg(t=('t','mean'),m=('mag','median'));D.append((b,g.t.values.astype(float),g.m.values.astype(float)))
    out=lambda p,s:(np.abs((p+.5)%1-.5)>.05)&(np.abs(p%1-.5)>.05+s)
    def model(x,b,p):
        lobe,inc,q,yg,yr,dT=x[:6];return giant(p,min(lobe,1),inc,10**q,yg if b=='g' else yr,.85 if b=='g' else .72)
    T0=T+B*P
    def res(x,s=s0,full=False):
        R=[]
        for k,(b,t,m) in enumerate(D):
            p=((t-T0)/P-x[5]);f=10**(-.4*(m-np.median(m)))/x[6+k]/model(x,b,p)
            if full: R.append((b,p%1,f));continue
            o=out(p,s);R.append(np.where(o,(f-1)/.03,0))
        return R if full else np.concatenate(R+[[(x[3]-yg)/.15,(x[4]-yr)/.12,(x[2]-.3)/.5]])
    best=None
    for q0 in (-.2,.3,.8):
        x0=[.95,80,q0,yg,yr,0]+[1.1]*len(D)
        try: s=least_squares(res,x0,bounds=([.5,40,-1,.2,.15,-.06]+[.5]*len(D),[1,90,1.5,1,.8,.06]+[2]*len(D)),loss='soft_l1',diff_step=.01,max_nfev=40)
        except Exception as err: print(i,repr(err)[:150],flush=True);continue
        if best is None or s.cost<best.cost: best=s
    if best is None: return None
    x=best.x;o={'source_id':i,'P':P,'lobe':x[0],'inc':x[1],'q':10**x[2],'shift':x[5]}
    for b,p,f in res(x,full=True):
        n=out(p,s0);s=1.4826*np.median(np.abs(f[n]-1));a=np.abs(p-.5)<.03;c=np.abs((p+.5)%1-.5)<.02;o[f's_{b}']=s
        o[f'A_{b}']=1-np.median(f[a]) if a.sum()>3 else np.nan;o[f'B_{b}']=1-np.median(f[c]) if c.sum()>3 else np.nan
        o[f'nA_{b}'],o[f'nB_{b}']=a.sum(),c.sum()
        g=np.linspace(.3,.7,41);h=np.array([np.median(f[np.abs(p-v)<.015]) if (np.abs(p-v)<.015).sum()>2 else np.nan for v in g]);w=1-h>.5*o[f'A_{b}'];o[f'w_{b}']=w.sum()*.01
        if s0==.08 and yg==.55: np.savez(os.path.expanduser(f'~/.cache/duet-ztf-giants/disc-{i}-{b}.npz'),p=p,f=f,m=model(x,b,p))
    return o
def three(a):
    """the fit, and the crossing's depth in red with a wider mask and with stronger gravity darkening"""
    o=one(a)
    if o:
        for n,k in(('A_wide',dict(s0=.12)),('A_dark',dict(yg=.85,yr=.65))):
            v=one(a,**k);o[n]=v['A_r'] if v else np.nan
        o['A_low']=min(o['A_r'],o['A_wide'],o['A_dark'])
    return o
def fit():
    k=picked();d=W.table();z=load(k.index);print(len(k),'picked')
    with ProcessPoolExecutor(4) as ex: O=[o for o in ex.map(three,[(i,d.loc[i],g) for i,g in z.groupby('source_id')]) if o]
    o=pd.DataFrame(O).set_index('source_id').join(k[['k1','k1_error','fm']]).join(d[['ra','dec','g','bp_rp']]);o=o.sort_values('A_r',ascending=False);o['grade']=np.where((o.A_low>.12)&(o.A_g>.1),'solid',np.where(o.A_low>.06,'tentative','tide alone'));o['light']=o.B_r/o.A_r;o.round(4).to_csv(H+'discs.csv',lineterminator='\n');return o
def wise():
    w=pd.read_csv(H+'discs-wise.csv');o=pd.read_csv(H+'discs.csv').set_index('source_id');d=W.table();o['ir_visits']=0
    for i,g in w.groupby('row_id'):
        r,x=d.loc[int(i)],o.loc[int(i)];T,A,B=places(r);p=((g.btjd-T-B*r.period)/r.period-x['shift'])%1;v=np.floor(g.btjd/3)
        for b,c in(('w1mpro','ir_w1'),('w2mpro','ir_w2')):
            k=g[b].notna();e=pd.DataFrame(dict(v=v[k],p=p[k],m=g[b][k])).groupby('v').agg(p=('p','median'),m=('m','median'),n=('m','size'));e=e[e.n>3]
            if len(e)<10: continue
            f=10**(-.4*(e.m-e.m.median()))/giant(e.p.values,min(x.lobe,1),x.inc,x.q,.15,.2);a=(e.p-.5).abs()<.045;h=((e.p+.5)%1-.5).abs()<.03;u=((e.p-.5).abs()>.13)&~h;f=f/f[u].median()
            if a.sum(): o.loc[int(i),c]=f[h].median()-f[a].median() if h.sum() and f[h].median()>1 else 1-f[a].median();o.loc[int(i),'ir_visits']=a.sum()
    o.loc[(o.grade=='solid')&(o[['ir_w1','ir_w2']].max(axis=1)<.5*o.A_r),'grade']='tentative';o.round(4).to_csv(H+'discs.csv',lineterminator='\n');print(o[o.ir_visits>0][['A_g','A_r','ir_w1','ir_w2','ir_visits','grade']].round(3).to_string());print(o.grade.value_counts().to_dict())
NAME={448509553389134848:'NY Cam',3430457002856349952:'BG Gem'}
def show():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    o=pd.read_csv(H+'discs.csv');o=o[o.A_low>.12].sort_values('A_r',ascending=False);n=len(o);fig,ax=plt.subplots((n+3)//4,4,figsize=(15,3.1*((n+3)//4)),sharex=True,squeeze=False)
    for a in ax.flat[n:]: a.axis('off')
    for a,r in zip(ax.flat,o.itertuples()):
        for b,c,dy in(('g','#2a7f4f',0),('r','#b5352c',.55)):
            try: z=np.load(os.path.expanduser(f'~/.cache/duet-ztf-giants/disc-{r.source_id}-{b}.npz'))
            except OSError: continue
            p=(z['p']+.25)%1-.25;j=np.argsort(p);a.plot(p,z['f']*z['m']-dy,'.',c=c,ms=2.5);a.plot(p[j],z['m'][j]-dy,'k-',lw=.9)
        a.set_title(f"{NAME.get(r.source_id,'Gaia '+str(r.source_id))}  {r.P:.1f} d, f(M) {r.fm:.2f}{'' if r.grade=='solid' else ' (tentative)'}",fontsize=9);a.set_ylim(-.35,1.2);a.set_yticks([]);a.spines[['top','right','left']].set_visible(False)
    for a in ax[-1]: a.set_xlabel('phase (0 = giant in front, 0.5 = its partner in front)',fontsize=8)
    fig.suptitle('Giants crossed by something large that hardly shines: ZTF green and red (shifted down), and the tide-stretched giant alone (line)',fontsize=11);fig.tight_layout();fig.savefig(H+'discs.png',dpi=95)
if __name__=='__main__':
    pd.set_option('display.width',250)
    if sys.argv[1]=='survey': o=survey();print(len(o));print(len(picked()))
    if sys.argv[1]=='fit': print(fit().drop(columns=['ra','dec']).round(3).to_string())
    if sys.argv[1]=='wise': wise()
    if sys.argv[1]=='show': show()
