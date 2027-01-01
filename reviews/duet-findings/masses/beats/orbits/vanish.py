"""Fast waves in the light of eclipsing giants: are they there, do they stop in an eclipse, where on the pixels do they sit, and do they swing with Gaia's orbit?
LIGHT=cache/ python3 vanish.py eclipsing-bright-giants.csv out.csv     (light: ../../../circumbinary/raw-search/light.py on those stars)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,json,collections,pickle,numpy as np,pandas as pd,warnings
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../../'
sys.path[:0]=[R+'triples/giants/pairs',R+'triples/tipping',R+'ffi-pixels',R+'novelty'];import inner as I,clock2 as K
warnings.filterwarnings('ignore');C=I.C;FR=np.arange(3.5,23.8,.004)
t=pd.read_csv(sys.argv[1],dtype={'gaia':str}).set_index('gaia');q=K.q
def loc(T,y,w=.55,deg=2):
    """what is left beside a running parabola"""
    o=np.full(len(T),np.nan)
    for i in range(len(T)):
        k=slice(np.searchsorted(T,T[i]-w/2),np.searchsorted(T,T[i]+w/2));u=T[k]-T[i]
        if len(u)>=12 and u[0]<-.12 and u[-1]>.12: o[i]=y[i]-np.polyval(np.polyfit(u,y[k],deg),0)
    return o
def spec(T,z): return np.array([2*abs(np.exp(-2j*np.pi*f*T)@z) for f in FR])/len(T)
def read(a):
    fn,L=a;Z=np.load(fn);O=[]
    for r in L:
        if r not in Z.files: continue
        b=q.loc[r];e=t.loc[r[1:]];f=Z[r].astype(float);a1,a2,bg,g=I.light(f,Z[r+'|xy']);T0=Z['t'];T=T0+K.lk.delay(T0,b.ra_deg,b.dec_deg)-K.lk.delay(T0,*Z['cr']);m=np.percentile(a1,70)
        if not m>100: continue
        ok=(bg<np.median(bg)+8*I.mad(bg))&np.isfinite(a1);P=e.period;d1=(T-e.mid_btjd+P/2)%P-P/2;h=max(e.hours,4)/24;d2=(T-e.mid_btjd-e.other_turn*P+P/2)%P-P/2 if e.other_turn==e.other_turn else np.full(len(T),99.)
        y=a1/m;out=ok&(abs(d1)>.62*h)&(abs(d2)>.62*h);z=np.full(len(T),np.nan)
        for s in np.split(np.flatnonzero(out),np.flatnonzero(np.diff(T[out])>.1)+1):
            if len(s)>20: z[s]=loc(T[s],y[s])
        k=np.isfinite(z)
        if k.sum()<250: continue
        s0=I.mad(z[k]);k&=abs(z)<5*s0;O.append((r,int(os.path.basename(fn).split('-')[0]),T[k],z[k],[(T[ok&(abs(d)<.36*h)],y[ok&(abs(d)<.36*h)]) for d in(d1,d2)],fn))
    return O
def star(a):
    r,S=a;S=sorted(S,key=lambda x:x[1]);W=[];A=0;n=0
    for _,s,T,z,E,fn in S: p=spec(T,z);A=A+p*p*len(T);n+=len(T)
    A=np.sqrt(A/n);md=np.array([np.median(A[abs(FR-f)<1.5]) for f in FR[::25]]);N=A/np.interp(FR,FR[::25],md);f0=[];M=N.copy()
    for _ in range(8):
        j=M.argmax()
        if M[j]<4.2: break
        f0.append((FR[j],N[j],A[j]*1e3));M[abs(FR-FR[j])<.09]=0
    if not f0: return None
    F=[f[0] for f in f0];amp=[];V={0:[],1:[]}
    for _,s,T,z,E,fn in S:
        tm=T.mean();D=lambda x:np.concatenate([[np.cos(2*np.pi*f*(x-tm)),np.sin(2*np.pi*f*(x-tm))] for f in F]).T
        # refine pitches within the sector, strongest first
        c=np.linalg.lstsq(D(T),z,rcond=None)[0];amp.append(np.hypot(c[0],c[1])*1e3)
        for j in(0,1):
            te,ye=E[j]
            for seg in np.split(np.arange(len(te)),np.flatnonzero(np.diff(te)>.5)+1):
                if len(seg)<14 or np.ptp(te[seg])<.25: continue
                x=te[seg];near=abs(T-x.mean())<5
                if near.sum()<80: continue
                cn=np.linalg.lstsq(D(T[near]),z[near],rcond=None)[0];w=D(x)@cn;dg=max(2,int(np.ptp(x)/.3));B=np.polynomial.legendre.legvander((x-x.mean())/np.ptp(x)*2,dg);Q=np.linalg.qr(B)[0];yy=ye[seg]-Q@(Q.T@ye[seg]);ww=w-Q@(Q.T@w);ss=ww@ww
                if ss<=0: continue
                b=ww@yy/ss;e=np.sqrt(max(((yy-b*ww)**2).sum()/(len(x)-dg-2),1e-12)/ss);V[j].append((b,max(e,.03)))
    def wm(v):
        if not v: return np.nan,np.nan
        v=np.array(v);w=1/v[:,1]**2;m=(v[:,0]*w).sum()/w.sum();return m,np.sqrt(1/w.sum()*max(1,((v[:,0]-m)**2*w).sum()/max(len(v)-1,1)))
    (v1,e1),(v2,e2)=wm(V[0]),wm(V[1]);o=t.loc[r[1:]];return dict(gaia_dr4=r[1:],G=o.g,period=o.period,kind=o.kind,depth=o.depth_ppt,other=o.other_ppt,hours=o.hours,ns=len(S),f=' '.join('%.3f'%x[0] for x in f0),sn=round(f0[0][1],1),ppt=round(f0[0][2],3),nw=len(f0),amp_lo=round(min(amp),3),in1=round(v1,2),e1=round(e1,2),n1=len(V[0]),in2=round(v2,2),e2=round(e2,2),n2=len(V[1]),known=o.already_here)
if __name__=='__main__':
    G=collections.defaultdict(list)
    for pl,l in(('plan.json','lc'),('plan1.json','lc1')):
        for j in json.load(open(C+pl)):
            fn=C+l+'/%d-%d-%d.npz'%tuple(j[3:6])
            if os.path.exists(fn): G[fn].append(j[0])
    with Pool(4) as p:
        D=collections.defaultdict(list)
        for v in p.imap_unordered(read,sorted(G.items(),key=lambda x:-len(x[1])),chunksize=2):
            for x in v: D[x[0]].append(x)
        pickle.dump(dict(D),open(sys.argv[2].replace('.csv','.pkl'),'wb'));O=[x for x in p.imap_unordered(star,list(D.items()),chunksize=4) if x]
    d=pd.DataFrame(O).sort_values('sn',ascending=False);d.to_csv(sys.argv[2],index=False);print(len(D),len(d))
