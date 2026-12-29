"""R10572's fading eclipses -> r10572.png"""
import json,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt,three as T
S=json.load(open(T.H+'solutions.json'));C=['#1f5fa8','#c8641b'];yr=lambda t:2014.94+np.asarray(t)/365.25;d=T.d
def model(q,a,b,st=1): n=np.arange(int((a-T.TC)/T.P),int((b-T.TC)/T.P),st);g=[(0,T.TC+x*T.P) for x in n];o=T.times(T.full(q),g,T.T0);return o,g,q[16]*T.lens(o[:,1]/.00465047,q[14],q[14]*q[15])/np.pi
f,ax=plt.subplots(3,1,figsize=(11,9));q=S[0][1];o,g,D=model(q,1320,4050)
y=(o[:,0]-[x[1] for x in g])*1440;m=D>.003;ax[0].plot(yr(o[m,0]),y[m],color='#888',lw=1)
for k in(0,1):
    e=d[(d.kind==k)&(d.err<1)];n=np.round((e.btjd-T.TC-k*.5079*T.P)/T.P);ax[0].errorbar(yr(e.btjd),(e.btjd-T.TC-(n+k*.5079)*T.P)*1440,e.err*1440,fmt='o',ms=3.5,color=C[k],lw=.7,label=('deeper eclipse','shallower eclipse')[k])
    e=d[d.kind==k];ax[1].errorbar(yr(e.btjd),e.depth*100,e.derr*100,fmt='o',ms=3.5,color=C[k],lw=.7)
ax[0].legend(frameon=False,ncol=2,fontsize=9);ax[0].set_ylabel('minutes off a straight clock');ax[0].set_title('R10572: a third star rushes and delays the eclipses, and has tipped them out of sight',fontsize=11);ax[0].set_xlim(ax[1].get_xlim())
ax[1].plot(yr(o[:,0]),D*100,color='#888',lw=1);ax[1].set_ylabel('light lost, %');ax[1].axhline(0,color='#ccc',lw=.7,zorder=0)
for s in S:
    if s[0]>S[0][0]+9: break
    o,g,D=model(s[1],-9000,13500,4);ax[2].plot(yr(o[:,0]),D*100,lw=1,color='#2a8f5a',alpha=.6)
ax[2].set_ylabel('deeper eclipse, %');ax[2].set_title('the same, before and after, under every solution that fits about as well',fontsize=10)
for a in ax: a.spines[['top','right']].set_visible(False)
f.tight_layout();f.savefig(T.H+'r10572.png',dpi=110)
