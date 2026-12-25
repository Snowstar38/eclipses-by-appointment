"""tilted.svg from tilted-curves.csv: pulsation amplitude and phase through the orbit for the locked pairs.   Run from the repository root:  python3 reviews/duet-findings/masses/pulsators/tilted_figure.py"""
import os,numpy as np,pandas as pd,matplotlib;matplotlib.use('Agg');matplotlib.rcParams['svg.hashsalt']='duet';import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__));c=pd.read_csv(os.path.join(H,'tilted-curves.csv'))
L=[('R3108',12.4),('R3108',15.4),('R2409',50.6),('R3211',35.7),('R1225',18.1),('R1002',48.6),('R1002',51.6)]
f,ax=plt.subplots(2,len(L),figsize=(2.05*len(L),4),sharex=True,gridspec_kw=dict(hspace=.08,wspace=.34))
for i,(r,u) in enumerate(L):
    q=c[(c.row_id==r)&((c.f1-u).between(0,.12))].sort_values('phase');x=np.r_[q.phase,q.phase+1];a=ax[0,i];b=ax[1,i];col='#2a78d6' if r!='R1002' else '#7a7975'
    a.errorbar(x,np.tile(q.amp_ppt,2),np.tile(q.err,2),fmt='o',ms=3,lw=1,color=col);a.set_ylim(0,None);g=np.linspace(0,2,400);A=np.nanmax(q.amp_ppt);s=np.cos(2*np.pi*g) if u!=51.6 else np.sin(2*np.pi*g);a.plot(g,A*.95*abs(s),color='#c3c2b7',lw=1,zorder=0)
    b.plot(x,np.tile(q.pulsation_phase_deg,2)%360,'o',ms=3,color=col);b.set_ylim(-20,380);b.set_yticks([0,90,180,270,360]);b.set_xlabel('orbital phase');a.set_title(f'{r}\n{(q.f1.iloc[0]+q.f2.iloc[0])/2:.2f} c/d',fontsize=9)
    for k in(a,b):
        k.spines[['top','right']].set_visible(False);k.tick_params(labelsize=7);[k.axvline(z,color='#e1e0d9',lw=.8,zorder=0) for z in(0,.5,1,1.5,2)]
ax[0,0].set_ylabel('pulsation amplitude (ppt)',fontsize=8);ax[1,0].set_ylabel('pulsation phase (deg)',fontsize=8)
f.savefig(os.path.join(H,'tilted.svg'),bbox_inches='tight',metadata=dict(Date=None));f.savefig('/tmp/tilted.png',dpi=130,bbox_inches='tight')
