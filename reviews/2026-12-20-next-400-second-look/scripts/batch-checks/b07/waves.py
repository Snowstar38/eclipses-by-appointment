import sys; sys.path.insert(0,'.')
from lib import *
for tic in ['446952940','387283891','376134991','454053049','414203495','140015010']:
    t,f,s,g=load(tic); seg=s*100+g
    Pg,e,om,Tp,cj=conj(tic); o=orbit(tic)
    # detrend with per-segment quadratic to keep the wave
    y=np.empty_like(f)
    for sid in np.unique(seg):
        i=seg==sid; tt=t[i]-t[i].mean()
        # joint fit: quadratic + 3 harmonics of Pg, then remove only the quadratic
        cols=[np.ones_like(tt),tt,tt**2]
        for k in (1,2,3): cols+=[np.cos(2*np.pi*k*t[i]/Pg),np.sin(2*np.pi*k*t[i]/Pg)]
        A=np.vstack(cols).T
        if i.sum()<40 or np.ptp(tt)<1.5*Pg: y[i]=np.nan; continue
        c,*_=np.linalg.lstsq(A,f[i],rcond=None); y[i]=f[i]/(A[:,:3]@c[:3])-1
    ok=np.isfinite(y); t2,y2,s2=t[ok],y[ok],s[ok]
    # best photometric period near Pg
    best=None
    for P in np.arange(Pg*0.99,Pg*1.01,Pg*2e-5):
        c,m=lsq_sin(t2,y2,[1/P,2/P]); chi=((y2-m)**2).sum()
        if best is None or chi<best[0]: best=(chi,P)
    Pph=best[1]
    print('TIC %s Gaia P=%.6f+-%.6f e=%.2f K1=%s; photometric wave P=%.6f (dP=%+.1f sigma_gaia); sectors %s'%(tic,Pg,float(o['period_error']),e,o.get('semi_amplitude_primary','?'),Pph,(Pph-Pg)/float(o['period_error']),list(np.unique(s2))))
    for lab,T0 in (('A',cj['A']),):
        ph=wrap((t2-T0)/Pg); prof,c=binfold(ph,y2*1e3,40,-0.5,0.5); print('  fold on Gaia P centred conj A (40 bins, ppt):',pr(prof))
    for s_ in np.unique(s2):
        m=s2==s_; ph=2*np.pi*(t2[m]-cj['A'])/Pg
        A=np.vstack([np.ones(m.sum()),np.cos(ph),np.sin(ph),np.cos(2*ph),np.sin(2*ph)]).T
        c,*_=np.linalg.lstsq(A,y2[m],rcond=None)
        a1=np.hypot(c[1],c[2])*1e3; p1=np.arctan2(c[2],c[1])/(2*np.pi); a2=np.hypot(c[3],c[4])*1e3; p2=np.arctan2(c[4],c[3])/(2*np.pi)/2
        # phase of minimum of fundamental: cos term max at p1 -> min at p1+0.5
        ncyc=round((np.median(t2[m])-cj['A'])/Pg)
        print('   s%d: fund amp %.1f ppt, min at phase %+.3f from conj A; 2nd harm amp %.1f ppt, minima at %+.3f (and +0.5); cycles from Gaia epoch %d (phase err from eP %.3f)'%(s_,a1,wrap(p1+0.5),a2,wrap(2*(p2+0.25))/2,ncyc,abs(ncyc)*float(o['period_error'])/Pg))
