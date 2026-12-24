"""R4022's seven QLP sectors on its 40.858-d clock with the fitted light, each sector divided by its own baseline.  Run from the repository root:  python3 reviews/duet-findings/masses/giants/r4022_figure.py   (writes r4022.svg)"""
import os,sys,json,pickle,numpy as np;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);sys.argv=sys.argv[:1];import lightcurve as L
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
T=390450232;r=L.s.loc[T];X=np.array(json.load(open(os.path.join(H,'lightcurve.json')))[str(T)]['light']['x']);O=L.prep([(s,x,f.astype(float)) for t,s,x,f in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')) if t==T],r)
f,a=plt.subplots(figsize=(9,4.6));C=['#2a78d6','#1baf7a','#eda100','#4a3aa7','#e34948','#008300','#e87ba4'];M=L.model(*X[:7]);g=np.linspace(-.25,.75,1200);a.plot(g,np.interp(np.abs((g+.5)%1-.5),L.PH,M),color='#0b0b0b',lw=1.6,zorder=3,label='fitted model')
for c,(s,t,ph,y,m,k) in zip(C,L.resid(X,O,r,True)):
    x=(t-t.mean())/13;b=k[0]+k[1]*x+k[2]*x*x+k[3]-1;a.plot(((t-r['T0'])/r.P+.25)%1-.25,1+(y-b-0*x-1+1-1)/k[3],'.',ms=4,color=c,label='sector %d'%s)
a.set_ylim(.7,1.12);a.set_xlabel('orbital phase (40.858 d)');a.set_ylabel('brightness');a.spines[['top','right']].set_visible(False);a.grid(axis='y',color='#e5e5e0',lw=.6);a.legend(ncol=4,fontsize=8,frameon=False,loc='upper center')
a.annotate('companion hidden\nbehind the giant',(0,.80),(.06,.74),fontsize=9);a.annotate('companion crossing\nthe giant',(.5,.76),(.56,.74),fontsize=9);a.set_title('R4022: a giant of a third of a solar mass, pulled egg-shaped by a heavier star',loc='left',fontsize=11)
plt.tight_layout();plt.savefig(os.path.join(H,'r4022.svg'));plt.savefig('/root/work/fig/r4022.png',dpi=80)
