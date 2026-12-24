"""Whether the giants' tides have the size gravity gives: one factor on the predicted light of every star, with each star's mass, tilt and radius left free within its eclipse length, K1 and Gaia radius (weigh.py's grid), and a 4% chance a star's light is something else (spots; +- 40 ppt).
Run from the repository root:  python3 reviews/duet-findings/masses/giants/scale.py > reviews/duet-findings/masses/giants/scale-output.txt"""
import numpy as np,weigh as W
S=np.arange(0,2.01,.05);R=W.R;d=W.d[(W.d.sectors>=3)].copy();rows=[]
pm=np.exp(-.5*((np.log(W.m/1.4))/.45)**2)        # giants of 0.9-2.2 Msun
def like(r):
    c,m=W.c,W.m;si=np.sqrt(1-c*c);M=W.m2(r.f/si**3,m);a=215.03*((m+M)*(r.P/365.25)**2)**(1/3);r2=np.where(M<1.6,M**.9,M**.6)/a;w=np.sin(np.pi*r.dur*(1+W.dt)/24/r.P);r1=np.sqrt((w*si)**2+c*c)-r2;q=M/m;L=R.lobe(q);ok=(r1>.01)&(r1<.995*L)&(c<r1+r2)
    if not ok.any(): return None
    A=-W.TB(np.c_[np.log(q[ok]),(r1/L)[ok]])*(q*r1**3*si**2)[ok];z=(r1*a)[ok];ch=0
    if r.RG==r.RG: ch=ch+np.minimum((np.log(z/r.RG)/r.sRG)**2,16)
    if r.RV==r.RV and r.RV>0: ch=ch+np.minimum((np.log(z/r.RV)/.15)**2,16)
    w=(W.WT*pm)[ok]*np.exp(-.5*ch);w/=w.sum();e=np.hypot(r.err,0);o=np.argsort(A);med=A[o][np.searchsorted(np.cumsum(w[o]),.5)]
    G=lambda s,e_:np.sum(w*np.exp(-.5*((r.c2-s*A)/e_)**2))/e_
    return med,np.log([.96*G(s,e)+.04*np.exp(-.5*(r.c2/40)**2)/40 for s in S])
for t,r in d.iterrows():
    q=like(r)
    if q: rows.append((r.row_id,t,r.P,r.dur,r.c2,r.err,q[0],q[1]))
T=np.array([x[3]/24/x[2] for x in rows]);c2,er,md=(np.array([x[k] for x in rows]) for k in(4,5,6));LL=np.array([x[7] for x in rows])
def est(k):
    l=LL[k].sum(0);p=np.exp(l-l.max());p/=p.sum();m=(p*S).sum();b=[S[(LL[k][np.random.default_rng(i).integers(0,k.sum(),k.sum())]).sum(0).argmax()] for i in range(300)];return m,((p*(S-m)**2).sum())**.5,np.std(b),l.max()-l[0]
for n,k in(('all',np.ones(len(rows),bool)),('predicted tide 2-10 ppt',(md<-2)&(md>=-10)),('predicted over 10 ppt',md<-10),('predicted under 2 ppt',md>=-2),('P under 25 d',np.array([x[2]<25 for x in rows])),('P over 25 d',np.array([x[2]>=25 for x in rows]))):
    if k.sum()>3: print('%-26s %3d stars: tide %.2f +- %.2f (bootstrap %.2f) of the prediction; lnL %.0f over no tide'%(n,k.sum(),*est(k)))
i=np.where((md<-2)&(np.abs(c2-md)>3*np.hypot(er,.5*np.abs(md))))[0];print('off by more than 3 errors with half the prediction allowed:',[(rows[j][0],round(c2[j],1),round(er[j],1),round(md[j],1)) for j in i])
import sys
if 'inject' in sys.argv:       # a 6-ppt wave put into each star's own light: how much of it measure.py's fit gives back
    import os,pickle,measure as Q
    for tic,sec,x,f in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')):
        if tic in Q.s.index: Q.D[tic].append((sec,x,f.astype(float)))
    o=[]
    for t in d.index:
        r=Q.s.loc[t];L=sorted(Q.D[t],key=lambda z:z[0]);a=Q.fit(L,r.P,r['T0'],r.ps,r.dur);b=Q.fit([(s_,x,f*(1-.006*np.cos(4*np.pi*(x-r['T0'])/r.P))) for s_,x,f in L],r.P,r['T0'],r.ps,r.dur)
        if a and b: o.append((r.P,(b[0][2]-a[0][2])/-6))
    o=np.array(o)
    for lo,hi in((12,25),(25,40),(40,80)): k=(o[:,0]>=lo)&(o[:,0]<hi);print('injected 6 ppt at P %d-%d d: %d stars, returned %.2f (median), 16-84%% %.2f-%.2f'%(lo,hi,k.sum(),np.median(o[k,1]),*np.percentile(o[k,1],[16,84])))
