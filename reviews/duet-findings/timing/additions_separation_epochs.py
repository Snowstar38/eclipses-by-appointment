"""Secondary-minus-primary separation of the December 19 additions by epoch (sectors grouped by gaps over 100 d; an epoch needs two or more sectors, its error the larger of 1.2x the formal one and its sectors' scatter). Constancy chi2 for eccentric rows and circular controls. Run after additions_separation_sectors.py: python3 additions_separation_epochs.py > additions-separation-epochs-output.txt (SciPy)."""
import os,json,csv,math,numpy as np
from scipy.stats import chi2 as C2
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'); HERE=os.path.dirname(os.path.abspath(__file__))
host={r['tic']:r for r in csv.DictReader(open(os.path.join(ROOT,'reviews','2026-12-19-dr4-adjudication','host-stars.csv'),encoding='utf-8-sig'))}
pulls={r['tic']:r for r in csv.DictReader(open(os.path.join(ROOT,'reviews','duet-findings','gaia-errors','dr4-additions-ecosw.csv')))}
d=json.load(open(os.path.join(HERE,'additions-separation-sectors.json')))
K=1.2
out=[]
for tic,res in d.items():
    res=sorted(res,key=lambda r:r['tmid'])
    t=np.array([r['tmid'] for r in res]); sep=np.array([1440*(r['s'][0]-r['p'][0]) for r in res]); e=K*np.array([1440*math.hypot(r['s'][1],r['p'][1]) for r in res])
    g=np.concatenate([[0],np.cumsum(np.diff(t)>100)])
    E=[]
    for k in np.unique(g):
        m=g==k; w=e[m]**-2; mu=np.sum(w*sep[m])/np.sum(w); er=math.sqrt(1/np.sum(w))
        if m.sum()>=2:
            s=math.sqrt(np.sum(w*(sep[m]-mu)**2)/np.sum(w)/(m.sum()-1)); er=max(er,s)
            ok=True
        else: ok=False
        E.append((t[m].mean(),mu,er,m.sum()))
    if len(E)<2: continue
    E=np.array(E); multi=E[:,3]>=2
    if multi.sum()<2: continue           # need two epochs each with 2+ sectors (an internal check)
    E=E[multi]
    w=E[:,2]**-2; mu=np.sum(w*E[:,1])/np.sum(w); chi=np.sum(w*(E[:,1]-mu)**2); dof=len(E)-1
    span=(E[:,0].max()-E[:,0].min())/365.25
    rate=(E[-1,1]-E[0,1])/span if len(E)==2 else np.polyfit(E[:,0]/365.25,E[:,1],1,w=1/E[:,2])[0]
    ecc=abs(float(pulls[tic]['ecosw_dr4']))>0.03 or abs(float(host[tic]['secondary_phase'])-0.5)>0.02
    out.append(dict(review_id=host[tic]['review_id'],tic=tic,P=float(host[tic]['period_days']),e_dr4=float(pulls[tic]['e']),sec_phase=float(host[tic]['secondary_phase']),eccentric=int(ecc),
        n_epochs=len(E),span_yr=span,chi2=chi,dof=dof,p=C2.sf(chi,dof),rate_min_per_yr=rate,
        epochs='|'.join(f'{x[1]:.1f}±{x[2]:.1f}(n{int(x[3])})' for x in E)))
out.sort(key=lambda r:r['p'])
for lab,v in (('eccentric',1),('circular',0)):
    rr=[r for r in out if r['eccentric']==v]; c=sum(r['chi2'] for r in rr); dd=sum(r['dof'] for r in rr)
    print(f"{lab}: {len(rr)} stars, chi2/dof {c:.0f}/{dd} = {c/dd:.2f}, median p {np.median([r['p'] for r in rr]):.2f}, p<0.001: {sum(r['p']<1e-3 for r in rr)}, p<0.01: {sum(r['p']<1e-2 for r in rr)} (expected {0.01*len(rr):.1f})")
for r in out[:15]:
    print(f"{r['review_id']} TIC {r['tic']} P {r['P']:.3f} e {r['e_dr4']:.3f} ph2 {r['sec_phase']:.4f} ecc {r['eccentric']} p {r['p']:.1g} rate {r['rate_min_per_yr']:+.1f} min/yr  {r['epochs']}")
w=csv.DictWriter(open(os.path.join(HERE,'additions-separation-epochs.csv'),'w',newline=''),fieldnames=list(out[0]),lineterminator='\n'); w.writeheader()
[w.writerow({k:(f'{v:.5g}' if isinstance(v,float) else v) for k,v in r.items()}) for r in out]
# adjacent-sector check of the per-sector errors
z=[]
for tic,res in d.items():
    res=sorted(res,key=lambda r:r['sector'])
    for a,b in zip(res,res[1:]):
        if b['sector']-a['sector']==1:
            ea,eb=1440*math.hypot(*[a[k][1] for k in 'sp']),1440*math.hypot(*[b[k][1] for k in 'sp'])
            if ea<60 and eb<60: z.append(1440*((a['s'][0]-a['p'][0])-(b['s'][0]-b['p'][0]))/math.hypot(ea,eb))
z=np.array(z); print(f'\nadjacent sectors: {len(z)} pairs, separation difference robust width {np.median(np.abs(z))/0.6745:.2f}, beyond 3 sigma {np.mean(np.abs(z)>3):.3f}')
