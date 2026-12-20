import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
from sl import SL
import csv
O={r['tic']:r for r in csv.DictReader(open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig'))}
tic='30684040'
t,f,s,g=load('12',tic);seg=s*100+g
# drop ramp points in s94
bad=((t>3856.5)&(t<3857.3))|((t>3869.4)&(t<3870.4))
print('s94 seg starts:',[ (round(t[seg==k].min(),3),round(t[seg==k].max(),3)) for k in np.unique(seg[s==94])])
for a,b in ((3856.5,3857.4),(3869.4,3870.5)):
    m=(t>a)&(t<b);tb,fb=binned(t[m],f[m],0.05);print(' '.join(f'{x:.2f}:{(v-1)*1e3:.0f}' for x,v in zip(tb,fb)))
t,f,s,g,seg=[x[~bad] for x in (t,f,s,g,seg)]
Ph=1.5386535
# iterate: mask dips, detrend
y=f/runmed(t,f,seg,0.6)-1
# find T0 by fold at half period
c,m,n=fold(t,y,Ph,0,nb=150)
j=np.nanargmin(m);T0=c[j]*Ph
mask=np.abs(wrap((t-T0)/Ph))*Ph<0.12
y=f/runmed(t,f,seg,0.6,mask)-1
sig=mad(y[~mask]);print('sig',sig*1e3)
P=2*Ph
for sec in np.unique(s):
    i=s==sec
    for nm,off in (('A',0),('B',Ph)):
        c,m,n=fold(t[i],y[i],P,T0+off,nb=40,lo=-0.05,hi=0.05)
        print(sec,nm,' '.join(f'{v*1e3:.1f}' for v in m))
for nm,off in (('A',0),('B',Ph)):
    c,m,n=fold(t,y,P,T0+off,nb=60,lo=-0.06,hi=0.06)
    print('all',nm,' '.join(f'{x*P*24:+.1f}:{v*1e3:.1f}' for x,v in zip(c,m)))
c,m,n=fold(t,y,P,T0,nb=100,lo=-0.25,hi=0.75);print('full',' '.join(f'{v*1e3:.1f}' for v in m))
np.save('/home/user/work/agent_out/b11/306_T0.npy',np.array([T0]))
# time events with SL
for nm,off in (('A',0),('B',Ph)):
    ph=wrap((t-T0-off)/P)*P;mm=np.abs(ph)<0.3
    chi,depth,T14,fin,sh=SL.fit_trap(ph[mm],y[mm],np.array([1.5,2,2.5,3,3.5,4,5])/24,[0.05,0.25,0.45,0.65])
    print(nm,'trap depth',depth*1e3,'T14 h',T14*24,'fin',fin,'shift min',sh*1440)
    ev=SL.time_events(t,y,s,sig,P,T0+off+sh,depth,T14,fin)
    lf=SL.linfit(ev)
    print(nm,'n good',sum(e['good'] for e in ev),'of',len(ev),'P',lf['P'],lf['eP'],'T0',lf['T0'],'rms',lf['rms_min'],'chi2',lf['chi2'],lf['dof'])
    bs={}
    for n_,r_,e_,s_ in zip(lf['n'],lf['res_min'],lf['et_min'],lf['sectors']): bs.setdefault(s_,[]).append((r_,e_))
    print('  O-C by sector',{k:(round(np.average([a for a,b in v],weights=[1/b**2 for a,b in v]),2),round(1/np.sqrt(sum(1/b**2 for a,b in v)),2),len(v)) for k,v in bs.items()})
    ds={}
    for e in ev:
        if e['good']: ds.setdefault(e['sector'],[]).append(e)
    print('  depth by sector',{k:(round(np.average([e['amp'] for e in v],weights=[1/e['eamp']**2 for e in v])*depth*1e3,2),round(depth*1e3/np.sqrt(sum(1/e['eamp']**2 for e in v)),2),len(v)) for k,v in ds.items()})
    oc=SL.orbit_check(O[tic],lf['P'],lf['T0']+round((np.median(t)-lf['T0'])/lf['P'])*lf['P'],lf['eT'])
    print('  orbit',{k:(round(v,4) if isinstance(v,float) else v) for k,v in oc.items()},'dP sigma',(lf['P']-oc['Pg'])/np.hypot(oc['ePg'],lf['eP']))
