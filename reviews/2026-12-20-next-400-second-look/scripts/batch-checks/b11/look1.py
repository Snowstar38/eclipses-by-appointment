import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
# 235043865: P2 tag, narrow eclipses?
t,f,s,g=load('11','235043865')
secinfo(t,s,g)
a=json.load(open('/home/user/work/fits/235043865.json'))
print(a['P'],a['T0'],a['T14_h'],a['depth_ppt'],a['secondary_fit'],a['sector_depth_ppt'])
P=a['P'];T0=a['T0']
seg=s*100+g
y=f/runmed(t,f,seg,0.35)-1
print('sig',mad(y)*1e3)
for sec in np.unique(s):
    i=s==sec
    c,m,n=fold(t[i],y[i],P,T0,nb=120)
    j=np.abs(c)<0.06
    print(sec,'prim',' '.join(f'{v*1e3:.1f}' for v in m[j]))
    c,m,n=fold(t[i],y[i],P,T0+P/2,nb=120)
    print(sec,'sec ',' '.join(f'{v*1e3:.1f}' for v in m[j]))
c,m,n=fold(t,y,P,T0,nb=200,lo=0,hi=1)
c,m,n=fold(t,y,P,T0,nb=200)
print('all', ' '.join(f'{v*1e3:.1f}' for v in m))
