"""Single extra dips in the light of catalogue stars: events outside both of the row's own eclipses, as a third star crossing the pair would make.
The QLP sectors of second-eclipsers/search.py (up to four a row, 30-min bins, own eclipses and rows with a known second signal cut out), a running median of 2 d taken off,
and boxes of 2, 4, 8 and 16 h; A dip that comes back at the same orbital phase in any other cycle is an eclipse the table lacks: its phase is cut out too and the search repeated. The noise is the scatter of the same box's means over the sector, so spots and pulsations raise it. Upward boxes are scored the same way and are the null.
Kept: dips over 9 times that scatter and twice the sector's strongest rise, with light on both sides, at a phase the light covers in at least one other cycle, whose time is shared by fewer than 3 other stars of the same sector within 0.15 d.  Writes events.csv.
Run from the repository root:  python3 reviews/duet-findings/triples/extra-dips/search.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,re,collections,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));SE=os.path.join(H,'..','..','second-eclipsers');sys.path.insert(0,SE);import search as S
def scan(t,f,m,wide):
    """The strongest dip and rise of one sector outside the mask."""
    y=(f/S.rmed(t,f,~m,2.)-1)*1e3;ok=~m&np.isfinite(y);g=np.diff(t)>.25;edge=np.r_[t[0],t[1:][g],t[:-1][g],t[-1]];tt,yy,ww=t[ok],y[ok],wide[ok]
    if len(tt)<300: return None
    cs=np.r_[0,np.cumsum(yy)];best=None;up=0;dist=np.min(np.abs(tt[:,None]-edge[None]),1)
    for w in(2,4,8,16):
        hw=w/48;i=np.searchsorted(tt,tt-hw);j=np.searchsorted(tt,tt+hw,'right');n=j-i;l=np.searchsorted(tt,tt-2*hw-.25);r=np.searchsorted(tt,tt+2*hw+.25,'right');nl=i-l;nr=r-j;good=(n>=1.5*w)&(nl>=4)&(nr>=4)
        if good.sum()<100: continue
        mean=(cs[j]-cs[i])/np.maximum(n,1);sl=(cs[i]-cs[l])/np.maximum(nl,1);sr=(cs[r]-cs[j])/np.maximum(nr,1);z=mean-.5*(sl+sr);sd=1.4826*np.median(np.abs(z[good]-np.median(z[good])));good&=(dist>hw+.35)&~ww
        if good.sum()<50 or sd<=0: continue
        lo=mean-np.minimum(sl,sr);hi=mean-np.maximum(sl,sr);sn=np.where(good,-lo/sd,-9);up=max(up,np.where(good,hi/sd,-9).max());k=np.argmax(sn)
        if best is None or sn[k]>best[0]: best=(sn[k],tt[k],w,-lo[k],sd)
    return None if best is None else (*best,up)
def at(t,f,c,w):
    """Depth (ppt) of a box of width w hours at time c, or nan where the light does not cover it."""
    hw=w/48;i=np.abs(t-c)<hw;l=(t<c-hw)&(t>c-2*hw-.25);r=(t>c+hw)&(t<c+2*hw+.25);return np.nan if i.sum()<1.4*w or l.sum()<4 or r.sum()<4 else 1e3*(.5*(np.median(f[l])+np.median(f[r]))-np.mean(f[i]))
def one(a):
    tic,secs,own=a;P,T0,du,ps=own;D=[(s,t,f) for s,t,f in S.load(tic,secs)];h=(du if du==du else np.clip(3.2*P**(1/3),3,16))/24;h=min(h,.2*P);ph=lambda t,q:np.abs(((t-T0)/P-q+.5)%1-.5)*P;M=[S.mask(t,*own) for _,t,_ in D];W=[(ph(t,0)<h)|(ph(t,ps if ps==ps else .5)<1.3*h) for _,t,_ in D];O=[];Q=[]
    for it in range(6):
        B=[(scan(t,f,m,w),k) for k,((s,t,f),m,w) in enumerate(zip(D,M,W))];B=[(b,k) for b,k in B if b is not None and b[0]>7]
        if not B: break
        b,k=max(B,key=lambda x:x[0][0]);c=b[1];o=[]
        for s,t,f in D:       # the same phase in every other cycle the light covers
            for n in range(int(np.ceil((t[0]-c)/P)),int(np.floor((t[-1]-c)/P))+1):
                if n: o.append(at(t,f,c+n*P,b[2]))
        o=np.array(o,float);o=o[np.isfinite(o)];q=((c-T0)/P)%1;rep=int((o>.4*b[3]).sum())
        if rep==0 or b[2]/24>.3*P: O.append((tic,D[k][0],*b[:5],q,b[5],len(o),rep,np.max(o) if len(o) else np.nan))
        x=.5*b[2]/24+.12
        for j,(s,t,f) in enumerate(D): z=(ph(t,q)<x) if rep else (np.abs(t-c)<x);M[j]=M[j]|z;W[j]=W[j]|(ph(t,q)<2*x if rep else np.abs(t-c)<2*x)
    return O
if __name__=='__main__':
    E=S.ephem();F=collections.defaultdict(list)
    for p in glob.glob(S.qlp.CACHE+'/*_v0*.fits'):
        a=os.path.basename(p).split('_');F[int(a[0])].append(int(a[1])) if int(a[1]) not in F[int(a[0])] else None
    ex=set(pd.read_csv(os.path.join(SE,'second-signals.csv')).tic);J=[(k,sorted(v),E[k]) for k,v in F.items() if k in E and k not in ex and v]
    with Pool(4) as p: R=[x for r in p.imap_unordered(one,J,chunksize=20) for x in r]
    d=pd.DataFrame(R,columns='tic sector sn time width_h depth_ppt noise_ppt phase rise_sn covered repeats other_max_ppt'.split());names=S.C.reset_index().drop_duplicates('tic').set_index('tic').row_id;d.insert(0,'row_id',d.tic.map(names))
    print(len(J),'rows,',len(d),' strongest dip over 9:',(d.sn>9).sum(),', strongest rise over 9:',(d.rise_sn>9).sum())
    big=d;d['shared']=[((big.sector==s)&(np.abs(big.time-t)<.15)&(big.tic!=c)).sum() for s,t,c in zip(d.sector,d.time,d.tic)]
    k=d[(d.sn>9)&(d.sn>2*d.rise_sn)&(d.shared<3)&(d.covered>=1)].sort_values('sn',ascending=False).round(4);k.to_csv(os.path.join(H,'events.csv'),index=False);print(len(k),'kept');print(k.head(90).to_string(index=False))
