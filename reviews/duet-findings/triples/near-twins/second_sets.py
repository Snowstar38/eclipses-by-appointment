"""Eleven more stars listed with two eclipsing pairs in one point of light (reviews/2026-12-28-hidden-pairs, 2026-12-28-more-hidden-pairs, 2026-12-29-fainter-pairs): is the second set of eclipses real, and do the two clocks lean opposite ways, as bound pairs' must?
Each sector's eclipses of a set are timed together with one shape a set; both sets of a sector sit on one spacecraft clock.
python3 second_sets.py > second-sets-output.txt   (67 cubes, 4 min the first time; then 15 s on 4 processes)  -> second-sets.csv"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../edge-on/unseen')
import numpy as np,pandas as pd,common as C
from concurrent.futures import ProcessPoolExecutor
# tic: (row, P1, T1, turn of its second eclipse, half-length d, P2)
W={39846387:('R8979',5.6300568,2206.68923,.45,.10,6.2467),256158466:('R8998',5.7744931,1670.41077,.4969,.085,7.454),371907559:('R8789',4.3426941,3424.18135,None,.13,10.312),337346017:('R8795',4.3716382,1680.39471,.5,.08,5.739),365705692:('R9410',10.3804319,3390.84108,.4794,.19,3.4536),467202086:('R8406',2.5649452,2314.35212,.5003,.125,.5664),737729393:('R10605',11.5152792,2175.28295,.4331,.10,13.585),
 326222946:('R6632',3.0669557,3104.19767,None,.075,6.1240),255975310:('R7268',12.2960444,2008.64501,.551,.17,7.907),203046306:('R8635',3.5004135,3355.78682,.3025,.11,22.715),346741895:('R8866',4.8352297,1962.25222,.4992,.10,13.81)}
trap=lambda x,w,g:np.clip((w-abs(x))/(w*g),0,1)
def load(tic):
    r=pd.concat([pd.read_csv(H+f'../../../{v}/host-stars.csv',header=None,skiprows=1,dtype=str)[[0,2,3]] for v in('2026-12-29-fainter-pairs','2026-12-28-hidden-pairs','2026-12-28-more-hidden-pairs')]);r=r[r[0]==str(tic)].iloc[0];ra,de=float(r[2]),float(r[3]);a,s=C.looks([tic],[ra],[de]);E=C.cubes([(tic,int(x),ra,de) for x in sorted(set(s)) if x<=111],f'second-{tic}.pkl');L={}
    for (k,s),v in sorted(E.items()):
        t,f=C.clean(np.asarray(v[0],float),np.asarray(v[1],float),4.5);g=np.isfinite(f);t,f=t[g],f[g]
        if len(t)<200: continue
        dt=np.median(np.diff(t));n=max(1,int(round(.0208/dt)))
        if n>1: b=np.round(t/(n*dt));u,i=np.unique(b,return_inverse=True);c=np.bincount(i);t=np.bincount(i,t)/c;f=np.array([np.median(f[i==j]) for j in range(len(u))])
        # drop half days whose light scatters by more than twice the sector's own
        d=np.floor(t*2);sd=pd.Series(abs(np.r_[0,np.diff(f)])).groupby(d).transform('median').values;k=sd<2.2*np.median(sd);L[s]=(t[k],f[k],1.48*np.median(abs(np.diff(f[k])))/1.41)
    return L
def group(L,s,P,T,w,g,span):
    t,f,n=L[s];j=np.round((t-T)/P);x=t-T-j*P;h=min(3*w,.48*P);m=abs(x)<h;t,f,j,x=t[m],f[m],j[m],x[m];J=[u for u in np.unique(j) if (abs(x[j==u])<w).sum()>3 and (x[j==u]<-w).sum()>1 and (x[j==u]>w).sum()>1];k=np.isin(j,J);f,j,x=f[k],j[k],x[k]
    if not J: return None
    c=np.minimum(1,1.);b=[(j==u).astype(float) for u in J];B=[]
    for d in np.arange(-span,span+1e-9,.001): A=np.array(b+[-trap(x-d,w,g)]).T;p=np.linalg.lstsq(A,f,rcond=None)[0];r=(f-A@p)/n;B.append((np.minimum(r*r,16).sum(),d,p[-1]))
    B=np.array(B);i=B[:,0].argmin();v=max(B[i,0]/max(len(x)-len(J)-2,1),1);q=B[:,0]<B[i,0]+v;u=np.round(np.mean(J));return u,T+u*P+B[i,1],max(np.ptp(B[q,1])/2,.0007),B[i,2],len(J),B[i,0],abs(B[i,1])>span-.002
def cut(L,P,T,h2,w,wide=1.25):
    O={}
    for s,(t,f,n) in L.items():
        k=abs((t-T+P/2)%P-P/2)>wide*w
        if h2: k&=abs((t-T-h2*P+P/2)%P-P/2)>wide*w
        O[s]=(t[k],f[k],n)
    return O
def search(L,P0):
    """the second set in what the first leaves: period, date, half-length, second eclipse"""
    t=np.concatenate([L[s][0] for s in L]);f=np.concatenate([L[s][1] for s in L]);e=np.concatenate([np.full(len(L[s][0]),L[s][2]) for s in L]);y=np.clip((1-f)/e**2,-8/e,30/e);v=1/e**2;best=(0,)
    span=np.ptp(t);dP=.02*P0/span*P0 if P0>1 else .02*P0*P0/span
    for P in np.arange(P0*(1-.0012),P0*(1+.0012),max(dP,P0*2e-6)):
        nb=int(max(20,min(P/.03,400)));i=((t%P)/P*nb).astype(int);a=np.bincount(i,y,nb);b=np.bincount(i,v,nb)
        for m in(2,4,7):
            if m>=nb//3: continue
            q=np.convolve(np.r_[a,a[:m]],np.ones(m))[m-1:m-1+nb];u=np.convolve(np.r_[b,b[:m]],np.ones(m))[m-1:m-1+nb];z=q/np.sqrt(np.maximum(u,1e-9))*(u>0);j=z.argmax()
            if z[j]>best[0]: best=(z[j],P,(j+m/2)*P/nb,m*P/nb/2)
    return best
def one(tic):
    """times of the four kinds of eclipse: 1 and 2, the two sets; m main, s second"""
    row,P1,T1,h2,w1,P2=W[tic];L=load(tic);out=[f'\n{row} (TIC {tic}), sectors {sorted(L)}'];z,p2,t2,w2=search(cut(L,P1,T1,h2,w1),P2);w2=max(w2,.05);t2+=np.round((T1-t2)/p2)*p2;K={'1m':(P1,T1,w1)}
    if h2: K['1s']=(P1,T1+h2*P1,w1)
    K['2m']=(p2,t2,w2);out.append(f'  second set: {p2:.5f} d, strength {z:.0f}')
    if P2>1:
        zz,_,t3,w3=search(cut(cut(L,P1,T1,h2,w1),p2,t2,None,w2,1.4),p2);out.append(f'  its own second eclipse: strength {zz:.0f}, {((t3-t2)/p2)%1:.3f} of a turn on')
        if zz>25: K['2s']=(p2,t2+(((t3-t2)/p2)%1)*p2,max(w3,.05))
    R=[]
    for it in range(2):       # the second time with better dates, so that the cuts sit right
        S={}
        for nm,(P,T,w0) in K.items():
            D=L
            for o,(p,t,w) in K.items():
                if o!=nm: D=cut(D,p,t,None,w)
            sp=min(.12,.2*P);F=lambda w,g:{s:group(D,s,P,T,w,g,sp) for s in D};G={(w,g):F(w,g) for w in w0*np.array([.75,1,1.3]) for g in(.5,1.)};k=min(G,key=lambda k:sum(x[5] for x in G[k].values() if x)/max(1,sum(x[4] for x in G[k].values() if x)));X={s:x for s,x in G[k].items() if x and not x[6] and x[3]>0};S[nm]=(X,k[0])
        for nm,(X,w) in S.items():
            if len(X)>2: u=np.array([x[0] for x in X.values()]);y=np.array([x[1] for x in X.values()]);p=np.polyfit(u,y,1);K[nm]=(p[0],p[1],w)
    for nm,(X,w) in S.items():
        u=np.array([x[0] for x in X.values()]);y=np.array([x[1] for x in X.values()]);e=np.array([x[2] for x in X.values()])
        if len(u)>2: p=np.polyfit(u,y,1,w=1/np.hypot(e,.0007));d=y-np.polyval(p,u);out.append(f'  {nm}: P {p[0]:.6f}, half-length {24*w:.1f} h, depth {100*np.median([x[3] for x in X.values()]):.2f}%, chi2 {((d/e)**2).sum():.0f} for {len(u)-2}')
        else: d=y*0
        [R.append((row,tic,nm,s,int(x[0]),round(x[1],4),round(x[2],4),round(x[3],4),x[4],round(1440*a,1))) for (s,x),a in zip(X.items(),d)]
    c=pd.DataFrame(R,columns='row tic kind sector turn btjd err depth eclipses off_min'.split());out.append('  minutes off each kind\'s own straight clock: '+'  '.join(f'{k:>12s}' for k in K))
    for s in sorted(L): out.append(f'    sector {s:<3d} BTJD {np.median(L[s][0]):.0f}'+' '*18+'  '.join((lambda x:f'{x.off_min.iloc[0]:+6.1f}+-{1440*x.err.iloc[0]:4.1f}' if len(x) else ' '*12)(c[(c.kind==k)&(c.sector==s)]) for k in K))
    return '\n'.join(out),c
if __name__=='__main__':
    K=[int(x) for x in sys.argv[1:]] or list(W)
    with ProcessPoolExecutor(4) as p: O=list(p.map(one,K))
    print(*[o[0] for o in O],sep='\n')
    if len(K)==len(W): pd.concat([o[1] for o in O]).to_csv(H+'second-sets.csv',index=False)
