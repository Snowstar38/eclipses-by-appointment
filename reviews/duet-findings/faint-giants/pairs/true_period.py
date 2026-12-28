"""The pairs' own periods, asked again: every sector of QLP light of the 75 solid giants, folded on 1/3 to 3 times the period of giants-with-pairs.csv.  Each point is foretold by the others of its phase in the same sector, so a longer period wins only if its eclipses really differ, and a shorter one only if they do not.
python3 reviews/duet-findings/faint-giants/pairs/true_period.py > reviews/duet-findings/faint-giants/pairs/true-period-output.txt   (network, 3 min; writes true-periods.csv, and true_period and light into giants-with-pairs.csv)"""
import os,sys,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../long-orbits');import qlp,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
VSX={417436070:2.6387,435965748:4.0861,389415385:1.96287,105515178:2.02506,282847378:2.46599,318176980:9.0876,312366523:1.4347,440442196:1.45453,97210244:4.104569,366713722:.188827}   # Earthshine's look at VSX, where it differs
# settled from the table this writes and the folds themselves (and, for the first nine, VSX's own period)
MULT={417436070:2,435965748:2,389415385:2,105515178:2,282847378:2,318176980:2,97210244:3,312366523:2/3,440442196:2/3,420736997:2,242132789:2,154821076:2,76875059:2/3,247356175:2/3};WAVE={139235898:'pulsation',315287192:'smooth wave',265065190:'smooth wave'}
Q=((1/3,'1_3'),(1/2,'1_2'),(2/3,'2_3'),(1,'1'),(3/2,'3_2'),(2,'2'),(3,'3'))
def one(a):
    i,P=a;L=qlp.allsec(i);B={n:0. for _,n in Q};N=0;d=max(P/36,.012);seen={n:0 for _,n in Q}
    for s,(t,f) in L.items():
        k=np.floor(t*144).astype(int);u,ix=np.unique(k,return_inverse=True);n=np.bincount(ix);t=np.bincount(ix,t)/n;f=np.bincount(ix,f)/n;f/=np.median(f);w=max(2.2*P,1.);lo,hi=np.searchsorted(t,t-w/2),np.searchsorted(t,t+w/2);y=f-np.array([np.median(f[p:q]) for p,q in zip(lo,hi)]);y-=np.median(y);sg=1.48*np.median(abs(y));m=(y<5*sg)&(y>np.quantile(y,.002)*1.5);t,y=t[m],y[m]
        if len(t)<300 or t[-1]-t[0]<max(12,2.2*P): continue
        def resid(q):
            nb=max(6,int(round(q/d)));b=np.floor((t/q%1)*nb).astype(int);c=np.bincount(b,minlength=nb);v=np.bincount(b,y,minlength=nb)/np.maximum(c,1);r=(y-v[b])*np.sqrt(np.maximum(c[b],1)/np.maximum(c[b]-1,1));k=c[b]>1;return np.mean(np.clip(r[k],-6*sg,6*sg)**2)       # each point against the others of its phase
        R={n:resid(P*m) for m,n in Q};base=min(R.values());N+=1
        for m,n in Q: B[n]+=len(t)/6*np.log(R[n]/base) if R[n]>0 else 0       # ten-minute points of one hour count as one
    return i,P,N,B
if __name__=='__main__':
    T=pd.read_csv(H+'giants-with-pairs.csv');T=T[T.standing=='solid'];O=[]
    with ProcessPoolExecutor(4) as p: R=[r for r in p.map(one,list(zip(T.tic,T.pair_period))) if r[2]]
    for i,P,n,B in R:
        m=min(B.values());ok=[(q,k) for q,k in Q if B[k]<m+12];q,k=ok[0]       # the shortest period that does as well as the best
        O.append(dict(tic=i,tabled=P,sectors=n,shortest_that_fits=round(P*q,6),ratio=k,**{'x'+k:round(v-m) for k,v in B.items()},vsx=VSX.get(i)))
    O=pd.DataFrame(O);O.to_csv(H+'true-periods.csv',index=False,lineterminator='\n');print(len(O),'pairs; shortest period that the light keeps, over the tabled one:',O.ratio.value_counts().to_dict());print('loss in fit (2 ln L-like units) at each multiple of the tabled period, where another multiple does better or VSX differs');print(O[(O.ratio!='1')|O.vsx.notna()].to_string(index=False))
    T=pd.read_csv(H+'giants-with-pairs.csv');T['true_period']=[round(P*MULT.get(i,1),6) for i,P in zip(T.tic,T.pair_period)];T['light']=[WAVE.get(i,'eclipses') if s=='solid' else np.nan for i,s in zip(T.tic,T.standing)];T.to_csv(H+'giants-with-pairs.csv',index=False,lineterminator='\n')
