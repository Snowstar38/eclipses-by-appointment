"""The pair's 80 eclipses timed with their own mean shape: they come late when the pair is behind the giant, early when in front, and by how much weighs the giant against the pair.   python3 clock.py > clock-output.txt   (times.csv)"""
import numpy as np,weigh as W
d=W.d;P=W.g_[0];T=W.g_[1];T0,P3=1617.05,196.0802
def win(c):
    k=abs(d['btjd']-c)<.36;t,y=d['btjd'][k]-c,d['light'][k];o=abs(t)>.17
    if o.sum()<12 or (abs(t)<.1).sum()<7 or (t[o]<0).sum()<4 or (t[o]>0).sum()<4: return None
    q=np.polyfit(t[o],y[o],2 if 0 else 1);return t,y/np.polyval(q,t)-1
N=[(n,T+P*n) for n in range(-20,1400)];V=[(n,c,win(c)) for n,c in N if (d['btjd'].min()<c<d['btjd'].max()) and not 1613.5<c<1620.5];V=[v for v in V if v[2] is not None];X=np.arange(-.36,.361,.01);dt={v[0]:0. for v in V}
for it in range(6):
    t=np.concatenate([v[2][0]-dt[v[0]] for v in V]);y=np.concatenate([v[2][1] for v in V]);t=np.r_[t,-t];y=np.r_[y,y];S=np.array([np.median(y[abs(t-x)<.012]) for x in X]);S-=np.median(S[abs(X)>.2]);O=[]
    for n,c,(a,b) in V:
        g=np.arange(-.04,.0401,.001);Q=[]
        for s in g:
            m=np.interp(a-s,X,S);A=np.c_[m,np.ones(len(a)),a];r=b-A@np.linalg.lstsq(A,b,rcond=None)[0];Q.append((np.minimum(r*r,(4*np.median(abs(r))*1.48)**2)).sum())
        Q=np.array(Q);j=np.clip(Q.argmin(),3,len(g)-4);f=np.polyfit(g[j-3:j+4],Q[j-3:j+4],2);s=-f[1]/2/f[0];var=Q.min()/(len(a)-4);dt[n]=np.clip(s,-.04,.04);O.append((n,c+s,np.sqrt(var/f[0]) if f[0]>0 else .05))
O=np.array(O);n,tc,e=O.T;e=np.hypot(e,.0008)
def fit(B,k): w=1/e[k];C=np.linalg.inv((B[k]*w[:,None]).T@(B[k]*w[:,None]));x=C@((B[k]*w[:,None]).T@(tc[k]*w));r=(tc-B@x)/e;return x,np.sqrt(np.diag(C)),r
k=e<.01;a=2*np.pi*(tc-T0)/P3
for name,B in(('steady clock',np.c_[np.ones(len(n)),n]),('with the orbit, delay greatest behind the giant',np.c_[np.ones(len(n)),n,np.cos(a)]),('with its phase free',np.c_[np.ones(len(n)),n,np.cos(a),np.sin(a)]),('and the two kinds apart',np.c_[np.ones(len(n)),n,np.cos(a),np.sin(a),n%2])):
    q=k.copy()
    for _ in range(6): x,s,r=fit(B,q);q=k&(abs(r)<4*max(1,1.48*np.median(abs(r[k]))))
    f=np.sqrt((r[q]**2).sum()/(q.sum()-B.shape[1]));print('%-50s chi2 %.0f for %d; period %.7f'%(name,(r[q]**2).sum(),q.sum(),2*x[1]),' '.join('%.2f +- %.2f min'%(1440*v,1440*u*max(f,1)) for v,u in zip(x[2:],s[2:])))
    if name.startswith('with the orbit'): A,eA=x[2],s[2]*max(f,1)
np.savetxt('times.csv',np.c_[n,tc,e*1440],delimiter=',',fmt=['%d','%.5f','%.2f'],header='n,btjd,err_min',comments='')
D=np.genfromtxt('draws.csv',delimiter=',',names=True);g=np.random.default_rng(2);m=len(D);v=D['v'];Ar=v*P3/2/np.pi;share=(P3/W.PI[0])**2/Ar**3;K=g.normal(W.K1,W.eK,m);a1=K*P3*86400/2/np.pi/695700.;a2=g.normal(A,eA,m)*86400*299792.458/695700.;q=a1/a2;sh2=q/(1+q)      # the pair's share of the weight from the clock
print('pair/giant by the clock %.2f +- %.2f'%(np.median(q),q.std()),' by the steps %.2f (%.2f-%.2f)'%tuple(np.percentile(share/(1-share),[50,16,84])))
# both together: weight the step fits by the clock
am=a1*(1-share)/share;w=np.exp(-.5*((am*695700/299792.458/86400-A)/eA)**2);w/=w.sum();i=g.choice(m,5000,p=w);inc=np.arccos(D['b']/Ar);aa=(a1/share/np.sin(inc))[i];M=aa**3/P3**2/74.53;s=share[i];ain=aa/Ar[i];f=lambda x:'%.2f +- %.2f'%(np.median(x),(np.percentile(x,84)-np.percentile(x,16))/2)
print('TOGETHER (effective draws %.0f): giant %s Msun %s Rsun; pair %s Msun: %s and %s, %s and %s Rsun, %s Rsun apart; outer orbit %s Rsun, tilt %s'%(1/(w**2).sum(),f(M*(1-s)),f(D['R1'][i]*ain),f(M*s),f(M*s*D['f2'][i]),f(M*s*(1-D['f2'][i])),f(D['r2'][i]*ain),f(D['r3'][i]*ain),f(ain),f(aa),f(np.degrees(inc[i]))))
print('giant log g',f(np.log10(27400*M*(1-s)/(D['R1'][i]*ain)**2)))
