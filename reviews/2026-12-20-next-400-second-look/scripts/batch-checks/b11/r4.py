import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
from raw import show
for tic,T14s in (('457165685',[5,5.5,6,6.5]),('3764399',[4.5,5,5.5,6]),('98778229',[3,3.3,3.6]),('219074747',[5.5,6,6.5])):
    j=json.load(open('/home/user/work/out/json/%s.json'%tic));P=j['P'];T0=j['T0'];sp=j['secondary']['phase']
    t,y,s,seg,mask=prep(tic,P,T0,0.2,1.5,extra_mask_phase=sp)
    r=measure(tic,t,y,s,P,T0,T14s,label='prim')
    r2=measure(tic,t,y,s,P,T0+sp*P,T14s,label='sec',orbit=False)
    g1=[e for e in r['ev'] if e['good']];g2=[e for e in r2['ev'] if e['good']]
    print(f'   => {tic}: timed primaries {len(g1)} in sectors {sorted(set(e["sector"] for e in g1))}; timed secondaries {len(g2)} in sectors {sorted(set(e["sector"] for e in g2))}')
    if r2['lf'] and r['lf']: print('   sec phase from lines',((r2['lf']['T0']-r['lf']['T0'])/r['lf']['P'])%1, 'sec P',r2['lf']['P'],'prim P',r['lf']['P'])
    else:
        for e in g2: print('   sec event phase',((e['tc']-r['lf']['T0'])/r['lf']['P'])%1,'+-',e['et']/P)
