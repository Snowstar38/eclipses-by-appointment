"""The larger body from its dip of BTJD 2928.253 alone (J. A. Orosz's talk of January 2025 has two crossings and prefers 448.9 d; outer.py shows the other): which periods its length, its single dip and the empty hours allow -> second.csv, second-output.txt.   python3 second.py"""
from photo import *
FL2=np.load(fn)
def tab():
    z0,O,n,sg,_=one(59,2928.253,1);c=max(1,O[:,0].min()/(n-7));k=np.round(O[:,2]*10).astype(int),np.round(O[:,3]*100).astype(int);V=np.unique(k[0]);B=np.unique(k[1]);M=np.full((len(V),len(B)),1e9);np.minimum.at(M,(np.searchsorted(V,k[0]),np.searchsorted(B,k[1])),O[:,0]/c);return V/10,B/100,M-M.min()
def trial(a):
    P_,sd,V,B,M=a;g=np.random.default_rng(sd);out=[];w1=-(star1([2928.303])-star1([2928.203]))[0]/.1
    for _ in range(120):
        e=min(g.rayleigh(.07),.35);w=g.uniform(-np.pi,np.pi);aa=(GM*(m.sum())*(P_/2/np.pi)**2)**(1/3)*RS;ci=g.uniform(-1,1)*R[0]/aa*1.1;Om=g.normal(0,.02);T_=2928.25
        for _ in range(14):
            s_=state(mm,inn,[(P_,e,w,np.arccos(ci),Om,T_)]);X=crossings(mm,s_,2900.,2950.);j=abs(X[:,0]-2928.253).argmin() if len(X) else None
            if j is None: break
            if abs(X[j,0]-2928.253)<.003: break
            T_+=2928.253-X[j,0]
        if j is None or abs(X[j,0]-2928.253)>.02: continue
        b=X[j,1]/R[0];v=X[j,2]+w1
        if b>.95: continue
        c=M[abs(V-v).argmin(),abs(B-b).argmin()]+(0 if V[0]<v<V[-1] else 50)
        if c>16: out.append((P_,e,b,v,c,0.,0));continue
        s_=state(mm,inn,[(P_,e,w,np.arccos(ci),Om,T_)]);X=crossings(mm,s_,1815.,3664.);bad=0.;n=0
        for x in X:
            h=x[1]/R[0]
            if abs(x[0]-2928.253)<.3 or h>.98: continue
            n+=1;i=abs(FL2[:,0]-x[0])<.75*np.sqrt(1.05**2-h*h)*R[0]/x[2]
            if i.sum()>=3 and (FL2[i,1]).mean()>-1.5e-3: bad+=60
        out.append((P_,e,b,v,c,bad,n))
    return out
if __name__=='__main__':
    V,B,M=tab();G_=np.r_[np.arange(70,140,1.),np.arange(140,260,2.),np.arange(260,520,5.)]
    with ProcessPoolExecutor(4) as p: Z=[x for o in p.map(trial,[(P_,i,V,B,M) for i,P_ in enumerate(G_)],chunksize=4) for x in o]
    Z=np.array(Z);w=np.exp(-(Z[:,4]+Z[:,5])/2);L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a))
    W=np.array([w[Z[:,0]==P_].mean() if (Z[:,0]==P_).any() else 0 for P_ in G_])*np.gradient(G_)/G_;W/=W.sum();cs=np.cumsum(W);say('period of the larger body, circle-ish orbits (e about 0.07), even in log P: 2.5, 16, 50, 84, 97.5%% at %s d'%' '.join('%.0f'%G_[np.searchsorted(cs,x)] for x in(.025,.16,.5,.84,.975)))
    say('height on the star %.2f+-%.2f'%((w*Z[:,2]).sum()/w.sum(),np.sqrt((w*Z[:,2]**2).sum()/w.sum()-((w*Z[:,2]).sum()/w.sum())**2)));no=(Z[:,5]==0);say('share of the speed-allowed orbits that also leave no empty hour, by period:',' '.join('%d-%d:%.2f'%(a,b,no[(Z[:,0]>=a)&(Z[:,0]<b)&(Z[:,4]<9)].mean() if ((Z[:,0]>=a)&(Z[:,0]<b)&(Z[:,4]<9)).any() else -1) for a,b in((70,80),(80,90),(90,100),(100,110),(110,120),(120,140),(140,170),(170,220),(220,300),(300,520))))
    import csv;wr=csv.writer(open(H+'second.csv','w'),lineterminator='\n');wr.writerow(['period_d','weight']);wr.writerows([(x,round(float(y),5)) for x,y in zip(G_,W)]);open(H+'second-output.txt','w').write('\n'.join(L)+'\n')
