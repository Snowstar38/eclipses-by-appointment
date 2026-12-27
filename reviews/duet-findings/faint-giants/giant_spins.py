"""How giants on stretched orbits turn: the wave of their spots in ZTF's light against Gaia DR4's orbit, and the spin that tides at closest approach would set (Hut 1981).
Steps, from the repository root (python3 reviews/duet-findings/faint-giants/giant_spins.py <step>):
  light   ZTF of the giants over 12 Rsun on SB1 orbits under 250 d with e - 2 sigma over 0.2, into ~/.cache/duet-ztf-giants (g*.parquet there from the other giant scripts are read too)
  round_  the same for 800 giants on round orbits;  waves   the strongest wave of 4-900 d in g and r together, its size in each half of the years, the runner-up: giant-waves.csv.gz
  stats   giant-spins.csv, giant-spins-output.txt;  show   giant-spins.png"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,io,contextlib,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor
import dark_partners as D,inside_giants as N
H=D.H;F=np.arange(1/900,1/4.,1/(6*2200))
BANDS=((.30,.322),(.44,.47),(.52,.546),(.615,.66),(.86,.915))      # where the first 35 stars bunch
def light():
    import ztf_fast as Z;d,_,_=N.table();have=set().union(*[set(pd.read_parquet(z,columns=['source_id']).source_id) for z in glob.glob(D.C+'g*.parquet')]);n=d[d.solution_type.str.contains('SB1')&(d.dec>-29)&~d.index.isin(have)&(d.eccentricity-2*d.eccentricity_error>.2)&(d.R>12)&(d.period<250)];print(len(n));Z.fetch(n.sort_values('ra').reset_index()[['source_id','ra','dec']],'gj',4)
def round_():
    """800 giants alike on round orbits, for comparison (e under 0.1, or under 0.15 within 2 sigma of 0; 40-160 d)"""
    import ztf_fast as Z;d,_,_=N.table();have=set().union(*[set(pd.read_parquet(z,columns=['source_id']).source_id) for z in glob.glob(D.C+'g*.parquet')]);n=d[d.solution_type.str.contains('SB1')&(d.dec>-29)&~d.index.isin(have)&((d.eccentricity<.1)|((d.eccentricity<.15)&(d.eccentricity<2*d.eccentricity_error)))&(d.R>12)&(d.R<45)&d.period.between(40,160)].sort_index();print(len(n));n=n.sample(min(800,len(n)),random_state=1);Z.fetch(n.sort_values('ra').reset_index()[['source_id','ra','dec']],'gk',4)
def one(a):
    i,q=a;o=dict(source_id=i);B={b:(t,y) for b,t,y,_ in D.bands(q,None) if len(t)>=80};P=W=0
    if 'r' not in B: return
    for b,(t,y) in B.items():
        s=1.4826*np.median(abs(y-np.median(y)));y=np.clip(y-np.median(y),-6*s,6*s);n=(t-t.mean())/1000;X=np.c_[np.ones(len(t)),n,n**2,n**3];y=y-X@np.linalg.lstsq(X,y,rcond=None)[0]
        if not y@y>0: return
        z=np.exp(2j*np.pi*np.outer(F,t-2000.));C=z.real-z.real.mean(1)[:,None];S=z.imag-z.imag.mean(1)[:,None];cc=(C*C).sum(1);ss=(S*S).sum(1);cs=(C*S).sum(1);cy=C@y;sy=S@y;p=(cy**2*ss+sy**2*cc-2*cy*sy*cs)/(cc*ss-cs**2)/(y@y);P=P+p*len(y);W+=len(y);o['n_'+b]=len(y);o['sd_'+b]=s;o['peak_'+b]=1/F[p.argmax()];B[b]=(t,y)
    P=P/W;j=P.argmax();o['wave']=1/F[j];o['share']=P[j];m=abs(F-F[j])>1/300.;o['next_share']=P[m].max()
    for b,(t,y) in B.items(): o['amp_'+b]=np.hypot(*np.linalg.lstsq(np.c_[np.ones(len(t)),np.cos(2*np.pi*F[j]*t),np.sin(2*np.pi*F[j]*t)],y,rcond=None)[0][1:])
    t,y=B['r'];h=t<np.median(t);r=[]
    for u in(h,~h): c=np.linalg.lstsq(np.c_[np.ones(u.sum()),np.cos(2*np.pi*F[j]*(t[u]-2000)),np.sin(2*np.pi*F[j]*(t[u]-2000))],y[u],rcond=None)[0];r.append(c[1]+1j*c[2])
    o['half1'],o['half2'],o['turn']=abs(r[0]),abs(r[1]),np.angle(r[1]/r[0])/2/np.pi;return o
def waves():
    f=H+'giant-waves.csv.gz';R=pd.read_csv(f).to_dict('records') if os.path.exists(f) else [];done={r['source_id'] for r in R}
    for z in sorted(glob.glob(D.C+'g*.parquet')):
        x=pd.read_parquet(z);J=[(int(i),q) for i,q in x.groupby('source_id') if i not in done]
        with ProcessPoolExecutor(4) as ex: R+=[r for r in ex.map(one,J,chunksize=8) if r]
        print(z[-13:],len(R),flush=True)
    pd.DataFrame(R).drop_duplicates('source_id').sort_values('source_id').round(5).to_csv(f,index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0))
def hut(e):
    """orbital period over the pseudo-synchronous spin period"""
    e2=e*e;return (1+7.5*e2+45/8*e2**2+5/16*e2**3)/((1+3*e2+3/8*e2**2)*(1-e2)**1.5)
def table():
    """one steady wave, the same in g and r, 4 sigma stretched orbit, no pulsator's size; not the Moon's month, not the tide (P/2, P/3) nor P itself"""
    d,_,_=N.table();o=pd.read_csv(H+'giant-waves.csv.gz').set_index('source_id').join(d[['ra','dec','g','bp_rp','period','eccentricity','eccentricity_error','k1','significance','solution_type','R']]);o=o[o.solution_type.str.contains('SB1',na=False)]
    a=N.orb(1.2,o,o.eccentricity);o['near']=o.R/(a*(1-o.eccentricity));o['ratio']=o.wave/o.period;o['pseudo']=1/hut(o.eccentricity);o['lag']=o.ratio/o.pseudo
    k=o[(o.share>.15)&(o.next_share<.6*o.share)&((o.peak_g/o.wave-1).abs()<.05)&((o.peak_r/o.wave-1).abs()<.05)&(o.R<45)&~o.wave.between(28.6,30.6)&(o.wave<300)&(o.eccentricity>.2)&(o.eccentricity>4*o.eccentricity_error)]
    t=np.minimum.reduce([(k.ratio*m-1).abs() for m in(2,3)])<.03;i=(k.ratio-1).abs()<.03;return o,k,t,i
def stats():
    from scipy.stats import spearmanr
    o,k,t,i=table();u=k[~t&~i];u=u.assign(later=u.index.isin(set().union(set(),*[set(pd.read_parquet(z,columns=['source_id']).source_id) for z in glob.glob(D.C+'gj*.parquet')])));print(len(o),'SB1 giants with ZTF light;',len(k),'steady waves on stretched orbits;',int(t.sum()),'at half or a third of the orbit (tides);',int(i.sum()),'at the orbit;',len(u),'at none of these')
    u[['ra','dec','g','bp_rp','R','near','period','eccentricity','k1','significance','wave','share','next_share','amp_g','amp_r','ratio','pseudo','lag','later']].sort_values('period').round(4).to_csv(H+'giant-spins.csv',lineterminator='\n')
    q=lambda x:[round(float(v),2) for v in np.nanpercentile(x,[16,50,84])]
    print('radius',q(u.R),'period',q(u.period),'wave',q(u.wave),'half swing in red',q(u.amp_r),'green over red',q(u.amp_g/u.amp_r));print('faster than the orbit',int((u.ratio<1).sum()),'slower',int((u.ratio>1).sum()))
    r=np.random.default_rng(1)
    for n,m in(('all',u.near>0),('closest approach within 5 radii',u.near>.2),('5-8 radii',u.near.between(.125,.2)),('beyond 8 radii',u.near<.125)):
        v=u[m&(u.ratio<1.6)];
        if len(v)<8: continue
        c=spearmanr(v.eccentricity,v.ratio);l=np.log(v.lag);f=lambda x:1.4826*np.median(abs(x-np.median(x)));z=np.array([f(np.log(v.ratio.values)-np.log(r.permutation(v.pseudo.values))) for _ in range(4000)])
        print(f'{n}: {len(v)}, spin period over the orbit',q(v.ratio),'over the pseudo-synchronous one',q(v.lag),f'; with e: rho {c[0]:.2f}, p {c[1]:.1e}; scatter of ln(lag) {f(l):.2f}, with the orbits shuffled {np.median(z):.2f} (as tight in {(z<=f(l)).mean():.4f})')
        for lo,hi in((.2,.3),(.3,.4),(.4,.5),(.5,.65),(.65,.9)):
            w=v[v.eccentricity.between(lo,hi)]
            if len(w)>2: print(f'    e {lo}-{hi}: {len(w)}, spin over orbit',q(w.ratio),'foretold',round(w.pseudo.median(),2),'lag',q(w.lag))
def show():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':12,'axes.edgecolor':'#999','xtick.color':'#444','ytick.color':'#444','axes.labelcolor':'#222'})
    u=pd.read_csv(H+'giant-spins.csv').set_index('source_id');u=u[u.ratio<1.6];S=u[(u.amp_r>.02)&(u.bp_rp<2)].sort_values('share',ascending=False).head(4);Z={}
    for z in sorted(glob.glob(D.C+'g*.parquet')):
        for i,q in pd.read_parquet(z,filters=[('source_id','in',list(S.index))]).groupby('source_id'): Z.setdefault(int(i),q)
    fig=plt.figure(figsize=(13.5,6.4));G=fig.add_gridspec(4,2,width_ratios=[1.25,1],hspace=.75,wspace=.17);a=fig.add_subplot(G[:,0]);e=np.linspace(0,.85,300)
    v=pd.read_csv(H+'giant-spins-round.csv');v=v[v.ratio<1.3];a.plot(v.eccentricity,v.ratio,'o',ms=5,c='#999',mec='white',mew=.5,zorder=2);a.axhline(1,c='#888',lw=1.4,ls=(0,(5,4)));a.plot(e,1/hut(e),c='#333',lw=2);a.scatter(u.eccentricity,u.ratio,s=26+260*(u.near-.05).clip(0,.6),c='#3b6fb6',ec='white',lw=.8,zorder=3)
    a.text(.85,1.015,'one turn an orbit',ha='right',color='#555');a.text(.675,.17,'in step with\nclosest approach',ha='left',color='#222',fontsize=11);[a.axhspan(*b,color='#3b6fb6',alpha=.1,lw=0) for b in BANDS];a.set_xlim(-.01,.86);a.set_ylim(0,1.2);a.set_xlabel('eccentricity of the orbit (Gaia DR4)');a.set_ylabel('time to turn once ÷ time to orbit once');a.set_title(f'{len(u)} spotted giants on stretched orbits (blue), {len(v)} on round ones (grey)',loc='left',fontsize=12.5);a.spines[['top','right']].set_visible(False)
    for n,(i,r) in enumerate(S.iterrows()):
        b=fig.add_subplot(G[n,1]);t,y=[(t,y) for c,t,y,_ in D.bands(Z[i],None) if c=='r'][0];p=(t/r.wave)%1;m=(t-t.mean())/1000;y=y-np.polyval(np.polyfit(m,y,2),m);b.plot(np.r_[p,p+1],100*np.r_[y,y],'.',ms=3,c='#3b6fb6',alpha=.6);b.set_xlim(0,2);b.set_ylim(*(100*np.percentile(y,[.7,99.3])+[-2,2]));b.set_title(f'turns in {r.wave:.1f} d, orbits in {r.period:.1f} d, e {r.eccentricity:.2f}',loc='left',fontsize=11);b.spines[['top','right']].set_visible(False)
        if n==3: b.set_xlabel('turns');b.set_ylabel('light (%)')
        else: b.set_xticklabels([])
    fig.savefig(H+'giant-spins.png',dpi=90,bbox_inches='tight')
def rounds():
    """the comparison giants of step round_: the same cuts, no cut on e"""
    o,_,_,_=table();c=o[o.index.isin(set().union(*[set(pd.read_parquet(z,columns=['source_id']).source_id) for z in glob.glob(D.C+'gk*.parquet')]))];n=len(c);c=c[(c.share>.15)&(c.next_share<.6*c.share)&((c.peak_g/c.wave-1).abs()<.05)&((c.peak_r/c.wave-1).abs()<.05)&~c.wave.between(28.6,30.6)&(c.wave<300)];t=np.minimum.reduce([(c.ratio*m-1).abs() for m in(2,3)])<.03;u=c[~t]
    u[['ra','dec','g','bp_rp','R','near','period','eccentricity','k1','significance','wave','share','next_share','amp_g','amp_r','ratio']].sort_values('period').round(4).to_csv(H+'giant-spins-round.csv',lineterminator='\n');print('round orbits:',n,'with light,',len(c),'steady waves,',int(t.sum()),'at half the orbit,',len(u),'others:',int(u.ratio.between(.95,1.05).sum()),'within 5% of the orbit, median',round(u.ratio.median(),3),', two in three between',u.ratio.quantile([.16,.84]).round(3).tolist(),'; 0.51-0.69:',int(u.ratio.between(.51,.69).sum()))
def bunches():
    """are the ratios bunched? pairs closer than 2.5% against draws from the same ratios blurred by 15%, with the same gaps cut out"""
    u=pd.read_csv(H+'giant-spins.csv');x=np.log(u.ratio[u.ratio.between(.28,1.2)].values);r=np.random.default_rng(2);f=lambda x:(abs(np.subtract.outer(x,x))[np.triu_indices(len(x),1)]<.025).sum()
    def draw():
        o=[]
        while len(o)<len(x):
            v=r.choice(x)+r.normal(0,.15);q=np.exp(v)
            if .28<q<1.2 and min(abs(q-1),abs(2*q-1),abs(3*q-1))>=.03: o.append(v)
        return np.array(o)
    z=np.array([f(draw()) for _ in range(3000)]);print(f'{len(x)} ratios of 0.28-1.2: {f(x)} pairs closer than 2.5%, {z.mean():.0f} +- {z.std():.0f} from the blurred ones, as many in {(z>=f(x)).mean():.4f}');v=u[u.ratio.between(.28,1.2)];w=lambda q:sum(((q>a)&(q<b)) for a,b in BANDS);n=v[v.later];Z=np.array([w(np.exp(r.choice(draw(),len(n),replace=False))).sum() for _ in range(3000)]);c=int(w(n.ratio.values).sum());print('in the five bands, first stars',int(w(v[~v.later].ratio.values).sum()),'of',int((~v.later).sum()),'; the later ones',c,'of',len(n),f'against {Z.mean():.1f} +- {Z.std():.1f} smoothly spread, as many in {(Z>=c).mean():.4f}; by band',[int(((n.ratio>a)&(n.ratio<b)).sum()) for a,b in BANDS])
if __name__=='__main__':
    if sys.argv[1]=='stats':
        x=io.StringIO()
        with contextlib.redirect_stdout(x): stats();rounds();bunches()
        open(H+'giant-spins-output.txt','w').write(x.getvalue());print(x.getvalue())
    else: globals()[sys.argv[1]]()
