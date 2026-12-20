"""Gaia DR4 e cos w against the TESS secondary eclipse for the December 19 additions (reviews/2026-12-19-dr4-adjudication). The prediction is the median Sterne phase over 20,000 draws of DR4 P, e, w, T_p with their correlations, from the conjunction the primary falls on; rows whose eclipse clock is not within 1% of the DR4 period are left out. Writes dr4-additions-ecosw.csv. Run: python3 dr4_additions_ecosw.py > dr4-additions-ecosw-output.txt (NumPy, SciPy)."""
import csv,sys,math
import numpy as np
import os
HERE=os.path.dirname(os.path.abspath(__file__))
A=os.path.join(HERE,'..','..','2026-12-19-dr4-adjudication')+'/'
rd=lambda p:list(csv.DictReader(open(p,encoding='utf-8-sig')))
orb={r['tic']:r for r in rd(A+'orbits/orbit-inputs.csv')}
phy={r['tic']:r for r in rd(A+'orbits/physical.csv')}
host={r['tic']:r for r in rd(A+'host-stars.csv')}
def conjph(P,e,w,side):
    v=(np.pi/2 if side=='A' else 3*np.pi/2)-w
    E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2))
    return ((E-e*np.sin(E))/(2*np.pi))%1
wrap=lambda x:(x+.5)%1-.5
out=[]
for tic,p in phy.items():
    if tic not in orb or p['secondary_delta']=='' : continue
    o=orb[tic]
    Ptess=float(p['period_days'])
    if abs(Ptess/float(o['period'])-1)>0.01: continue          # eclipse clock not at the DR4 period
    if abs(wrap(float(p['secondary_delta'])+float(p['predicted_secondary'])))<0.01: continue   # blank secondary read as phase 0
    q=np.array([float(o[k]) for k in ('period','eccentricity','arg_periastron','t_periastron')])
    err=np.array([float(o[k+'_error']) for k in ('period','eccentricity','arg_periastron','t_periastron')])
    q[2]=np.deg2rad(q[2]);err[2]=np.deg2rad(err[2])
    C=np.eye(4)
    for j in range(1,4):
        for i in range(j): C[i,j]=C[j,i]=float(o[f'corr_{i}{j}'])
    vals,vecs=np.linalg.eigh(C)
    rng=np.random.default_rng(int(tic)%2**32)
    d=q[:,None]+err[:,None]*((vecs*np.sqrt(np.maximum(vals,0)))@rng.normal(size=(4,20000)))
    d=d[:,(d[1]>=0)&(d[1]<1)]
    s=p['conjunction']; other='B' if s=='A' else 'A'
    point=(conjph(q[0],q[1],q[2],other)-conjph(q[0],q[1],q[2],s))%1
    dr=(conjph(d[0],d[1],d[2],other)-conjph(d[0],d[1],d[2],s))%1
    meas=(point+float(p['secondary_delta']))%1
    x=wrap(dr-meas)      # predictive draws relative to measured
    med=np.median(x)
    lo,hi=np.percentile(x,[15.87,84.13])
    sig=max((hi-lo)/2,0.0005)
    # tail probability: fraction of draws beyond measured on the far side
    frac=min((x<0).mean(),(x>0).mean())
    z=-med/sig
    ecw=q[1]*math.cos(q[2])
    out.append(dict(tic=tic,review_id=host.get(tic,{}).get('review_id',''),tier=p['tier'],solution=o['solution'],P=q[0],e=q[1],e_err=err[1],w_deg=math.degrees(q[2]),
        ecosw_dr4=ecw,meas_phase=meas,pred_point=point,pred_median=(meas+med)%1,sigma=sig,z=z,tailfrac=frac,
        used=p['use_secondary'],sec_depth=host.get(tic,{}).get('secondary_depth_ppt',''),depth=p['depth_ppt']))
w=csv.DictWriter(open(os.path.join(HERE,'dr4-additions-ecosw.csv'),'w',newline=''),fieldnames=list(out[0]),lineterminator='\n')
w.writeheader();[w.writerow({k:(f'{v:.6g}' if isinstance(v,float) else v) for k,v in r.items()}) for r in out]
z=np.array([r['z'] for r in out]); ecc=np.array([abs(r['ecosw_dr4'])>0.03 for r in out])
def summ(m,lab):
    a=np.abs(z[m]); n=m.sum()
    print(f'{lab}: n={n} median|z|={np.median(a):.2f} scale={np.median(a)/0.6745:.2f} >2s {np.sum(a>2)} (exp {0.0455*n:.1f}) >3s {np.sum(a>3)} (exp {0.0027*n:.2f})')
allm=np.ones(len(z),bool); used=np.array([r['used']=='1' for r in out])
summ(allm,'all'); summ(used,'kept by house'); summ(~used,'dropped by house'); summ(ecc,'eccentric |ecosw|>0.03'); summ(~ecc,'near-circular')
for sol in sorted(set(r['solution'] for r in out)):
    summ(np.array([r['solution']==sol for r in out]),sol)
# Rayleigh scale of e/sigma_e where the eclipses say circular: secondary within 0.002 of 0.5, P < 5 d
c=[r for r in out if abs(r['meas_phase']-0.5)<0.002 and r['P']<5]
x=np.array([r['e']/r['e_err'] for r in c])
k=np.sqrt(np.mean(x**2)/2); kmed=np.median(x)/1.1774
print(f'\ncircular by eclipses (|phase-0.5|<0.002, P<5 d): n={len(c)} Rayleigh scale of e/sigma_e {k:.2f} (from median {kmed:.2f}); e/sigma>3: {np.sum(x>3)} (expected {len(c)*np.exp(-4.5):.1f})')
for sol in ('SB1','AstroSpectroSB1'):
    xs=np.array([r['e']/r['e_err'] for r in c if r['solution']==sol])
    if len(xs): print(f'  {sol}: n={len(xs)} scale {np.sqrt(np.mean(xs**2)/2):.2f} median-based {np.median(xs)/1.1774:.2f}')
print('\nbeyond 3 sigma:')
for r in sorted(out,key=lambda r:-abs(r['z'])):
    if abs(r['z'])<3: break
    print(f"{r['review_id']:6} TIC {r['tic']:>10} {r['solution']:16} P {r['P']:.3f} e {r['e']:.3f}±{r['e_err']:.3f} w {r['w_deg']:.0f} meas {r['meas_phase']:.4f} pred {r['pred_median']:.4f}±{r['sigma']:.4f} z {r['z']:+.1f} used {r['used']} sec {r['sec_depth']}/{r['depth']}")
from scipy.stats import poisson
print('\nkept by the house (secondaries checked real at every |z|>3):')
for lab,m in (('eccentric',lambda r:abs(r['ecosw_dr4'])>0.03),('near-circular',lambda r:abs(r['ecosw_dr4'])<=0.03)):
    a=np.abs(np.array([r['z'] for r in out if r['used']=='1' and m(r)])); n=len(a)
    k2,k3=np.sum(a>2),np.sum(a>3)
    bs=[np.median(np.random.default_rng(i).choice(a,n))/0.6745 for i in range(2000)]
    print(f'  {lab}: n={n} scale {np.median(a)/0.6745:.2f} (95% {np.percentile(bs,2.5):.2f}-{np.percentile(bs,97.5):.2f}); >2s {k2} vs {0.0455*n:.1f} (p={poisson.sf(k2-1,0.0455*n):.1g}); >3s {k3} vs {0.0027*n:.2f} (p={poisson.sf(k3-1,0.0027*n):.1g})')
