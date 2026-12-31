"""One eclipse or dip timed in the raw light with a free trapezoid.   python3 events.py ROW LENGTH_H BTJD [BTJD ...]"""
from dips import *;import json
def find(r,s):
    for fn in glob.glob(f'{C}{'lc' if s>98 else 'lc1'}/{s}-*.npz'):
        Z=np.load(fn)
        if r in Z.files: return Z
def get(r,s):
    Z=find(r,s);a=q.loc[r];xy=Z[r+'|xy'];y1,y2,bg,g=light(Z[r].astype(float),xy);t0=Z['t'];cr=Z['cr'];return t0+lk.delay(t0,a.ra_deg,a.dec_deg)-lk.delay(t0,*cr),y1/np.median(y1),y2/np.median(y2),bg/np.median(y1),g,xy,a

def series(r):
    J=json.load(open(C+'plan.json'))+json.load(open(C+'plan1.json'));O={}
    for s in sorted(j[3] for j in J if j[0]==r):
        t,y1,y2,b,g,xy,a=get(r,s);O[s]=(t,y1,(b<np.median(b)+8*1.48*np.median(abs(b-np.median(b)))+.2))
    return O
def tt(t,y,ok,c,w0,H=None,srch=.3):   # trapezoid with free width, slope, depth; c centre
    H=H or 1.6*w0+.25;i=ok&(abs(t-c)<H+srch);t,y=t[i],y[i];R=[]
    if len(t)<25: return None
    for x in np.arange(-srch,srch+.001,.01):
        for w in w0*np.array([.7,.85,1,1.15,1.3]):
            for g in(.15,.3,.5):
                h=sum(np.clip((w/2-abs(t+k-c-x))/(g*w),0,1) for k in(-.007,0,.007))/3;A=np.c_[np.ones(len(t)),t-c,(t-c)**2,-h];q=np.linalg.lstsq(A,y,rcond=None)[0];R.append((((y-A@q)**2).sum(),x,w,g,q[3]*1e3))
    b=min(R);x0=b[1];G=np.arange(-.02,.0201,.001);Q=[]
    for d in G:
        h=sum(np.clip((b[2]/2-abs(t+k-c-x0-d))/(b[3]*b[2]),0,1) for k in(-.007,0,.007))/3;A=np.c_[np.ones(len(t)),t-c,(t-c)**2,-h];q=np.linalg.lstsq(A,y,rcond=None)[0];Q.append(((y-A@q)**2).sum())
    Q=np.array(Q);k=Q.argmin();s2=Q[k]/(len(t)-7);p=np.polyfit(G,Q/s2,2);return c+x0+G[k],1/np.sqrt(max(p[0],1e-9)),b[4],b[2]*24,len(t)
if __name__=='__main__':
    r=sys.argv[1];w0=float(sys.argv[2])/24;S=series(r)
    for a in sys.argv[3:]:
        c=float(a);s=[k for k,v in S.items() if v[0][0]<c<v[0][-1]]
        if not s: continue
        z=tt(*S[s[0]],c,w0);print(s[0],a,'none' if z is None else 'BTJD %.4f +- %.4f  %.1f ppt %.1f h (%d)'%z)
