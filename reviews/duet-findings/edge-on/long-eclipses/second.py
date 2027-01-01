"""The other eclipse of each star, at any phase, all sectors together.   second.py"""
import numpy as np,pandas as pd,json,solve as S,eclfit as E,longfit as L
from multiprocessing import Pool
S.FILES={}
for s in('plan.json','plan1.json'):
    for j in json.load(open(L.C+s)): S.FILES.setdefault(j[0],[]).append('%d-%d-%d'%tuple(j[3:6]))
def one(a):
    r,P,T0,wd,ing,dep=a;D=S.light(r);O=[]
    lo=min(x[1][0] for x in D);hi=max(x[1][-1] for x in D);R=[]
    for ph in np.arange(1.3*wd/P,1-1.3*wd/P,.12*wd/P):
        b=[S.look(D,T0+(n+ph)*P,wd,ing) for n in range(int((lo-T0)/P)-1,int((hi-T0)/P)+2)];b=[x for x in b if x and np.isfinite(x[1])]
        if b: w=np.array([1/(x[1]**2+(.0006*dep)**2) for x in b]);d=np.array([x[0] for x in b]);R.append((ph,(w*d).sum()/w.sum(),np.sqrt(1/w.sum()),len(b)))
    if len(R)<5: return r,None
    R=np.array(R);z=R[:,1]/np.hypot(R[:,2],1.48*np.median(abs(R[:,1]-np.median(R[:,1]))));i=z.argmax();return r,(R[i,0],R[i,1],z[i],R[i,3],-z.min(),len(R)*.12*wd/P)
if __name__=='__main__':
    import sys;c=pd.read_csv(sys.argv[1]);c=c[c.P.notna()];J=[(x.row,x.P,x.T0,x.w_h/24,min(max(x.ing,.05),.49),x.ppt) for x in c.itertuples()]
    with Pool(4) as p: X=p.map(one,J,chunksize=1)
    pd.DataFrame([dict(row=r,**(dict(zip(('ph2','ppt2','z2','n2','zneg','cover'),v)) if v else {})) for r,v in X]).to_csv(sys.argv[2],index=False)
    for (r,v),j in zip(X,J): print(r,'P%.2f dep %.0f'%(j[1],j[5]),None if v is None else 'phase %.3f depth %.2f z %.1f seen %d | deepest rise z %.1f | phases covered %.2f'%v)
