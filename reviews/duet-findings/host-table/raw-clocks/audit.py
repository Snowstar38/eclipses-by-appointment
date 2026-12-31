"""Main eclipses that should be there and are not: every predicted window of every row, in raw light -> ~/.cache/duet-newlight/audit.csv.   python3 audit.py (3 min; light first: circumbinary/raw-search/light.py)"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../../circumbinary/raw-search')
from dips import *
import collections
def depth(t,y,ok,c,D):
    best=(-9,0);e=9
    for d in np.arange(-.3,.301,.05) if D>.08 else np.arange(-.15,.151,.03):
        i=ok&(abs(t-c-d)<max(.3*D,.022));o=ok&(abs(t-c-d)>.75*D+.03)&(abs(t-c-d)<1.6*D+.25)
        l=(o&(t<c+d)).sum();r=(o&(t>c+d)).sum()
        if i.sum()<2 or min(l,r)<4: continue
        v=1e3*(.5*(np.median(y[o&(t<c+d)])+np.median(y[o&(t>c+d)]))-np.median(y[i]))
        if v>best[0]: best=(v,d)
    i=ok&(abs(t-c)<1.2*D+.25);cov=(ok&(abs(t-c)<.5*D+.1)).sum()/max((D+.2)/np.median(np.diff(t)),1)
    return best+(cov,)
def one2(fn):
    Z=np.load(fn);s=int(os.path.basename(fn).split('-')[0]);O=[];t0=Z['t'];cr=Z['cr']
    for r in Z.files:
        if '|' in r or r in('t','cr'): continue
        a=q.loc[r]
        if not(a.Puse>1.5) : continue
        y1,y2,bg,g=light(Z[r].astype(float),Z[r+'|xy']);m=np.median(y1)
        if not m>50: continue
        t=t0+lk.delay(t0,a.ra_deg,a.dec_deg)-lk.delay(t0,*cr);y=y1/m;ok=(bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+20);D=min((a['T14'] if a['T14']==a['T14'] else 4)/24,.2*a.Puse);sg=1e3*1.48*np.median(abs(np.diff(y[ok],2)))/6**.5
        for n in range(int((t[0]-a['T0'])/a.Puse),int((t[-1]-a['T0'])/a.Puse)+2):
            c=a['T0']+n*a.Puse
            if t[0]+.5<c<t[-1]-.5:
                v,d,cov=depth(t,y,ok,c,D)
                if v>-9 and cov>.8: O.append((r,s,n,round(v,2),round(d,2),round(sg,2)))
    return O
if __name__=='__main__':
    F=sorted(glob.glob(C+'lc/*.npz')+glob.glob(C+'lc1/*.npz'),key=os.path.getsize)[::-1]
    with Pool(4) as p: X=[x for v in p.imap_unordered(one2,F,chunksize=2) for x in v]
    pd.DataFrame(X,columns='row s n ppt shift noise'.split()).to_csv(C+'audit.csv',index=False);print(len(X))
