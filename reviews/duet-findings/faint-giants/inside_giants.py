"""Gaia DR4 orbits that would lie inside their own giant, and what those giants' light does at Gaia's period.
The angular size comes from G and BP - RP (dust moves a star nearly along that relation), set on the 2,228 giants whose size heartbeat_giants.py takes from 2MASS K.
Steps, from the repository root (python3 reviews/duet-findings/faint-giants/inside_giants.py <step>):
  orbits   giant against orbit for all 76,911, the ones that cannot be: inside-giants.csv;  light   ZTF, into ~/.cache/duet-ztf-giants
  waves    is there a wave at Gaia's period, its half or its double: inside-giants-waves.csv;  stats   inside-giants-output.txt"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor
import dark_partners as D
H=D.H
def shape(d): x=d.bp_rp.clip(.9,3.5);return np.c_[np.ones(len(d)),x,x**2,x**3]
def orb(M,d,e):
    y=1.0361e-7*(1-e*e)**1.5*d.k1**3*d.period/(np.pi/4)**3;m=y+.5
    for _ in range(80): m=np.cbrt(y*(M+m)**2)
    return np.cbrt(.0002959122*(M+m)*d.period**2/4/np.pi**2)*215.032
def table():
    g=pd.read_csv(H+'../../2026-12-10-fable51-run107-giants/giants_dr4.csv').drop_duplicates('source_id').set_index('source_id')
    c=pd.read_csv(H+'heartbeat-expected.csv.gz').set_index('source_id').join(g[['g','bp_rp','parallax','parallax_over_error']]);k=c[c.R.notna()&(c.parallax_over_error>8)&c.bp_rp.between(.9,3.5)];y=np.log10(k.R*k.parallax)+.2*k.g;u=np.ones(len(k),bool)
    for _ in range(4): q=np.linalg.lstsq(shape(k)[u],y[u],rcond=None)[0];r=y-shape(k)@q;s=1.4826*np.median(abs(r[u]));u=(abs(r)<4*s).values
    d=g[g.bp_rp.notna()&(g.period>0)&g.k1.notna()].copy();d['R']=10**(shape(d)@q-.2*d.g)/d.parallax
    d['x']=d.R/(orb(1.2,d,d.eccentricity)*(1-d.eccentricity))                       # as published: giant of 1.2 Msun
    e=(d.eccentricity-2*d.eccentricity_error).clip(lower=0);a=orb(2.5,d,e);R=.85*d.R/(1+2/d.parallax_over_error);d['x_kind']=R/(a*(1-e));d['x_mean']=R/a   # 15% smaller, 2 sigma nearer, 2 sigma rounder, 2.5 Msun
    d['cannot']=(d.x_kind>1)&(d.parallax_over_error>5);return d,s,len(k)
def orbits():
    d,s,n=table();h=d[d.cannot];h.reset_index().sort_values('period')[['source_id','ra','dec','g','bp_rp','solution_type','period','eccentricity','eccentricity_error','k1','significance','parallax_over_error','R','x','x_kind','x_mean']].round(4).to_csv(H+'inside-giants.csv',index=False,lineterminator='\n');print(len(h))
def light():
    import ztf_fast as F;h=pd.read_csv(H+'inside-giants.csv');h=h[h.dec>-29];have=set().union(*[set(pd.read_parquet(z,columns=['source_id']).source_id) for z in glob.glob(D.C+'g*.parquet')]);F.fetch(h[~h.source_id.isin(have)].sort_values('ra')[['source_id','ra','dec']].reset_index(drop=True),'gi',3)
def gain(t,y,f):
    """share of the scatter that a sine at f takes"""
    return 1-np.sum((y-(lambda X:X@np.linalg.lstsq(X,y,rcond=None)[0])(np.c_[np.ones(len(t)),np.cos(2*np.pi*f*t),np.sin(2*np.pi*f*t)]))**2)/np.sum((y-y.mean())**2)
def one(a):
    i,P,q=a;B=[(t,y) for b,t,y,_ in D.bands(q,None) if b=='r' and len(t)>=80]
    if not B: return
    t,y=B[0];s=1.4826*np.median(abs(y-np.median(y)));y=np.clip(y-np.median(y),-6*s,6*s)
    b=np.floor((t-t.min())/max(180,3*P));y=y-pd.Series(y).groupby(b).transform('median').values
    f=np.exp(np.arange(np.log(1/400),np.log(1/8),1/(6*2000/20)));G=np.array([gain(t,y,x) for x in f]);o=dict(source_id=i,period=P,n=len(t),sd=s,P_best=1/f[G.argmax()],best=G.max())
    for n,m in(('P',1.),('half',2.),('double',.5)): j=np.arange(.97,1.031,.002)*m/P;o[n]=max(gain(t,y,x) for x in j)
    j=[max(gain(t,y,x) for x in np.arange(.97,1.031,.004)*m/P) for m in(.61,.69,.77,.84,1.19,1.3,1.42,1.57)];o['near']=np.median(j);o['near_max']=max(j);return o
def waves():
    h=pd.read_csv(H+'inside-giants.csv').set_index('source_id');J=[]
    for z in sorted(glob.glob(D.C+'g*.parquet')):
        x=pd.read_parquet(z,filters=[('source_id','in',list(h.index))])
        J+=[(int(i),h.period[i],q) for i,q in x.groupby('source_id')]
    with ProcessPoolExecutor(4) as ex: r=[x for x in ex.map(one,J,chunksize=4) if x]
    w=pd.DataFrame(r).drop_duplicates('source_id').set_index('source_id').join(h[['solution_type']]);w.round(4).to_csv(H+'inside-giants-waves.csv',lineterminator='\n');print(len(w))
def stats():
    d,s,n=table();h=d[d.cannot];v=d[d.parallax_over_error>5];print(f'{len(d)} DR4 giants; radius from G and colour against the K radius of {n}: scatter {10**s-1:.3f}');print('as published, the partner passes inside the star:',int((d.x>1).sum()),'; however kindly read:',len(h),', inside even at the mean distance',int((h.x_mean>1).sum()));print('labelled',h.solution_type.value_counts().to_dict(),'of',d.solution_type.value_counts().to_dict());print('medians: period',h.period.median(),'K1',h.k1.median(),'e',h.eccentricity.median(),'significance',h.significance.median(),'R',round(h.R.median(),1),'BP-RP',h.bp_rp.median())
    s=v[v.solution_type.str.contains('SB1')]
    for c,b in(('period',[10,15,20,30,50,100,200,400,5000]),('significance',[4,6,8,10,13,20,40,1e4]),('eccentricity',[0,.1,.2,.3,.5,.7,.8,1]),('R',[0,20,40,60,80,100,150,1e4])):
        for lo,hi in zip(b[:-1],b[1:]): k=s[(s[c]>=lo)&(s[c]<hi)];print(f'  {c} {lo}-{hi}: {int(k.cannot.sum())} of {len(k)} spectroscopic orbits, {k.cannot.mean():.3f}')
    k=s[(s.R>60)&(s.period<30)];print('giants over 60 Rsun with an SB1 orbit under 30 d:',len(k),'cannot be',int(k.cannot.sum()))
    f=H+'inside-giants-waves.csv'
    if os.path.exists(f):
        w=pd.read_csv(f);w['SB1']=w.solution_type.str.contains('SB1')
        for n,k in(('Pulsation',w[~w.SB1]),('SB1',w[w.SB1])): print(n,len(k),'in ZTF; scatter in red',round(k.sd.median(),4),*[f'; wave at {c}: {int(((k[c]>.1)&(k[c]>2*k.near_max)).sum())}' for c in('P','half','double')],'; any of the three',int(((k[['P','half','double']].max(axis=1)>.1)&(k[['P','half','double']].max(axis=1)>2*k.near_max)).sum()),'; strongest wave within 5% of P',int((abs(k.P_best/k.period-1)<.05).sum()),'P/2',int((abs(k.P_best/k.period*2-1)<.05).sum()),'2P',int((abs(k.P_best/k.period/2-1)<.05).sum()),'; medians',k[['P','half','double','near','best','P_best']].median().round(3).to_dict())
def silent():
    """stretched orbits: the tide seen on Gaia's date over the one foretold (heartbeat_giants.py expect), and the same with periastron half an orbit off"""
    e=pd.read_csv(H+'heartbeat-expected.csv.gz').set_index('source_id');q=pd.read_csv(H+'heartbeat-search.csv.gz').set_index('source_id');g=pd.read_csv(H+'../../2026-12-10-fable51-run107-giants/giants_dr4.csv').drop_duplicates('source_id').set_index('source_id');e=e.join(q[['ev2']]).join(g[['parallax_over_error','significance']])
    for lim in(8,14):
        v=e[(e['T']<5600)&e.R.notna()&(e.ev_foretold>.4)&(e.parallax_over_error>lim)];s=np.sqrt(v.ev0.clip(lower=0))*v.sd_r/v.foretold;c=np.sqrt(v.ev2.clip(lower=0))*v.sd_r/v.foretold
        print(f'tide foretold to be 40% or more of the variation, parallax over {lim} sigma: {len(v)} giants; under a fifth of it seen: {int((s<.2).sum())} (periastron half an orbit off: {int((c<.2).sum())}); over 0.4: {int((s>.4).sum())} ({int((c>.4).sum())})')
        for n,k in(('  significance under 10',v.significance<10),('  10-20',v.significance.between(10,20)),('  over 20',v.significance>20),('  e under 0.3',v.eccentricity<.3),('  e 0.3-0.45',v.eccentricity.between(.3,.45)),('  e over 0.45',v.eccentricity>.45)): print(n,int(k.sum()),'under a fifth',int((s[k]<.2).sum()),'over 0.4',int((s[k]>.4).sum()),'control over 0.4',int((c[k]>.4).sum()))
if __name__=='__main__':
    a=sys.argv[1]
    if a=='stats':
        import io,contextlib;o=io.StringIO()
        with contextlib.redirect_stdout(o): stats();silent()
        open(H+'inside-giants-output.txt','w').write(o.getvalue());print(o.getvalue())
    else: globals()[a]()
