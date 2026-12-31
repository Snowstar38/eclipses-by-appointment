"""Wrong clocks of ../../edge-on/eclipsers.csv put right: each eclipse timed with a trapezoid, the period that fits them all and leaves no watched window empty -> mend-output.txt.   python3 mend.py"""
from passes import *
def tt(S,c,w0,half=False):
    s=[k for k,v in S.items() if v[0][0]-.3<c<v[0][-1]+.3][0];t,y,ok=S[s];H_=1.3*w0+.35;i=ok&(abs(t-c)<H_);t,y=t[i],y[i];b=None
    def f(x,w,g): h=sum(np.clip((w/2-abs(t+k-x))/(g*w),0,1) for k in(-.007,0,.007))/3;A=np.c_[np.ones(len(t)),t-c,-h];q_=np.linalg.lstsq(A,y,rcond=None)[0];return ((y-A@q_)**2).sum(),q_[2]
    for x in np.arange(c-.25,c+.251,.02):
        for w in w0*np.arange(.5,1.7,.1):
            for g in(.1,.2,.3,.4,.5):
                z=f(x,w,g)
                if b is None or z[0]<b[0]: b=(z[0],x,w,g,z[1])
    for st in(.005,.001):
        for x in b[1]+np.arange(-6,7)*st:
            for w in b[2]*np.array([.94,.97,1,1.03,1.06]):
                for g in np.clip(b[3]+np.array([-.05,0,.05]),.03,.5):
                    z=f(x,w,g)
                    if z[0]<b[0]: b=(z[0],x,w,g,z[1])
    G=np.arange(-.02,.0201,.002);Q=np.array([f(b[1]+d,b[2],b[3])[0] for d in G]);p=np.polyfit(G,Q/(b[0]/(len(t)-6)),2);return s,b[1],1/np.sqrt(max(p[0],1)),b[4]*1e3,b[2]*24,len(t)
JOB={'317690273':(.5,(2216.46,3666.40,4310.83)),'301014606':(.18,(2450.56,2458.4,2462.32,2466.24,2470.18,3211.22,3215.14,3222.97,3226.89,3230.81)),'57053424':(.16,(2503.30,3250.36))}
if __name__=='__main__':
    L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a))
    for k,(w,E) in JOB.items():
        S=series('T'+k);R=[tt(S,c,w) for c in E];say('TIC',k);[say('   s%d BTJD %.4f +- %.4f  %.1f ppt %.2f h (%d points)'%r) for r in R];t=np.array([r[1] for r in R]);e=np.hypot([r[2] for r in R],.0007)
        T0,T1=min(v[0][0] for v in S.values()),max(v[0][-1] for v in S.values());d=np.median([r[3] for r in R]);C_=[]
        for P in sorted({(t[-1]-t[0])/n for n in range(1,1200) if (t[-1]-t[0])/n>1.5}):
            for sub in((t,e),):
                n=np.round((t-t[0])/P);A=np.c_[np.ones(len(t)),n];co=np.linalg.lstsq(A/e[:,None],t/e,rcond=None)[0];x2=(((t-A@co)/np.maximum(e,.002))**2).sum()
                if x2>25*len(t): continue
                m=[z for z in(depth(S,co[0]+j*co[1],np.median([r[4] for r in R])) for j in range(int((T0-t[0])/P)-1,int((T1-t[0])/P)+2)) if z];em=sum(z[1]<.3*d for z in m);C_.append((em,x2,co[1],co[0],len(m)))
        C_.sort();[say('   P %.5f epoch %.4f: %d watched windows, %d empty, chi2 %.1f for %d'%(c[2],c[3],c[4],c[0],c[1],len(t)-2)) for c in C_[:6]]
    open(H+'mend-output.txt','w').write('\n'.join(L)+'\n')
