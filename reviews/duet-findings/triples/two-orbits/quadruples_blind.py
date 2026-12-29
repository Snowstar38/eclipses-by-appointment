"""The quadruples' fits on sectors to 98 (quadruples.py -old), carried to the full-frame images after: does pair B's clock keep to Gaia's orbit?   python3 .../quadruples_blind.py > quadruples-blind-output.txt"""
import os,pickle,numpy as np,pandas as pd,clocks as C,quadruples as U
A=pickle.load(open(C.W+'quad-old.pkl','rb'));N=pickle.load(open(C.W+'quad.pkl','rb'));s=pd.read_parquet(C.W+'sample.parquet').merge(pd.read_csv(C.W+'tic.csv',dtype={'source_id':str})[['source_id','tic']],on='source_id').set_index('tic');R=np.random.default_rng(3)
for t,(j,O,P) in A.items():
    X=N[t][1];K=X[X[:,0]<=98];X=X[X[:,0]>98].copy()
    if not len(X): continue
    PB=j['PB'];d=np.angle(np.mean([np.exp(2j*np.pi*(k[1]-o[1])/PB) for k in K for o in O if o[0]==k[0] and abs(o[1]-k[1])<PB]))/2/np.pi*PB;X[:,1]-=d      # the two runs' mean shapes start at different phases
    r=s.loc[t];E=lambda c,d,m:max(float(np.nan_to_num(r[c],nan=d)),m);P2,T2,e2,w2,Kv=r['period2'],r['t_periastron2']+C.J0,r['eccentricity2'],np.radians(r['arg_periastron2']),r['semi_amplitude_primary2']
    sg=np.array([E('period2_error',.02*P2,1e-4*P2),E('t_periastron2_error',.2*P2,.002*P2),E('eccentricity2_error',.1,.01),np.radians(E('arg_periastron2_error',90,1)),E('semi_amplitude_primary2_error',.2*Kv,.02*Kv)])
    el=lambda p:(P2+p[0]*sg[0],T2+p[3]*sg[3]/2/np.pi*P2+p[1]*max(.35*sg[1],.01*P2),float(np.clip(e2+p[2]*sg[2],0,.9)),w2+p[3]*sg[3],max(Kv+p[4]*sg[4],.1))
    tb,eb=O[:,1],np.hypot(O[:,2]*1.3,.4/1440);n=j['n'];M=np.c_[np.ones(len(n)),n]
    def off(p,on=1):
        a=el(p);y=lambda q:on*np.exp(p[5])*C.orbit(q,*a);z=tb+y(tb);c=np.linalg.lstsq(M/eb[:,None],z/eb,rcond=None)[0];q=X[:,1]+y(X[:,1])-c[0];return ((q+c[1]/2)%c[1]-c[1]/2)*1440
    g=off(j['x']);e=np.std([off(p) for p in R.multivariate_normal(j['x'],j['V'],400)],axis=0);l=off(j['x'],0);u=X[:,0]
    print(t,f'pair B {PB:.6f} d; sectors {sorted(set(u.astype(int).tolist()))}, {len(X)} times');print('   off the forecast of Gaia\'s orbit, min :',g.round(1),'  its error',e.round(1));print('   off a straight clock, min            :',l.round(1))
