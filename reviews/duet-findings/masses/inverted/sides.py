"""Which star is in front at each catalogue row's deeper eclipse, by Gaia's single-lined orbit.
Conjunction A has Gaia's velocity star behind (true anomaly + omega = 90 deg), B has it in front (270 deg). The row's eclipse epoch is carried back to the orbit's
own time (DR4 J2017.5 = BTJD 936.875, DR3 J2016.0 = BTJD 389.0) with the better of the two periods, and the P, e, omega, Tp errors with their correlations are drawn 4,000 times.
Writes sides.csv.  Run from the repository root:  python3 reviews/duet-findings/masses/inverted/sides.py"""
import os,glob,ast,re,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));R=os.path.join(H,'..','..','..','..');J=lambda *a:os.path.join(R,*a);rng=np.random.default_rng(1)
C=pd.read_csv(J('catalogue/systems-table.csv'))
E={}
for f in sorted(glob.glob(J('reviews','2026-1*','host-stars.csv'))):
    for r in pd.read_csv(f,low_memory=False).to_dict('records'):
        P=r.get('period_days',r.get('adopted_period_days'));T=r.get('epoch_btjd',r.get('adopted_epoch_btjd'))
        try: P,T=float(P),float(T)
        except (TypeError,ValueError): continue
        if P>0 and T==T: E[int(r['tic'])]=(P,T,r.get('period_err_days',np.nan),r.get('n_sectors',np.nan),os.path.basename(os.path.dirname(f)))
for f in ('confirmed-audit.csv','probable-recheck.csv'):      # the older rows, timed the same way
    for r in pd.read_csv(J('reviews/2026-12-19-dr4-fold-review',f)).to_dict('records'):
        if int(r['tic']) not in E and r['epoch_btjd']==r['epoch_btjd'] and r['period_days']>0: E[int(r['tic'])]=(r['period_days'],r['epoch_btjd'],r['period_err_days'],np.nan,'2026-12-19-dr4-fold-review/'+f)
def nums(s): return [float(x) for x in re.findall(r'[-+]?(?:\d+\.?\d*(?:[eE][-+]?\d+)?|nan|NaN)',str(s))]
O={}   # source_id -> dict; later wins (DR4 over DR3)
def put(sid,rel,t,P,Pe,e,ee,w,we,Tp,Tpe,c): 
    v=np.array([P,Pe,w,we,Tp,Tpe],float)
    if np.isfinite(v).all(): O[int(sid)]=(rel,t,P,Pe,e if e==e else 0.,ee if ee==ee else 0.,w,we,Tp,Tpe,c)
def corr(P=0,e=0): return None
def sb1(s,typ,rel='DR4'):      # packed upper triangle by column; SB1 order gamma,P,K,e,w,Tp in DR4 and P,gamma,K,e,w,Tp in DR3
    c=nums(s)
    if typ!='SB1' or len(c)!=15: return None
    m=np.eye(6);k=0
    for j in range(1,6):
        for i in range(j): m[i,j]=m[j,i]=c[k];k+=1
    i=[1,3,4,5] if rel=='DR4' else [0,3,4,5];return m[np.ix_(i,i)]
for f in ['reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv']:
    d=pd.read_csv(J(f),low_memory=False)
    d=d[d.nss_solution_type.str.contains('SB1')&d.period.notna()]
    cat=dict(zip(C.row_id,C.gaia_dr3_source_id));cc=[x for x in d.columns if 'corr' in x]
    for r in d.to_dict('records'):
        if r['review_id'] in cat and cat[r['review_id']]==cat[r['review_id']]: put(cat[r['review_id']],'DR3',r['nss_solution_type'],r['period'],r['period_error'],r['eccentricity'],r['eccentricity_error'],r['arg_periastron'],r['arg_periastron_error'],r['t_periastron'],r['t_periastron_error'],sb1(r[cc[0]],r['nss_solution_type'],'DR3') if cc else None)
d=pd.read_csv(J('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'))
for r in d[d.nss_solution_type.str.contains('SB1',na=False)].to_dict('records'): put(r['source_id'],'DR3',r['nss_solution_type'],r['period'],r['period_error'],r['eccentricity'],r['eccentricity_error'],r['arg_periastron'],r['arg_periastron_error'],r['t_periastron'],r['t_periastron_error'],None)
for f in ['2026-12-19-dr4-adjudication','2026-12-20-next-400','2026-12-20-orbit-recheck']:
    for r in pd.read_csv(J('reviews',f,'orbits/orbit-inputs.csv')).to_dict('records'):
        if 'SB1' not in str(r['solution']): continue
        m=np.eye(4)
        for a,b in((0,1),(0,2),(1,2),(0,3),(1,3),(2,3)):
            v=r[f'corr_{a}{b}'];m[a,b]=m[b,a]=v if v==v else 0
        put(r['source_id'],'DR4',r['solution'],r['period'],r['period_error'],r['eccentricity'],r['eccentricity_error'],r['arg_periastron'],r['arg_periastron_error'],r['t_periastron'],r['t_periastron_error'],m)
d=pd.read_csv(J('reviews/duet-findings/long-orbits/dr4-nss-rows.csv'),low_memory=False);dl=dict(zip(C.row_id,C.gaia_dr3_source_id))
for r in d[d.solution_type.str.contains('SB1',na=False)].to_dict('records'):
    if r['rid'] in dl: put(dl[r['rid']],'DR4',r['solution_type'],r['period'],r['period_error'],r['eccentricity'],r['eccentricity_error'],r['arg_periastron'],r['arg_periastron_error'],r['t_periastron'],r['t_periastron_error'],sb1(r['correlations'],r['solution_type']))
def conj(P,e,w,Tp,side):
    nu=np.radians((90 if side=='A' else 270)-w);Ea=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return Tp+P/2/np.pi*(Ea-e*np.sin(Ea))
wr=lambda x:(x+.5)%1-.5
out=[]
for r in C.itertuples():
    if r.gaia_dr3_source_id!=r.gaia_dr3_source_id or int(r.gaia_dr3_source_id) not in O or int(r.tic) not in E: continue
    rel,typ,P,Pe,e,ee,w,we,Tp,Tpe,m=O[int(r.gaia_dr3_source_id)];Pt,T0,Pte,ns,src=E[int(r.tic)]
    if abs(Pt/P-1)>.01: continue
    ref=936.875 if rel=='DR4' else 389.0
    we=min(we,180.);sd=np.array([Pe,ee,we,Tpe])
    if m is None: m=np.eye(4);m[2,3]=m[3,2]=.98 if e<.3 else .9
    L=np.linalg.eigh(m);A=L[1]*np.sqrt(np.clip(L[0],0,None));z=rng.standard_normal((4000,4))@A.T*sd
    p,ec,om,tp=P+z[:,0],np.clip(np.abs(e+z[:,1]),0,.98),w+z[:,2],Tp+z[:,3]
    N=round((T0-ref-Tp)/Pt);Pte=Pte if Pte==Pte and Pte>0 else np.inf   # carry with whichever period is better known
    use=Pt+rng.standard_normal(4000)*Pte if Pte<Pe else p
    t0=T0-ref-N*use;q={}
    for s in 'AB':
        d=wr((t0-conj(p,ec,om,tp,s))/P);c0=wr((T0-ref-N*(Pt if Pte<Pe else P)-conj(P,e,w,Tp,s))/P)
        q[s]=(c0,1.4826*np.median(np.abs(wr(d-c0))))
    out.append(dict(row_id=r.row_id,tic=r.tic,release=rel,orbit=typ,P=Pt,T0=T0,N=N,e=e,e_err=ee,w=w%360,w_err=we,esw=e*np.sin(np.radians(w)),esw_err=np.std(ec*np.sin(np.radians(om))),K1=r.gaia_K1_kms,depth=r.primary_depth_ppt,sec=r.secondary_depth_ppt,G=r.gaia_g_mag,dA=q['A'][0],sA=q['A'][1],dB=q['B'][0],sB=q['B'][1],src=src))
D=pd.DataFrame(out);D['zA']=D.dA/D.sA;D['zB']=D.dB/D.sB
D['side']=np.where((D.zB.abs()<3)&(D.dA.abs()>4*D.sA)&(D.dA.abs()>.12),'B',np.where((D.zA.abs()<3)&(D.dB.abs()>4*D.sB)&(D.dB.abs()>.12),'A','?'))
D.round(5).to_csv(os.path.join(H,'sides.csv'),index=False)
print(len(C),'catalogue rows;',len(D),'with an eclipse epoch and the elements of a Gaia SB1-family orbit at the eclipse period');print(D.groupby(['release','side']).size().unstack())
