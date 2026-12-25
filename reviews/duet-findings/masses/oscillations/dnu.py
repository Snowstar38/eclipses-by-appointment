"""The spacing dnu of the overtones, for every star whose hump passes D_near > 12 and amp_near 0.08-3.  Sectors are joined into stretches of up to 400 d, their spectra averaged, and a comb of l = 0, 2 and 1 ridges on the giants' epsilon-dnu relation (Corsaro et al. 2012, +-0.14) is slid from 0.72 to 1.35 of the spacing nu_max asks for.
'contrast' is the best comb's score over the best score more than 5% away in spacing; null.py says how often noise reaches it.
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/dnu.py giants|controls [part parts]   (writes <name>-dnu.csv; 20 s, controls 2 min on 4 cores)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,pickle,collections,numpy as np,pandas as pd,osc
from multiprocessing import Pool
def maskf(r):
    P,T0,dur,ps=[r.get(k,np.nan) for k in('P','T0','dur','ps')]
    def mk(t):
        if T0!=T0: return np.zeros(len(t),bool)
        h=(.58*dur/24 if dur==dur else .03*P);p=((t-T0)/P+.5)%1-.5;s=ps if ps==ps else .5;return (np.abs(p)*P<h)|(np.abs((p-s+.5)%1-.5)*P<h*(1 if ps==ps else 1.4))
    return mk
def longspec(L,mk,f):
    """Mean power on grid f (uHz) over stretches of sectors no more than 60 d apart, at most 400 d; each light curve cleaned a sector at a time."""
    C=[]
    for sec,cam,dt,t,y in sorted(L,key=lambda x:x[0]):
        c=osc.clean(t,y.astype(float),dt,mk(t))
        if c is None: continue
        z,w=c;tt=t[0]+np.arange(len(z))*dt/86400;k=w>0;p,_=osc.psd(z,w,dt);C.append((tt[k],z[k],np.median(p[osc.FC>150]),dt))
    if not C: return None
    best=min(c[2] for c in C);C=[c for c in C if c[2]<4*best];G=[]
    for c in C:
        if G and c[0][0]-G[-1][-1][0][-1]<60 and c[0][-1]-G[-1][0][0][0]<400: G[-1].append(c)
        else: G.append([c])
    S=[];W=[]
    for g in G:
        w=np.concatenate([np.full(len(c[0]),c[3]/c[2]) for c in g]);t=np.concatenate([c[0] for c in g]);y=np.concatenate([c[1] for c in g])
        n=600/86400;i=np.round((t-t[0])/n).astype(int);N=int(np.ceil(1/(( f[1]-f[0])*1e-6*600)));N=max(N,i[-1]+1);x=np.zeros(N);np.add.at(x,i,y*w)
        F=np.abs(np.fft.rfft(x))**2;fr=np.arange(len(F))/(N*600)*1e6;S.append(np.interp(f,fr,F)/(w*w).sum());W.append((w).sum()/ (g[0][3]/600))
    return np.average(S,axis=0,weights=W),len(G),max(g[-1][0][-1]-g[0][0][0] for g in G)
F=np.arange(8,280,.02)
def template(d,eps,nm):
    x=F/d-eps;ph=(x+.5)%1-.5;w=.028
    t=np.exp(-ph**2/2/w**2)+.8*np.exp(-((ph+.125+.5)%1-.5)**2/2/w**2)+.35*np.exp(-((ph-.49+.5)%1-.5)**2/2/.07**2)
    return t
def dnu(L,mk,nm):
    r=longspec(L,mk,F)
    if r is None: return None
    S,ns,span=r;sg=.66*nm**.88/2.355;k=np.abs(F-nm)<1.9*sg;f=F[k];s=S[k];cc=np.polyfit(np.log(f),np.log(np.maximum(np.convolve(S,np.ones(41)/41,'same')[k],1e-9)),2);b=np.exp(np.polyval(cc,np.log(f)));q=s/b
    q=np.minimum(q,np.percentile(q,99.7));q=np.convolve(q,np.ones(5)/5,'same');g=np.exp(-(f-nm)**2/2/(1.1*sg)**2);d0=.267*nm**.764;R=[]
    for d in np.arange(.72*d0,1.35*d0,.0025*d0):
        e0=.601+.632*np.log10(d);R.append(max(((lambda t:((q*g*(t-np.average(t,weights=g))).sum()/np.sqrt((g*g*(t-np.average(t,weights=g))**2).sum()),d,e))(template(d,e,nm)[k])) for e in np.arange(e0-.14,e0+.141,.028)))
    R=np.array(R);i=np.argmax(R[:,0]);far=np.abs(R[:,1]/R[i,1]-1)>.05
    ci=R[R[:,0]>R[i,0]*.93,1];ci=ci[np.abs(ci/R[i,1]-1)<.06]
    return R[i,1],(ci.max()-ci.min())/2,R[i,2],R[i,0]/R[far,0].max(),(R[i,0]-np.median(R[:,0]))/(1.4826*np.median(np.abs(R[:,0]-np.median(R[:,0])))),ns,span,d0,f,q,s
def refine(O,n0):
    n=n0*np.exp(np.linspace(-.18,.18,25));c=np.array([osc.fit(O,x)[0] for x in n]);w=np.exp(-(c-c.min())/2);m=(n*w).sum()/w.sum();return m,np.sqrt((w*(n-m)**2).sum()/w.sum())
def go(a):
    t,L,r,n0=a;mk=maskf(r);O=osc.spectra(L,mk);nm,ne=refine(O,n0);d=dnu(L,mk,nm)
    return (t,nm,ne)+d if d else None
if __name__=='__main__':
    n=sys.argv[1];D=osc.lights(n);s=osc.stars(n);a=pd.read_csv(os.path.join(osc.H,n+'-osc.csv')).set_index('tic');k=a.index[(a.D_near>12)&a.amp_near.between(.08,3)]
    if len(sys.argv)>2: k=k[int(sys.argv[2])::int(sys.argv[3])]
    with Pool(4) as p: R=[x for x in p.imap(go,[(t,D[t],s.loc[t].to_dict(),a.numax_near[t]) for t in k]) if x]
    d=pd.DataFrame([x[:11] for x in R],columns='tic numax_seis numax_err dnu dnu_err eps contrast sig stretches span_d dnu_exp'.split());d['Rgaia']=s.R.reindex(d.tic).values
    if 'row_id' in s: d.insert(0,'row_id',s.row_id.reindex(d.tic).values)
    d.sort_values('contrast',ascending=False).round(4).to_csv(os.path.join(osc.H,n+'-dnu.csv'),index=False);pickle.dump(R,open(os.path.join(osc.K,n+'-dnu.pkl'),'wb'));print(n,len(d),'with a hump; contrast over 1.5:',(d.contrast>1.5).sum(),', 1.3-1.5:',d.contrast.between(1.3,1.5).sum())
