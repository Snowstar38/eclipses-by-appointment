"""The same weights without the beats: the hidden star's weight from its share of the light, the giant's from Gaia's orbit, for the stars that the beats weigh best.   python3 nobeats.py > nobeats-output.txt"""
import warnings;warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
L0=lambda m:(.39704170*m**5.5+8.527626*m**11)/(.00025546+m**3+5.432889*m**5+5.563579*m**7+.7886606*m**8+.00586685*m**9.5)
m=np.linspace(.5,6,2000);from weigh import d;w=d[d.weighed&~d.two_stars].copy()
def solve(x,off):
    Mt=4.72-2.5*np.log10(L0(m))+off;MGt=x.G+5*np.log10(x.parallax/100)-x.A_G;q=1.2
    for _ in range(60):
        b=max((1-x.a0_over_a1)/(1+q),1e-4);m2=np.interp(-(MGt-2.5*np.log10(b)),-Mt[::1],m);m1=max(np.sqrt(m2**3/x.F)-m2,.05);q=.5*q+.5*m1/m2
    return m1,m2
g=w[(w.ratio_err<.15)]
for off in(-.3,-.45,-.6,-.75,-.9):
    P=np.array([solve(x,off) for x in g.itertuples()]);r2=np.log(P[:,1]/g.hidden);r1=np.log(P[:,0]/g.giant);print(off,len(g),'hidden: middle %.3f scatter %.3f (errors of the beats %.3f); giant: middle %.3f scatter %.3f (%.3f); ratio scatter %.3f'%(np.median(r2),1.48*np.median(abs(r2-np.median(r2))),(g.hidden_err/g.hidden).median(),np.median(r1),1.48*np.median(abs(r1-np.median(r1))),(g.giant_err/g.giant).median(),1.48*np.median(abs(np.log(P[:,0]/P[:,1]/g.ratio)-np.median(np.log(P[:,0]/P[:,1]/g.ratio))))))
print('single stars, dimmer than a new star of their weight by: middle %.2f'%g.dimmer.median(),len(g))
