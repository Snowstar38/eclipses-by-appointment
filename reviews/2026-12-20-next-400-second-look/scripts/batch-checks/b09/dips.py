import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from lib import *
def find_dips(tic, width=1.0, thr=3.5, minpts=3, P=None, T0=None, half=None):
    t,f,s,g=load(tic)
    seg=s*100+g
    y=f/runmed(t,f,seg,width)-1
    # second pass masking low points
    sig=mad(y)
    mask=y<-3*sig
    y=f/runmed(t,f,seg,width,mask)-1
    sig=mad(y[~mask])
    low=y<-thr*sig
    out=[]
    i=0;N=len(t)
    while i<N:
        if low[i]:
            j=i
            while j+1<N and seg[j+1]==seg[i] and t[j+1]-t[j]<0.03 and (low[j+1] or (j+2<N and low[j+2] and t[j+2]-t[j]<0.05)):
                j+=1
            n=j-i+1
            if n>=minpts:
                d=-y[i:j+1]
                w=np.clip(d-0.3*d.max(),0,None)
                tc=(w*t[i:j+1]).sum()/w.sum()
                si=np.where(seg==seg[i])[0]
                out.append(dict(t=tc,depth=d.max()*1e3,mean=d.mean()*1e3,dur=(t[j]-t[i]+np.median(np.diff(t)))*24,n=n,sec=int(s[i]),edge=min(t[i]-t[si[0]],t[si[-1]]-t[j]),z=d.sum()/(sig*math.sqrt(n))))
            i=j+1
        else: i+=1
    return t,y,s,sig,out
if __name__=='__main__':
    tic=sys.argv[1]
    width=float(sys.argv[2]) if len(sys.argv)>2 else 1.0
    thr=float(sys.argv[3]) if len(sys.argv)>3 else 3.5
    m=mine(tic)
    P,T0=m['P'],m['T0']
    t,y,s,sig,out=find_dips(tic,width,thr)
    print('sigma ppt',sig*1e3,'P',P,'T0',T0)
    for d in out:
        ph=((d['t']-T0)/P)%1
        print(f"{d['t']:10.4f} s{d['sec']:3d} depth {d['depth']:6.1f} mean {d['mean']:6.1f} dur {d['dur']:5.2f}h n={d['n']:3d} z={d['z']:6.1f} edge {d['edge']:5.2f} phase {ph:.4f}")
