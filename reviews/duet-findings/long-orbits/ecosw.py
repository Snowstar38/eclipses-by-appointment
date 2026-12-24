"""Gaia DR4's e cos w against TESS's second eclipse on the long-orbit additions (R3504-R3858, P 20-545 d). The DR4 rows are the house's
full export (dr4-nss-rows.csv); the measured phase is secondaries.py's (folded S/N >= 7), kept only
where the long-appointments review also measured a second eclipse and the two depths agree within a factor of 2.5. From 20,000 draws of P, e, w and T_p with
their correlations, the phase between the two conjunctions is set against the measured one, starting from whichever conjunction the
timed eclipse falls on (its epoch against both, in sigma; ambiguous rows, neither kind 2 sigma better, are listed and kept out).
Writes ecosw.csv. Run from the repository root:  python3 reviews/duet-findings/long-orbits/ecosw.py > reviews/duet-findings/long-orbits/ecosw-output.txt"""
import os,ast,math,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));N=pd.read_csv(os.path.join(H,'dr4-nss-rows.csv'));S=pd.read_csv(os.path.join(H,'secondaries-events.csv'))
IDX={'SB1':(1,3,4,5),'SB2':(1,4,5,6),'AstroSpectroSB1':(12,11,6,13)}   # P, e, w, T_p... in each solution's packed order: SB1/SB2 pairs (4,5)/(5,6) are w,T_p
rng=np.random.default_rng(7);h=pd.read_csv(os.path.join(H,'..','..','2026-12-23-long-appointments','host-stars.csv')).set_index('review_id');wrap=lambda x:(x+.5)%1-.5
def conj(e,w,A):                                       # mean phase after periastron; A: star 1 behind (nu + w = 90 deg)
    v=(np.pi/2 if A else 1.5*np.pi)-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2));return ((E-e*np.sin(E))/2/np.pi)%1
BAD={'R3751':'the review sees its B eclipse in sector 43, off this phase','R3840':'the review measures B 24.7 d (0.255) before A in raw pixels','R3760':'only egresses of B are seen'}
out=[];skip=[]
for rid,g in S[S.sn>=7].groupby('review_id'):
    s=g.iloc[0]
    d2=h.secondary_depth_ppt.get(rid,np.nan)
    if not np.isfinite(s.P): continue
    if rid in BAD: print('left out:',rid,BAD[rid]);continue
    if not .4<s.dep/d2<2.5: skip.append(rid);continue
    r=N[(N.rid==rid)&N.solution_type.isin(IDX)&(abs(N.period/s.P-1)<.01)]
    if not len(r): print('no spectroscopic row at the eclipse period:',rid);continue
    r=r.iloc[0];c=ast.literal_eval(r.correlations.replace('NaN','None'));ix=IDX[r.solution_type]
    q=np.array([r.period,r.eccentricity,math.radians(r.arg_periastron),r.t_periastron]);er=np.array([r.period_error,r.eccentricity_error,math.radians(r.arg_periastron_error),r.t_periastron_error])
    C=np.eye(4)
    for j in range(4):
        for i in range(j): a,b=sorted((ix[i],ix[j]));C[i,j]=C[j,i]=c[b*(b-1)//2+a] or 0
    w_,U=np.linalg.eigh(C);d=q[:,None]+er[:,None]*((U*np.sqrt(np.maximum(w_,0)))@rng.normal(size=(4,20000)));d=d[:,(d[1]>=0)&(d[1]<.98)]
    ref=s.T0;z={}
    for A in(True,False):
        n=round((ref-936.875-q[3])/s.P-conj(q[1],q[2],A));t=936.875+d[3]+d[0]*(n+conj(d[1],d[2],A));z[A]=abs(np.median(t)-ref)/t.std()
        z[A]=min(z[A],99)
    A=z[True]<z[False];amb=abs(z[True]-z[False])<2
    x=wrap(conj(d[1],d[2],not A)-conj(d[1],d[2],A)-s.ph);med=np.median(x);lo,hi=np.percentile(x,[15.87,84.13]);sg=(hi-lo)/2
    x2=wrap(conj(d[1],d[2],A)-conj(d[1],d[2],not A)-s.ph)
    out.append(dict(review_id=rid,tic=s.tic,solution=r.solution_type,P=s.P,e=q[1],e_err=er[1],ecosw=q[1]*math.cos(q[2]),sn=s.sn,phase=s.ph,predicted=(s.ph+med)%1,sigma=sg,pull=med/sg,ref='A' if A else 'B',zA=z[True],zB=z[False],ambiguous=int(amb),pull_other=np.median(x2)/((np.percentile(x2,84.13)-np.percentile(x2,15.87))/2),half=int(abs(wrap(s.ph-.5))<.002)))
print(len(skip),'folded dips set aside (no second eclipse in the review, or another depth):',' '.join(skip))
o=pd.DataFrame(out).sort_values('pull',key=abs,ascending=False);o.round(5).to_csv(os.path.join(H,'ecosw.csv'),index=False,lineterminator='\n')
def summ(m,l):
    a=o[m].pull.abs()
    if len(a):
        b=np.median(rng.choice(a.values,(4000,len(a))),1)/.6745
        print(f'{l}: n {len(a)}, median |pull| {a.median():.2f}, scale {a.median()/.6745:.2f} (95% {np.percentile(b,2.5):.2f}-{np.percentile(b,97.5):.2f}), >2 sigma {(a>2).sum()} (expect {.0455*len(a):.1f}), >3 sigma {(a>3).sum()}')
u=o.ambiguous==0;E=o.ecosw.abs()>.03
summ(u,'all with the kind settled');summ(u&E,'eccentric, |e cos w| > 0.03');summ(u&~E,'near-circular')
for k in o.solution.unique(): summ(u&(o.solution==k),k)
print(o[u].head(16)[['review_id','solution','P','e','e_err','sn','phase','predicted','sigma','pull','ref','zA','zB','pull_other']].round(3).to_string());print('kind ambiguous');print(o[~u][['review_id','P','e','sn','phase','predicted','sigma','pull','pull_other','zA','zB']].round(3).to_string())
c=o[(o.half==1)];print('second eclipse within 0.002 of half an orbit: e/e_err median',round((c.e/c.e_err).median(),2),'(1.18 if circular), over 3:',list(c[c.e/c.e_err>3].review_id),'of',len(c))
