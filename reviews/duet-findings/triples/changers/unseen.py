"""Fit without the last visit (sectors within 150 d of the last), foretell its eclipses, compare.  python3 unseen.py SECONDS ROW ... -> unseen.csv (appended)"""
import sys,os,json,numpy as np,fit3 as F
from concurrent.futures import ProcessPoolExecutor
def fore(s,f,x):
    """depth and time of each window of the full data set f by the solution x of s"""
    a,b=f.t.min()-2*f.P,f.t.max()+2*f.P;m,R,L,o=s.allpass(x,a,b);d=s.dep(R,L,o);O=[]
    for tc,_,_,_,k in f.ob0:
        w=(o[:,2]<0) if k==0 else (o[:,2]>=0)
        if not w.any(): O.append((np.nan,np.nan));continue
        j=abs(o[w,0]-tc).argmin();O.append((d[w][j],o[w,0][j]))
    return np.array(O)
def core(R,L): return 1
if __name__=='__main__':
    sec=float(sys.argv[1])
    with ProcessPoolExecutor(4) as p:
        for row in sys.argv[2:]:
            try:
                f=F.S(row);f.ob0=np.array([[w['tc'],w['etc'],w['dep'],w['edep'],w['k']] for w in f.W],float);T=np.array([[w['t'][0],w['s']] for w in f.W]);last=T[:,0].max();dr=sorted({int(s) for t,s in T if t>last-150});rest=sorted(t for t,s in T if t<=last-150)
                nv=1+int((np.diff(rest)>150).sum()) if rest else 0
                if nv<2: print(row,'visits',nv);continue
                Q=list(p.map(F.run,[(row,sec,50+i,i%2,tuple(dr)) for i in range(4)]));O=sorted([o for q in Q for o in q[2]],key=lambda o:o[0]);O=[o for o in O if o[0]<O[0][0]+15][:6];u=np.isin(T[:,1],dr);z=[]
                for c,fl,x in O: s=F.S(row,fl,tuple(dr));z.append(fore(s,f,np.array(x)))
                z=np.array(z);se=f.ob0
                for k in (0,1):
                    a=u&(se[:,4]==k)&(se[:,1]<1.5);g=~u&(se[:,4]==k)
                    if not (u&(se[:,4]==k)).any() or g.sum()<2: continue
                    i=u&(se[:,4]==k);obs=np.average(se[i,2],weights=1/np.maximum(se[i,3],1e-3)**2);eo=1/np.sqrt((1/np.maximum(se[i,3],1e-3)**2).sum());pr=np.array([np.nanmean(q[i,0]) for q in z]);t=T[:,0];A=np.polyfit(t[g],se[g,2],1,w=1/np.hypot(se[g,3],.05*se[g,2]+1e-3)) if len(np.unique(np.round(t[g]/150)))>1 else [0,np.mean(se[g,2])];lin=max(0,np.polyval(A,t[i].mean()));old=se[g,2][np.argmax(t[g])]
                    ot=(z[0][i,1]-se[i,0])*1440;ot=np.median(ot[se[i,1]<.03]) if (se[i,1]<.03).any() else np.nan
                    r=dict(row=row,kind='main' if k==0 else 'second',visits=nv,without='+'.join(map(str,dr)),seen=round(1e3*obs,1),err=round(1e3*eo,1),foretold=round(1e3*pr[0],1),lo=round(1e3*pr.min(),1),hi=round(1e3*pr.max(),1),line=round(1e3*lin,1),before=round(1e3*old,1),min_off=round(float(ot),1),chi2=round(O[0][0]));print(r,flush=True)
                    h=not os.path.exists(F.H+'unseen.csv');open(F.H+'unseen.csv','a').write((','.join(r)+'\n' if h else '')+','.join(str(v) for v in r.values())+'\n')
            except Exception as e: print(row,repr(e)[:150],flush=True)
