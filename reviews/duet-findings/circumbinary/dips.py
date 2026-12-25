"""Single dips outside the binary's own eclipses, in every QLP sector (cache of fetch.py): the search for planets that circle both stars.
Per star-sector: own eclipses (and any second signal on record) cut out, a running median of 2 d taken off, boxes of 2, 4, 8, 12 and 20 h measured against the light on both sides, the noise being the scatter of the same boxes over the sector; up to four dips and four rises (the null) over 5.5 times it.
A dip that comes back at its own phase of the binary in another cycle is an eclipse, not a planet: its phase is dropped.  Writes dips.csv.
Run from the repository root:  python3 reviews/duet-findings/circumbinary/dips.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,pickle,collections,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));SE=os.path.join(H,'..','second-eclipsers');sys.path.insert(0,SE);import search as S
CACHE=os.path.expanduser('~/.cache/duet-cbp');W=(2,4,8,12,20);E=S.ephem();LIM=5.5
def own(P,T0,du,ps):
    h=(du if du==du else np.clip(3.2*P**(1/3),3,16))/24;return min(h,.15*P)
def mask(t,P,T0,du,ps):
    h=own(P,T0,du,ps);ph=lambda q:np.abs(((t-T0)/P-q+.5)%1-.5)*P
    return (ph(0)<.7*h)|(ph(ps if ps==ps else .5)<(.9 if ps==ps else 1.3)*h)
def boxes(t,f,m,win=2.):
    """For every box width: centre times, depth against both sides (ppt, dips positive), depth against the nearer side in level (the cautious one), scatter, usable flag."""
    y=(f/S.rmed(t,f,~m,win)-1)*1e3;ok=~m&np.isfinite(y);tt,yy=t[ok],y[ok]
    if len(tt)<300: return None
    g=np.diff(t)>.25;edge=np.r_[t[0],t[1:][g],t[:-1][g],t[-1]];dist=np.min(np.abs(tt[:,None]-edge[None]),1);cs=np.r_[0,np.cumsum(yy)];O=[]
    for w in W:
        hw=w/48;i=np.searchsorted(tt,tt-hw);j=np.searchsorted(tt,tt+hw,'right');n=j-i;l=np.searchsorted(tt,tt-2*hw-.25);r=np.searchsorted(tt,tt+2*hw+.25,'right');nl=i-l;nr=r-j;good=(n>=1.5*w)&(nl>=4)&(nr>=4)&(dist>.3)
        if good.sum()<80: continue
        mu=(cs[j]-cs[i])/np.maximum(n,1);a=(cs[i]-cs[l])/np.maximum(nl,1);b=(cs[r]-cs[j])/np.maximum(nr,1);z=mu-.5*(a+b);sd=1.4826*np.median(np.abs(z[good]-np.median(z[good])))
        if sd<=0: continue
        O.append((w,tt,np.where(good,np.minimum(a,b)-mu,-99),np.where(good,mu-np.maximum(a,b),-99),sd))
    return O or None
def peaks(B,k,n=4):
    out=[];taken=[]
    for _ in range(n):
        best=None
        for w,tt,dn,up,sd in B:
            s=(dn if k==0 else up)/sd
            for c,h in taken: s=np.where(np.abs(tt-c)<h+w/48,-99,s)
            q=s.argmax()
            if s[q]>LIM and (best is None or s[q]>best[0]): best=(s[q],tt[q],w,s[q]*sd,sd)
        if best is None: break
        out.append(best);taken.append((best[1],best[2]/48+.15))
    return out
def at(t,f,c,w):
    hw=w/48;i=np.abs(t-c)<hw;l=(t<c-hw)&(t>c-2*hw-.25);r=(t>c+hw)&(t<c+2*hw+.25);return np.nan if i.sum()<1.4*w or l.sum()<4 or r.sum()<4 else 1e3*(.5*(np.median(f[l])+np.median(f[r]))-np.mean(f[i]))
def one(a):
    tic,D,(P,T0,du,ps)=a;O=[]
    for s,t,c in D:
        f=c['F'].astype(float);B=boxes(t,f,mask(t,P,T0,du,ps))
        if B is None: continue
        for k in(0,1):
            for sn,tc,w,dep,sd in peaks(B,k):
                q=((tc-T0)/P)%1;o=[at(t2,c2['F'].astype(float),tc+n*P,w) for s2,t2,c2 in D for n in range(int(np.ceil((t2[0]-tc)/P)),int(np.floor((t2[-1]-tc)/P))+1) if n] if k==0 else []
                o=np.array(o,float);o=o[np.isfinite(o)];i=np.abs(t-tc)<w/48;x=(np.abs(t-tc)>w/48)&(np.abs(t-tc)<w/24+.25);r={}
                for n in('KSPSAP_FLUX_SML','KSPSAP_FLUX_LAG'): r[n[-3:].lower()]=1e3*(np.median(c[n][x])-np.mean(c[n][i])) if n in c else np.nan
                for n in('SAP_X','SAP_Y','SAP_BKG'):
                    if n in c: v=c[n]; r['d'+n[4:].lower()]=(np.mean(v[i])-np.median(v[x]))/(1.4826*np.median(np.abs(v-np.median(v)))+1e-9)
                O.append(dict(kind='dip' if k==0 else 'rise',tic=tic,sector=s,sn=sn,time=tc,width_h=w,depth_ppt=dep,noise_ppt=sd,phase=q,covered=len(o),repeats=int((o>.4*dep).sum()),other_med_ppt=np.median(o) if len(o) else np.nan,**r))
    return O
def data():
    DD=collections.defaultdict(list)
    for p in glob.glob(CACHE+'/*.pkl'):
        for tic,s,t,c in pickle.load(open(p,'rb')): DD[tic].append((s,t,c))
    return {k:sorted(v,key=lambda x:x[0]) for k,v in DD.items() if k in E}
if __name__=='__main__':
    ex=set(pd.read_csv(os.path.join(SE,'second-signals.csv')).tic);J=[(k,v,E[k]) for k,v in data().items() if k not in ex];J.sort(key=lambda j:-len(j[1]))
    with Pool(4) as p: R=[x for r in p.imap_unordered(one,J,chunksize=4) for x in r]
    d=pd.DataFrame(R);d.insert(0,'row_id',d.tic.map(S.C.reset_index().drop_duplicates('tic').set_index('tic').row_id));d['shared']=0
    for (s,k),g in d.groupby(['sector','kind']):
        T,C=g.time.values,g.tic.values;d.loc[g.index,'shared']=[(np.abs(T-t)<.2).sum()-(C[np.abs(T-t)<.2]==c).sum() for t,c in zip(T,C)]
    d.round(4).to_csv(os.path.join(H,'dips-raw.csv.gz'),index=False);print(len(J),'rows,',sum(len(j[1]) for j in J),'star-sectors,',d.kind.value_counts().to_dict())
