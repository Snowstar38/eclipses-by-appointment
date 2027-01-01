"""Each star's highest brightenings, with what its CCD neighbours do at that hour.   python3 peaks.py TIC [TIC ...]   (after scan.py)"""
import sys,os,pickle,numpy as np;from flash import C,prep,rs
def load():
    X=[]
    for b in('lc','lc1'):
        f=C+f'scan-{b}.pkl'
        if os.path.exists(f): X+=pickle.load(open(f,'rb'))
    return X
def peaks(x,n=3):
    r,s,f,g0,L,m,_,rec=x;R=prep(rec);sn=np.where(R[:,1]>0,R[:,0]/np.sqrt(np.maximum(R[:,1],1e-9)),0);o=[]
    for _ in range(n):
        l,i=np.unravel_index(sn.argmax(),sn.shape);o.append((sn[l,i],g0+i/24,l,rec[l,0,i],rec[l,2,i],rec[l,3,i],1/np.sqrt(max(R[l,1,i],1e-9))));sn[:,max(0,i-24):i+24]=0
    return o
if __name__=='__main__':
    X=load();T=['Q'+a for a in sys.argv[1:]]
    for t in T:
        for x in sorted([x for x in X if x[0]==t],key=lambda x:x[1]):
            nb=[y for y in X if y[2]==x[2] and y[0]!=t];print(t,x[2],'span %.1f-%.1f flux %.0f'%(x[3],x[3]+x[4]/24,x[5]))
            for p in peaks(x):
                if p[0]<3: continue
                v=[]
                for y in nb:
                    i=int(round((p[1]-y[3])*24))
                    if 0<=i<y[4]: R=prep(y[7]);v.append((R[p[2],0,i]/np.sqrt(R[p[2],1,i])) if R[p[2],1,i]>0 else np.nan)
                v=np.array(v);print('   sn %.1f  t %.3f  len %d  height %.2f ppt (wide %.2f, sky %.2f) +- %.2f; neighbours %d, middle %.1f, over 3: %d'%(p[0],p[1],p[2],p[3]*1e3,p[4]*1e3,p[5]*1e3,p[6]*1e3,len(v),np.nanmedian(v) if len(v) else np.nan,(v>3).sum()))
