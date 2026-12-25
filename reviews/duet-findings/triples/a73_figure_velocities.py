"""Figure: Gaia DR4's velocities of A73 against the motion the eclipses foretell (a73-photodyn-rv.json): the pair's orbit with the third star's pull taken off, and the pull with the pair's orbit taken off.
Run from the repository root:  python3 reviews/duet-findings/triples/a73_figure_velocities.py   (needs Matplotlib; writes a73-velocities.png)"""
import os,sys,json,numpy as np;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import a73_photodyn as A
x,sup=json.load(open(os.path.join(H,'a73-photodyn-rv.json')));x=np.array(x);d=A.gaiarv();z,g,r,v=A.speeds(x,sup,full=True);M=x[11:14];c=(M[1]*v[0]+M[2]*v[1])/(M[1]+M[2]);inn=v[0]-c
t=np.linspace(d[0].min(),d[0].max(),6000);w=A.lines(x,sup,t);cw=(M[1]*w[0]+M[2]*w[1])/(M[1]+M[2]);iw=w[0]-cw;P1,P2=17.5386,125.12;f=lambda a,P:((a-d[0].min())/P)%1
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False});F,a=plt.subplots(1,3,figsize=(12,3.8),gridspec_kw=dict(width_ratios=(1,1,1.25),wspace=.28));B,G,O='#2a78d6','#52514e','#c9c7c0'
for k,(q,m,res,P,n) in enumerate(((iw,inn,inn+r,P1,"Star 1 round star 2, 17.54 d"),(cw,c,c+r,P2,"The pair round the third star, 125.1 d"))):
    a[k].plot(f(t,P),q,'.',ms=1.2,color=O,rasterized=True,zorder=1);a[k].errorbar(f(d[0],P),res,d[2],fmt='o',ms=4,lw=1,color=B,zorder=3);a[k].set(title=n,xlabel='phase',ylabel='km/s' if k==0 else '');a[k].title.set_fontsize(10.5)
s=t>t.max()-420;a[2].plot(t[s],w[0][s],color=O,lw=1.3);k=d[0]>t.max()-420;a[2].errorbar(d[0][k],d[1][k]-g,d[2][k],fmt='o',ms=4,lw=1,color=B);a[2].set(title='Both together, 2019-20',xlabel='BTJD (days)');a[2].title.set_fontsize(10.5)
F.text(.125,-.06,'Blue: Gaia DR4. Grey: the orbits found from TESS eclipses of 2019-2024, run back to 2014-2020; only their size was fitted here.',color=G,fontsize=9.5);F.savefig(os.path.join(H,'a73-velocities.png'),dpi=130,bbox_inches='tight',facecolor='white')
