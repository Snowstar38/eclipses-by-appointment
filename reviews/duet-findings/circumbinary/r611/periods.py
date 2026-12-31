"""Which periods the one passage leaves: a body on a circular orbit in the pair's sense, crossing star 1 at BTJD 4388.675, must not cross again where the light is there and level.   python3 periods.py > periods-output.txt (1 min)"""
from times import L,P,T0,trap,solve;import numpy as np,mass as m
RS=.0046505;k=1.496e8/86400;R1=1.045
_g=np.linspace(0,1,2001);_x=np.array([-m.M2/(m.M1+m.M2)*m.inner(T0+p*P)[0][0] for p in _g])
def x1(t): return np.interp(((t-T0)/P)%1,_g,_x)
def cross(P3,n):   # circular, same sense: body x=-a sin(2pi (t-tm)/P3)
    a=((m.M1+m.M2)*(P3/365.25)**2)**(1/3);v=2*np.pi*a/P3;tm=m.TD+x1(m.TD)/v
    t=tm+n*P3
    for _ in range(40): t=t-.5*((t-tm-n*P3)+x1(t)/v)
    return t,v
# coverage: depth at t for a 5.3-h box
_c={}
def meas(tc):
    k=round(tc/.03)
    if k not in _c: _c[k]=meas0(k*.03)
    return _c[k]
def meas0(tc):
    for s,(t,y,ex) in L.items():
        if not t[0]<tc<t[-1]: continue
        for ph in(0,.3682):
            if abs((tc-T0)/P-ph-round((tc-T0)/P-ph))*P<.23+.08: return 'ecl'
        i=abs(t-tc)<.09;o=(abs(t-tc)>.14)&(abs(t-tc)<.45);f=abs(((t-T0)/P+.5)%1-.5)*P>.14;f&=abs(((t-T0)/P-.3682+.5)%1-.5)*P>.11
        if i.sum()<.7*.18/ex or (o&f).sum()<.25/ex: return None
        return 1e3*(np.median(y[o&f])-np.mean(y[i]))
    return None
ok=[];why={}
for P3 in np.arange(50,1100,.1):
    bad=None
    for n in range(-60,2):
        t,v=cross(P3,n)
        if n==0 or t<1490 or t>4391: continue
        z=meas(t)
        if z is not None and z!='ecl' and z<6: bad=(round(t,2),round(z,1));break
    ok.append(bad is None)
ok=np.array(ok);g=np.arange(50,1100,.1);e=np.flatnonzero(np.diff(np.r_[0,ok,0]));runs=[(g[a],g[b-1]) for a,b in zip(e[::2],e[1::2])]
print('periods left (circular):',[(round(a,1),round(b,1)) for a,b in runs if b<700]);print('share of 50-75, 75-150,150-300,300-600 left',[ok[(g>=a)&(g<b)].mean().round(3) for a,b in((50,75),(75,150),(150,300),(300,600))])
vs=m.inner(m.TD)[1][0]*-m.M2/(m.M1+m.M2)*k
for P3 in(72,80,100,150,200,300,500):
    v=cross(P3,0)[1]*k
    for T in(4.8,5.3,5.8): print(P3,'v',round(v+vs,1),'T',T,'half chord R1',round((v+vs)*T*1800/(R1*695700),2),end=' | ')
    print()
print('stability limit (Holman & Wiegert) a/ab',(lambda e,u:1.6+5.1*e-2.22*e*e+4.12*u-4.27*e*u-5.09*u*u+4.61*e*e*u*u)(m.EI,m.M2/(m.M1+m.M2)));c=(lambda e,u:1.6+5.1*e-2.22*e*e+4.12*u-4.27*e*u-5.09*u*u+4.61*e*e*u*u)(m.EI,m.M2/(m.M1+m.M2));print('period',P*c**1.5)
