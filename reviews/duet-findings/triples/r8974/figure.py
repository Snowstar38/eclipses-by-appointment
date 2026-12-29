"""R8974's clock, seen and foretold -> r8974.png"""
import json,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt,three as T
q=json.load(open(T.H+'solutions.json'))[0][1];d=T.d;C=['#1f5fa8','#c8641b'];P=5.6193694
def grid(a,b): return [(k,T.TC+(n+k/2)*P) for n in range(int((a-T.TC)/P),int((b-T.TC)/P)) for k in(0,1)]
f,ax=plt.subplots(2,1,figsize=(11,7))
g=grid(1320,4470);o=T.times(T.full(q),g,T.T0)[:,0];y=(o-[x[1] for x in g])*1440;K=np.array([x[0] for x in g]);yr=lambda t:2014.94+np.asarray(t)/365.25
O=(d.btjd-T.TC-(d.n-T.N0+d.kind/2)*P)*1440
pf=np.polyfit(o,y,1);y=y-np.polyval(pf,o);O=O-np.polyval(pf,d.btjd)
for k in(0,1): ax[0].plot(yr(o[K==k]),y[K==k],color=C[k],lw=1);ax[0].plot(yr(d.btjd[d.kind==k]),O[d.kind==k],'o',ms=3.5,color=C[k],label=('first eclipse','second eclipse')[k])
ax[0].axvline(2026.99,color='#777',ls=':');ax[0].set_xlabel('year');ax[0].legend(frameon=False,ncol=2,fontsize=9);ax[0].set_title('R8974: a third star swings by every 231 days, and the clock jumps by an hour',fontsize=11)
w=q[6];P2=np.exp(q[5]);x=((d.btjd-w)/P2+.5)%1-.5;h=((o-w)/P2+.5)%1-.5
for k in(0,1):
    m=(K==k)&(o>2300)&(o<4300);i=np.argsort(h[m]);ax[1].plot(h[m][i]*P2,y[m][i],'.',ms=2,color=C[k],alpha=.35);ax[1].plot(x[d.kind==k]*P2,O[d.kind==k],'o',ms=3.5,color=C[k])
ax[1].set_xlabel('days from the third star\'s closest pass')
for a in ax: a.set_ylabel('minutes off a straight clock');a.spines[['top','right']].set_visible(False)
f.tight_layout();f.savefig(T.H+'r8974.png',dpi=110)
