import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
from sl import SL
import csv
O={r['tic']:r for r in csv.DictReader(open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig'))}
Q=[r for r in csv.DictReader(open(ROOT+'/queue.csv',encoding='utf-8-sig')) if r['batch'] in ('11','12')]
def circ(tic,P,T0):
    o=O[tic];Pg=float(o['period']);e=float(o['eccentricity']);om=np.deg2rad(float(o['arg_periastron']));Tp=float(o['t_periastron'])+936.875
    n=round((Tp-T0)/P);te=T0+n*P
    out={}
    for s_,lam in (('A',np.pi/2),('B',3*np.pi/2)):
        M=(lam-om)%(2*np.pi);tc=Tp+M/(2*np.pi)*Pg
        out[s_]=float(wrap((te-tc)/Pg))
    return out
if __name__=='__main__':
    for q in Q:
        tic=q['tic'];j=json.load(open(f'/home/user/work/out/json/{tic}.json'))
        oc=j['orbit'];c=circ(tic,j['P'],j['T0'])
        k=min(c,key=lambda s_:abs(c[s_]))
        print(f"{tic} b{q['batch']} e={oc['e']:.3f}+-{oc['ee']:.3f} | eccentric: {oc['dphi']:+.4f} from {oc['conj']} (z {oc['z_phase'] if oc['z_phase'] is None else round(oc['z_phase'],2)}) | circularised (same mean longitude): {c[k]:+.4f} from {k}")
