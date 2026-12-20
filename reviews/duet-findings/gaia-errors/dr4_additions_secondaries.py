"""QLP check of the December 19 additions whose TESS secondary phase disagrees with Gaia DR4 by 3 sigma or more (dr4-additions-ecosw.csv),
and of six rows whose secondary host-stars.csv leaves blank: box depth at the measured secondary phase and at DR4's predicted phase
(half the eclipse duration wide, against a ring 0.6-1.5 durations out), and the deepest such dip elsewhere. Also times the second
eclipsing signal in R2849's light curve. QLP from the public bucket through ../ffi-pixels/qlp_lc.py. Writes dr4-additions-secondaries.csv.
Run: python3 dr4_additions_secondaries.py > dr4-additions-secondaries-output.txt"""
import os,sys,csv
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'..','ffi-pixels')); import qlp_lc as q
A=os.path.join(HERE,'..','..','2026-12-19-dr4-adjudication')
host={r['tic']:r for r in csv.DictReader(open(os.path.join(A,'host-stars.csv'),encoding='utf-8-sig'))}
pulls={r['tic']:r for r in csv.DictReader(open(os.path.join(HERE,'dr4-additions-ecosw.csv')))}
def load(tic):
    T,F,S=[],[],[]
    for s,p in q.sectors(int(tic),98):
        d=q.read(p,cols=('TIME','KSPSAP_FLUX','SAP_FLUX','QUALITY'))
        k='KSPSAP_FLUX' if 'KSPSAP_FLUX' in d else 'SAP_FLUX'
        ok=np.isfinite(d['TIME'])&np.isfinite(d[k])&(d['QUALITY']==0)
        if ok.sum()<100: continue
        T.append(d['TIME'][ok]); F.append(d[k][ok]/np.median(d[k][ok])); S.append(np.full(ok.sum(),s))
    return np.concatenate(T),np.concatenate(F),np.concatenate(S)
def box(ph,f,c,w):
    x=np.abs(((ph-c+.5)%1)-.5)
    inn=x<w/2; ring=(x>0.6*w)&(x<1.5*w)
    if inn.sum()<5 or ring.sum()<10: return np.nan,np.nan
    return 1e3*(np.median(f[ring])-np.median(f[inn])),1e3*1.2533*np.std(f[ring])/np.sqrt(inn.sum())
rows=[]
tail=[t for t,r in pulls.items() if abs(float(r['z']))>=3]
blank=[t for t,r in pulls.items() if r['used']=='0' and abs(float(r['z']))<3]
for tic in tail+blank:
    h=host[tic]; r=pulls[tic]; P=float(h['period_days']); T0=float(h['epoch_btjd']); w=float(h['duration_h'])/24/P
    t,f,s=load(tic); ph=((t-T0)/P)%1
    m,pp=float(r['meas_phase']),float(r['pred_median'])
    dm,em=box(ph,f,m,w); dp,ep=box(ph,f,pp,w)
    grid=np.arange(0.06,0.94,0.001); sc=np.array([box(ph,f,c,w)[0] for c in grid]); b=grid[np.nanargmax(sc)]
    rows.append(dict(review_id=r['review_id'],tic=tic,group='3 sigma' if tic in tail else 'blank in host-stars',used=r['used'],P=P,e_dr4=r['e'],
        meas_phase=m,depth_meas_ppt=round(dm,2),err_meas=round(em,2),pred_phase=round(pp,4),depth_pred_ppt=round(dp,2),err_pred=round(ep,2),
        deepest_phase=round(b,3),deepest_ppt=round(np.nanmax(sc),2),sectors='|'.join(map(str,sorted(set(s.tolist()))))))
    x=rows[-1]; print(f"{x['review_id']} TIC {tic} [{x['group']}] e {float(x['e_dr4']):.3f}: at TESS {m:.4f} {dm:.1f}±{em:.1f} ppt; at DR4 {pp:.4f} {dp:.1f}±{ep:.1f}; deepest {b:.3f} {np.nanmax(sc):.1f}")
w=csv.DictWriter(open(os.path.join(HERE,'dr4-additions-secondaries.csv'),'w',newline=''),fieldnames=list(rows[0]),lineterminator='\n'); w.writeheader(); w.writerows(rows)
# R2849 (TIC 404516445): the second signal
tic='404516445'; h=host[tic]; P=float(h['period_days']); T0=float(h['epoch_btjd'])
t,f,s=load(tic)
print('\nR2849 TIC 404516445, QLP SAP/KSPSAP per sector:')
far=np.abs(((t-T0)/P+.5)%1-.5)>0.03
ev=[]
for sec in sorted(set(s.tolist())):
    k=(s==sec); n0=int(np.floor((t[k].min()-T0)/P)); 
    prim=[]
    for n in range(n0,n0+3):
        tc=T0+n*P; x=np.abs(t[k]-tc); i_=x<0.05; r_=(x>0.2)&(x<0.6)
        if i_.sum()>3 and r_.sum()>10: prim.append(1e3*(np.median(f[k][r_])-np.median(f[k][i_])))
    # dips of the other signal: minima of a 1-h running median below 0.985, away from the 18.7-d eclipses
    tt,ff=t[k&far],f[k&far]
    sm=np.array([np.median(ff[np.abs(tt-x)<0.02]) for x in tt])
    low=np.where(sm<0.988)[0]
    grp=np.split(low,np.where(np.diff(tt[low])>0.3)[0]+1) if len(low) else []
    d=[(tt[g][np.argmin(sm[g])],1e3*(1-sm[g].min())) for g in grp if len(g)>5]
    ev+=d
    print(f"  s{sec}: 18.7-d primary {', '.join(f'{v:.0f}' for v in prim)} ppt; other dips {len(d)}, median depth {np.median([x[1] for x in d]):.0f} ppt")
for lo,hi,lab in ((2800,3000,'s56'),(3500,3600,'s82')):
    tm=np.array([e[0] for e in ev if lo<e[0]<hi]); n=np.round((tm-tm[0])/2.25)
    A_=np.vstack([np.ones_like(n),n]).T; c,*_=np.linalg.lstsq(A_,tm,rcond=None); res=tm-A_@c
    print(f"  other signal in {lab}: {len(tm)} dips over {int(n.max())} cycles of {c[1]:.4f} d (dip-time rms {1440*res.std():.0f} min); depths {', '.join(f'{e[1]:.0f}' for e in ev if lo<e[0]<hi)} ppt")
