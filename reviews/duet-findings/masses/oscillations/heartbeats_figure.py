"""Six heartbeats of ringing giants over the tide predicted from their oscillations and Gaia's K1; only the orbit's angle is fitted (R3793's is DR4's).  Run from the repository root after heartbeats.py:  python3 reviews/duet-findings/masses/oscillations/heartbeats_figure.py   (writes heartbeats.png)"""
import numpy as np,pandas as pd,heartbeats as B,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
I,M,G,C,O='#0b0b0b','#6b6a66','#e5e5e0','#2a78d6','#0b0b0b';plt.rcParams.update({'font.size':10,'axes.edgecolor':'#b8b7b2','text.color':I,'axes.labelcolor':M,'xtick.color':M,'ytick.color':M})
d=pd.read_csv(B.H+'/heartbeats.csv').set_index('row');fig,ax=plt.subplots(2,3,figsize=(14,7.4),facecolor='#fcfcfb')
for i,a in zip(['R4120','R4116','R4118','R3793','R4104','R4119'],ax.flat):
    r=B.S.loc[i];nu=np.radians(d.nu_DR4[i] if d.nu_DR4[i]==d.nu_DR4[i] else d.nu_ecl[i]);X,Y=[],[]
    for t,f in B.L[i]:
        p=(t-r['T0'])/r.P;m=2*np.pi*p+B.ma(nu,r.e);k=np.abs((p+.5)%1-.5)>.75*r.dur/24/r.P
        if k.sum()<30: continue
        s=B.shape(m,nu,r.e,r.A);x=t-t.mean();X.append(((m/2/np.pi+.5)%1-.5)[k]*r.P);Y.append((f-np.polyval(np.polyfit(x[k],(f-s)[k],2),x))[k])
    x,y=np.concatenate(X),np.concatenate(Y);b=np.floor(x/.5);u=[j for j in np.unique(b) if (b==j).sum()>3];z=np.linspace(-.5,.5,4000);s=B.shape(z*2*np.pi,nu,r.e,r.A);a.plot((np.array(u)+.5)*.5,[np.median(y[b==j]) for j in u],'o',ms=4,color=C,label='TESS, half-day medians');a.plot(z*r.P,s,color=I,lw=1.5,label='predicted')
    ec=((-B.ma(nu,r.e)*-1/2/np.pi+.5)%1-.5)*r.P;a.axvspan(ec-.6*r.dur/24,ec+.6*r.dur/24,color='#eda100',alpha=.25,lw=0,label='eclipse (left out)');a.set_xlim(-25,25);a.set_ylim(1.45*s.min()-.4,1.7*s.max()+.6);a.set_title(f'{i}: {r.P:.0f} d, e {r.e:.2f}, giant {r.M:.1f} M☉, {r.R:.1f} R☉',loc='left',fontsize=10.5);a.spines[['top','right']].set_visible(False);a.set_facecolor('#fcfcfb');a.grid(axis='y',color=G,lw=.6)
[a.set_xlabel('days from closest approach') for a in ax[1]];[a.set_ylabel('light (ppt)') for a in ax[:,0]];ax[0,0].legend(frameon=False,fontsize=9,loc='lower left');plt.tight_layout();plt.savefig(B.H+'/heartbeats.png',dpi=85)
