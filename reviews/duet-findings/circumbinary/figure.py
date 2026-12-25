"""Figure r3024.png: R3024's two extra dips with one planet-sized disc's transit (r3024_planet.py), and the pair's own eclipse for scale.
Run from the repository root:  python3 reviews/duet-findings/circumbinary/figure.py"""
import os,sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import r3024_planet as R
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#c3c2b7','xtick.color':'#52514e','ytick.color':'#52514e','axes.labelcolor':'#52514e','figure.facecolor':'#fcfcfb','axes.facecolor':'#fcfcfb'})
q=R.fit(124.18,True).x;v=R.vp(124.18);w=np.radians(228.);fig,ax=plt.subplots(1,3,figsize=(12,3.4),sharey=False)
for a,(t,f,s),c,b,n in zip(ax,R.W,q[:2],q[2:4],('September 4, 2022','September 17, 2024')):
    m=R.curve(t,c,b,q[4],q[5],v,w);z=np.linalg.lstsq(np.c_[m,m*(t-c)],f,rcond=None)[0];y=f/(z[0]+z[1]*(t-c));u=np.floor((t-c)*24);g=np.array([(24*(t[u==i]-c).mean(),100*y[u==i].mean()) for i in np.unique(u)]);tt=np.linspace(c-.9,c+.9,300);a.plot(24*(t-c),100*y,'.',ms=2,color='#9dc8f7');a.plot(*g.T,'o',ms=5,color='#257de0',mec='#fcfcfb',mew=.6);a.plot(24*(tt-c),100*R.curve(tt,c,b,q[4],q[5],v,w),color='#0b0b0b',lw=1.4);a.set_ylim(98.2,100.9);a.set_xlim(-21,21);a.set_title(n+': extra dip',fontsize=9.5,loc='left',color='#0b0b0b')
t,f=R.L[83];c=R.T0+36*R.PB;k=np.abs(t-c)<.9;a=ax[2];a.plot(24*(t[k]-c),100*f[k]/np.median(f[k&(np.abs(t-c)>.2)]),'.',ms=3,color='#257de0');a.axhspan(98.2,100.9,color='#e1e0d9',alpha=.4,lw=0);a.set_title("the pair's own eclipse (band: other panels' range)",fontsize=9.5,loc='left',color='#0b0b0b')
for a in ax: a.set_xlabel('hours from mid-event');a.grid(axis='y',color='#e1e0d9',lw=.6);a.set_axisbelow(True)
ax[0].set_ylabel('light (%)');ax[0].text(-20,98.3,'large dots: hourly means; line: a 1-Jupiter-radius disc',fontsize=8,color='#52514e');plt.tight_layout();plt.savefig(os.path.join(H,'r3024.png'),dpi=130)
