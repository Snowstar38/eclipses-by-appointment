import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b03')
import lc, refit, numpy as np, json
SL=refit.SLmod()
def kepler(M,e):
    E=M+e*np.sin(M)
    for _ in range(30): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return E
def kumar(phase,e,w,inc,ph_peri):
    M=2*np.pi*(phase-ph_peri); E=kepler(M,e)
    v=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2)); r=1-e*np.cos(E)
    return (1-3*np.sin(inc)**2*np.sin(v+w)**2)/r**3
def fitstar(tic,side,nb=100):
    A=json.load(open(f'/home/user/work/fits/{tic}.json')); P,T0=A['P'],A['T0']
    orow=refit.orbit_row(tic); e0=float(orow['eccentricity']); w0=np.deg2rad(float(orow['arg_periastron']))
    t,f,s,g=lc.load(tic)
    y=np.zeros(len(f))
    for sid in np.unique(s*100+g):
        i=np.where(s*100+g==sid)[0]
        c=np.polyfit(t[i]-t[i].mean(),f[i],3 if len(i)>400 else 1)
        y[i]=f[i]/np.polyval(c,t[i]-t[i].mean())-1
    ok=np.abs(y)<0.05
    x,b,c=lc.fold_bins(t[ok],y[ok],P,T0,nb=nb); good=np.isfinite(b)
    sd=lc.mad(y[ok])/np.sqrt(np.maximum(c,1))
    def run(es,ws,incs,dphs,rel):
        best=(1e99,)
        for e in es:
            for w in ws:
                base=-((SL.conj(np.array([1.0,e,w,0.0]),side))%1) if rel else 0.0
                for inc in incs:
                    for dph in dphs:
                        k=kumar(x[good],e,w,inc,base+dph)
                        M=np.vstack([k,np.ones(good.sum())]).T
                        cf,*_=np.linalg.lstsq(M/sd[good,None],b[good]/sd[good],rcond=None)
                        chi=(((b[good]-M@cf)/sd[good])**2).sum()
                        if chi<best[0]: best=(chi,e,np.rad2deg(w),np.rad2deg(inc),base+dph,cf[0]*1e3,cf[1]*1e3)
        return best
    incs=np.deg2rad(np.arange(25,91,5))
    b1=run([e0],[w0],incs,np.arange(-0.06,0.061,0.005),True)
    b2=run(np.arange(0.1,0.85,0.05),np.deg2rad(np.arange(0,360,15)),np.deg2rad([40,60,80]),np.arange(-0.08,0.081,0.02),True)
    chi0=(((b[good]-np.average(b[good],weights=1/sd[good]**2))/sd[good])**2).sum()
    print(tic,'dip at conj',side,'| Gaia e=%.3f w=%.0f | flat-line chi2 %.0f, p2p %.1f ppt, nbins %d'%(e0,np.rad2deg(w0),chi0,(np.nanmax(b)-np.nanmin(b))*1e3,good.sum()))
    for lab,bb in (('Gaia e,w fixed',b1),('free e,w (coarse grid)',b2)):
        print('  %s: chi2 %.0f  e=%.2f w=%.0f i=%.0f ph_peri=%+.3f S=%.3f ppt'%(lab,bb[0],bb[1],bb[2],bb[3],bb[4],bb[5]))
    mod=b1[5]*kumar(x,b1[1],np.deg2rad(b1[2]),np.deg2rad(b1[3]),b1[4])+b1[6]
    print('  data  :',' '.join('%.1f'%(v*1e3) for v in b[::2]))
    print('  model :',' '.join('%.1f'%v for v in mod[::2]))
for tic,side in (('93954467','B'),('82586655','A')):
    fitstar(tic,side)
