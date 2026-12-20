import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from lib import *
tic='152086766'
t,f,s,g=load(tic)
seg=s*100+g
PA=2.5138705; TA=3192.00548
PB=6.3322; TB=3193.1477
phA=wrap((t-TA)/PA); phB=wrap((t-TB)/PB)
# mask all eclipses (A primary +-0.06, A secondary +-0.05 around .5, B primary +-0.025, B secondary around 0.507 +-0.02)
mask=(np.abs(phA)<0.035)|(np.abs(phB)<0.022)|(np.abs(wrap(phB-0.507))<0.018)
bad=(f>1.05)
print('bad high points',bad.sum(), np.unique(s[bad],return_counts=True))
trend=runmed(t,f,seg,0.6,mask|bad)
y=f/trend-1
ok=~bad
sig=mad(y[ok&~mask]); print('sig',sig*1e3)
# A template: fold with B masked
mB=(np.abs(phB)<0.03)|(np.abs(wrap(phB-0.507))<0.025)
for sec in np.unique(s):
    m=ok&~mB&(s==sec)
    edges=np.linspace(-0.06,0.06,25)
    idx=np.digitize(phA[m],edges)-1
    prof=[np.mean(y[m][idx==k])*1e3 if (idx==k).sum()>0 else np.nan for k in range(24)]
    print('A sector',sec,' '.join(f'{v:6.1f}' for v in prof))
# A secondary?
for sec in np.unique(s):
    m=ok&~mB&(s==sec)
    edges=np.linspace(0.4,0.6,21)
    idx=np.digitize(phA[m]%1,edges)-1
    prof=[np.mean(y[m][idx==k])*1e3 if (idx==k).sum()>0 else np.nan for k in range(20)]
    print('A sec    ',sec,' '.join(f'{v:6.1f}' for v in prof))
# B fold with A masked
mA=(np.abs(phA)<0.04)
for sec in np.unique(s):
    m=ok&~mA&(s==sec)
    edges=np.linspace(-0.03,0.03,25)
    idx=np.digitize(phB[m],edges)-1
    prof=[np.mean(y[m][idx==k])*1e3 if (idx==k).sum()>0 else np.nan for k in range(24)]
    print('B prim sector',sec,' '.join(f'{v:6.1f}' for v in prof))
for sec in np.unique(s):
    m=ok&~mA&(s==sec)
    edges=np.linspace(0.47,0.55,25)
    idx=np.digitize(phB[m]%1,edges)-1
    prof=[np.mean(y[m][idx==k])*1e3 if (idx==k).sum()>0 else np.nan for k in range(24)]
    print('B sec  sector',sec,' '.join(f'{v:6.1f}' for v in prof))
np.save('/home/user/work/agent_out/b09/152_y.npy',np.vstack([t,y,s,ok.astype(float)]))
