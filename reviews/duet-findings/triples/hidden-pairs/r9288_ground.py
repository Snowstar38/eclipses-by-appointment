"""R9288's third star with ASAS-SN's green light of 2017-2026 beside TESS's, the pair passing in front and behind, over a range of wide periods.  The points within 5 d of a line-up on either side's count (r9288-asassn.csv.gz, reduced by the house); one free scale for the green depth; heavy-tailed errors.
python3 reviews/duet-findings/triples/hidden-pairs/r9288_ground.py fit   (5 min, 4 cores) -> r9288-ground.json
python3 reviews/duet-findings/triples/hidden-pairs/r9288_ground.py       what follows -> r9288-ground-output.txt"""
from new_passages import *
import pandas as pd;D=pd.read_csv(H+'r9288-asassn.csv.gz')
def joint(k,cut=None):
    S=make(k);u=D if cut is None else D[~D.btjd.between(*cut)];t,y,e=u.btjd.to_numpy(),u.flux.to_numpy(),u.sigma.to_numpy();old=S.res;S.n0=None
    def ground(q):
        l=1-S.light(q,t);w=(l>0)/e**2;s=(np.sum(w*l*(1-y))+.8/.3**2)/(np.sum(w*l*l)+1/.3**2);z=(y-1+s*l)/e;return np.sign(z)*np.sqrt(5*np.log1p(z*z/4)),s
    def res(q,sc=1.):
        a=old(q,sc)
        if len(a)!=S.n0 and S.n0: return np.full(S.n0+len(t),50.)
        S.n0=len(a);b,s=ground(q);return np.r_[a,np.nan_to_num(b,nan=50.),(s-.8)/.3][:S.n0+len(t)]
    S.res=res;S.ground=ground;S.old=old;return S
def one(a):
    k,i,d=a;S=joint(k);q=np.array(Q[k][i]);q[8]+=d;q=S.fit(q,2.,'soft_l1',10);q=S.fit(q,1.,'linear',10);return k,S.cost(q,30),list(q)
if __name__=='__main__':
    F=H+'r9288-ground.json'
    if sys.argv[1:]==['fit']:
        with ProcessPoolExecutor(4) as p: R=list(p.map(one,[(k,i%2,d) for k in('R9288 in front','R9288 behind') for i,d in enumerate(np.arange(-.6,1.25,.12))]))
        J={k:[[round(c,1),q] for _,c,q in sorted((r for r in R if r[0]==k),key=lambda r:r[1])[:4]] for k in('R9288 in front','R9288 behind')};json.dump(J,open(F,'w'));print({k:[(c,round(q[8],3)) for c,q in v] for k,v in J.items()});sys.exit()
    J=json.load(open(F));L=[]
    for k,v in J.items():
        c,q=v[0];q=np.array(q);S=joint(k);b,s=S.ground(q);z=S.old(q);n=len(S.T);K,a=paths(q);L.append(f"{k}: chi2 {c}, TESS {(z[:n]**2).sum():.0f} of {n}, priors {(z[n:]**2).sum():.1f}, ASAS-SN {(b**2).sum():.1f} of {len(b)} (no passages {(5*np.log1p(((D.flux-1)/D.sigma)**2/4)).sum():.1f}), green depth {s:.2f} of TESS's; wide period {q[8]:.3f} d, e {np.hypot(q[10],q[11]):.2f}, masses {q[0]:.2f} {q[1]:.2f} {q[2]:.2f}, wobble {a:.2f} au; other starts {[x[0] for x in v[1:]]}")
        for x in passages(S,q,2700,3860): L.append(f'   past: {day(x[0])} to {day(x[1])}, {x[3]:.1f}%, {x[4]}')
        for x in passages(S,q,4396,4880): L.append(f'   {day(x[0])} to {day(x[1])}, deepest {day(x[2])}, {x[3]:.1f}%, {x[4]}')
    open(H+'r9288-ground-output.txt','w').write('\n'.join(L)+'\n');print('\n'.join(L))
