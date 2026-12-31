"""Where the missing light comes from: the picture out of eclipse less the picture in it, summed over every sector's main eclipses, its centre against the star's place -> place.csv.   python3 place.py ROW ...   (needs history.py fetch)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,re,numpy as np,pandas as pd,history as Y
from depth import q,H
from multiprocessing import Pool
def one(row):
    P,T0=q.Puse[row],q['T0'][row];T=q['T14'][row];T=T if T==T else 2.4*P**.33;h=float(np.clip(T/48,.015,min(.12*P,1.2)));O=[]
    for fn in glob.glob(f'{Y.lk.O}{int(q.tic[row])}-*.npz'):
        try: t,_,c,bg,(x,y),R=Y.lk.lc(fn,q.ra_deg[row],q.dec_deg[row],cad=30)
        except Exception: continue
        m=np.median(bg);ok=bg<m+6*1.48*np.median(abs(bg-m))+30;d=(t-T0+P/2)%P-P/2;i=ok&(abs(d)<.45*h);o=ok&(abs(d)>1.3*h)&(abs(d)<2.8*h+.1)
        if i.sum()<3 or o.sum()<6: continue
        D=c[:,:,o].mean(2)-c[:,:,i].mean(2);n=np.std(c[:,:,o],2)*np.sqrt(1/i.sum()+1/o.sum());yy,xx=np.mgrid[:15,:15];g=[]
        for sx in (x,): pass
        best=None
        for u in np.arange(-3,3.01,.25):          # a round star 0.75 px wide, moved about the target's place
            for v in np.arange(-3,3.01,.25):
                p=np.exp(-((xx-x-u)**2+(yy-y-v)**2)/2/.75**2);k=R<5;a=(p[k]@D[k])/(p[k]@p[k]);z=((D[k]-a*p[k])**2).sum()
                if a>0 and (best is None or z<best[0]): best=(z,u,v,a)
        if best: O.append((best[1],best[2],best[3]*np.sqrt((p[k]**2).sum())/np.median(n[k])))
    if not O: return row,np.nan,np.nan,0,0
    O=np.array(O);j=O[:,2]>6;O=O[j] if j.any() else O[[O[:,2].argmax()]];w=np.minimum(O[:,2],40);return row,round((w*O[:,0]).sum()/w.sum(),2),round((w*O[:,1]).sum()/w.sum(),2),len(O),round(O[:,2].max(),1)
if __name__=='__main__':
    R=sys.argv[1:] or open(H+'candidates.txt').read().split()
    with Pool(4) as p: d=pd.DataFrame(p.map(one,R,chunksize=2),columns='row dx dy sectors signal'.split())
    d['off_px']=np.hypot(d.dx,d.dy).round(2);d.to_csv(H+'place.csv',index=False);print(d.off_px.describe());print(d[d.off_px>.8].to_string(index=False))
