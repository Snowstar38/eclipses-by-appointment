"""R2776's eclipses in each TESS season against the three-body model, and the primary's depth from 2001 to 2025 (r2776.svg).  GAIA=1 python3 reviews/duet-findings/triples/r2776_figure.py"""
import os,json,numpy as np,switch_photodyn as S,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
r='R2776';S.setup(r);S.use(r);x=np.array(json.load(open(os.path.join(S.H,'switch-R2776.json')))['x']);m,g=S.fitted(x);yr=lambda t:2000+(t+2457000-2451544.5)/365.25
fig=plt.figure(figsize=(8,5.6));ax=[fig.add_subplot(2,5,i+1) for i in range(5)];b=fig.add_subplot(2,1,2);W=[(1728.123,'2019 September'),(1888.537,'2020 February'),(2423.226,'2021 July'),(2626.41,'2022 February'),(3364.295,'2024 February')]
for a,(c,l) in zip(ax,W):
    k=np.abs(S.T-c)<.2;a.plot((S.T[k]-c)*24,100*S.Y[k],'o',ms=3.2,color='#1f5fa8');t=np.linspace(c-.2,c+.2,200);a.plot((t-c)*24,100*S.flux(x,t),color='#c2571a',lw=1.3);a.set_ylim(86.5,101.2);a.set_xlim(-4.8,4.8);a.set_title(l,fontsize=9);a.set_xlabel('hours',fontsize=8);a.tick_params(labelsize=8)
    if a is not ax[0]: a.set_yticklabels([])
ax[0].set_ylabel("star's light (%)",fontsize=9)
O=S.seasons(x,-5700,4100);P=[(yr(o[1]),100*o[3]) for o in O if o[0]>0];b.fill_between(*zip(*P),color='#c2571a',alpha=.16,lw=0);b.plot(*zip(*P),color='#c2571a',lw=1.3);E=S.EV;k=(E[:,0]>0);b.plot(yr(E[k,1]),100*E[k,3],'o',ms=5,color='#1f5fa8',label='TESS');k=(E[:,0]==0)&(E[:,1]>3000);b.plot(yr(E[k,1]),0*E[k,1],'o',ms=5,mfc='white',color='#1f5fa8',label='TESS, no eclipse')
b.text(2012.4,24,'model: twenty years of eclipses,\nhalf the light at the peak',ha='center',fontsize=9,color='#8a3c10');b.set_xlim(2001,2026);b.set_ylim(-1.5,60);b.set_ylabel('primary eclipse (% of the light)',fontsize=9);b.legend(frameon=False,fontsize=9,loc='upper right');b.tick_params(labelsize=8)
for a in ax+[b]:
    for s in('top','right'): a.spines[s].set_visible(False)
fig.tight_layout();fig.savefig(os.path.join(S.H,'r2776.svg'));fig.savefig('/tmp/r2776.png',dpi=130)
