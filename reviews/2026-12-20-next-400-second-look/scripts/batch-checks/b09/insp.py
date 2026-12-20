import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
def prep(tic,P,T0,dur_d,width=None,extra_mask=None):
    t,f,s,g=load(tic); seg=s*100+g
    ph=wrap((t-T0)/P)*P
    mask=np.abs(ph)<0.8*dur_d
    if extra_mask is not None: mask|=extra_mask(t)
    w=width or float(np.clip(3.5*dur_d,1.0,3.0))
    y=f/runmed(t,f,seg,w,mask)-1
    sig=mad(y[~mask])
    return t,f,y,s,g,sig,mask
def events(tic,P,T0,dur_h,T14s=None,fins=(0.05,0.3,0.6),width=None,dtmax=None,show_lc=False,off=0.0,win=None):
    dur=dur_h/24
    t,f,y,s,g,sig,mask=prep(tic,P,T0,dur,width)
    if T14s is None: T14s=dur*np.array([0.7,0.85,1.0,1.15,1.3])
    n0=int(np.floor((t.min()-T0)/P))-1; n1=int(np.ceil((t.max()-T0)/P))+1
    out=[]
    for n in range(n0,n1+1):
        tc0=T0+n*P+off
        m=np.abs(t-tc0)<(win or max(1.5*dur,0.15))
        if m.sum()<8 or (np.abs(t-tc0)<dur/2).sum()<0.4*dur/np.median(np.diff(t)): continue
        e=fit_event(t,y,tc0,T14s,list(fins),win or max(1.5*dur,0.15),dtmax or max(0.4*dur,0.03),step=1/1440,sig=sig)
        if e is None: continue
        e['n']=n; e['sec']=int(np.bincount(s[m]).argmax()); e['oc']=(e['tc']-tc0)*1440
        out.append(e)
        if show_lc:
            tb,yb,nb=binned(t,y,tc0-2*dur,tc0+2*dur,dur/6)
            print(f"   n={n} s{e['sec']}: "+' '.join(f'{b*1e3:6.1f}' for b in yb))
    return out,sig
def table(out,sig,label=''):
    print(label,'sigma ppt %.2f'%(sig*1e3))
    for e in out:
        print(f"  n={e['n']:5d} s{e['sec']:3d} tc={e['tc']:.4f} O-C {e['oc']:7.1f}+-{(e['et'] or float('nan'))*1440:5.1f} min depth {e['depth']*1e3:7.2f}+-{e['edepth']*1e3:5.2f} ({e['depth']/e['edepth']:5.1f}sig) T14 {e['T14']*24:.1f}h fin {e['fin']} nin {e['nin']} {'EDGE' if e['edge'] else ''}")
def secfold(tic,P,T0,dur_h,lo=-2,hi=2,nb=24,width=None,phase0=0.0):
    dur=dur_h/24
    t,f,y,s,g,sig,mask=prep(tic,P,T0,dur,width)
    x=wrap((t-T0)/P-phase0)*P/dur
    for sec in np.unique(s):
        m=(s==sec)&(x>lo)&(x<hi)
        if m.sum()<5: continue
        idx=np.floor((x[m]-lo)/(hi-lo)*nb).astype(int)
        prof=[np.mean(y[m][idx==k])*1e3 if (idx==k).sum()>0 else np.nan for k in range(nb)]
        print(f"  s{sec:3d} "+' '.join(f'{v:6.1f}' for v in prof))
if __name__=='__main__':
    tic=sys.argv[1]
    m=mine(tic)
    P=float(sys.argv[2]) if len(sys.argv)>2 and sys.argv[2]!='-' else m['P']
    T0=float(sys.argv[3]) if len(sys.argv)>3 and sys.argv[3]!='-' else m['T0']
    dur=float(sys.argv[4]) if len(sys.argv)>4 and sys.argv[4]!='-' else m['T14_h']
    lc='lc' in sys.argv
    out,sig=events(tic,P,T0,dur,show_lc=lc)
    table(out,sig,f'TIC {tic} P={P} T0={T0} dur={dur}h')
    print(' per-sector fold (+-2 dur, 24 bins, ppt):')
    secfold(tic,P,T0,dur)
