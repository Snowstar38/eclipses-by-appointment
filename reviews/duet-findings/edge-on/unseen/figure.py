"""unseen.png: a dozen eclipses that came on Gaia's dates.  python3 reviews/duet-findings/edge-on/unseen/figure.py   (after others.py, first.py, rows.py)"""
from common import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
C=[('others',341179881,104,'1.7% known'),('others',392753678,102,'0.8% known'),('others',100776118,109,'1.3% known'),('others',328321923,109,'0.5% known'),('others',72513007,102,'5% known'),('others',439458546,107,'7% known'),('others',120281155,103,'3% known'),('rows',243506863,101,'R5840, 10% known'),('first',151373528,109,'none known'),('first',111244026,107,'none known'),('first',380999422,100,'none known'),('first',303914165,101,'none known')]
f,ax=plt.subplots(3,4,figsize=(15,8.4),facecolor='#fcfcfb')
for A,(w,t,s,n) in zip(ax.ravel(),C):
    r=pd.read_csv(H+w+'.csv');r=r[(r.tic==t)&(r.sector.astype(str)==str(s))].sort_values('depth').iloc[-1];T,y=pickle.load(open(W+w+'-cubes.pkl','rb'))[(t,s)];k=abs(T-r.btjd)<4;A.axvspan(r.due-r.due_err,r.due+r.due_err,color='#2a78d6',alpha=.16,lw=0);A.plot(T[k],100*y[k]/np.nanpercentile(y[k&(abs(T-r.btjd)<1.5)],75),'.',color='#0b0b0b',ms=3);A.set_xlim(r.btjd-4,r.btjd+4);A.set_ylim(100-135*r.depth-.5,100+25*r.depth+.4);A.set_title(f'TIC {t}: {n}, every {r.P:.0f} d',fontsize=10,loc='left');A.set_facecolor('#fcfcfb');A.grid(color='#e1e0d9',lw=.6);[A.spines[x].set_visible(False) for x in('top','right')]
for A in ax[:,0]: A.set_ylabel('light (%)')
for A in ax[2]: A.set_xlabel('BTJD (band: Gaia\'s date)')
plt.tight_layout();plt.savefig(H+'unseen.png',dpi=85)
