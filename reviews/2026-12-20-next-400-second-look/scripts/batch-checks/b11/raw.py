import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
import csv
Q={r['tic']:r for r in csv.DictReader(open(ROOT+'/queue.csv',encoding='utf-8-sig'))}
def show(tic,tc,half,w=1/24.,note=''):
    t,f,s,g=load(Q[tic]['batch'],tic);seg=s*100+g
    m=np.abs(t-tc)<half
    if m.sum()==0: print(tic,tc,'no data');return
    sgs=np.unique(seg[m]);st=[(k,round(t[seg==k].min(),2),round(t[seg==k].max(),2)) for k in sgs]
    tb,fb=binned(t[m],f[m],w)
    print(f'{tic} t={tc} {note} segs {st}:',' '.join(f'{(a-tc)*24:+.1f}:{(b-1)*1e3:.1f}' for a,b in zip(tb,fb)))
if __name__=='__main__':
    # 215301435 events
    T0=3084.21805;P=18.3957953
    for n in (-79,-78,-39,-38,0,57,59): show('215301435',T0+n*P,0.5,w=1/24.,note=f'prim n={n}')
    for tc in (4158.7984,3091.8382): show('215301435',tc,0.5,note='sec')
    show('232075266',2073.3288,0.6,note='dip52');show('232075266',2085.5579,0.5,note='dip21')
    show('409697215',4098.66254+13.4853806,1.0,w=2/24.,note='s101 event');show('409697215',4098.66254+5*13.4853806,1.0,w=2/24.,note='s103 event')
    show('409697215',4098.66254+6*13.4853806,1.0,w=2/24.,note='s104');show('409697215',4098.66254-151*13.4853806,1.0,w=2/24.,note='s27')
    show('288257718',2214.8917+111*13.176057,1.0,w=1/24.,note='single event')
