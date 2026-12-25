"""switch-seasons.png: the pairs that go in and out of eclipse, how deep each one's eclipses are at every moment from the three-body solutions, and TESS's sectors on them.
Run from the repository root:  python3 reviews/duet-findings/triples/switch_figure.py"""
import os,sys,json,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import switch_photodyn as S,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
yr=lambda t:2000+(np.asarray(t)+2457000-2451544.5)/365.25;fig,ax=plt.subplots(3,1,figsize=(9,6.6),sharex=True);INK,MUTE='#1f2328','#6b7280'
NOTE={'R776':'R776: a 3.18-day pair around a hot star every 59 days, tilt 16 deg (or 160)','R1337':'R1337: a 9.55-day pair with a small star every 200 days, tilt 29 deg','R1857':'R1857: a 9.50-day pair around a brighter star every 260 days, tilt 19 deg'}
for a,r in zip(ax,('R776','R1337','R1857')):
    S.setup(r);x=np.array(json.load(open(os.path.join(H,f'switch-{r}.json')))['x']);O=S.seasons(x,1000,13600)
    for k,c,l in((1,'#2a78d6','primary'),(-1,'#eb6834','secondary')): q=[(yr(o[1]),1e3*o[3]) for o in O if o[0]==k];a.plot(*zip(*q),'-',color=c,lw=1.8,label=l+' (model)')
    for kd,c in((1,'#2a78d6'),(-1,'#eb6834')):
        e=S.EV[S.EV[:,0]==kd]
        if len(e): a.plot(yr(e[:,1]),1e3*e[:,3],'o',ms=5,mfc=c,mec='white',mew=.8)
    z=S.EV[S.EV[:,0]!=0][:,1];e=S.EV[S.EV[:,0]==0];e=e[[np.abs(z-t).min()>40 for t in e[:,1]]];a.plot(yr(e[:,1]),0*e[:,1],'|',color=INK,ms=9,mew=1);a.set_title(NOTE[r],loc='left',fontsize=10,color=INK);a.set_ylabel('eclipse depth (ppt)',fontsize=9,color=MUTE);a.tick_params(labelsize=8,colors=MUTE);a.grid(axis='y',color='#e5e7eb',lw=.7);a.set_axisbelow(True)
    for s in('top','right'): a.spines[s].set_visible(False)
ax[0].plot([],[],'o',color=MUTE,ms=5,label='TESS eclipse');ax[0].plot([],[],'|',color=INK,ms=9,label='TESS looked, no eclipse');ax[0].legend(fontsize=8,frameon=False,ncol=4,loc='upper center',bbox_to_anchor=(.5,1.42));ax[2].set_xlim(2018,2053);plt.tight_layout();plt.savefig(os.path.join(H,'switch-seasons.png'),dpi=130)
