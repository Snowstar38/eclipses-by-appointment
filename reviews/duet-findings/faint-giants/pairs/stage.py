"""timing of every on-star candidate with the settled periods and all sectors."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd,pickle,coh,oc,bls
from alias import peaks
from types import SimpleNamespace as SN
from concurrent.futures import ProcessPoolExecutor
V=bls.W
def width(t,l,P):
    """phase and width (d) of the main eclipse at a fixed period"""
    y=l/np.std(l);nb=200;b=((t/P)%1*nb).astype(int)%nb;s=np.bincount(b,y,nb);n=np.bincount(b,minlength=nb);s=np.r_[s,s];n=np.r_[n,n];best=(-1,)
    for w in(6,9,13,18,26,38):
        a=np.convolve(s,np.ones(w),'valid')[:nb];c=np.convolve(n,np.ones(w),'valid')[:nb];g=np.where((a<0)&(c>4),a*a/np.maximum(c,1)/(1-np.minimum(c/len(t),.9)),0);j=g.argmax()
        if g[j]>best[0]: best=(g[j],(j+w/2)/nb*P,w/nb*P)
    return best[1],best[2]
def one(a):
    q,i,P,r=a
    try:
        t,l,y,s=coh.joined(coh.light(q,i));l0=l;best=None;c=[]
        for D0 in(0.,):
            for p in peaks(t,np.clip(y,-8,3)-np.mean(np.clip(y,-8,3)),P):
                T0,w=width(t,l,p);z=oc.star((q,SN(source_id=i,P=p,T0=T0,w_d=w),r),full=True)
                if not isinstance(z,tuple): continue
                c.append((z[0]['raw'],z[0]['raw0'],p,z,w))
        if not c: return (dict(source_id=i,err='none'),None,None)
        # the clock must be the best even when no swing is allowed for, unless the swing with 0 < k < 4 does ten times better
        c.sort(key=lambda v:v[1]);b=c[0];d=sorted([v for v in c if .1<abs(v[3][0]['k'])<3.5 and v[3][0]['n']>=c[0][3][0]['n']-1],key=lambda v:v[0])     # either sign may win, so that the wrong sign counts the accidents
        if d and b[1]-d[0][0]>12 and b[1]>2*d[0][0]: b=d[0]
        z=b[3];return (z[0]|dict(w=b[4],npk=len(c)),z[1],z[2])
    except Exception as e: return (dict(source_id=i,err=repr(e)[:80]),None,None)
if __name__=='__main__':
    al=pd.read_csv(V+'alias.csv');tab=pd.read_pickle(V+'sample.pkl').drop_duplicates('source_id').set_index('source_id');lc=V+'lcall/0000.npz';al['P']=np.where(al.P<.25,al.P*2,al.P)
    have=set(np.unique(np.load(lc)['id']).tolist());J=[(lc,int(i),P,SN(**tab.loc[i].to_dict())) for i,P in zip(al.source_id,al.P) if i in have]
    with ProcessPoolExecutor(4) as p: R=list(p.map(one,J,chunksize=2))
    pickle.dump(R,open(V+'stage.pkl','wb'));o=pd.DataFrame([x[0] for x in R]);o.to_csv(V+'stage.csv',index=False);print(len(o))
