import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
from raw import show
# 111014008
tic='111014008';j=json.load(open('/home/user/work/out/json/%s.json'%tic));P=j['P'];T0=j['T0']
t,y,s,seg,mask=prep(tic,P,T0,0.06,0.6)
foldprint(t,y,P,T0,3,nb=36,label='111014008 all')
for sec in np.unique(s):
    i=s==sec;foldprint(t[i],y[i],P,T0,3,nb=18,label=f's{sec}')
r=measure(tic,t,y,s,P,T0,[0.8,1.0,1.2,1.5,1.8],label='prim')
ph=wrap((t-r['T0'])/P)*P;inn=np.abs(ph)<r['T14']/24*0.35
print('box S/N',-(y[inn].mean()-np.median(y[~mask]))/(r['sig']/1e3/np.sqrt(inn.sum())),inn.sum(),-(y[inn].mean()-np.median(y[~mask]))*1e3)
# random-phase control: same box at 200 other phases
vals=[]
for k in range(1,200):
    ph2=wrap((t-r['T0']-k*P/200)/P)*P;i2=np.abs(ph2)<r['T14']/24*0.35
    if i2.sum()>5: vals.append(-(y[i2].mean()-np.median(y[~mask]))/(r['sig']/1e3/np.sqrt(i2.sum())))
vals=np.array(vals);print('control phases: max',vals.max(),'std',vals.std())
# 344416349 secondary
tic='344416349';j=json.load(open('/home/user/work/out/json/%s.json'%tic));P=j['P'];T0=j['T0']
t,y,s,seg,mask=prep(tic,P,T0,0.09,0.75,extra_mask_phase=0.4842)
r=measure(tic,t,y,s,P,T0,[2.0,2.4,2.8,3.2],label='prim')
r2=measure(tic,t,y,s,P,T0+0.4842*P,[1.6,2.0,2.4,2.8,3.2],label='sec',orbit=False)
foldprint(t,y,P,T0+0.4842*P,5,nb=30,label='sec')
if r2['lf']: print('sec phase',((r2['lf']['T0']-r['lf']['T0'])/r['lf']['P'])%1)
ph=wrap((t-r2['T0'])/P)*P;inn=np.abs(ph)<r2['T14']/24*0.35
print('sec box S/N',-(y[inn].mean()-np.median(y[~mask]))/(r2['sig']/1e3/np.sqrt(inn.sum())),inn.sum(),-(y[inn].mean()-np.median(y[~mask]))*1e3)
vals=[]
for k in range(1,300):
    ph2=wrap((t-r['T0']-k*P/300)/P)*P;i2=np.abs(ph2)<r2['T14']/24*0.35
    if i2.sum()>5 and abs(k/300-0.4842)>0.03 and 0.03<k/300<0.97: vals.append(-(y[i2].mean()-np.median(y[~mask]))/(r2['sig']/1e3/np.sqrt(i2.sum())))
vals=np.array(vals);print('control phases: max',vals.max(),'std',vals.std())
