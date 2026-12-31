"""The three small dips as one body: same size and speed, its height across the star free; and the dates that allows -> joint-output.txt.   python3 joint.py"""
from dips import *
if __name__=='__main__':
    L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a))
    J=[(s,t,se) for se in(1,-1) for s,t in E if abs(t-2928)>5]
    with ProcessPoolExecutor(4) as p: Z=list(p.map(job,J))
    for se in(1,-1):
        T_={}
        for s,t,sn,z0,O,n,sg in Z:
            if sn!=se: continue
            c=max(1,O[:,0].min()/(n-7));key=np.round(O[:,2]*10).astype(int)*1000+np.round(O[:,4]*1000).astype(int);u_,iv=np.unique(key,return_inverse=True);mn=np.full(len(u_),1e9);np.minimum.at(mn,iv,O[:,0]/c);arg={}
            T_[t]=(u_,mn,O,c,iv)
        ks=list(T_.values());tot=sum(k[1] for k in ks);g=tot.argmin();dc=tot-tot[g];w=np.exp(-dc/2);v=u_//1000/10 if 0 else ks[0][0]//1000/10;kk=ks[0][0]%1000/1000
        say('same way' if se>0 else 'backwards','joint chi2 %.1f (apart %.1f): speed %.1f k %.3f; mean speed %.2f+-%.2f, k %.4f+-%.4f; circle of %.1f d (%s)'%(tot[g],sum(k[1].min() for k in ks),v[g],kk[g],(w*v).sum()/w.sum(),np.sqrt((w*v*v).sum()/w.sum()-((w*v).sum()/w.sum())**2),(w*kk).sum()/w.sum(),np.sqrt((w*kk*kk).sum()/w.sum()-((w*kk).sum()/w.sum())**2),2*np.pi*GM*m.sum()/(v[g]/RS)**3,' '.join('%.0f'%(2*np.pi*GM*m.sum()/(x/RS)**3) for x in sorted({float(a) for a,d in zip(v,dc) if d<4},reverse=True))))
        for t,(a,mn,O,c,iv) in T_.items():
            i=np.flatnonzero(iv==g);j=i[O[i,0].argmin()];say('   %.3f: b %.2f tc %.3f chi2 %.0f'%(t,O[j,3],O[j,1],O[j,0]),'star 1 at x %.2f, body crosses the pair\'s centre %.3f'%(star1([O[j,1]])[0],O[j,1]+star1([O[j,1]])[0]/(se*v[g])))
        pv={}
        for x,d in zip(v,dc): pv[float(x)]=min(pv.get(float(x),99),float(d))
        say('   chi2 by speed:',' '.join('%.1f:%.1f'%(x,d) for x,d in sorted(pv.items()) if d<25))
    open(H+'joint-output.txt','w').write('\n'.join(L)+'\n')
