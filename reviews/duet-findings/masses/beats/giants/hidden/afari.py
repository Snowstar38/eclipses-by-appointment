"""AF Ari (Gaia DR4 100132734395672832): do the hidden star's vibrations stop when it goes behind its giant, and what do the two weigh?
python3 afari.py fetch      TESS pixels of the seven sectors into ~/.cache/duet-afari (network, 1 min)
python3 afari.py light      light.npz: outside and inside the eclipses, slow trends taken out; eclipses.npz: the two eclipses
python3 afari.py waves      every wave on one clock with the swing free; the same waves looked for behind the giant   (20 s)
python3 afari.py eclipse    shape of the two eclipses, weights and sizes                                             (20 s)
The Star class (waves, clock, swing) is ../weights/beats.py's; Gaia's orbit is in ../weights/dr4-rows.csv."""
import os;os.environ['OMP_NUM_THREADS']='4'
import sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';W=H+'../weights/';R=H+'../../../../';C=os.path.expanduser('~/.cache/duet-afari/')
RA,DE=35.527522,22.873589;SEC=(18,42,43,58,70,71,85);P0,T0=153.0429,3630.986
def beats():
    ns={'__file__':W+'beats.py','__name__':'b'};exec(compile(open(W+'beats.py').read().split("if __name__")[0],'b','exec'),ns);return ns
def fetch(s,n=21):
    sys.path[:0]=[R+'ffi-pixels',R+'novelty'];import ffi_wcs as FW,tess_cube as TC
    u=lambda a,d:np.array([np.cos(np.radians(d))*np.cos(np.radians(a)),np.cos(np.radians(d))*np.sin(np.radians(a)),np.sin(np.radians(d))])
    for c in range(1,5):
        for k in range(1,5):
            w=FW.cube_meta(s,c,k)['wcs']
            if u(w['CRVAL1'],w['CRVAL2'])@u(RA,DE)<np.cos(np.radians(9.5)): continue
            o=FW.sky2pix(w,RA,DE)
            if o is None or not(47<=o[0]<=2088 and 3<=o[1]<=2044): continue
            url=f'{TC.B}tess-s{s:04d}-{c}-{k}-cube.fits';L=TC.layout(url);T=TC.times(url,L);x0,y0=round(float(o[0]))-n//2,round(float(o[1]))-n//2;f,_=TC.cutout(url,L,y0,x0,n)
            os.makedirs(C,exist_ok=True);np.savez(C+f'{s}.npz',t=(T['TSTART']+T['TSTOP'])/2,q=T.get('DQUALITY',T.get('QUALITY')),f=np.nan_to_num(f),x=float(o[0])-x0,y=float(o[1])-y0);return
def summed(s,rad=6.5):
    z=np.load(C+f'{s}.npz');f=z['f'];yy,xx=np.mgrid[:21,:21];m=np.hypot(xx-z['x'],yy-z['y'])<rad;y=(f[m]-np.percentile(f.reshape(441,-1),12,axis=0)).sum(0);ok=(z['q']==0)&(y>0);return z['t'][ok],y[ok]
def steps(t,y,n): N=len(t)//n*n;t=t[:N].reshape(-1,n);g=np.ptp(t,axis=1)<.05;return t.mean(1)[g],y[:N].reshape(-1,n).mean(1)[g]
phase=lambda t:(t-T0+P0/2)%P0-P0/2
def light():
    out=[];ecl={}
    for s in SEC:
        t,y=summed(s);n=3 if s>=56 else 1;t,y=steps(t,y,n);p=phase(t);y=y/np.median(y[abs(p)>1.5])-1;zone=np.select([abs(p)<.80,abs(p)<1.32],[1,2],0);g=np.cumsum(np.r_[0,np.diff(t)>.2])*10+zone;r=np.full(len(t),np.nan)
        for q in np.unique(g):
            i=np.flatnonzero(g==q);x,v=t[i],y[i]
            for a,j in enumerate(i):
                m=abs(x-x[a])<.18
                if m.sum()<8: continue
                u=(x[m]-x[a])/.18;w=(1-u*u)**2;r[j]=v[a]-np.linalg.lstsq(np.c_[np.ones(m.sum()),u,u*u]*w[:,None],v[m]*w,rcond=None)[0][0]
        k=np.isfinite(r)&(zone!=2);k&=abs(r)<7.4*np.median(abs(r[k]-np.median(r[k])));out.append(np.c_[t[k],r[k],zone[k],np.full(k.sum(),s)])
        if s in(18,85):
            t,y=summed(s);p=phase(t);k=(p>-2.1)&(p<2.6);ecl[f't{s}'],ecl[f'y{s}']=steps(t[k],y[k]/np.median(y[k]),9 if s>26 else 1)
    o=np.concatenate(out);np.savez_compressed(H+'light.npz',t=o[:,0],r=o[:,1].astype('f4'),z=o[:,2].astype('i1'),s=o[:,3].astype('i2'));np.savez_compressed(H+'eclipses.npz',**ecl)
TX=lambda s:.0208 if s<27 else .00694
def star(ns,o,sec,zone=0):
    Z=np.load(H+'light.npz');return ns['Star']([(s,TX(s),Z['t'][m],Z['r'][m].astype(float)) for s in sec for m in [(Z['s']==s)&(Z['z']==zone)]],o)
def waves():
    ns=beats();o=ns['rows']().loc['100132734395672832'];S=star(ns,o,SEC)
    for n in(20,40,60):
        f=S.extract(n,1.45,70);f,k,c,r,X,V=S.solve(f,1.45,it=5,freek=True);l=[S.solve(f,q,it=4)[4]-X for q in(0,-k)];print(f'{len(f)} waves: swing {k:.3f} +- {V**.5:.3f} of the giant\'s own; a steady clock loses {l[0]:.0f} in chi2, the mirrored swing {l[1]:.0f}; left over {r.std()*1e6:.0f} ppm')
    n=len(f);A=np.hypot(c[:n],c[n:]);print('strongest (a day: ppm):','  '.join(f'{f[j]:.4f}: {A[j]*1e6:.0f}' for j in np.argsort(-A)[:12]))
    K=np.array([star(ns,o,[a for a in SEC if a!=d]).solve(f,k,it=4,freek=True)[1] for d in SEC]);print('leaving out a sector:',K.round(3),'error',round(float(np.sqrt(6/7*((K-K.mean())**2).sum())),3))
    T=star(ns,o,(18,85),1);T.tm=S.tm;C_,Q=T.A(f,k);M=np.c_[C_,Q]@c
    for s in(18,85): q=T.s==s;print(f'behind the giant, sector {s}: the same waves are there at {T.y[q]@M[q]/(M[q]@M[q]):+.3f} +- {T.y[q].std()/np.sqrt(M[q]@M[q]):.3f} of their strength ({q.sum()} points; flicker {T.y[q].std()*1e6:.0f} ppm where they would give {M[q].std()*1e6:.0f})')
    np.savez(H+'waves.npz',f=f,k=k,kerr=np.sqrt(6/7*((K-K.mean())**2).sum()),c=c,tm=S.tm)
rr=(np.arange(40)+.5)/40
def hid(d,r1,r2,u):   # share of a darkened disc r2 hidden by a disc r1
    r=rr[None]*r2;d=np.maximum(d,1e-9)[:,None];fr=np.arccos(np.clip((d*d+r*r-r1*r1)/(2*d*r),-1,1))/np.pi;I=(1-u*(1-np.sqrt(1-rr**2)))*rr;return (fr*I).sum(1)/I.sum()
def eclipse():
    rng=np.random.default_rng(3);ns=beats();o=ns['rows']().loc['100132734395672832'];e,w=o.eccentricity,np.radians(o.arg_periastron);z=np.load(H+'waves.npz');E_=np.load(H+'eclipses.npz');L={s:(E_[f't{s}'],E_[f'y{s}']) for s in(18,85)};F={}
    for s,(t,y) in L.items(): T=ns['Star']([(s,.0208,t,y)],o);T.tm=float(z['tm']);a,b=T.A(z['f'],float(z['k']));F[s]=np.c_[a,b]@z['c']
    def dist(t,Tc,P,i):
        nu0=-np.pi/2-w;E0=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu0/2));M=E0-e*np.sin(E0)+2*np.pi*(t-Tc)/P;M=(M+np.pi)%(2*np.pi)-np.pi;x=M+0
        for _ in range(30): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
        nu=2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2));return (1-e*e)/(1+e*np.cos(nu))*np.sqrt(np.clip(1-(np.sin(nu+w)*np.sin(i))**2,0,None))
    sig={18:2e-4,85:2e-4}
    def model(p,full=False):
        Tc,P,r1,r2,ci,l2,u=p;i=np.arccos(ci);ch=((np.degrees(i)-o.inclination)/o.inclination_error)**2+((u-.35)/.1)**2;Q={}
        for s,(t,y) in L.items():
            h=hid(dist(t,Tc,P,i),r1,r2,u);m=1-l2*h;yy=y-F[s]*(1-h);v=t-t.mean();B=np.c_[np.ones(len(t)),v,v*v,v**3]*m[:,None];r=yy-B@np.linalg.lstsq(B,yy,rcond=None)[0];ch+=(r/sig[s])@(r/sig[s]);Q[s]=r
        return (ch,Q) if full else ch
    def walk(x,n,st):
        cx=model(x);out=[];best=(cx,x);cov=np.diag((st*.35)**2)
        for j in range(n):
            if j in(n//4,n//2): cov=np.cov(np.array(out[j//2:]).T)*.48+np.diag((st*1e-3)**2)
            y=rng.multivariate_normal(x,cov);y[4]=abs(y[4]);cy=model(y) if y[3]>.002 else 1e99
            if np.log(rng.random())<(cx-cy)/2: x,cx=y,cy
            if cx<best[0]: best=(cx,x)
            out.append(x)
        return best,np.array(out)
    st=np.array([.003,.0003,.0008,.0005,.004,.0003,.05]);b,_=walk(np.array([3630.986,153.0429,.0524,.0122,.016,.128,.3]),2500,st);Q=model(b[1],True)[1];sig.update({s:Q[s].std() for s in Q});b,ch=walk(b[1],9000,st);ch=ch[4500:]
    print('left over, ppm:',{s:round(v*1e6) for s,v in sig.items()});[print(f'  {n:5s}{q.mean():.5f} +- {q.std():.5f}') for n,q in zip('mid period r1/a r2/a cos_i depth u'.split(),ch.T)]
    g=lambda x:f'{np.median(x):.3f} +- {(np.percentile(x,84)-np.percentile(x,16))/2:.3f}';n=len(ch);i=np.arccos(ch[:,4]);K=rng.normal(o.semi_amplitude_primary,o.semi_amplitude_primary_error,n);a1=K*ch[:,1]*86400*np.sqrt(1-e*e)/2/np.pi/np.sin(i)/6.957e5
    def weights(k): a=a1*(1+k);M=(a/215.032)**3/(ch[:,1]/365.25)**2;m1,m2=M*k/(1+k),M/(1+k);R1,R2=ch[:,2]*a,ch[:,3]*a;print('   giant',g(m1),'Msun',g(R1),'Rsun, log g',g(4.438+np.log10(m1/R1**2)),'| hidden',g(m2),'Msun',g(R2),'Rsun, log g',g(4.438+np.log10(m2/R2**2)),'| apart',g(a),'Rsun')
    k=rng.normal(float(z['k']),float(z['kerr']),n);print('tilt',g(np.degrees(i)),'; weights with the beats ratio',g(k));weights(k)
    sky=1-rng.normal(o.semi_major_axis,o.semi_major_axis_error,n)/rng.normal(o.parallax,o.parallax_error,n)*215.032/a1;print('share of the G light from the sky orbit and that ratio',g(sky/(1+k)),'; eclipse depth in TESS',g(ch[:,5]))
    sb=ch[:,5]/(1-ch[:,5])*(ch[:,2]/ch[:,3])**2;x=lambda T,l:14388/(l*T);T1=rng.uniform(4900,5300,n);c=np.expm1(x(T1,.77))/sb;T2=14388/.77/np.log1p(c);G=ch[:,5]/(1-ch[:,5])*(np.expm1(x(T1,.62))/np.expm1(x(T2,.62)))/(np.expm1(x(T1,.77))/np.expm1(x(T2,.77)));b2=G/(1+G);print('hidden star against the giant at 4900-5300 K:',g(T2),'K; the eclipse carried over to G',g(b2));k2=sky/b2-1;print('ratio without the beats, from the eclipse and the sky orbit',g(k2));weights(k2)
    front=2*np.pi;nu=np.pi/2-w;E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));nu0=-np.pi/2-w;E0=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu0/2));d=(((E-e*np.sin(E))-(E0-e*np.sin(E0)))/2/np.pi%1)*b[1][1];print(f'crossing in front {d:.2f} d after each hiding, {100*(1-ch[:,5].mean())*(ch[:,3]/ch[:,2]).mean()**2:.1f}% deep at most before the giant\'s darkened edge is counted')
    import datetime;D=lambda t:(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=t+5455)).strftime('%Y-%m-%d %H:%M')
    for j in range(5,10): q=b[1][0]+j*b[1][1];print('  behind',D(q),'  in front',D(q-b[1][1]+d))
if __name__=='__main__':
    a=sys.argv[1]
    if a=='fetch': [fetch(s) for s in SEC]
    else: {'light':light,'waves':waves,'eclipse':eclipse}[a]()
