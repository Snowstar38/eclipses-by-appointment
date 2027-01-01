"""Which of the giants with a hidden vibrating star should eclipse?  From Gaia's tilt and its error, the giant's speed, the beats' ratio (1.3 +- 0.25 where the beats hold it worse than 0.35) and a giant's size from its light (10%).
python3 who_hides.py > who-hides.csv      (light caches of ../weights/beats.py tell where TESS was looking; without them that column stays empty)"""
import os,csv,math,sys,datetime,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';W=H+'../weights/'
ns={'__file__':W+'beats.py','__name__':'b'};exec(compile(open(W+'beats.py').read().split("if __name__")[0],'b','exec'),ns)
D=ns['get']();R=ns['rows']();rng=np.random.default_rng(1);N=20000
utc=lambda b:(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=b+5455)).strftime('%Y-%m-%d %H')
o_=csv.writer(sys.stdout,lineterminator='\n');o_.writerow('gaia_dr4,ra,dec,G,orbit_d,tilt,tilt_err,giant_rsun,hidden_star,chance,chance_whole,next_utc,date_err_d,hours_if_central,tess_on_the_day'.split(','))
for r in csv.DictReader(open(W+'weights.csv')):
    g=r['gaia_dr4']
    if g not in R.index or not np.isfinite(R.loc[g].inclination) or float(r['ratio'])<.5: continue   # the last: partners that give no light
    o=R.loc[g];P=o.period;k,ke=float(r['ratio']),float(r['ratio_err']);k,ke=(k,ke) if ke<.35 and .6<k<2.5 else (1.3,.25);k=np.clip(rng.normal(k,ke,N),.7,2.5);i=np.radians(rng.normal(o.inclination,o.inclination_error,N));e,w=o.eccentricity,np.radians(o.arg_periastron)
    a=o.semi_amplitude_primary*P*86400*np.sqrt(1-e*e)/2/np.pi/6.957e5/np.sin(i)*(1+k);c0=o.bp_rp-.5*float(r['A_G'] or 0);M=r['M_G_giant'] if r['M_G_giant'] not in('','nan') else r['M_G_if_single'];R1=10**(-.2*(float(M)-.2*max(0,c0-.8)-4.67))*(5772*(.5+.42*c0)/5040)**2*rng.normal(1,.1,N);R2=2.2
    for kind,nu in(('goes behind',-np.pi/2-w),('crosses in front',np.pi/2-w)):
        b=a*(1-e*e)/(1+e*np.cos(nu))*abs(np.cos(i));p,pt=(b<R1+R2).mean(),(b<R1-R2).mean()
        if p<.2: continue
        E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));t0=o.t_periastron+936.875+P*(E-e*np.sin(E))/2/np.pi;q=math.ceil((4384-t0)/P)
        de=np.hypot(o.period_error*q,np.hypot(o.t_periastron_error if e>.1 else 0,.003*P));v=o.semi_amplitude_primary*(1+np.median(k))/np.sqrt(1-e*e)*(1+e*np.cos(nu))
        seen=sorted({s for s,tx,t,y in D.get(g,[]) for m in range(math.ceil((t[0]-t0)/P),math.floor((t[-1]-t0)/P)+1) if abs(t-t0-m*P).min()<.3})
        o_.writerow([g,r['ra'],r['dec'],r['G'],round(P,2),round(o.inclination,1),round(o.inclination_error,1),round(np.median(R1),1),kind,round(p,2),round(pt,2),utc(t0+q*P),round(de,1),round(2*np.median(R1+R2)*6.957e5/v/3600),' '.join(map(str,seen))])
