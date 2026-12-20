import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
from sl import SL
import csv
O={r['tic']:r for r in csv.DictReader(open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig'))}
Q={r['tic']:r for r in csv.DictReader(open(ROOT+'/queue.csv',encoding='utf-8-sig'))}
def prep(tic,P,T0,halfmask_d,wd,bad=(),extra_mask_phase=None):
    t,f,s,g=load(Q[tic]['batch'],tic);seg=s*100+g
    b=np.zeros(len(t),bool)
    for a,c in bad: b|=(t>a)&(t<c)
    t,f,s,g,seg=[x[~b] for x in (t,f,s,g,seg)]
    mask=np.abs(wrap((t-T0)/P))*P<halfmask_d
    if extra_mask_phase is not None:
        mask|=np.abs(wrap((t-T0)/P-extra_mask_phase))*P<halfmask_d
    y=f/runmed(t,f,seg,wd,mask)-1
    return t,y,s,seg,mask
def measure(tic,t,y,s,P,T0,T14s_h,label='',fins=(0.05,0.25,0.45,0.65,0.85),show=True,orbit=True,sig=None,mask=None):
    ph=wrap((t-T0)/P)*P
    if sig is None: sig=mad(y[np.abs(ph)>max(T14s_h)/24])
    mm=np.abs(ph)<2*max(T14s_h)/24
    base=np.median(y[(np.abs(ph)>max(T14s_h)/24*0.8)&mm]) if mm.sum() else 0
    chi,depth,T14,fin,sh=SL.fit_trap(ph[mm],y[mm]-base,np.array(T14s_h)/24,list(fins))
    T0=T0+sh
    ev=SL.time_events(t,y,s,sig,P,T0,depth,T14,fin)
    lf=SL.linfit(ev)
    out=dict(depth=depth*1e3,T14=T14*24,fin=fin,sig=sig*1e3,ev=ev,lf=lf,T0=T0)
    if show:
        print(f'[{tic} {label}] sig {sig*1e3:.2f} ppt; trap depth {depth*1e3:.2f} ppt T14 {T14*24:.2f} h fin {fin}; covered {len(ev)} good {sum(e["good"] for e in ev)}')
        if lf:
            print(f'   line P={lf["P"]:.7f}+-{lf["eP"]:.7f} T0={lf["T0"]:.5f} eT={lf["eT"]*1440:.2f}min rms {lf["rms_min"]:.2f} min chi2 {lf["chi2"]:.1f}/{lf["dof"]} nsec {lf["nsec"]}')
            bs={}
            for n_,r_,e_,s_ in zip(lf['n'],lf['res_min'],lf['et_min'],lf['sectors']): bs.setdefault(s_,[]).append((r_,e_))
            print('   O-C by sector (min):',' '.join(f's{k} {np.average([a for a,b in v],weights=[1/b**2 for a,b in v]):+.1f}+-{1/np.sqrt(sum(1/b**2 for a,b in v)):.1f}({len(v)})' for k,v in sorted(bs.items())))
        ds={}
        for e in ev:
            if e['good']: ds.setdefault(e['sector'],[]).append(e)
        print('   depth by sector (ppt):',' '.join(f's{k} {np.average([e["amp"] for e in v],weights=[1/e["eamp"]**2 for e in v])*depth*1e3:.2f}+-{depth*1e3/np.sqrt(sum(1/e["eamp"]**2 for e in v)):.2f}({len(v)})' for k,v in sorted(ds.items())))
        print('   events:',' '.join(f'{e["n"]}:s{e["sector"]}:{e["tc"]:.4f}:{e["amp"]:.2f}/{e["eamp"]:.2f}:{"Y" if e["good"] else "n"}' for e in ev))
        if lf and orbit:
            Pm=lf['P'];T0m=lf['T0']+round((np.median(t)-lf['T0'])/Pm)*Pm
            oc=SL.orbit_check(O[tic],Pm,T0m,lf['eT'])
            print(f'   orbit: dP {(Pm-oc["Pg"])/np.hypot(oc["ePg"],lf["eP"]):+.2f} sigma; epoch {oc["dphi"]:+.4f} cycles from conj {oc["conj"]} (err {oc["sig_phase"]:.4f}, z {oc["z_phase"]:+.2f}); other {oc["other_dphi"]:+.4f}; Gaia sec sep {oc["pred_sec"]:.3f}+-{oc["sig_sec"]:.3f}')
    return out
def foldprint(t,y,P,T0,half_h,nb=40,label=''):
    c,m,n=fold(t,y,P,T0,nb=nb,lo=-half_h/24/P,hi=half_h/24/P)
    print(f'   fold {label}:',' '.join(f'{x*P*24:+.1f}:{v*1e3:.1f}' for x,v in zip(c,m)))
