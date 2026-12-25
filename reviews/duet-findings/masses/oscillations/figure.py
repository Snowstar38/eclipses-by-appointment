"""One ringing giant's spectrum, how often giants ring by R1/a, and the companions' sizes.  Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/figure.py   (writes oscillations.png)"""
import numpy as np,pandas as pd,osc,dnu,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
H=osc.H;I,M,G,B,O='#0b0b0b','#6b6a66','#e5e5e0','#2a78d6','#eda100';plt.rcParams.update({'font.size':10,'axes.edgecolor':'#b8b7b2','text.color':I,'axes.labelcolor':M,'xtick.color':M,'ytick.color':M});f,a=plt.subplots(1,3,figsize=(15,4.7),facecolor='#fcfcfb')
w=pd.read_csv(H+'/weighed.csv').set_index('row_id');r=w.loc['R4119'];s=osc.stars('giants').loc[r.tic].to_dict();S,_,_=dnu.longspec(osc.lights('giants')[r.tic],dnu.maskf(s),dnu.F);k=(dnu.F>30)&(dnu.F<75);y=np.convolve(S,np.ones(7)/7,'same')[k];y=y/np.median(y);x=a[0];x.plot(dnu.F[k],y,color=B,lw=1);t=pd.read_csv(H+'/giants-dnu.csv').set_index('row_id').loc['R4119']
for n in range(6,13):
    v=t.dnu*(n+t.eps)
    if 38<v<64: x.axvline(v,color=M,lw=.7,ls=':',zorder=0)
x.set_ylim(0,y.max()*1.12);x.set_xlabel('frequency (µHz)');x.set_ylabel('power (relative)');x.set_title('R4119 rings: overtones 5.31 µHz apart (dotted)',loc='left',fontsize=11)
g=pd.read_csv(H+'/rate.csv');E=[0,.06,.08,.1,.128,.16,.25,.4];n=[];e=[]
for lo,hi in zip(E[:-1],E[1:]): q=g[g.Ra.between(lo,hi,inclusive='left')];n.append(q.seen.sum());e.append(q.p.sum())
x=a[1];p=np.arange(7);x.bar(p-.2,e,.36,color=O,label='expected from field giants');x.bar(p+.2,n,.36,color=B,label='seen');x.set_xticks(p,['<0.06','0.06–','0.08–','0.10–','0.128–','0.16–','0.25–0.4']);x.set_xlabel("giant's radius over the orbit's");x.set_ylabel('giants that ring');x.set_ylim(0,17.5);x.legend(frameon=False,loc='upper left');x.set_title('Giants close to their companions fall silent',loc='left',fontsize=11)
for i,j in zip(p,n): x.text(i+.2,j+.25,int(j),ha='center')
c=pd.read_csv(H+'/companions.csv');c=c[c.note.isna()&(c.M2<.7)];x=a[2]
for q,m,l in((c[c.flat>.85],'o','flat-bottomed eclipse'),(c[c.flat<=.85],'s','grazing or rounded')):
    x.errorbar(q.M2,q.R2,np.minimum(q.R2_err,.2),q.M2_err,fmt=m,ms=8,mfc=B if m=='o' else '#fcfcfb',mec=B,color=B,ecolor='#9cc0ea',elinewidth=1,label=l)
v=np.array([.28,.7]);x.plot(v,.0282+.935*v,color=M,lw=1.5);x.text(.30,.355,'single red dwarfs',rotation=36,color=M);x.set_xlim(.28,.72);x.set_ylim(.25,.8);x.set_xlabel("companion's mass (Sun = 1)");x.set_ylabel("companion's radius (Sun = 1)");x.legend(frameon=False,loc='upper left');x.set_title('Their companions come out as red dwarfs',loc='left',fontsize=11)
for x in a: x.spines[['top','right']].set_visible(False);x.set_facecolor('#fcfcfb');x.grid(axis='y',color=G,lw=.6);x.set_axisbelow(True)
plt.tight_layout();plt.savefig(H+'/oscillations.png',dpi=95)
