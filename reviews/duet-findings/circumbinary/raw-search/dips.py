"""Dips of 3-20 h in every catalogue star's raw light, its own main eclipse cut and its folded light taken off, each placed on the pixels -> ~/.cache/duet-newlight/dips.csv, dips1.csv.
python3 dips.py                          sectors 99-111 (1 min)
LC=lc1 OUT=dips1.csv python3 dips.py      sectors 1-98 (8 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,warnings,numpy as np,pandas as pd
from multiprocessing import Pool
warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../';C=os.path.expanduser(os.environ.get('LIGHT','~/.cache/duet-newlight/'))
sys.path[:0]=[R+'triples/tipping',R+'ffi-pixels',R+'novelty'];import cut as lk
q=pd.read_csv(os.path.expanduser(os.environ.get('ROWS','~/.cache/duet-changers/rows.csv')),low_memory=False).drop_duplicates('row_id').set_index('row_id')
LC,OUT=os.environ.get('LC','lc'),os.environ.get('OUT','dips.csv')
W=tuple(int(x) for x in os.environ.get('BOXES','3,5,8,12,20').split(','))
yy,xx=np.mgrid[:7,:7]
def light(f,xy):
    r=np.hypot(xx-xy[0],yy-xy[1]);m=np.median(f,2);far=(r>2.7)&(m<=np.percentile(m[r>2.7],35));bg=np.median(f[far],0);g=f-bg;return g[r<=1.6].sum(0),g[r<=2.6].sum(0),bg,g
def rmed(t,y,ok,win):
    o=np.full(len(t),np.nan);T,Y=t[ok],y[ok];a=np.searchsorted(T,t-win/2);b=np.searchsorted(T,t+win/2)
    k=np.r_[np.arange(0,len(t),4),len(t)-1]
    for i in k:
        if b[i]-a[i]>=8: o[i]=np.median(Y[a[i]:b[i]])
    e=k[np.isfinite(o[k])]
    if len(e)<2: return o
    z=np.interp(t,t[e],o[e]);z[(b-a)<8]=np.nan;return z
def fold(t,P,T0,ph=0.): return ((t-T0)/P-ph+.5)%1-.5
def clean(t,y,bg,P,T0,D):
    """own light out: folded median where the pair turns often enough, eclipses cut otherwise"""
    m=np.abs(fold(t,P,T0))*P<max(.75*D,.09);sp=(t[-1]-t[0])/P;good=(bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+20)
    if sp>4.5:
        z=y/rmed(t,y,good&~m,2.5);k=((fold(t,P,T0)+.5)*P/min(.035*P,.12)).astype(int)if P>1.2 else ((fold(t,P,T0)+.5)*30).astype(int)
        md=np.ones(len(t));
        for v in np.unique(k):
            i=k==v;g=i&good
            if g.sum()>3: md[i]=np.nanmedian(z[g])
            else: m[i]|=True
        md[~np.isfinite(md)|(md<.2)]=1;y=y/md
        if P<1.2: m[:]=False
    return y,good&~m
def dips(t,y,ok,sign=1):
    O=[];b=rmed(t,y,ok,2.6);r=(y/b-1)*1e3*sign;o=ok&np.isfinite(r);T,Y=t[o],r[o]
    if len(T)<250: return O
    cs=np.r_[0,np.cumsum(Y)];g=np.diff(t)>.3;ed=np.r_[t[0],t[1:][g],t[:-1][g],t[-1]];dist=np.abs(T[:,None]-ed[None]).min(1);B=[]
    for w in W:
        h=w/48;i=np.searchsorted(T,T-h);j=np.searchsorted(T,T+h,'right');l=np.searchsorted(T,T-2*h-.2);rr=np.searchsorted(T,T+2*h+.2,'right');n=j-i;nl=i-l;nr=rr-j;u=(n>=1.3*w)&(nl>=5)&(nr>=5)&(dist>.25+h/2)
        if u.sum()<80: continue
        mu=(cs[j]-cs[i])/np.maximum(n,1);a=(cs[i]-cs[l])/np.maximum(nl,1);c=(cs[rr]-cs[j])/np.maximum(nr,1);z=mu-.5*(a+c);sd=1.4826*np.median(abs(z[u]-np.median(z[u])));B.append((w,np.where(u,np.minimum(a,c)-mu,-99)/max(sd,.05),max(sd,.05)))
    tk=[]
    for _ in range(4):
        best=None
        for w,s,sd in B:
            for c,h in tk: s=np.where(abs(T-c)<h+w/48,-99,s)
            k=s.argmax()
            if s[k]>5.5 and(best is None or s[k]>best[0]): best=(s[k],T[k],w,s[k]*sd)
        if not best: break
        O.append(best);tk.append((best[1],best[2]/48+.15))
    return O
def place(t,g,tc,w,ok,xy):
    h=w/48;i=(abs(t-tc)<.7*h)&ok;o=(abs(t-tc)>1.25*h)&(abs(t-tc)<2.5*h+.15)&ok
    if i.sum()<2 or o.sum()<4: return (np.nan,)*4
    b=g[:,:,o].mean(2);D=b-g[:,:,i].mean(2);r=np.hypot(xx-xy[0],yy-xy[1]);p=np.array(xy,float)
    for _ in range(8):
        k=np.exp(-((xx-p[0])**2+(yy-p[1])**2)/(2*1.1**2))*np.clip(D,0,None);s=k.sum()
        if s<=0: return (np.nan,)*4
        p=np.array([(k*xx).sum()/s,(k*yy).sum()/s])*1.0
    nb=D[r>2.5];return p[0]-xy[0],p[1]-xy[1],D[r<1.6].sum()/b[r<1.6].sum()*1e3,D[r<1.6].max()/(1.48*np.median(abs(nb-np.median(nb)))+1e-9)
def one(fn):
    Z=np.load(fn);s,c,k=map(int,os.path.basename(fn)[:-4].split('-'));O=[];t0=Z['t'];cr=Z['cr'];L=0
    for r in Z.files:
        if '|' in r or r in('t','cr'): continue
        a=q.loc[r];xy=Z[r+'|xy'];f=Z[r].astype(float);y1,y2,bg,g=light(f,xy);t=t0+lk.delay(t0,a.ra_deg,a.dec_deg)-lk.delay(t0,*cr);L+=1
        if not np.median(y1)>50: continue
        D=(a['T14'] if a['T14']==a['T14'] else 3.*max(a.Puse,.3)**(1/3))/24;D=min(D,.15*a.Puse) if a.Puse>1 else D
        y,ok=clean(t,y1/np.median(y1),bg,a.Puse,a['T0'],D);z,ok2=clean(t,y2/np.median(y2),bg,a.Puse,a['T0'],D)
        for sg in(1,-1):
            for sn,tc,w,d in dips(t,y,ok,sg):
                h=w/48;i=(abs(t-tc)<h)&ok;u=(abs(t-tc)>1.2*h)&(abs(t-tc)<2.4*h+.2)&ok;e2=1e3*(np.median(z[u])-np.mean(z[i]))*sg if i.any() and u.any() else np.nan;sb=(np.mean(bg[i])-np.median(bg[u]))/np.median(y1)*8*1e3 if i.any() and u.any() else np.nan
                own=[1e3*(np.median(y[(abs(t-tc-n*a.Puse)>1.2*h)&(abs(t-tc-n*a.Puse)<2.4*h+.2)&ok])-np.mean(y[(abs(t-tc-n*a.Puse)<h)&ok]))*sg for n in range(-60,61) if n and t[0]+h<tc+n*a.Puse<t[-1]-h and ((abs(t-tc-n*a.Puse)<h)&ok).sum()>1.2*w] if a.Puse>1.2 else []
                own=np.array(own);own=own[np.isfinite(own)];pl=place(t,g,tc,w,ok,xy) if sg==1 else (np.nan,)*4
                O.append((r,s,c,k,sg,round(sn,1),round(tc,3),w,round(d,2),round(e2,2),round(sb,2),round(((tc-a['T0'])/a.Puse)%1,4),len(own),int((own>.45*d).sum()),*np.round(pl,3)))
    return O,L
if __name__=='__main__':
    F=sorted(glob.glob(C+LC+'/*.npz'),key=os.path.getsize)[::-1];F=[f for f in F if 'tmp' not in f]
    with Pool(int(os.environ.get('NP',4))) as p: X=p.map(one,F,chunksize=1)
    d=pd.DataFrame([x for v,_ in X for x in v],columns='row s cam ccd sign sn t h ppt ppt26 bgppt phase cover rep dx dy pxppt pxsn'.split())
    d['near']=0
    for _,g in d[d.sign==1].groupby(['s','cam']): d.loc[g.index,'near']=[(abs(g.t.values-t)<.2).sum()-1 for t in g.t]
    d['tot']=d.s.map(lambda s:0);d.to_csv(C+OUT,index=False);print(len(F),sum(n for _,n in X),d.sign.value_counts().to_dict(),d.row.nunique())
