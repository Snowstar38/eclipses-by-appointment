"""Eclipse seasons of a switch_photodyn.py solution over centuries: when the pair's eclipses (deeper than 2 ppt) begin and end between two years.
Run: GAIA=1 python3 reviews/duet-findings/triples/long_seasons.py R2776 1700 2400 [solutions]   (each solution of the light, in parallel)"""
import os,sys,json,math,numpy as np
from multiprocessing import Pool
import switch_photodyn as S
A=S.A;r=sys.argv[1];y0,y1=float(sys.argv[2]),float(sys.argv[3]);jd=lambda y:(y-2000)*365.25+2451544.5-2457000;yr=lambda t:2000+(t+2457000-2451544.5)/365.25
def one(q):
    S.setup(r);x=np.array(q[1]);p=x.copy();x0,v0,m=A.state(p,False);n=[int((jd(y1)-A.T0R)/S.HH),int((A.T0R-jd(y0))/S.HH)];O=[]
    R=p[14:16]*A.RS;L=[1-p[17]-p[18],p[17]]
    for sg,N in zip((1,-1),n):
        X,V=A.track(x0,v0,m,sg*S.HH,N);d=X[:,1]-X[:,0];w=V[:,1]-V[:,0];u=(d[:,:2]*w[:,:2]).sum(1);k=np.where(np.sign(u[1:])*sg>np.sign(u[:-1])*sg)[0] if sg>0 else np.where((u[:-1]>0)&(u[1:]<=0))[0]
        # a sky-plane minimum between steps k and k+1: cubic between them
        for i in k:
            h=sg*S.HH;a=np.linspace(0,1,33)[:,None];P=(1-3*a*a+2*a**3)*d[i]+(a-2*a*a+a**3)*h*w[i]+(3*a*a-2*a**3)*d[i+1]+(a**3-a*a)*h*w[i+1];s=np.hypot(P[:,0],P[:,1]);j=s.argmin();f=1 if P[j,2]<0 else -1;b=0 if f>0 else 1;O.append((A.T0R+(i+a[j,0])*h,f,L[b]*A.lost(s[j]/R[b],R[1-b]/R[b])))
    O.sort();t=np.array([o[0] for o in O if o[2]>.002]);b=np.where(np.diff(t)>5*365)[0];se=[(yr(a),yr(z)) for a,z in zip(np.r_[t[0],t[b+1]],np.r_[t[b],t[-1]])];pk=[1e3*max(o[2] for o in O if a<=yr(o[0])<=z) for a,z in se];return q[0],x[5],S.tilt(x),se,pk
if __name__=='__main__':
    f=os.path.join(S.H,r.lower()+'-solutions.json');Q=json.load(open(f if os.path.exists(f) else f'{S.CDIR}/{r}-light.json'))[:int(sys.argv[4]) if len(sys.argv)>4 else 8]
    with Pool(4) as p:
        for c,P2,tl,se,pk in p.imap(one,Q): print('%s chi2 %.1f, outer period %.1f d, tilt %.1f: '%(r,c,P2,tl)+'; '.join('%.1f-%.1f (to %.0f ppt)'%(a,b,d) for (a,b),d in zip(se,pk)))
