"""separate-pairs.png: R6232, R6438 and R5152 (run second_clocks.py place first)"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from separate_pairs import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
f,ax=plt.subplots(2,2,figsize=(11,6.4));C=['#2a78d6','#e07b28','#3a9d5d']
t=198187377
for (s,x),c in zip(((14,1694.660),(58,2909.717),(81,3517.242)),C):
    T,y=D[t][s];T=np.asarray(T);o=abs(T-x)<.6;ax[0,0].plot((T[o]-x)*24,y[o]/np.nanmedian(y),'.-',ms=4,lw=.8,color=c,label=f'sector {s}')
ax[0,0].legend(frameon=False);ax[0,0].set_title('R6232: the same 5% eclipse every 607.53 days',loc='left');ax[0,0].set_xlabel('hours from mid-eclipse');ax[0,0].set_ylabel('light')
v=pd.read_csv(B+'second-clocks.csv').set_index('tic')
for a,t in((ax[0,1],122124665),(ax[1,0],463778512)):
    r=v.loc[t];s,T,g,e=resid(t,D[t]);p=((T-r.epoch_btjd)/r.second_period+.25)%1-.25;a.plot(p,1+g,'.',ms=1.5,color='.7');b=np.linspace(-.25,.75,121);k=np.digitize(p,b);a.plot((b[1:]+b[:-1])/2,[1+np.median(g[k==i]) if (k==i).sum()>2 else np.nan for i in range(1,121)],color=C[0],lw=1.4);a.set_ylim(1-1.7*r.depth-.003,1.012);a.set_title(f"{r['row']}: what is left once the {r.pair_period:.3f}-d pair is taken out, on {r.second_period:.4f} d",loc='left');a.set_xlabel('turn');a.set_ylabel('light')
a=ax[1,1];X=[1641.2,3109.7,3842.6];a.errorbar(X,[.89,-8.15,1.67],[.52,.92,.51],fmt='o-',color=C[0],label='2.043-d pair');a.errorbar(X,[-.67,6.58,-1.60],[1.,1.81,1.09],fmt='s-',color=C[1],label='3.085-d pair');a.axhline(0,color='.7',lw=.6);a.legend(frameon=False);a.set_title("R6438: the two clocks lean opposite ways",loc='left');a.set_xlabel('BTJD');a.set_ylabel('minutes late')
plt.tight_layout();plt.savefig(B+'separate-pairs.png',dpi=110)
