"""Gaia DR4's orbits (dr4-nss-rows.csv, the house's full export) against the eclipses of the 280 stacked-appointment additions (R3859-R4138, P 20-284 d).
1. e cos w: pulls.py's second-eclipse phase (periods.csv) against DR4's covariance of P, e, w and T_p (20,000 draws), from whichever conjunction the reference eclipse falls on.
2. Which star is in front: the reference eclipse's epoch against both conjunctions; A = the companion crosses star 1 (the star whose velocity DR4 follows), B = it hides behind it.
3. The photocentre orbit over star 1's own (K1, P, e, i, parallax) for the AstroSpectroSB1 rows, and cos i over its error.
Writes ecosw.csv, sides.csv, astrometry.csv. Run from the repository root:
  python3 reviews/duet-findings/long-orbits/stacked/dr4_orbits.py > reviews/duet-findings/long-orbits/stacked/dr4-orbits-output.txt"""
import os,ast,math,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));N=pd.read_csv(os.path.join(H,'dr4-nss-rows.csv'));h=pd.read_csv(os.path.join(H,'..','..','..','2026-12-24-stacked-appointments','host-stars.csv')).set_index('review_id');h['secondary_phase']=pd.read_csv(os.path.join(H,'periods.csv')).set_index('row_id').phase2.reindex(h.index)
IDX={'SB1':(1,3,4,5),'SB2':(1,4,5,6),'AstroSpectroSB1':(12,11,6,13)};rng=np.random.default_rng(7);wrap=lambda x:(x+.5)%1-.5
def conj(e,w,front):                                   # mean phase after periastron at which star 1 is in front (nu + w = 270 deg) or behind (90 deg)
    v=(1.5*np.pi if front else np.pi/2)-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2));return ((E-e*np.sin(E))/2/np.pi)%1
sec=[];side=[]
for rid,g in N[N.row_id.isin(h.index)&N.solution_type.isin(IDX)].groupby('row_id'):
    s=h.loc[rid];r=g.iloc[0]
    if abs(r.period/s.period_days-1)>.01: continue
    c=ast.literal_eval(r.correlations.replace('NaN','None'));ix=IDX[r.solution_type];q=np.array([r.period,r.eccentricity,math.radians(r.arg_periastron),r.t_periastron]);er=np.array([r.period_error,r.eccentricity_error,math.radians(r.arg_periastron_error),r.t_periastron_error])
    C=np.eye(4)
    for j in range(4):
        for i in range(j): a,b=sorted((ix[i],ix[j]));C[i,j]=C[j,i]=c[b*(b-1)//2+a] or 0
    w_,U=np.linalg.eigh(C);d=q[:,None]+er[:,None]*((U*np.sqrt(np.maximum(w_,0)))@rng.normal(size=(4,20000)));d=d[:,(d[1]>=0)&(d[1]<.98)]
    z={}
    for f in(True,False):
        n=round((s.epoch_btjd-936.875-q[3])/s.period_days-conj(q[1],q[2],f));t=936.875+d[3]+d[0]*(n+conj(d[1],d[2],f));z[f]=min(abs(np.median(t)-s.epoch_btjd)/t.std(),99)
    front=z[True]<z[False];clear=abs(z[True]-z[False])>=3 and min(z.values())<4
    side.append(dict(row_id=rid,tic=s.tic,solution=r.solution_type,P=s.period_days,e=q[1],depth_ppt=s.depth_ppt,duration_h=s.duration_h,z_front=z[True],z_behind=z[False],reference='B' if front else 'A',clear=int(clear)))
    if np.isfinite(s.secondary_phase):
        x=wrap(conj(d[1],d[2],not front)-conj(d[1],d[2],front)-s.secondary_phase);m=np.median(x);lo,hi=np.percentile(x,[15.87,84.13])
        sec.append(dict(row_id=rid,tic=s.tic,solution=r.solution_type,P=s.period_days,e=q[1],e_err=er[1],ecosw=q[1]*math.cos(q[2]),phase=s.secondary_phase,predicted=(s.secondary_phase+m)%1,sigma=(hi-lo)/2,pull=m/((hi-lo)/2),clear=int(clear),d1=s.depth_ppt,d2=s.secondary_depth_ppt))
S=pd.DataFrame(side);S.round(4).to_csv(os.path.join(H,'sides.csv'),index=False,lineterminator='\n');o=pd.DataFrame(sec).sort_values('pull',key=abs,ascending=False);o.round(5).to_csv(os.path.join(H,'ecosw.csv'),index=False,lineterminator='\n')
def summ(p,l):
    a=p.pull.abs()
    if len(a)<4: return
    b=np.median(rng.choice(a.values,(4000,len(a))),1)/.6745;print(f'{l}: n {len(a)}, scale {a.median()/.6745:.2f} (95% {np.percentile(b,2.5):.2f}-{np.percentile(b,97.5):.2f}), >2 sigma {(a>2).sum()} (expect {.0455*len(a):.1f}), >3 sigma {(a>3).sum()}')
u=o[o.clear==1];print('1. second eclipses against DR4');summ(u,'conjunction clear');summ(u[u.ecosw.abs()>.03],'eccentric, |e cos w| > 0.03');summ(u[u.ecosw.abs()<=.03],'near-circular');summ(o[o.clear==0],'conjunction not clear')
print(o.head(14)[['row_id','solution','P','e','e_err','phase','predicted','sigma','pull','clear','d1','d2']].round(3).to_string(index=False))
k=S[S.clear==1];print(f'\n2. reference eclipse: {len(k)} of {len(S)} rows tell the conjunctions apart; companion behind star 1 (B) {(k.reference=="B").sum()}, in front (A) {(k.reference=="A").sum()}')
for lo,hi in((0,8),(8,24),(24,400)): q=k[k.duration_h.between(lo,hi)];print(f'   eclipses of {lo}-{hi} h: B {(q.reference=="B").sum()}, A {(q.reference=="A").sum()}')
z=S[[a<b for a,b in zip(S.z_front,S.z_behind)]];bad=S[S[['z_front','z_behind']].min(axis=1)>4];print('   reference eclipse over 4 sigma from both:',bad[['row_id','P','e','z_front','z_behind']].round(1).to_dict('records'))
x=N[N.solution_type.eq('AstroSpectroSB1')&N.row_id.isin(h.index)].set_index('row_id');x['P']=h.period_days.reindex(x.index);x=x[abs(x.period/x.P-1)<.01]
i=np.radians(x.inclination);p=np.cos(i)/(np.radians(x.inclination_error)*np.sin(i));a1=x.semi_amplitude_primary*x.period*86400*np.sqrt(1-x.eccentricity**2)/2/np.pi/1.495978707e8/np.sin(i)
x['ratio']=x.semi_major_axis/x.parallax/a1;x['ratio_err']=x.ratio*np.sqrt((x.semi_major_axis_error/x.semi_major_axis)**2+(x.parallax_error/x.parallax)**2+(x.semi_amplitude_primary_error/x.semi_amplitude_primary)**2);x['cosi_pull']=p;x['d1']=h.depth_ppt;x['d2']=h.secondary_depth_ppt
print(f'\n3. {len(x)} AstroSpectroSB1 rows: cos i / error robust width {p.abs().median()/.6745:.2f}, beyond 2: {(p.abs()>2).sum()} (chance {.0455*len(p):.1f}), beyond 3: {(p.abs()>3).sum()}')
def comb(k,l): w=k.ratio_err**-2;m=(k.ratio*w).sum()/w.sum();z=(k.ratio-m)/k.ratio_err;print(f'   {l}: n {len(k)}, photocentre/star-1 orbit {m:.3f} +- {w.sum()**-.5:.3f}, scatter/error {1.4826*(z-z.median()).abs().median():.2f}')
B=S.set_index('row_id').reference.reindex(x.index);C=S.set_index('row_id').clear.reindex(x.index);dd=np.where(x.d2.notna(),np.minimum(x.d1,x.d2),np.nan)
dB=np.where(B.eq('B'),x.d1,x.d2);x['dB']=dB;c=x[C.eq(1)&np.isfinite(x.dB)]
for lo,hi in((0,10),(10,30),(30,80),(80,900)): q=c[c.dB.between(lo,hi)];len(q)>2 and comb(q,f'companion hidden costs {lo}-{hi} ppt')
q=x[C.eq(1)&B.eq('A')&x.d2.isna()];len(q)>2 and comb(q,'only the crossing seen')
x['low']=(1-x.ratio)/x.ratio_err;print(x[(x.low.abs()>3)][['P','eccentricity','ratio','ratio_err','d1','d2']].round(3).join(B).join(C).to_string())
x[['tic'] if 'tic' in x else ['P','eccentricity','inclination','inclination_error','cosi_pull','ratio','ratio_err','d1','d2']].round(5).to_csv(os.path.join(H,'astrometry.csv'),lineterminator='\n')
