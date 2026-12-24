"""Second-eclipse depths of relation.py's clean rows on the same QLP light curves: a flat-bottomed dip with the primary's ingress shape and the length the orbit
gives, slid over the phases the orbit allows (+-0.015 P or 0.05 d if circular, else 0.05 P or 0.12 d, up to 0.08 P), each eclipse with its own linear baseline;
the depth is the weighted mean over eclipses. Writes secondaries.csv; relation.py reads it.
Run from the repository root:  python3 reviews/duet-findings/masses/companions/secondaries.py   (after eclipse_fit.py; under 1 min)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import math,warnings,numpy as np,pandas as pd,eclipse_fit as fit,relation
from multiprocessing import Pool
warnings.filterwarnings('ignore');H=fit.H;D=relation.d.set_index('row_id')
def phi2(e,w):
    def M(nu): E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));return E-e*math.sin(E)
    return ((M(-math.pi/2-w)-M(math.pi/2-w))/(2*math.pi))%1
def job(r):
    x=D.loc[r];P,T0,e=x.P,x.T0,x.e_use;w=math.radians(x.w) if e>0 else 0;ph=phi2(e,w);es=e*math.sin(w);L=fit.load(int(x.tic))
    w2=x.T14_h/24*(1+es)/(1-es);pad=max(.6*w2,.08);sl=max(.015*P,.05) if e==0 else min(.08*P,max(.05*P,.12));T=[];out=[]
    for s,t,f in L:
        for n in range(math.floor((t[0]-T0)/P)-1,math.ceil((t[-1]-T0)/P)+1):
            c=T0+(n+ph)*P;m=np.abs(t-c)<sl+w2/2+pad
            if m.sum()>=30: T.append((t[m]-c,f[m]/np.median(f[m])))
    for c in np.linspace(-sl,sl,int(2*sl/(.12*w2))|1):
        R=[]
        for t,y in T:
            m=np.abs(t-c)<w2/2+pad;tt=t[m]-c;q=np.clip((w2/2-np.abs(tt))/(max(x.f_ing,.02)*w2),0,1)
            if m.sum()<20 or (q>.5).sum()<5 or ((q==0)&(tt<0)).sum()<4 or ((q==0)&(tt>0)).sum()<4: continue
            B=np.c_[-q,np.ones(len(tt)),tt];co,*_=np.linalg.lstsq(B,y[m],rcond=None);R.append((co[0],np.linalg.inv(B.T@B)[0,0]*np.var(y[m]-B@co)*3))
        if not R: continue
        R=np.array(R);wt=1/(R[:,1]+1e-8);out.append((c,(R[:,0]*wt).sum()/wt.sum(),max(wt.sum()**-.5,(1.2533*1.4826*np.median(np.abs(R[:,0]-np.median(R[:,0])))/len(R)**.5) if len(R)>3 else 0),len(R)))
    if not out: return None
    O=np.array(out);sn=O[:,1]/O[:,2];i=sn.argmax();return dict(row_id=r,sec_depth=O[i,1],sec_err=O[i,2],sec_n=int(O[i,3]),sec_phase=(ph+O[i,0]/P)%1,orbit_phase=ph,sn=sn[i])
if __name__=='__main__':
    with Pool(4) as p: z=pd.DataFrame([o for o in p.map(job,list(D.index[D.good]),chunksize=2) if o])
    z.round(6).to_csv(os.path.join(H,'secondaries.csv'),index=False,lineterminator='\n');z=z.join(D[['d2']],on='row_id');b=z[(z.sn>5)&z.d2.notna()];print(len(z),'rows,',(z.sn>5).sum(),'second eclipses over 5 sigma; against the tabled depths of',len(b),': ratio 16, 50, 84%',np.round((b.sec_depth/b.d2).quantile([.16,.5,.84]).values,2))
