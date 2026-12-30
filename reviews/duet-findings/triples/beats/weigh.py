"""what beats.py's fits say of the hidden pairs: their mass, their share of the light, and whether their own eclipses swing the other way by as much as they should"""
from beats import *
TT=K.times()
def pair(t,r):
    """a sin i of the pair by its eclipses, on the orbit the waves chose; and by how much gravity's own effect on its period could spoil that"""
    g=TT[(TT.tic==t)&(TT.err_d<.02)&(TT.depth>0)];q=pd.concat([u[(u.depth>.4*u.depth.median())&(u.depth<2.5*u.depth.median())] for u in(g[g.second==0],g[g.second==1]) if len(u)]) if len(g) else g
    if len(q)<12 or q.sector.nunique()<5: return np.nan,np.nan
    x=-roemer(q.btjd.to_numpy(),W.loc[t],r['p'][:4],r['turn']);c=q.cycle-q.cycle.mean();A=np.c_[x,np.ones(len(q)),c]
    if q.second.nunique()>1: A=np.c_[A,q.second]
    y=(q.btjd-np.median(q.btjd)).to_numpy()*1440;j=.5
    for _ in range(8):
        s=np.hypot(q.err_d*1440,j).to_numpy()
        for _ in range(6): p=np.linalg.lstsq(A/s[:,None],y/s,rcond=None)[0];z=(y-A@p)/s;s=s*np.sqrt(np.maximum(1,abs(z)/2.5)) if False else s
        j=np.clip(j*1.48*np.median(abs(z)),.1,20)
    return p[0],np.sqrt(np.linalg.inv((A/s[:,None]).T@(A/s[:,None]))[0,0])
def second(f,m1):
    m=np.ones_like(f)
    for _ in range(200): m=.5*m+.5*(f*(m1+m)**2)**(1/3)
    return m
# G-band brightness of stars on the main sequence against mass (Pecaut & Mamajek 2013, rounded)
MASS=np.array([.18,.40,.57,.70,.82,1.0,1.18,1.33,1.59,1.88,2.18,2.75,3.4,4.7,5.4,7.3,11.,17.7]);MAG=np.array([11.6,9.0,7.6,6.7,5.8,4.65,3.95,3.35,2.5,1.95,1.1,.5,-.1,-1.0,-1.45,-2.2,-2.9,-3.7])
def mass(mag): return np.interp(-mag,-MAG,MASS)
def mag(m): return np.interp(m,MASS,MAG)
def main():
    d=pd.read_csv(D9+'delays.csv.gz');h=pd.read_csv(D9+'../dark/wobble.csv').drop_duplicates('tic').set_index('tic')
    with ProcessPoolExecutor(4) as ex: R={t:r for t,r in ex.map(job,list(d.groupby('tic'))) if r}
    J=[(t,s) for t,r in R.items() if r['none']>30 for s in sorted(r['B'].sector.unique())]
    with ProcessPoolExecutor(4) as ex: A=list(ex.map(without,[(t,s,R[t]['B'],R[t]['turn'],R[t]['jit']) for t,s in J]))
    LO={t:np.array([x for (u,_),x in zip(J,A) if u==t and x==x]) for t,_ in J}      # a sin i without one sector at a time
    for t,r in R.items(): v=LO.get(t,np.zeros(0));r['fit_err']=r['err'];r['err']=max(r['err'],np.sqrt((len(v)-1)/len(v)*((v-v.mean())**2).sum())) if len(v)>2 else r['err']
    O=[];L=[];say=lambda *z:(print(*z,flush=True),L.append(' '.join(map(str,z))));g=np.random.default_rng(1)
    for t,r in R.items():
        o,x=W.loc[t],h.loc[t];n=4000;P=o.period/365.25;inc=o.inclination if o.inclination==o.inclination else np.nan;si=np.sin(np.radians(inc+g.normal(size=n)*np.nan_to_num(o.inclination_error)));a=np.clip(r['a']+r['err']*g.normal(size=n),.02,None);a0=x.a0+x.a0_err*g.normal(size=n)
        l=np.zeros(n);k=1+.15*g.normal(size=n);off=.4      # hosts are some 0.4 mag past the main sequence
        for _ in range(25): m1=k*mass(x.MG-2.5*np.log10(np.clip(1-l,.1,1))+off);m2=second((a/si)**3/P**2,m1);A=((m1+m2)*P*P)**(1/3);l=np.clip((a/si-a0)/A,-.2,.9)
        b,eb=pair(t,r);each=np.array(r['each']);q=lambda v:np.nanpercentile(v,[16,50,84]);M1,M2,L2=q(m1),q(m2),q(l);H=2*10**(-.4*mag(m2/2));ms=q(H/(H+10**(-.4*(mag(m1/k)-off))));ex=q(a*m1/m2)
        dyn=.16*2*np.pi/2/np.pi*1440*x.period_days**2/o.period*(M1[1]/(M1[1]+M2[1]))*(1-o.eccentricity**2)**-1.5
        O.append(dict(row=x.review_id,tic=t,G=round(x.gaia_g_mag,2),wide_d=round(o.period,1),e_wide=round(o.eccentricity,2),pair_d=x.period_days,waves=len(r['fs']),sectors=r['sectors'],dates=r['n'],gain=round(r['none'],1),other_way=round(r['other'],1),wrong_dates=round(r['wrong'],1),jitter_min=round(np.median(r['jit']/r['B'].wave)*1440,2),a_sini=round(r['a'],3),err=round(r['err'],3),gaia_a0_sini=round(x.a0*np.sin(np.radians(inc)),3),moved=' '.join(f'{v:+.1f}' for v in r['p'][:4]),host=round(M1[1],2),pair=round(M2[1],2),pair_lo=round(M2[0],2),pair_hi=round(M2[2],2),light=round(L2[1],2),light_lo=round(L2[0],2),light_hi=round(L2[2],2),light_expected=round(ms[1],2),pair_a_sini=round(b,2),pair_err=round(eb,2),pair_expected=round(ex[1],2),gravity_min=round(dyn,2),each=' '.join(f'{f:.2f}:{v:.2f}' for f,v in zip(r['fs'],each) if v==v)))
    O=pd.DataFrame(O).sort_values('gain',ascending=False);O.to_csv(D9+'orbits.csv',index=False)
    lim=1.25*(5*(O.wide_d/365.25)**2)**(1/3);ok=(O.gain>30)&(O.jitter_min<=5)&(O.a_sini<.98*lim)&(abs(O.light-O.light_expected)<.3)&(O.light>-.05);good=O[ok&(O.gain>60)&(O.wrong_dates>20)&(O.a_sini>2.5*O.err)];maybe=O[ok&~O.row.isin(good.row)]
    say(f'{d.tic.nunique()} hosts with steady waves, {len(O)} with three sectors or more and a Gaia orbit whose direction is known; {(O.gain>30).sum()} gain more than 30 in -2 ln L by an orbit, of which {(~ok&(O.gain>30)).sum()} ask for one that no pair can make or scatter by over 5 minutes: '+' '.join(O.row[~ok&(O.gain>30)]))
    for name,G in(('Firm',good),('Tentative',maybe)):
        say('\n'+name)
        for z in G.itertuples():
            v=LO[z.tic];n=len(v)
            say(f"{z.row} (TIC {z.tic}, G {z.G}): {z.pair_d:.2f}-d pair in {z.wide_d:.0f} d; {z.waves} waves, {z.sectors} sectors, jitter {z.jitter_min:.1f} min; a sin i {z.a_sini:.2f} +- {z.err:.2f} au by the beats ({z.a_sini*8.317:.0f} min), {z.gaia_a0_sini:.2f} by Gaia's light; better than no orbit by {z.gain:.0f}, than the orbit faced the other way by {z.other_way:.0f}, than dates a quarter turn off by {z.wrong_dates:.0f}; Gaia's P date e omega moved by {z.moved} sigma")
            say(f"   star some {z.host:.1f} Msun: pair {z.pair:.1f} ({z.pair_lo:.1f}-{z.pair_hi:.1f}) Msun, gives {z.light:.2f} ({z.light_lo:.2f}-{z.light_hi:.2f}) of the light, two equal stars of that mass would give {z.light_expected:.2f}"+(f"; its eclipses swing the other way by {z.pair_a_sini:.2f} +- {z.pair_err:.2f} au, {z.pair_expected:.2f} due (gravity adds up to {z.gravity_min:.1f} min)" if z.pair_a_sini==z.pair_a_sini else '')+f"; a sin i without one sector at a time {v.min():.2f}-{v.max():.2f}, error by the fit alone {R[z.tic]['fit_err']:.2f}");say('   wave by wave '+z.each)
    open(D9+'output.txt','w').write('\n'.join(L)+'\n');figure(R,O,good,maybe)
def without(a):
    t,s,B,u,J=a;B=B[B.sector!=s];B=B[B.groupby('wave').sector.transform('nunique')>1]
    try: return fit(t,B,u,True,J)['a']
    except Exception: return np.nan
def figure(R,O,good,maybe):
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    fig,ax=plt.subplots(2,4,figsize=(18,8.4),gridspec_kw=dict(width_ratios=[1,1,1,1]));col=['#2a78d6','#eb6834','#1baf7a','#eda100','#e87ba4','#008300','#4a3aa7','#e34948']
    for a,z in zip(np.r_[ax[0,:3],ax[1,:3]],pd.concat([good,maybe]).itertuples()):
        r=R[z.tic];o=W.loc[z.tic];p=r['p'];B=r['B'];P=o.period+p[0]*o.period_error;s=np.hypot(B.err_min,r['jit']/B.wave*1440).to_numpy();m=roemer(B.btjd.to_numpy(),o,p[:4],r['turn'])*p[4];y=m+r['res']/B.wave.to_numpy()*1440;T=B.btjd.min();ph=(B.btjd-T)/P
        for i,f in enumerate(sorted(r['fs'],key=lambda f:np.median(s[B.wave==f]))[:6]):
            k=(B.wave==f).to_numpy();a.errorbar(ph[k]%1,y[k],s[k],fmt='o',ms=4,lw=.8,color=col[i],label=f'{f:.1f} a day')
        x=np.linspace(0,1,300);c=roemer(T+x*P,o,p[:4],r['turn'])*p[4];a.plot(x,c,color='#222',lw=1.4,zorder=0);h=np.ptp(c)*.75;a.set_ylim((c.max()+c.min())/2-h,(c.max()+c.min())/2+h);a.set_title(f'{z.row}: a star circling a hidden pair every {z.wide_d:.0f} d',fontsize=10.5);a.set_xlabel('turns of the wide orbit');a.set_ylabel('beats late (minutes)');a.legend(fontsize=7.5,frameon=False,ncol=2)
    gs=ax[0,3].get_gridspec();[a.remove() for a in ax[:,3]];a=fig.add_subplot(gs[:,3])
    for i,z in enumerate(pd.concat([good,maybe]).itertuples()): a.errorbar(z.light_expected*100,z.light*100,[[100*(z.light-z.light_lo)],[100*(z.light_hi-z.light)]],fmt='o',ms=8,color=col[0],mfc=col[0] if z.row in set(good.row) else 'white');a.annotate(z.row,(z.light_expected*100,z.light*100),xytext=(7,5),textcoords='offset points',fontsize=9)
    a.plot([0,50],[0,50],color='#888',lw=1);a.set_xlim(0,50);a.set_ylim(0,50);a.set_xlabel("light due from two equal stars of the pair's mass (%)");a.set_ylabel("the pair's light: beats against Gaia's path (%)");a.set_title("The pairs' light and their weight (open: tentative)",fontsize=10.5)
    for b in fig.axes: b.spines[['top','right']].set_visible(False)
    plt.tight_layout();plt.savefig(D9+'beats.png',dpi=95)
