"""dark.png: the eclipse clocks of R5558 and R9004 on Gaia's orbit, and the fifteen stars weighed by their two paths.   python3 figure.py"""
import os,sys,numpy as np,pandas as pd,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H];import photometry as F;from clock import cols
S=dict(R5558=(8.2815458,3101.44748,2.27,1.189),R9004=(5.8334906,3159.46354,1.585,.71));fig,ax=plt.subplots(1,3,figsize=(16,4.6),facecolor='#fcfcfb')
for a,(k,(P1,T0,M,m)) in zip(ax,S.items()):
    r=F.hosts().loc[k];d=pd.read_csv(H+k.lower()+'-times.csv');n,s,t=d['cycle'].values,d.second.values,d.btjd.values;e=np.hypot(d.err.values,.7/1440);best=None
    for sg in(0,180):
        for dT in np.linspace(-2,2,9)*r.t_periastron_error:
            def f(x,sg=sg,dT=dT): L,Q=cols(x,r.period,r.t_periastron_btjd+dT,r.eccentricity,np.radians(r.arg_periastron+sg),r.inclination);q=m/(M+m);return ((M+m)*(r.period/365.25)**2)**(1/3)*q*L+q*P1**2/(2*np.pi*r.period)*(1-r.eccentricity**2)**-1.5*Q
            Z=np.c_[np.ones(len(n)),n+.5*s,s];y=t-T0-(n+.5*s)*P1;c=np.linalg.lstsq(Z/e[:,None],(y-f(t))/e,rcond=None)[0];x2=((((y-f(t))-Z@c)/e)**2).sum()
            if best is None or x2<best[0]: best=(x2,f,c)
    x2,f,c=best;g=np.linspace(t.min()-60,t.max()+60,1500);f0=f(g).mean();res=(y-Z@c)*1440
    a.plot(2014.94+g/365.25,(f(g)-f0)*1440,color='#2a78d6',lw=2,label="Gaia's orbit and the masses")
    for i,mk,lab in((0,'o','main eclipse'),(1,'s','second eclipse')): z=s==i;a.errorbar(2014.94+t[z]/365.25,res[z]-f0*1440,e[z]*1440,fmt=mk,color='#0b0b0b' if i==0 else '#eb6834',ms=5,lw=1,label=lab)
    a.set_title('%s: a dark body of %.1f M☉'%(k,m),loc='left',fontsize=11);a.set_ylabel('eclipses late (minutes)');a.legend(frameon=False,fontsize=8);print(k,round(x2,1))
w=pd.read_csv(H+'weighed.csv');w=w[w.good];a=ax[2];col=np.where((w.colour>.95)&(w.MG<3.3),'#eb6834','#2a78d6');a.errorbar(w.lone,w['pair'],w.pair_err,w.lone_err,fmt='none',ecolor='#b9b8b0',lw=1);a.scatter(w.lone,w['pair'],c=col,s=34,zorder=3);a.plot([.5,4],[.5,4],color='#b9b8b0',lw=.8,ls=':');a.set_xlabel('lone star (M☉)');a.set_ylabel('hidden pair, both stars (M☉)');a.set_title('Weighed by the sizes of their paths alone',loc='left',fontsize=11);a.scatter([],[],c='#eb6834',label='giant');a.scatter([],[],c='#2a78d6',label='dwarf or slightly evolved');a.legend(frameon=False,fontsize=8);a.set_xlim(.6,4.4);a.set_ylim(.6,4)
for a in ax: a.set_facecolor('#fcfcfb');a.grid(color='#e1e0d9',lw=.6);[a.spines[z].set_visible(False) for z in('top','right')]
plt.tight_layout();plt.savefig(H+'dark.png',dpi=85)
