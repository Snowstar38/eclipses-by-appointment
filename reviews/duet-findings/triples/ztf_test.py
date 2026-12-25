"""A three-body solution of switch_photodyn.py against the ZTF DR23 points near the pair's eclipses, which are not in its fit.
Run: GAIA=1 python3 reviews/duet-findings/triples/ztf_test.py R1857 [half window in days] > reviews/duet-findings/triples/ztf-test-R1857-output.txt   (writes ztf-test-<row>.csv the first time)"""
import os,sys,json,numpy as np
import switch_photodyn as S
A=S.A;r=sys.argv[1];h=float(sys.argv[2]) if len(sys.argv)>2 else .2;c=S.ROWS[r];f=os.path.join(S.H,f'ztf-test-{r}.csv')
if not os.path.exists(f):
    sys.path.insert(0,os.path.join(S.H,'..','ztf'));import ztf_lc;O=[]
    for q in ztf_lc.lightcurves(c['ra'],c['dec']):
        for t,m,e in zip(q['t'],q['mag'],q['err']): O.append((q['objectid']%10**9,'gri'.index(q['filter']),t+69.2/86400,m,e))
    np.savetxt(f,sorted(O,key=lambda o:o[2]),fmt=['%d','%d','%.5f','%.4f','%.4f'],delimiter=',',header='object,band_0g_1r_2i,btjd,mag,err',comments='')
D=np.loadtxt(f,delimiter=',',skiprows=1);q=json.load(open(os.path.join(S.H,f'switch-{r}.json')));S.setup(r);x=np.array(q['x']);t=D[:,2]
S.BACK=max(S.BACK,A.T0R-t.min()+30);S.FWD=max(S.FWD,t.max()-A.T0R+30);F=S.flux(x,t);E=S.seasons(x,t.min()-15,t.max()+15,99);C=np.array([o[1] for o in E]);I=np.abs(t[:,None]-C).argmin(1);d=t-C[I];near=np.abs(d)<h;y=np.zeros(len(t));sg=np.zeros(len(t))
for o in np.unique(D[:,0]):
    k=D[:,0]==o;b=k&~near
    for i in np.where(k)[0]:
        w=b&(np.abs(t-t[i])<60);y[i]=10**(-.4*(D[i,3]-np.median(D[w if w.sum()>4 else b,3])))
    sg[k]=np.hypot(1.4826*np.median(np.abs(y[b]-1)),D[k,4]*0)
print(r,'%d points, scatter g %.3f r %.3f; %d within %.2f d of a conjunction; %d inside a foretold eclipse'%(len(t),np.median(sg[D[:,1]==0]),np.median(sg[D[:,1]==1]),near.sum(),h,(F<.998).sum()))
yr=lambda v:2000+(v+2457000-2451544.5)/365.25;k=F<.998;e=np.hypot(sg,.02*(1-F)/.1)
print('chi2 of the %d points foretold in eclipse: none %.1f, model %.1f'%(k.sum(),(((y-1)/sg)[k]**2).sum(),(((y-F)/e)[k]**2).sum()))
b=near&~k;print('chi2 of the %d others near conjunctions: none %.1f'%(b.sum(),(((y-1)/sg)[b]**2).sum()))
for a in np.arange(np.floor(yr(t.min())*2)/2,yr(t.max()),.5):
    m=k&(yr(t)>=a)&(yr(t)<a+.5)
    if m.sum(): w=(1-F[m])/sg[m]**2;print('  %.1f-%.1f: %d points, size of the eclipse over the model\'s %.2f +- %.2f'%(a,a+.5,m.sum(),(w*(1-y[m])).sum()/(w*(1-F[m])).sum(),(w*(1-F[m])).sum()**-.5))
for i in np.where(k|(near&(np.abs(y-1)>4*sg)))[0]: print('  %.4f %s %s %+d %+.0f min  %.3f +- %.3f  model %.3f'%(t[i],S.iso(t[i])[:10],'gri'[int(D[i,1])],E[I[i]][0],d[i]*1440,y[i],sg[i],F[i]))
