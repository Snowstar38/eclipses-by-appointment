"""Check the two resolved stars at the same predicted primary eclipses."""
from fold_g import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=stars['24318948']
stars['24318935']=r|{'gaia_dr3':'4588516529592439424'}
out=[]
for t in ['24318948','24318935']:
 out+=measure(t,r)[1]
savecsv(here/'neighbour.csv',out)
fig,ax=plt.subplots(figsize=(9,3.9),dpi=160)
fig.subplots_adjust(left=.11,right=.95,top=.64,bottom=.17)
fig.text(.055,.891,'Which star eclipsed?',fontsize=17,weight='bold',color='#102f43')
fig.text(.055,.804,'Gaia G brightness at five predicted eclipses, relative to each star’s own baseline',fontsize=11,color='#425970')
ax.axhline(0,color='#98adbc',lw=1)
a,b=out[:5],out[5:]
assert len(a)==len(b)==5
for i,(u,v) in enumerate(zip(a,b)):
 assert abs(float(u['btjd'])-float(v['btjd']))<.002
 ax.plot([i,i],[-float(u['deficit_ppt'])/10,-float(v['deficit_ppt'])/10],color='#b9cbd4',lw=1.7)
for points,color,name in [(a,'#0d657e','TIC 24318948  ·  candidate'),(b,'#ac4523','TIC 24318935  ·  known binary')]:
 ax.scatter(range(5),[-float(row['deficit_ppt'])/10 for row in points],s=58,color=color,label=name,zorder=3)
ax.set(xticks=range(5),xticklabels=[f"{float(z['btjd']):.2f}" for z in a],xlim=(-.38,4.38),ylim=(-6.6,1.2),ylabel='Flux change (%)',xlabel='Time (BTJD)')
ax.spines[:].set_visible(False)
ax.tick_params(length=0,colors='#38546a')
ax.legend(loc='upper center',ncol=2,frameon=False,bbox_to_anchor=(.5,1.24))
fig.savefig(here/'neighbour.png')
