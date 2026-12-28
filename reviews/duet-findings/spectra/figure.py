"""barium.png: the barium giants' spectra against ordinary ones, and their Gaia DR4 orbits.  After barium.py measure.  python3 reviews/duet-findings/spectra/figure.py"""
import os,sys,numpy as np,pandas as pd,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);import barium as b
S=b.joined();la=(S.zLa4333+S.zLa6262+S.zLa6390)/3**.5;S['sure']=(S.ba>5)&(la/(1.4826*np.median(abs(la)))>2)
INK,MUT,BLU,GRY='#0b0b0b','#52514e','#257de0','#b9b8b2';plt.rcParams.update({'font.size':10,'text.color':INK,'axes.labelcolor':MUT,'xtick.color':MUT,'ytick.color':MUT,'axes.edgecolor':GRY,'axes.spines.top':False,'axes.spines.right':False})
f=plt.figure(figsize=(12,7.6),facecolor='#fcfcfb');gs=f.add_gridspec(2,6,height_ratios=[1,1.35],hspace=.42,wspace=.5)
z=np.load(b.D+'rows-0.npz');G={'B':z['GB'],'R':z['GR']};L={a:np.load(b.D+f'left-{a}.npy',mmap_mode='r') for a in'BR'}
rg=np.random.default_rng(0);i=S.row[S.sure].values;c=S[~S.sure&(S.ba.abs()<2)];j=np.concatenate([c.row.values[np.argsort(((c.teff-t)/80)**2+((c.logg-g)/.25)**2+((c.feh-m)/.12)**2)[:4]] for t,g,m in S[S.sure][['teff','logg','feh']].values])
for k,(n,l,a) in enumerate((('Ba II 4554',4555.31,'B'),('Ba II 4934',4935.46,'B'),('Ba II 6142',6143.41,'R'),('Ba II 6497',6498.69,'R'),('La II 6262',6264.0,'R'),('La II 6390',6392.2,'R'))):
    ax=f.add_subplot(gs[0,k],facecolor='#fcfcfb');q=np.flatnonzero(abs(G[a]-l)<11);x=G[a][q]-l
    for r,co,w in((j,GRY,2),(i,BLU,2)): y=np.median(L[a][np.sort(r)][:,q],0);ax.plot(x,1+y-np.median(y),color=co,lw=w)
    ax.set_ylim(.84,1.035);ax.set_title(n,fontsize=10,loc='left');ax.set_xticks([-10,0,10]);ax.set_yticks([.85,.9,.95,1]);ax.tick_params(length=2)
    if k: ax.set_yticklabels([])
    else: ax.set_ylabel('light, model divided out')
    if k==5: ax.text(-4,.873,'barium giants',fontsize=9);ax.plot([-10,-5],[.876,.876],color=BLU,lw=2);ax.text(-4,.893,'ordinary',fontsize=9);ax.plot([-10,-5],[.896,.896],color=GRY,lw=2)
    if k==2: ax.set_xlabel('Å from the line')
ax=f.add_subplot(gs[1,:],facecolor='#fcfcfb');o=S[S.orbit&~S.solution_type.fillna('').str.startswith('Puls')&(S.teff>4300)&S.period.notna()];n=o[~(o.ba>5)];d=o[o.ba>5]
ax.axhspan(.5,1.1,color='#257de0',alpha=.07,lw=0);ax.scatter(n.period,n.m2,s=16,color=GRY,edgecolor='#fcfcfb',lw=.5);ax.scatter(d.period,d.m2,s=95,color=BLU,edgecolor='#fcfcfb',lw=2,zorder=3);ax.set_xscale('log');ax.set_yscale('log');ax.set_yticks([.1,.2,.5,1,2]);ax.set_yticklabels(['0.1','0.2','0.5','1','2']);ax.minorticks_off();ax.set_xticks([10,30,100,300,1000,3000]);ax.set_xticklabels(['10','30','100','300','1,000','3,000']);ax.set_ylim(.1,3.5)
ax.set_xlabel("orbit in Gaia DR4 (days)");ax.set_ylabel('partner (M☉, mean tilt)');ax.text(3300,.47,'shaded: 0.5 to 1.1 M☉',fontsize=9,color=MUT,va='top',ha='right',bbox=dict(fc='#fcfcfb',ec='none',pad=1.5));ax.set_title(f'{len(d)} barium giants (blue) among {len(o)} red giants with an orbit',loc='left',fontsize=10.5)
f.suptitle('Giants rich in barium all circle partners as heavy as white dwarfs',x=.125,ha='left',fontsize=13.5,weight='bold',y=.965);f.savefig(H+'barium.png',dpi=110,bbox_inches='tight',facecolor=f.get_facecolor())
