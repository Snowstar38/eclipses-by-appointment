"""How late each pair's eclipses run in four stars with two pairs (second-sets.csv).   python3 clocks_figure.py -> clocks.png"""
import os,numpy as np,pandas as pd,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__))+'/';D=pd.read_csv(H+'second-sets.csv');D=D[D.err<.008]
f,a=plt.subplots(2,2,figsize=(11,6.4),sharey=True)
for x,(r,t) in zip(a.flat,(('R8795','opposite ways'),('R8866','opposite ways, on Gaia\'s 1,072-day orbit'),('R8979','opposite ways'),('R8998','delay and pull add in one, nearly cancel in the other'))):
    d=D[D.row==r]
    for k,c,m,l in(('1m','#2a78d6','o','first pair, main eclipse'),('1s','#2a78d6','v','first pair, second eclipse'),('2m','#eb6834','o','other pair, main eclipse'),('2s','#eb6834','v','other pair, second eclipse')):
        e=d[d.kind==k]
        if len(e)<3: continue
        x.errorbar(2019+(e.btjd-1484.5)/365.25,e.off_min,1440*e.err,color=c,marker=m,ls='',ms=6,mfc=c if m=='o' else 'white',lw=1,label=l)
    x.axhline(0,color='#999',lw=.8);x.set_title(f'{r}: {t}',fontsize=10.5,loc='left');[x.spines[s].set_visible(False) for s in('top','right')];x.grid(alpha=.2)
a[0,0].legend(fontsize=8,frameon=False,loc='upper left');[x.set_ylabel('minutes late') for x in a[:,0]];f.tight_layout();f.savefig(H+'clocks.png',dpi=110)
