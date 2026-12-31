"""The period on which all the raw light agrees, for every row whose tabled clock misses main eclipses or drifts by 2.4 h between sectors (audit.py).
A clock is scored by the depth in every window it names, seen or missing, over all periods from a third to six times the tabled one.
python3 mend.py light (5 s)   python3 mend.py fit (2 min; needs gcc)   then clocks.py"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../../circumbinary/raw-search')
from dips import *
import pickle,json,ctypes,collections
K=os.path.dirname(os.path.abspath(__file__))+'/';so=C+'score.so'
if not os.path.exists(so): os.system(f'gcc -O3 -ffast-math -fno-finite-math-only -shared -fPIC {K}score.c -o {so} -lm')
LB=ctypes.CDLL(so);dd=ctypes.c_double;ii=ctypes.c_int;vv=ctypes.c_void_p;LB.score.restype=dd;LB.score.argtypes=[vv,vv,ii,dd,dd,dd,dd,vv,vv];LB.scan.argtypes=[vv,vv,ii,dd,dd,dd,ii,dd,dd,vv]
FULL=False
def grab(a):
    fn,rows=a;Z=np.load(fn);s=int(os.path.basename(fn).split('-')[0]);O=[];t0=Z['t'];cr=Z['cr']
    for r in rows:
        if r not in Z.files: continue
        b=q.loc[r];y1,y2,bg,g=light(Z[r].astype(float),Z[r+'|xy']);m=np.median(y1)
        if m<30: continue
        t=t0+lk.delay(t0,b.ra_deg,b.dec_deg)-lk.delay(t0,*cr);ok=(bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+20);O.append((r,s,t,y1/m,ok))
    return O
def level(t,y,ok,D):   # own dips out of the running level by two rounds of clipping
    k=ok.copy();win=max(1.4,6*D)
    for _ in range(3):
        b=rmed(t,y,k,win);r=y/b-1;s=1.48*np.nanmedian(abs(r[k]-np.nanmedian(r[k])));n=ok&(r>-3.5*s)&(r<5*s)
        n&=np.isfinite(r);k=n
    return 1e3*r,ok&np.isfinite(r)&(np.abs(r)<1),1e3*s
def solve(a):
    r,L=a;b=q.loc[r];P0=b.Puse;D=min((b['T14'] if b['T14']==b['T14'] else 4)/24,.2*P0);h=max(.3*D,.022);T=[];X=[];N=[]
    for s,t,y,ok in L:
        z,g,sg=level(t,y,ok,D)
        if g.sum()<100: continue
        T.append(t[g]);X.append(-z[g]);N.append(np.full(g.sum(),sg))
    if not T: return None
    T,X,N=map(np.concatenate,(T,X,N));i=np.argsort(T);T,X,N=T[i],X[i],N[i];cs=np.r_[0,np.cumsum(X)];cn=np.r_[0,np.cumsum(N)];full=2*h*48
    def box(c):
        i=np.searchsorted(T,c-h);j=np.searchsorted(T,c+h);n=j-i;g=n>=.6*full;m=np.maximum(n,1);return np.where(g,(cs[j]-cs[i])/m,np.nan),np.where(g,(cn[j]-cn[i])/m/np.sqrt(m),np.nan)
    # anchor: the deepest well-seen boxes near the tabled clock
    n=np.arange(int((T[0]-b['T0'])/P0)-1,int((T[-1]-b['T0'])/P0)+2);best=[]
    for d in np.arange(-.12,.121,.02): v,e=box(b['T0']+n*P0+d);best.append(v)
    V=np.array(best);V=np.where(np.isfinite(V),V,-9);kd=V.argmax(0);v=V.max(0);u=v>-9
    if u.sum()<2: return None
    ref=np.percentile(v[u],75);o=np.argsort(abs(v-ref));anc=[b['T0']+n[k]*P0+(-.12+.02*kd[k]) for k in o[:3] if u[k]]
    # recentre anchors
    A=[]
    for c in anc:
        g=np.arange(-.12,.121,.01);w=box(c+g)[0];w=np.where(np.isfinite(w),w,-9);pk=g[w>.9*w.max()].mean();A.append(c+pk)
    span=T[-1]-T[0];t0=T[0]-.5;m=int((span+1)*100);Gd=t0+np.arange(m)*.01;V,Er=(np.ascontiguousarray(z,np.float32) for z in box(Gd));vp,ep=V.ctypes.data,Er.ctypes.data
    def score(P,c): a,b=ctypes.c_int(),ctypes.c_int();x=LB.score(vp,ep,m,t0,P,c,ref,ctypes.byref(a),ctypes.byref(b));return x,a.value,b.value
    f0,f1=1/max(min(6*P0,150),2.2*P0),1/max(P0*.32,.9);df=.3*h/span;nf=int((f1-f0)/df);R=[]
    for c in A[:3]:
        Sx=np.empty(nf,np.float32);LB.scan(vp,ep,m,t0,f0,df,nf,c,ref,Sx.ctypes.data)
        for j in np.argsort(-Sx)[:40]:
            P=1/(f0+j*df);z=max((score(1/(f0+(j+d)*df),c+e)+(1/(f0+(j+d)*df),c+e) for d in np.arange(-1,1.01,.2) for e in(-.02,-.01,0,.01,.02)));R.append((z[0],z[3],z[4],z[1],z[2]))
    base=max(score(P0,c) for c in A+[b['T0']]);R=sorted(R,reverse=True);top=R[0]
    alt=next((x for x in R if abs(x[1]/top[1]-1)>3e-3 and x[0]>0),None)
    if FULL:
        O=[]
        for x in R:
            if x[0]>.3*top[0] and all(abs(1/x[1]-1/y[1])*span>.6 for y in O): O.append(x)
            if len(O)>=10: break
        return r,P0,ref,D,base,O
    return r,P0,round(ref,1),base[0],f'{base[1]}/{base[2]}',top[0],round(top[1],5),round(top[2],3),f'{top[3]}/{top[4]}',None if alt is None else (round(alt[0]),round(alt[1],4),f'{alt[3]}/{alt[4]}'),round(top[1]/P0,4),len(L)
if __name__=='__main__':
    if sys.argv[1]=='light':
        d=pd.read_csv(C+'audit.csv');g=d.groupby('row').ppt.quantile(.75);d['ref']=d.row.map(g);nz=d.groupby('row').noise.median();e=d[(d.ref>=6)&(d.ref>8*d.row.map(nz))]
        miss=e[(e.ppt<.3*e.ref)&(e.ppt<e.ref-6*e.noise)].groupby('row').size();late=d[(d.ppt>.6*d.ref)&(d.ppt>10*d.noise)&(d.ref>6)].groupby(['row','s'])['shift'].median().abs().groupby('row').max()
        rows=set(miss.index)|set(late.index[late>=.099]);F=glob.glob(C+'lc/*.npz')+glob.glob(C+'lc1/*.npz')
        J=json.load(open(C+'plan.json'))+json.load(open(C+'plan1.json'));w=collections.defaultdict(list) if 'collections' in globals() else {}
        for j in J:
            if j[0] in rows: w.setdefault(f'{j[3]}-{j[4]}-{j[5]}',[]).append(j[0])
        A=[(f,w[os.path.basename(f)[:-4]]) for f in F if os.path.basename(f)[:-4] in w]
        with Pool(4) as p: X=[x for v in p.imap_unordered(grab,A,chunksize=4) for x in v]
        L={}
        for r,s,*z in sorted(X,key=lambda x:x[1]): L.setdefault(r,[]).append((s,*z))
        pickle.dump(L,open(C+'mend.pkl','wb'));print(len(L),sum(map(len,L.values())))
    else:
        L=pickle.load(open(C+'mend.pkl','rb'));K=[(r,L[r]) for r in (sys.argv[2:] or L)]
        with Pool(4) as p: R=[x for x in p.imap_unordered(solve,K,chunksize=1) if x]
        d=pd.DataFrame(R,columns='row P0 ref s0 hit0 s1 P1 T1 hit1 alt ratio sectors'.split());d['gain']=d.s1-d.s0;d.to_csv(C+'mend.csv',index=False);pd.set_option('display.width',230,'display.max_rows',400,'display.max_colwidth',40);print(d.sort_values('gain',ascending=False).round(1).to_string(index=False) if len(d)<60 else len(d))
