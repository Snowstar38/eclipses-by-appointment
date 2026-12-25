"""The catalogue's motions through the Galaxy, two of its oldest pairs with their fits, circular orbits by age, and the no-velocity masses against measured ones.
Run from the repository root:  python3 reviews/duet-findings/old-stars/figure.py   (writes old-stars.svg)"""
import matplotlib;matplotlib.use('Agg');import os,numpy as np,pandas as pd,matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__));k=pd.read_csv(os.path.join(H,'kinematics.csv'));o=pd.read_csv(os.path.join(H,'old-rows.csv'));F=np.load(os.path.join(H,'folds.npz'));P=pd.read_csv(os.path.join(H,'published-ages.csv'));fig,ax=plt.subplots(2,3,figsize=(13,7.5));a=ax[0,0]
c=k[k.row_id.notna()];a.plot(c.V,np.hypot(c.U,c.W),'.',color='#9aa5b1',ms=3);a.plot(o.V,np.hypot(o.U,o.W),'o',color='#c4572e',ms=4)
for r in o.head(3).itertuples(): a.annotate(r.row_id,(r.V,np.hypot(r.U,r.W)),fontsize=8,xytext=(4,3),textcoords='offset points')
t=np.linspace(0,np.pi,200);[a.plot(v*np.cos(t),v*np.sin(t),'k:',lw=.6) for v in(70,180)];a.set(xlabel='V (km/s)',ylabel='(U² + W²)½ (km/s)',title='3,939 catalogue stars; red: fast and metal-poor',xlim=(-290,130),ylim=(0,260))
for x,r in zip((ax[0,1],ax[0,2]),('R2414','R1245')):
    for w,s in((0,0),(1,.0)):
        for cad,m in((200,'k.'),(600,'b.')):
            n=f'{r}|{w}|{cad}'
            if n in F: d=F[n];x.plot(d[0]*24+w*11,d[1],m,ms=3);x.plot(d[0]*24+w*11,d[3],'-',color='#c4572e',lw=1)
    x.set(title=r+', both eclipses and the fit',xlabel='hours (second eclipse shifted by 11)')
a=ax[1,0];z=k[k.e.notna()&(k.M_G>2.8)&(k.P_orbit>0)];b=[(12,20),(20,30),(30,45),(45,60)]
for q,l,c,dx in((z[z.tdd<.1],'thin disc','#4a7ab5',-.1),(z[z.tdd>2],'thick disc and halo','#c4572e',.1)):
    y=[(q[q.P_orbit.between(*i)].e<.05) for i in b];f=[i.mean() for i in y];a.errorbar(np.arange(4)+dx,f,[np.sqrt(max(i,.01)*(1-i)/len(j)) for i,j in zip(f,y)],fmt='o',color=c,label=l)
a.set_xticks(range(4),[f'{i}-{j} d' for i,j in b]);a.set(ylabel='share with e < 0.05',title='circular orbits among dwarfs');a.legend(fontsize=8)
for a,(x,y,u,n) in zip(ax[1,1:],(('M','M','Msun','mass'),('age','age','Gyr','age'))):
    for i in(('1','2') if n=='mass' else ('',)): v=P[f'{x}{i}'];a.errorbar(P[f'{x}{i}_pub'],v,[v-P[f'{x}{i}_lo'],P[f'{x}{i}_hi']-v],fmt='o',color='#4a7ab5' if i!='2' else '#7fb069',ms=4)
    l=(.6,1.2) if n=='mass' else (0,14);a.plot(l,l,'k-',lw=.6);a.set(xlabel=f'measured {n} ({u}), arXiv 2609.19248',ylabel=f'{n} from the light, no velocities',title=f'the method on {len(P)} published pairs')
plt.tight_layout();plt.savefig(os.path.join(H,'old-stars.svg'));plt.savefig('/tmp/old.png',dpi=80)
