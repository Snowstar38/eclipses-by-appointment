"""Figure a73-crossings.png: A73's three crossings with its third star in TESS light, and its eclipse depths over eight years, with the model of a73_photodyn.py.
The model's depth is scaled to the light in the first and third panels (the sector's own factor, 1.00-1.07), not in the held-out second.
Run from the repository root:  python3 reviews/duet-findings/triples/a73_figure_crossings.py   (needs circumbinary/fetch.py's cache)"""
import os,sys,json,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','circumbinary')];import a73_photodyn as A,dips as D
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#c3c2b7','xtick.color':'#52514e','ytick.color':'#52514e','axes.labelcolor':'#52514e','figure.facecolor':'#fcfcfb','axes.facecolor':'#fcfcfb'})
x,s=json.load(open(os.path.join(H,'a73-photodyn.json')));L={a:(t,c) for a,t,c in D.data()[A.TIC]};fig=plt.figure(figsize=(12,6.6));g=fig.add_gridspec(2,3,hspace=.42,wspace=.24)
for k,(se,c,w,n,ref) in enumerate(((79,3453.5,.45,'May 23, 2024: the third star passes\nbehind the brightest',(3452.6,3454.4)),(80,3506.,.3,'July 14, 2024: it passes in front\n(kept out of the fit)',(3506.15,3506.32)),(85,3633.8,1.7,'November 18-20, 2024: in front for two days,\nwith the pair\'s own eclipse on top',(3635.2,3636.)))):
    a=fig.add_subplot(g[0,k]);t,z=L[se];f=z['F'].astype(float);r=(t>ref[0])&(t<ref[1])&((np.abs(t-c)>.3) if k==0 else True);f=f/np.median(f[r]);q=(np.abs(t-c)<w)&((t>3505.87)|(k!=1));tt=np.linspace(c-w,c+w,500);mm=lambda t:A.model(np.array(x),s,t=t)-1;v=mm(t[q]);m=1+(1. if k==1 else float(v@(f[q]-1)/(v@v)))*mm(tt);a.plot(24*(t[q]-c),100*f[q],'o',ms=4,color='#257de0',mec='none',alpha=.75,label='TESS');a.plot(24*(tt-c),100*m,color='#0b0b0b',lw=1.3,label='three-star model');a.set_title(n,fontsize=9.5,loc='left',color='#0b0b0b');a.set_xlabel('hours from mid-crossing');a.grid(axis='y',color='#e1e0d9',lw=.6);a.set_axisbelow(True)
    if k==0: a.set_ylabel('light (%)')
    if k==2: fig.legend(*a.get_legend_handles_labels(),frameon=False,fontsize=9,loc='upper right',bbox_to_anchor=(.905,1.03),ncol=2)
a=fig.add_subplot(g[1,:]);A.use(0,1);y=lambda t:2014.9315+np.asarray(t)/365.25;O=[o for o in A.crossings(x,s,1700,6200) if '3' not in o[3]]
for kd,b,c,n in((1,'2','#257de0','smaller star in front'),(-1,'1','#f47230','brighter star in front')):
    z=[o for o in O if o[3].startswith(b)];a.plot(y([o[0] for o in z]),[.1*o[1] for o in z],color=c,lw=1.6,alpha=.55);e=A.EV[(A.EV[:,0]==kd)&(A.EV[:,2]<.004)];a.plot(y(e[:,1]),100*e[:,3]/1.05,'o',ms=6,color=c,mec='#fcfcfb',mew=.8,label=n+' (dots: TESS)')
a.set_ylim(0,36);a.set_ylabel('eclipse depth (%)');a.set_xlabel('year');a.grid(axis='y',color='#e1e0d9',lw=.6);a.legend(frameon=False,fontsize=8.5,loc='lower right',ncol=2);a.set_title('The pair tips out of line and back as the third star turns its orbit',fontsize=9.5,loc='left',color='#0b0b0b')
plt.savefig(os.path.join(H,'a73-crossings.png'),dpi=130,bbox_inches='tight')
