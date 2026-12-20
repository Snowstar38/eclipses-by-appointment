"""Figures for the varying eclipses and the offset control."""
from base import *
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
bg='#0c1e30';fg='#f6f5ec';dim='#b2c6d5';cyan='#69e2d5';gold='#ffc36b';grid='#31485e'
plt.rcParams.update({'axes.facecolor':bg,'figure.facecolor':bg,'text.color':fg,'axes.labelcolor':dim,'xtick.color':dim,'ytick.color':dim,'axes.edgecolor':grid,'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
def changing():
 f=plt.figure(figsize=(12,8))
 f.text(.08,.937,'TIC 198181362    /    11.142 days',color=cyan,weight='bold')
 f.text(.08,.87,'Two eclipses come into view',size=26,weight='bold')
 f.text(.08,.816,'Each coloured point measures the light missing near one predicted eclipse. Grey points repeat the test 16 hours away.',color=dim)
 rows=read(here/'spoc-depths.csv')
 for i,(kind,col) in enumerate([('primary',cyan),('secondary',gold)]):
    a=f.add_axes([.084+i*.48,.51,.388,.22])
    for flag in [False, True]:
        r=[x for x in rows if x['kind']==kind and (x['offset_h']=='0')==flag]
        x,y=np.array([[float(z['btjd']),float(z['sap_ppt'])] for z in r]).T
        print(kind,flag,len(x),np.round([np.median(y[x<2100]),np.median(y[x>3420])],2))
        a.scatter(x,y,s=22 if flag else 10,c=col if flag else '#718397',lw=0,alpha=.9 if flag else .65,zorder=3)
    a.set_title(kind.capitalize()+' eclipse',loc='left',color=col,weight='bold')
    a.set_ylabel('Missing light (ppt)')
    a.set_xlabel('TESS date (BTJD)')
    a.grid(axis='y',color=grid)
    a.set_xlim(1600,3700)
 a=f.add_axes([.084,.139,.57,.22])
 a.axhline(0,color=grid)
 rows=read(here/'timing/separation-198181362.csv')
 for src,col,marker,label in [('qlp',cyan,'o','QLP'),('spoc_sap',gold,'s','TESS-SPOC')]:
    x,y,e=np.array([[float(z[k]) for k in ('n','relative_min','formal_error_min')] for z in rows if z['source']==src]).T
    a.errorbar(x,y,yerr=e,fmt=marker,color=col,ms=5,capsize=3,label=label,alpha=.92)
 a.set_title('Time from the primary to the next secondary',loc='left',weight='bold')
 a.set_xlabel('Orbital cycle relative to the fitted epoch')
 a.set_ylabel('Change (min)')
 a.legend(frameon=False,loc='upper right')
 f.text(.69,.34,'About 90 minutes shorter',weight='bold',color=cyan,size=14)
 f.text(.69,.307,'Between cycles −10 and +5 the gap\nshrinks in both reductions of the same\nimages. The points show departures\nfrom the mean-fold prediction.\nBars give formal timing errors.\nThe cause remains open.',va='top',linespacing=1.45)
 f.text(.084,.027,'TESS-SPOC aperture flux, median over the central two hours   /   1 ppt = 0.1% of the light   /   Sectors 14–86',color=dim,size=10)
 f.savefig(here/'changing.png',dpi=140)
 plt.close(f)
def six():
 f=plt.figure(figsize=(12,5))
 f.text(.064,.90,'TIC 320524760    /    The signal belongs to MNIC V138',weight='bold',color=gold)
 f.text(.064,.775,'What happened every sixth time?',size=24,weight='bold')
 f.text(.064,.69,'The original search expected a dip every 1.492 days. Sort those predictions into six groups and two eclipses appear.',color=dim)
 rows=read(here/'six.csv')
 for j,i in enumerate((3,4,5,0,1,2)):
    a=f.add_axes([.082+j*.148,.258,.134,.315])
    x,y=np.array([[float(r['phase'])*1.492042*24,float(r['flux_ppt'])] for r in rows if int(r['slot'])==i]).T
    a.plot(x,y,color=cyan if j==0 else gold if j==3 else dim,lw=2)
    a.set_ylim(-61,6);a.set_xlim(-5,5)
    a.set_xticks([-4,0,4])
    a.set_title(['Primary','2','3','Secondary','5','6'][j],color=cyan if j==0 else gold if j==3 else dim,fontsize=11)
    if j:a.set_yticks([])
    else:a.set_ylabel('Flux change (ppt)')
 f.text(.525,.146,'Hours from each prediction',color=dim,ha='center')
 f.text(.064,.044,'The 8.95224-day binary lies 62″ away. In three TESS sectors the missing light centres within 3.4″ of that neighbour.',color=fg)
 f.savefig(here/'six.png',dpi=140)
if __name__=='__main__':changing();six()
