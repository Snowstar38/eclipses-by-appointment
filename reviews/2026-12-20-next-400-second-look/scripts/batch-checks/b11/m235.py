import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
tic='235043865'
a=json.load(open('/home/user/work/fits/%s.json'%tic));P=a['P'];T0=a['T0']
t,y,s,seg,mask=prep(tic,P,T0,0.05,0.35,extra_mask_phase=0.5)
foldprint(t,y,P,T0,2.5,nb=30,label='prim');foldprint(t,y,P,T0+P/2,2.5,nb=30,label='sec')
r=measure(tic,t,y,s,P,T0,[0.7,0.9,1.1,1.3,1.6],label='prim')
r2=measure(tic,t,y,s,P,T0+P/2,[0.7,0.9,1.1,1.3,1.6],label='sec')
print('sec phase',((r2['lf']['T0']-r['lf']['T0'])/P)%1)
# fold S/N
for nm,rr in (('prim',r),('sec',r2)):
    ph=wrap((t-rr['T0'])/P)*P;inn=np.abs(ph)<rr['T14']/24*0.35
    print(nm,'box depth',-(y[inn].mean()-np.median(y[~mask]))*1e3,'S/N',-(y[inn].mean()-np.median(y[~mask]))/(rr['sig']/1e3/np.sqrt(inn.sum())),inn.sum())
