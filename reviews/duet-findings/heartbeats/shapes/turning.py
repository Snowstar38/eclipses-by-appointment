"""Do the stretched orbits of passed.csv turn? omega from the tide's shape in each sector, e held at its value from all -> turning.csv, turning-output.txt (1 min)"""
import shapes as K,numpy as np,pandas as pd,sys
from multiprocessing import Pool
p=pd.read_csv(K.H+'passed.csv').set_index('row')
def one(r):
    q=p.loc[r];L=K.h.sect(r,cad=30);O=[]
    for v in L:
        try: x,y,s,hw=K.fold(r,[v])
        except Exception: continue
        if len(x)<120: continue
        W=q.w+np.arange(-60,61,1.);Z=[];
        for w in W: V,_=K.cols(x,q.e,np.radians(w),hw);z,c=K.solve(V,y,s);Z.append(z if c[1]>0 else 1e9)
        Z=np.array(Z);j=int(Z.argmin());V,_=K.cols(x,q.e,np.radians(W[j]),hw);c=K.solve(V,y,s)[1];m=V[:,1:]@c[1:];dof=len(x)/4;k=Z<Z[j]*(1+1/dof);O.append((v[0],round(v[1].mean(),1),W[j],max(1.,np.ptp(W[k])/2)))
    if len(O)<3: return None
    a=np.array(O);t=(a[:,1]-a[:,1].mean())/365.25;A=np.c_[t*0+1,t]/a[:,3:4];C=np.linalg.inv(A.T@A);c=C@A.T@(a[:,2]/a[:,3]);z=a[:,2]-np.c_[t*0+1,t]@c;c0=((a[:,2]-np.average(a[:,2],weights=a[:,3]**-2))/a[:,3]);x2=(z/a[:,3])@(z/a[:,3]);sc=max(1,(x2/max(1,len(a)-2))**.5)
    return dict(row=r,P=q.P,e=q.e,rate=round(c[1],2),err=round(C[1,1]**.5*sc,2),chi2=round(x2,1),chi2_still=round(c0@c0,1),sectors=' '.join(f'{int(v[0])}:{v[2]:.0f}+-{v[3]:.0f}' for v in O))
if __name__=='__main__':
    with Pool(4) as P: d=pd.DataFrame([v for v in P.map(one,sys.argv[1:] or list(p.index)) if v])
    d['sigma']=(d.rate/d.err).round(1);d=d.sort_values('sigma',ascending=False);t=d.to_string(index=False);print(t)
    if not sys.argv[1:]: d.to_csv(K.H+'turning.csv',index=False);open(K.H+'turning-output.txt','w').write('omega from the tide, degrees; rate in degrees a year\n'+t+'\n')
