"""Generate both figures from the review tables, without network access."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd
from clocks import ROOT, orbits, lightcurve, solve, basis, tess

ink,muted,grid = '#142c41','#466273','#dae3e9'
teal,clay,blue = '#00776c','#b94423','#234f92'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,
    'axes.spines.right':False,'axes.edgecolor':grid,'text.color':ink,'axes.labelcolor':muted,
    'xtick.color':muted,'ytick.color':muted,'xtick.major.size':0,'ytick.major.size':0})
delays = pd.read_csv(ROOT/'delays.csv')


def showcase():
    o = orbits[orbits.tic==47935311].iloc[0]
    v = delays.loc[delays.tic==o.tic].iloc[0]
    t,y,D,seconds = lightcurve(o)
    tt = tess[tess.tic==o.tic]
    fig = plt.figure(figsize=(11,7.7))
    fig.text(.09,.94,'TIC 47935311     /     655-DAY OUTER ORBIT',color=teal,weight='bold',size=11)
    fig.text(.09,.877,'How far does the eclipsing pair travel?',size=23,weight='bold')
    fig.text(.09,.83,'Projected semimajor axis in light-seconds',size=12)
    for x,name,val,color in [(.09,'Gaia positions',v.vim,teal),(.39,'Gaia brightness',v.g6,blue),
                             (.69,'TESS brightness',v.tess2,clay)]:
        fig.text(x,.765,f'{val*seconds:.0f}',size=23,color=color,weight='bold')
        fig.text(x+.082,.77,name,size=11)
    ax = fig.add_axes([.09,.475,.87,.24])
    days = np.linspace(1650,3700,1800)
    e,w = o.eccentricity,np.deg2rad(o.arg_periastron)
    M = 2*np.pi*(days+(days+12655)*1.55052e-8-936.875-o.t_periastron)/o.period
    E = M.copy()
    for _ in range(8):
        E -= (E-e*np.sin(E)-M)/(1-e*np.cos(E))
    curve = -v.vim*seconds*((np.cos(E)-e)*np.sin(w)+np.sqrt(1-e**2)*np.sin(E)*np.cos(w))
    ax.axhline(0,color=grid)
    ax.plot(days,curve/60,color=teal,lw=2.3,label='Delay from Gaia positions')
    ax.scatter(tt.t,tt.oc2/60,color=clay,edgecolor='white',s=48,zorder=3,label='TESS sector timing')
    ax.set(ylabel='Delay (min)',xlim=(1650,3700),ylim=(-9,15),xlabel='Time (BJD − 2,457,000)')
    ax.legend(loc='upper center',frameon=False,ncol=2,fontsize=10)
    for j,sc in enumerate([0,v.vim]):
        x,r,c = solve(o,t,y,D,scale=sc)
        h = (t-1000+sc*D/86400)/(o.inner+x[0]*1e-6)
        ph = np.linspace(0,1,5001)
        center = ph[np.argmin(basis(ph,6)@c)]
        u = (h-center+.25)%1-.25
        z = np.linspace(-.25,.75,1001)
        a = fig.add_axes([.09+j*.462,.104,.408,.225])
        a.plot(z,basis(z+center,6)@c,color=blue,lw=1.25)
        a.scatter(u,y,s=16,c=blue,edgecolors='white',linewidths=.4,zorder=3)
        a.set(xlim=(-.25,.75),ylim=(.80,1.075),xlabel='Eclipse phase',xticks=[0,.25,.5])
        if j==0: a.set_ylabel('Relative G flux')
        label = ['Steady clock','With positional delay'][j]
        a.set_title(label,loc='left',fontsize=12,weight='bold',color=ink,pad=8)
        a.text(.98,.04,f'RMS {np.std(r)*1000:.2f} ppt',transform=a.transAxes,ha='right',color=blue,fontsize=10)
    fig.text(.09,.017,'90 Gaia brightness measurements. Each fold refits the period and the six-harmonic profile.',size=10,color=muted)
    fig.savefig(ROOT/'three-views.png',dpi=165)
    plt.close(fig)


def scatter():
    data = pd.read_csv(ROOT/'shifts.csv')
    fig,axes = plt.subplots(2,4,figsize=(13,7.7))
    fig.subplots_adjust(left=.075,right=.98,bottom=.122,top=.79,wspace=.28,hspace=.36)
    fig.text(.075,.922,'Does the light move the right way?',weight='bold',size=23)
    fig.text(.075,.865,'Each dot is one Gaia visit. The diagonal marks perfect agreement with the timing prediction.',size=13)
    for ax,o in zip(axes.flat,orbits.itertuples()):
        d = data[data.source_id==o.source_id]
        x,y = d.predicted_mas*1000,d.measured_mas*1000
        lim = np.ceil(max(abs(x).max(),abs(y).max())*1.06/25)*25
        ax.axhline(0,color=grid); ax.axvline(0,color=grid)
        ax.plot([-lim,lim],[-lim,lim],color=ink,lw=1.1,ls='--')
        color = blue if o.main else (clay if o.tic==281497865 else teal)
        ax.scatter(x,y,s=17,color=color,edgecolors='white',linewidths=.35,alpha=.84)
        ax.set(xlim=(-lim,lim),ylim=(-lim,lim),aspect='equal')
        ax.set_title(f'TIC {o.tic}',color=color,fontsize=12,weight='bold')
        for axis in [ax.xaxis,ax.yaxis]:
            axis.set_major_locator(MaxNLocator(nbins=4,symmetric=True))
        ax.tick_params(labelsize=9)
    fig.text(.52,.038,'Predicted shift along scan (microarcseconds)',ha='center',size=13)
    fig.text(.011,.46,'Measured shift (microarcseconds)',rotation=90,va='center',size=13)
    fig.savefig(ROOT/'eight.png',dpi=150)
    plt.close(fig)


if __name__=='__main__':
    showcase()
    scatter()
