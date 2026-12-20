import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
from pgram import dft
tic='215301435'
t,f,s,g=load('11',tic);seg=s*100+g
P=18.3957953;T0=3084.21805
ecl=(np.abs(wrap((t-T0)/P))*P<0.22)|(np.abs(wrap((t-T0)/P-0.4145))*P<0.22)
y=f-1;yc=y.copy()
for sec in np.unique(s):
    i=np.where(s==sec)[0];oo=~ecl[i];tt=t[i]-t[i].mean()
    # baseline: per-segment linear + sinusoids
    freqs=[];fr=np.arange(0.1,4,0.002)
    def design(tt_,segs):
        cols=[]
        for k in np.unique(segs):
            m=(segs==k).astype(float);cols+=[m,m*tt_]
        for fq in freqs: cols+=[np.cos(2*np.pi*fq*tt_),np.sin(2*np.pi*fq*tt_)]
        return np.vstack(cols).T
    for it in range(10):
        A=design(tt,seg[i]);cf,*_=np.linalg.lstsq(A[oo],y[i][oo],rcond=None);r=y[i]-A@cf
        a=dft(tt[oo],r[oo]-r[oo].mean(),fr);j=int(np.argmax(a))
        if a[j]<4.5*np.median(a): break
        freqs.append(fr[j])
    A=design(tt,seg[i]);cf,*_=np.linalg.lstsq(A[oo],y[i][oo],rcond=None);yc[i]=y[i]-A@cf
    print(f's{sec}: prewhitened {len(freqs)} freqs {[round(1/q,2) for q in freqs]} d; ooe rms before {np.std(y[i][oo]-np.mean(y[i][oo]))*1e3:.1f} after {np.std(yc[i][oo])*1e3:.1f} ppt')
n0=int(np.floor((t.min()-T0)/P))-1;n1=int(np.ceil((t.max()-T0)/P))+1
for php,lab in ((0.0,'PRIM'),(0.4145,'SEC')):
    print(lab)
    for n in range(n0,n1+1):
        tc0=T0+(n+php)*P;m=np.abs(t-tc0)<0.5
        if m.sum()<25 or (np.abs(t[m]-tc0)<0.1).sum()<4: continue
        x=t[m];yv=yc[m];best=(np.inf,)
        for T14 in np.array([5.5,6.0,6.5,7.0,7.5])/24:
            for fin in (0.05,0.25,0.45):
                for d in np.arange(-0.03,0.0301,0.002):
                    B=np.vstack([np.ones(len(x)),x-tc0,SL.trap(x-tc0-d,T14,fin)]).T
                    cf,*_=np.linalg.lstsq(B,yv,rcond=None);chi=((yv-B@cf)**2).sum()
                    if chi<best[0]: best=(chi,T14,fin,d,-cf[-1],np.sqrt(chi/(len(x)-3)*np.linalg.inv(B.T@B)[-1,-1]))
        mn=np.mean(np.sort(yv)[:6]);print(f'  n={n} s{s[m][0]} tc={tc0+best[3]:.4f} T14={best[1]*24:.1f} fin={best[2]} depth={best[4]*1e3:.1f}+-{best[5]*1e3:.1f} ppt (min6 {mn*1e3:.1f}) rms {np.sqrt(best[0]/len(x))*1e3:.1f}')
