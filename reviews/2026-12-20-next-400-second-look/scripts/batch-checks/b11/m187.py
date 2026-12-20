import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
tic='18796210'
a=json.load(open('/home/user/work/fits/%s.json'%tic));P=a['P'];T0=a['T0']
print('astra',P,T0,a['T14_h'],a['depth_ppt'],a['sector_depth_ppt'],a['timing_rms_min'])
t,y,s,seg,mask=prep(tic,P,T0,0.12,0.6)
secinfo(t,s,seg)
foldprint(t,y,P,T0,8,nb=40,label='prim')
for sec in np.unique(s):
    i=s==sec;foldprint(t[i],y[i],P,T0,8,nb=20,label=f's{sec}')
r=measure(tic,t,y,s,P,T0,[2,2.5,3,3.5,4,4.5,5],label='prim')
ph=wrap((t-r['T0'])/P)*P;inn=np.abs(ph)<r['T14']/24*0.3
print('box S/N',-(y[inn].mean()-np.median(y[~mask]))/(r['sig']/1e3/np.sqrt(inn.sum())),inn.sum(), -(y[inn].mean()-np.median(y[~mask]))*1e3)
# secondary search: fold whole orbit with 0.6d median
c,m,n=fold(t,y,P,r['T0'],nb=100,lo=-0.25,hi=0.75);print('full',' '.join(f'{v*1e3:.1f}' for v in m))
