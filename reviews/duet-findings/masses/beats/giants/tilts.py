"""Giants whose unseen partner seems too light to vibrate yet does: their orbits must lean.  Are there as many as random tilts ask for?
python3 tilts.py giants-with-pulses.csv light-partners.csv > tilts-output.txt"""
import sys,numpy as np,pandas as pd
a=pd.read_csv(sys.argv[1],dtype={'gaia_dr4':str});b=pd.read_csv(sys.argv[2],dtype={'gaia_dr4':str});d=pd.concat([a,b]);d=d[d.kind!='close pair'].copy();d['f']=1.0361e-7*d.K1**3*d.orbit_d*(1-d.e**2)**1.5
e=[.01,.1,.2,.28,.36,.6];share=[2500/47422,1,1,1,1]   # of the lightest only 2,500 in 47,422 were asked
rng=np.random.default_rng(1);n=2000000;m=rng.uniform(1.5,2.3,n);s3=(1-rng.uniform(0,1,n)**2)**1.5
for nm,g in(('all with waves that are no pair\'s multiples',d),('vibrating stars, two waves or more',d[d.kind=='vibrating star'])):
    print(nm);o=np.histogram(g.f,e)[0]
    for k in(1.0,1.16,1.3):
        h=np.histogram(m*s3/(1+k)**2,e)[0]*np.array(share);h=h/h[1:].sum()*o[1:].sum();print('  giant/partner %.2f: '%k+'; '.join('f %.2f-%.2f seen %d due %.1f'%(e[i],e[i+1],o[i],h[i]) for i in range(5)))
g=d[d.kind=='vibrating star'];o=np.histogram(g.f,e)[0];K=np.arange(.8,1.61,.02);print('weight ratio that the spread of tilts asks for (Poisson likelihood, scale free), vibrating stars')
for lo,hi in((1.5,2.3),(1.5,2.0),(1.6,2.5)):
    for sp in(0.,.2):
        m=rng.uniform(lo,hi,n);L=[]
        for k in K:
            h=np.histogram(m*s3/(1+np.maximum(k+sp*rng.standard_normal(n),.3))**2,e)[0]*np.array(share)+1.;h=h/h.sum()*o.sum();L.append((o*np.log(h)).sum())
        L=np.array(L);ok=K[L>L.max()-.5];print('  partners of %.1f-%.1f Msun, ratios spread by %.1f: %.2f (%.2f to %.2f)'%(lo,hi,sp,K[L.argmax()],ok.min(),ok.max()))
x=b[(b.status=='solid')&(b.kind!='close pair')].copy();lo=np.degrees(np.arcsin(np.clip((x.partner_msun/2.3)**(1/3),0,1)));hi=np.degrees(np.arcsin(np.clip((x.partner_msun/1.5)**(1/3),0,1)))
x['tilt_if_2.3']=lo.round(0);x['tilt_if_1.5']=hi.round(0);pd.set_option('display.width',250);print('tilt of the orbit (90 = edge-on) if the partner weighs 2.3 or 1.5 Msun');print(x.sort_values('gain_steady',ascending=False)['gaia_dr4 ra dec G orbit_d ratio ratio_err partner_msun tilt_if_2.3 tilt_if_1.5 gain_steady gain_wrong_side foretold_with_orbit foretold_steady waves_per_day'.split()].round(2).to_string(index=False))
