"""A test the fits never saw: R983's main eclipse of 2018 November (sector 5, TESS-SPOC light: 136.0 +- 0.3 ppt at BTJD 1450.054; ../../host-table/sparse-rows-epochs.csv).   python3 heldout.py"""
import json,ctypes,numpy as np,tilt as T,predict as P
s=T.S('R983')
for x in json.load(open(T.H+'tilt-R983.json'))[:7]:
    x=np.array(x);c=s.chi(x)[0]
    if c>600: continue
    t,g,k,R,L=P.passes(s,x,1400.);i=np.flatnonzero((k==0)&(abs(t-1450.05)<1));tc=t[i[0]];u=np.sort(np.r_[tc+np.arange(-.4,.4,.01),2178.89+np.arange(-.4,.4,.01)]);ex=np.full(len(u),.007);o=np.empty(len(u));rv=np.empty(3*len(u));z=np.empty(2*len(u));m=np.empty(3);st=np.empty(18);T.Lb.stl_(ctypes.byref(s.d),T.p_(x),T.p_(m),T.p_(st),T.p_(R),T.p_(L));T.Lb.run(T.p_(m),T.p_(st),T.cd(s.Ec+s.off),T.cd(s.d.h),T.p_(u),T.p_(ex),len(u),T.p_(R),T.p_(L),s.d.ld,T.p_(o),T.p_(rv),T.p_(z));a=u<2000
    print('P3 %5.0f d chi2 %.0f: foretold %.3f, %.1f ppt; the eclipse of 2020 is %.1f ppt here (145.4 seen)'%(np.exp(x[5]),c,tc,1e3*(1-o[a].min()),1e3*(1-o[~a].min())))
