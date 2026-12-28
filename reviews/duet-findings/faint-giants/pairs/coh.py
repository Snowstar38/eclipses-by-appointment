"""coherent period and shape of the candidates over all sectors; pictures"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,numpy as np,pandas as pd,bls
from concurrent.futures import ProcessPoolExecutor
W=bls.W
def index():
    I={}
    for q in sorted(glob.glob(W+'lc/[0-9]*.npz')):
        for i in np.unique(np.load(q)['id']): I[int(i)]=q
    return I
def light(q,i,key='k'):
    d=np.load(q);e=np.r_[0,np.cumsum(d['n'])];return [(int(d['s'][j]),d['t'][e[j]:e[j+1]],d[key][e[j]:e[j+1]].astype(float)) for j in np.flatnonzero(d['id']==i)]
def joined(L):
    T=[];Y=[];S=[];R=[]
    for s,t,f in L:
        c=bls.clean(t,f)
        if c is None: continue
        t,r,sg=c;T.append(t);R.append(r-np.median(r));Y.append(np.clip((r-np.median(r))/sg,-12,4));S.append(np.full(len(t),s))
    if len(R)>1:      # frames spoilt in one sector fall far below the star's own eclipses elsewhere
        q=np.sort([np.percentile(r,.5) for r in R]);lim=1.6*q[max(1,len(q)//3)]-3*1.4826*np.median([np.median(np.abs(r)) for r in R])
        for j in range(len(R)): g=R[j]>lim;T[j],R[j],Y[j],S[j]=T[j][g],R[j][g],Y[j][g],S[j][g]
    return np.concatenate(T),np.concatenate(R),np.concatenate(Y),np.concatenate(S)
def refine(a):
    q,i,P=a
    try:
        t,r,y,s=joined(light(q,i));f0=1/P;span=np.ptp(t);best=(-1,)
        for m in(1,.5,2):      # P, 2P, P/2
            FR=np.arange(f0*m-.0025,f0*m+.0025,.012/max(span,27));FR=FR[(FR>.08)&(FR<3.2)]
            if not len(FR): continue
            S,ph,wd=bls.bls(t,y-y.mean(),FR,bls.NB*2,np.array([4,7,11,17,26]));j=S.argmax()
            if S[j]>best[0]*(1.0 if m==1 else 1.08): best=(S[j],1/FR[j],ph[j],wd[j]/(2*bls.NB))
        S,P,ph,w=best;x=(t/P-ph+.5)%1-.5;w=float(w);inn=np.abs(x)<w*.3;out=(np.abs(x)>w*.8)&(np.abs(x)<w*.8+.12)
        dep=np.median(r[out])-np.median(r[inn]);n=np.round(t/P-ph).astype(int);odd=n%2==1
        de=np.median(r[out])-np.median(r[inn&~odd]) if (inn&~odd).sum()>3 else np.nan;do=np.median(r[out])-np.median(r[inn&odd]) if (inn&odd).sum()>3 else np.nan
        # second eclipse anywhere
        b=np.array([(-(r[np.abs((x-c+.5)%1-.5)<w*.35].mean())+np.median(r)) if (np.abs((x-c+.5)%1-.5)<w*.35).sum()>4 else -1 for c in np.arange(.1,.901,.01)]);k=b.argmax()
        # sinus-likeness: share of variance in cos 1,2 harmonics against the box
        X=np.c_[np.ones(len(x)),np.cos(2*np.pi*x),np.sin(2*np.pi*x),np.cos(4*np.pi*x),np.sin(4*np.pi*x)];c=np.linalg.lstsq(X,y,rcond=None)[0];g_s=((y-y.mean())**2).sum()-((y-X@c)**2).sum()
        z=(S/ (np.var(y)));per=[-(np.median(r[inn&(s==u)])-np.median(r[out&(s==u)])) if (inn&(s==u)).sum()>2 and (out&(s==u)).sum()>4 else np.nan for u in np.unique(s)]
        return dict(source_id=i,P=P,T0=ph*P,w_d=w*P,dep=dep,even=de,odd=do,sec=b[k],sec_ph=.1+.01*k,S=S,S_sin=g_s,var=np.var(y),nsec=len(per),agree=np.nanmean(np.array(per)>.4*dep))
    except Exception as e: return dict(source_id=i,P=P,err=repr(e)[:60])
if __name__=='__main__':
    c=pd.read_csv(sys.argv[1]);I=index()
    with ProcessPoolExecutor(4) as p: o=pd.DataFrame(list(p.map(refine,[(I[int(i)],int(i),P) for i,P in zip(c.source_id,c.P)],chunksize=4)))
    o.to_csv(sys.argv[2],index=False);print(len(o))
