"""R2937's third star foretold, one reading a column: how fast the pair as a whole moves along our line of sight, day by day, for Gaia DR4's epoch velocities to test.   python3 sealed.py > r2937-forecast.txt   (r2937-forecast.csv, every 5 d of 2014.6-2020.1)
Scaled to a pair of 2.4 Msun (Gaia's K1 of 58.9 km/s with like stars); the speed goes as the cube root of that."""
import json,ctypes,numpy as np,pandas as pd,tilt as T,predict as P
s=T.S('R2937');A=[np.array(x) for x in json.load(open(T.H+'tilt-R2937.json'))];c=np.array([s.chi(x)[0] for x in A]);i=np.argsort(c);keep=[]
for j in i:
    if c[j]<1.4*c[i[0]] and all(abs(A[j][5]-k[5])>.08 for k in keep): keep.append(A[j])
g=np.arange(-130.,1870.,5.);O=[]
for x in keep:
    m=np.empty(3);st=np.empty(18);R=np.empty(3);L=np.empty(4);T.Lb.stl_(ctypes.byref(s.d),T.p_(np.ascontiguousarray(x)),T.p_(m),T.p_(st),T.p_(R),T.p_(L));b=g[::-1].copy();o=np.empty((len(b),18));T.Lb.states(T.p_(m),T.p_(st),T.cd(s.Ec+s.off),T.cd(s.d.h),T.p_(b),len(b),T.p_(o));v=-(m[0]*o[:,11]+m[1]*o[:,14])/(m[0]+m[1])*1731.45684*(2.4/2.2)**(1/3);O.append(v[::-1]);e3=np.hypot(x[7],x[8])
    print('chi2 %.0f  P3 %.2f d  m3/pair %.3f  e3 %.3f  lean %.0f  inner e %.3f  swing %.1f km/s either way'%(s.chi(x)[0],np.exp(x[5]),np.exp(x[4]),e3,np.degrees(np.arccos(np.clip(np.cos(np.arccos(x[11]))*np.cos(np.arccos(x[9]))+np.sin(np.arccos(x[11]))*np.sin(np.arccos(x[9]))*np.cos(x[10]),-1,1))),np.hypot(x[2],x[3]),np.ptp(v)/2))
O=np.array(O);pd.DataFrame(np.c_[g,O.T.round(2)],columns=['btjd']+['rv_%.0f_d'%np.exp(x[5]) for x in keep]).to_csv(T.H+'r2937-forecast.csv',index=False)
