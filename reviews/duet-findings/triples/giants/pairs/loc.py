"""Where in the pixels a short clock sits, and its shape.  python3 loc.py cand.csv(row,P) out.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,json,collections,numpy as np,pandas as pd,warnings
from multiprocessing import Pool
import inner as I
warnings.filterwarnings('ignore');C=I.C
def cen(D,xy):
    r=np.hypot(I.xx-xy[0],I.yy-xy[1]);p=np.array(xy,float)
    for _ in range(12):
        k=np.exp(-((I.xx-p[0])**2+(I.yy-p[1])**2)/(2*1.2**2))*np.clip(D,0,None);s=k.sum()
        if s<=0: return np.nan,np.nan
        p=np.array([(k*I.xx).sum()/s,(k*I.yy).sum()/s])
    return p[0]-xy[0],p[1]-xy[1]
def ccd(a):
    fn,L=a;t,K,Y,ok,cr=I.frame(fn);Z=np.load(fn);O=[]
    if Y is None: return O
    for r,P in L:
        if r not in K: continue
        y=Y[K.index(r)];T=t[ok];z=y[ok];xy=Z[r+'|xy']
        # refine the period inside the sector
        best=None;nb=24
        for p in P*(1+np.linspace(-1,1,41)*.5*P/27):
            k=((T/p)%1*nb).astype(int);n=np.bincount(k,minlength=nb);m=np.bincount(k,z,minlength=nb)/np.maximum(n,1);c=((np.clip(z,-.5,.5)-m[k])**2).sum()
            if best is None or c<best[0]: best=(c,p,m,k)
        c,p,m,k=best;m=m-np.median(m);tm=m[k];tm=tm-tm.mean();amp=(tm@tm)
        dep=np.median(m[np.argsort(m)[-12:]])-m.min();mn=np.array([m[k==-1].mean() if 0 else 0]);ph0=m.argmin();opp=np.median(m[np.argsort(m)[-12:]])-min(np.roll(m,-ph0)[9:16])
        f=Z[r].astype(float);a1,a2,bg,g=I.light(f,xy);med=np.median(a1);img=np.zeros((7,7))
        for i in range(7):
            for j in range(7):
                q=g[i,j];lv=np.median(q);u=np.arange(len(t));w=np.searchsorted(t,t-.75),np.searchsorted(t,t+.75)
                cs=np.r_[0,np.cumsum(q)];s=(cs[w[1]]-cs[w[0]])/(w[1]-w[0]);h=(q-s)[ok];img[i,j]=(h@tm)/amp/med
        dx,dy=cen(img,xy);sx,sy=cen(np.median(g,2),xy);rr=np.hypot(I.xx-xy[0],I.yy-xy[1]);nz=1.48*np.median(abs(img[rr>2.5]-np.median(img[rr>2.5])))
        O.append((r,int(os.path.basename(fn).split('-')[0]),round(p,5),round(dep*1e3,2),round(opp*1e3,2),round(amp/len(T)/I.mad(z-tm)**2*len(T),0),dx,dy,sx,sy,img[rr<1.6].sum(),img[rr<2.6].sum(),img.max()/nz,round(np.median(a2)/med,2)))
    return O
if __name__=='__main__':
    d=pd.read_csv(sys.argv[1]);W=dict(zip(d.row,d.P));G=collections.defaultdict(list)
    for pl,l in(('plan.json','lc'),('plan1.json','lc1')):
        for j in json.load(open(C+pl)):
            if j[0] in W:
                fn=C+l+'/%d-%d-%d.npz'%tuple(j[3:6])
                if os.path.exists(fn): G[fn].append((j[0],W[j[0]]))
    with Pool(4) as p: O=[x for v in p.imap_unordered(ccd,sorted(G.items(),key=lambda x:-len(x[1]))) for x in v]
    pd.DataFrame(O,columns='row s P dep opp chi dx dy sx sy a1 a2 psn crowd'.split()).round(4).to_csv(sys.argv[2],index=False);print(len(W),len(O))
