"""Waves made up on a giant's partner and put into real light: does clock() give back the ratio?"""
import waves as W,numpy as np,glob,collections,sys,os
r0=np.random.default_rng(5);C=W.C
G=collections.defaultdict(list)
for f in glob.glob(C+'wv/*.npz'):
    if 'tmp' in f: continue
    for r in np.load(f)['K']: G[r].append(f)
R=[r for r in G if len(G[r])>=4][:400];out=[]
for r in r0.choice(R,int(sys.argv[1]),replace=False):
    o=W.q.loc[r];k=r0.choice([.8,-1.,0]);am=r0.choice([.3,1.])*1e-3;f=r0.uniform(6,20);ph=r0.uniform(0,6.28);orig=np.load
    def load(fn,orig=orig):
        z=orig(fn);i=list(z['K']).index(r);T=z['T'][i:i+1];n=float(z['n'][i]);Y=z['Y'][i:i+1]+am*np.sin(2*np.pi*f*(T+k*W.z1(T,o))+ph);t=T[0];A=abs(np.exp(-2j*np.pi*np.outer(W.F,t-t[0]))@Y[0])*2/len(t);return dict(K=np.array([r]),T=T,Y=Y,P=(A/n)[None],n=np.array([n]))
    W.np.load=load
    try: x=W.clock((r,G[r]))
    finally: W.np.load=orig
    print('put k %4.1f f %.3f amp %.1f ppt a1 %4.0f s laps %4.1f -> '%(k,f,am*1e3,o.a1_s,0 if not x else x['laps']),'' if not x else 'k %.1f (%.1f to %.1f) with %.0f zero %.0f against %.0f full %.0f waves %s'%(x['k'],x['klo'],x['khi'],x['with_'],x['zero'],x['against'],x['full'],x['waves']))
