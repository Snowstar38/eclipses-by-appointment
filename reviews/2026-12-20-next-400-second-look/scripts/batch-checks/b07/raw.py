import sys; sys.path.insert(0,'.')
from lib import *
def look(tic,tc,hw,step=2,win=2.0):
    t,f,s,g=load(tic); seg=s*100+g
    m=np.abs(t-tc)<hw
    med=np.median(f[(np.abs(t-tc)<3*hw)])
    print('TIC %s around %.3f (s%d, seg %s) raw flux-median ppt, dt days:'%(tic,tc,np.bincount(s[m]).argmax() if m.any() else -1,np.unique(g[m])))
    print('   ',' '.join('%.2f:%.1f'%(a-tc,(b-med)*1e3) for a,b in zip(t[m][::step],f[m][::step])))
for tic in ('261369656','269221854','406115330'):
    look(tic,3874.88,0.6,4)
look('12036590',3676.3119,0.3,2)
look('302032935',3822.9121,0.25,1)
# 189814371: s20 dips
tic='189814371'
t,f,s,g=load(tic); seg=s*100+g
P=2.7924731;T0=2959.72844
ph=wrap((t-T0)/P); mask=(np.abs(ph)*P<0.1)|(np.abs(wrap(ph-0.5))*P<0.1)
m=(s==20)
print('189814371 s20 raw (eclipses masked) 3-h means:')
tt=t[m&~mask]; ff=f[m&~mask]
b=np.floor((tt-tt[0])/0.125).astype(int)
print('  ',' '.join('%.2f:%.0f'%(tt[b==k].mean(),(ff[b==k].mean()-1)*1e3) for k in np.unique(b)))
