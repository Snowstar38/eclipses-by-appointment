"""Where the light goes missing: difference image centroid, pixels from the star.  place.py ev.csv out"""
import sys,numpy as np,pandas as pd,longfit as L
from multiprocessing import Pool
yy,xx=L.yy,L.xx
def one(a):
    f,rows=a;s=int(f.split('-')[0]);Z=np.load(L.C+('lc' if s>98 else 'lc1')+'/'+f+'.npz');t=Z['t'];O=[]
    for r,tc,w in rows:
        xy=Z[r+'|xy'];_,_,bg,g=L.light(Z[r].astype(float),xy);h=w/48;i=np.abs(t-tc)<.6*h;ol=(t<tc-1.35*h)&(t>tc-1.35*h-1.);or_=(t>tc+1.35*h)&(t<tc+1.35*h+1.);S=[g[:,:,k].mean(2) for k in(ol,or_) if k.sum()>8]
        if i.sum()<3 or not S: O.append((r,f,np.nan,np.nan));continue
        D=np.mean(S,0)-g[:,:,i].mean(2);b=np.mean(S,0);o=[]
        for im in(D,b):
            p=np.array(xy,float)
            for _ in range(10):
                k=np.exp(-((xx-p[0])**2+(yy-p[1])**2)/2.42)*np.clip(im,0,None);q=k.sum();p=np.array([(k*xx).sum()/q,(k*yy).sum()/q]) if q>0 else p
            o.append(p)
        O.append((r,f,np.hypot(*(o[0]-xy)),np.hypot(*(o[0]-o[1]))))
    return O
if __name__=='__main__':
    e=pd.read_csv(sys.argv[1]);J=[(f,list(g[['row','t_raw','w_h']].itertuples(index=False,name=None))) for f,g in e.groupby('f')]
    with Pool(4) as p: R=[x for v in p.map(one,J) for x in v]
    d=pd.DataFrame(R,columns=['row','f','off_star','off_light']);d.to_csv(sys.argv[2],index=False);print(d.off_star.describe().round(2).to_dict());print(d[(d.off_star>.5)|d.off_star.isna()].round(2).to_string())
