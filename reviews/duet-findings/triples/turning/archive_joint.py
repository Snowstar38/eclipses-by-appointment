"""R5792: TESS's eclipses and the archives' dips (archive.csv, those that fall in the pair's eclipses) fitted together, the third star's period held on a grid: when it next swings close, and what goes out then.
A dip's depth is met by the model anywhere within ten minutes, with errors of 5% of the depth and 1% of the light added.
python3 reviews/duet-findings/triples/turning/archive_joint.py SEC   -> archive-joint.json, archive-joint-output.txt (SEC a grid point; 4 processes)"""
import sys,os,json,time,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor
H0=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H0);import r5792 as W
d=pd.read_csv(H0+'archive.csv');d=d[(d.star=='r5792')&(d.model_peak>3)];TA=d.btjd.to_numpy(float);DA=d.depth.to_numpy(float);EA=np.sqrt(d.error**2+1+(.05*d.depth)**2).to_numpy();SV=d.survey.to_numpy()
def arch(S,q): T=np.concatenate([TA-1/144,TA,TA+1/144]);o=np.argsort(T);m=np.empty(len(T));m[o]=S.light(q,T[o]);m=100*(1-m.reshape(3,-1));lo,hi=m.min(0),m.max(0);return (DA-np.clip(DA,lo,hi))/EA
def make(P,w=1.):
    S=W.make9();o=S.prior;S.prior=lambda q:np.r_[o(q),(q[8]-P)/3.,w*np.clip(arch(S,q),-5,5)];return S
def fit(a):
    P,Q0,sd,TL=a;g=np.random.default_rng(sd);S=make(P);t=time.time();B=(1e99,None);n=0
    while time.time()-t<TL or n<1:
        q=np.array(Q0[(sd+n)%len(Q0)]) if n<4 or B[1] is None else B[1].copy();pe=W.tp(q);q=q+(S.SC*g.normal(size=19)*(1. if n<4 else 2) if n else 0);q[8]=P;k=np.round((pe-W.tp(q))/P);q[9]+=pe-W.tp(q);q=S.clip(q);x=S.fit(S.fit(q,3.,'soft_l1',15),1.,'soft_l1',15);v=S.cost(x,30);n+=1
        if v<B[0]: B=(v,x)
    return P,B[0],list(map(float,B[1])),n
def steps(q):
    X,v=W.run(q);return X,v
if __name__=='__main__':
    G=np.arange(1900,2351,50.);A=[q for c,q in json.load(open(H0+'r5792.json'))];F=H0+'archive-joint.json';old={int(P):(c,q) for P,c,q in json.load(open(F))} if os.path.exists(F) else {}
    if float(sys.argv[1])>0:
        with ProcessPoolExecutor(4) as p: R=list(p.map(fit,[(P,sorted(A,key=lambda q:abs(q[8]-P))[:3]+([old[int(P)][1]]*2 if int(P) in old else []),i+int(time.time())%9999,float(sys.argv[1])) for i,P in enumerate(G)]))
        for P,c,q,n in R:
            if int(P) not in old or c<old[int(P)][0]: old[int(P)]=(c,q)
        json.dump([[P,c,q] for P,(c,q) in sorted(old.items())],open(F,'w'))
    S=make(0);O=[];n=len(S.T)
    with ProcessPoolExecutor(4) as p: V=list(p.map(steps,[q for P,(c,q) in sorted(old.items())]))
    for (P,(c,q)),(X,v) in zip(sorted(old.items()),V):
        q=np.array(q);r=S.res(q);z=arch(S,q);y=W.year(X);g=lambda u:v[abs(y-u).argmin()];O.append(f'{P} d: total {c:.0f}: TESS {(r[:n]**2).sum():.0f}/{n}, '+', '.join(f'{s} {(z[SV==s]**2).sum():.0f}/{(SV==s).sum()}' for s in np.unique(SV))+f'; closest {W.day(W.tp(q)-0*q[8])[:10]}, {W.day(W.tp(q)+q[8])[:10]}; third star {q[0]:.2f}, lean {W.tilt(q):.0f}; main/second % '+', '.join(f'{u} {g(u)[0]:.0f}/{g(u)[1]:.1f}' for u in(1940,1960,1980,2001,2006,2015,2020,2027,2029.5,2035,2050)))
    open(H0+'archive-joint-output.txt','w').write('\n'.join(O)+'\n');print('\n'.join(O))
