"""The pairs' clocks to sector 98 carried to the full-frame images of sectors 99-111: Gaia's second orbit against a straight clock -> heldout.csv, heldout-output.txt   (1 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import pickle,numpy as np,pandas as pd,clocks as C,weigh as Wg;Q=C.Q
from multiprocessing import Pool
def one(a):
    r,g,D=a;s=Wg.Star(r,g);h=min(max(r['T'],1.2)/24*.6,.13*r['P1']);O=[]
    try: A,_=Q.times(D,r['P1'],r['T0'],h*1.3,[])
    except Exception: return []
    A=A[(A[:,4]>.4*r['d'])&(A[:,4]<2.5*r['d'])&(A[:,3]<.02)]
    if not len(A): return []
    f=s.flat();N=s.n.mean();t0,n0,Z0=s.t,s.n,s.Z;out={}
    for nm,p,on in(('straight',f.x,0),('printed',np.zeros(5),1),('gaia',f.x,1)):
        q=s.q*(1+p[4]*s.sK/s.K);y=on*s.model(p,q,0,0);c,rr,w=Q.rob(Z0,t0-y,s.e,12);s.t=A[:,2];yn=on*s.model(p,q,0,0);s.t=t0
        x=A[:,2]-yn-c[0];per=c[1];m=np.round(x/per);out[nm]=(x-m*per)*1440;W=w/s.e
        if nm=='gaia': V=np.linalg.inv((Z0*W[:,None]).T@(Z0*W[:,None]));el=np.sqrt(V[0,0]+2*(m)*V[0,1]+m*m*V[1,1])*1440
    J=f.jac;Vp=np.linalg.inv(J.T@J);R=np.random.default_rng(0);S_=[]
    for p in R.multivariate_normal(f.x,Vp,60):
        q=s.q*(1+p[4]*s.sK/s.K);y=s.model(p,q,0,0);c,rr,w=Q.rob(Z0,t0-y,s.e,4);s.t=A[:,2];yn=s.model(p,q,0,0);s.t=t0;x=A[:,2]-yn-c[0];S_.append((x-np.round(x/c[1])*c[1])*1440)
    ef=np.std(S_,axis=0)
    return [dict(tic=r['tic'],P1=r['P1'],P2=r['period2'],sector=int(A[i,0]),btjd=A[i,2],err_min=A[i,3]*1440,straight=out['straight'][i],printed=out['printed'][i],gaia=out['gaia'][i],e_fore=np.hypot(ef[i],el[i])) for i in range(len(A))]
if __name__=='__main__':
    D={}
    for (t,s),v in pickle.load(open(os.path.expanduser('~/.cache/duet-unseen/two-newest.pkl'),'rb')).items():
        if not isinstance(v,str): D.setdefault(t,{})[s]=(np.asarray(v[0],float),np.asarray(v[1],float))
    d=pd.read_csv(C.H+'times.csv.gz');G={t:g for t,g in d.groupby('tic')};w=pd.read_csv(C.H+'weigh.csv').set_index('tic');x=C.rows();x=x[x.tic.isin(w.index)&x.tic.isin(D)];x['Mp']=w.Mpair.reindex(x.tic).values;x['due']=w.due.reindex(x.tic).values;p=C.pairs().set_index('tic');x['T']=p['T'].reindex(x.tic).values;x['T0']=p['T0'].reindex(x.tic).values;x['d']=p.d.reindex(x.tic).values
    with Pool(4) as P: L=[y for z in P.map(one,[(r,G[r['tic']],D[r['tic']]) for r in x.to_dict('records')],chunksize=1) for y in z]
    o=pd.DataFrame(L);o.round(4).to_csv(C.H+'heldout.csv',index=False);O=[]
    for t,g in o.groupby('tic'):
        q=lambda c:np.average(g[c],weights=1/np.hypot(g.err_min,.3)**2);O.append(dict(tic=t,P1=g.P1.iloc[0],P2=g.P2.iloc[0],due=w.due[t],n=len(g),sectors=len(g.sector.unique()),err=1/np.sqrt((1/np.hypot(g.err_min,.3)**2).sum()),straight=q('straight'),printed=q('printed'),gaia=q('gaia'),e_forecast=np.median(g.e_fore)))
    O=pd.DataFrame(O).sort_values('due',ascending=False);txt='mean distance of the new eclipses from each forecast, minutes\n'+O.round(2).to_string(index=False);k=O[(O.straight.abs()>3*O.err)];txt+=f'\n{len(O)} stars; {len(k)} have left a straight clock by over 3 sigma: median distance {k.straight.abs().median():.1f} min from the straight clock, {k.printed.abs().median():.1f} from Gaia as printed, {k.gaia.abs().median():.1f} from Gaia within its errors; Gaia nearer in {(k.gaia.abs()<k.straight.abs()).sum()}, as printed nearer in {(k.printed.abs()<k.straight.abs()).sum()}; within 2 of the forecast\'s errors {((k.gaia.abs()/np.hypot(k.e_forecast,k.err))<2).sum()}'
    print(txt);open(C.H+'heldout-output.txt','w').write(txt+'\n')
