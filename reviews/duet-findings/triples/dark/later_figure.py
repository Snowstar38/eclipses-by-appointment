"""later-light.png: nine clocks of later_light.py with the swing on Gaia's orbit, and the paths seen against the paths foretold.   python3 later_figure.py"""
import types,numpy as np,pandas as pd,later_light as L,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
H=L.H;f=pd.read_csv(H+'later-fits.csv').set_index('review_id');p=pd.read_csv(H+'later-paths.csv').set_index('review_id');d=dict(list(pd.read_csv(H+'later-times.csv').groupby('tic')));S={r.review_id:r for r in L.stars().itertuples()}
k=f[(f.reading=='follows Gaia')].copy();k['s']=k.swing_min/k.path_err*k.path_au.abs()*np.minimum(1,2*k.times/k.gaia);k=k[k.pull_min<3].sort_values('s',ascending=False).index[:9]
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False});F=plt.figure(figsize=(13,7.6));G=F.add_gridspec(3,5,width_ratios=[1,1,1,.12,1.75],hspace=.55,wspace=.28);yr=lambda t:2014.94+np.asarray(t)/365.25
for j,i in enumerate(k):
    x=d[f.tic[i]];x=x[(x.err<5)&x.gain.between(.25,8)&(x.late.abs()<58)];r=S[i];t,y,e=x.t.values,x.late.values,np.hypot(x.err.values,.8);a=F.add_subplot(G[j//3,j%3]);v=f.loc[i];tt=np.linspace(t.min()-60,t.max()+60,600)
    def g(t): m,E,_=L.kep(t,v.fit_d,v.fit_tp,v.fit_e);return (np.cos(E)-v.fit_e)*np.sin(v.fit_w)+np.sqrt(1-v.fit_e**2)*np.sin(E)*np.cos(v.fit_w)
    A=np.c_[np.ones(len(t)),(t-3000)/1000,g(t)]/e[:,None];w=np.ones(len(t))
    for _ in range(12): c=np.linalg.lstsq(A*w[:,None],y/e*w,rcond=None)[0];u=y/e-A@c;w=1/np.sqrt(1+u*u/9)
    l=lambda t:c[0]+c[1]*(np.asarray(t)-3000)/1000;m=c[2]*g(tt);a.plot(yr(tt),m,color='#3b6fd4',lw=1.4);a.errorbar(yr(t),y-l(t),x.err,fmt='o',ms=3.2,color='#334',lw=.8);R=max(np.ptp(m)*.75,3);a.set_ylim(m.mean()-R,m.mean()+R);a.set_title(f'{i}: {r.period_days:.2f} d in {r.period:,.0f} d',fontsize=9.5);a.set_ylabel('late, min') if j%3==0 else 0;a.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4,integer=True))
a=F.add_subplot(G[:,4]);z=p[p.lit_path.notna()]
for n,c,q in(('follows Gaia','#3b6fd4',z[(z.reading=='follows Gaia')&(z.path_au>4*z.path_err)]),('keeps steady time','#e0672f',z[z.reading=='steady'])): a.errorbar(q.lit_path,q.path_au,q.path_err,[q.lit_path-q.lit_lo,q.lit_hi-q.lit_path],fmt='o',ms=5,color=c,lw=.8,label=n)
m=2.8;a.plot([0,m],[0,m],':',color='#999');a.set_xlim(0,m);a.set_ylim(-.1,m);a.set_xlabel("the pair's path foretold from the star's light and Gaia's wobble, au");a.set_ylabel('path the clock shows, au');a.legend(frameon=False,loc='upper left');F.savefig(H+'later-light.png',dpi=120,bbox_inches='tight');print(list(k))
