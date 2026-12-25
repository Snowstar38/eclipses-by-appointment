"""Single-eclipse red dwarfs in clusters from the 2-min search: is the orbit P with a dark companion, or 2P with twins?  The eclipse's length decides: two spheres on a circular orbit at each period give (R1+R2)/Mtot^(1/3).
Light curves: the cache of search/step9_two_minute.py.   Run: python3 one_eclipse.py"""
import os,sys,pickle,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import r999_fit as F
from scipy.optimize import least_squares
S={26017840:(1.38556,2523.5580,'Pleiades'),20497187:(19.53385,2516.7458,'Praesepe'),365462119:(13.67548,1449.6737,'Hyades')};f=open(os.path.expanduser('~/.cache/duet-clusters/ev2.pkl'),'rb')
while True:
    try: a=pickle.load(f)
    except EOFError: break
    if a[0] not in S: continue
    P,T0,c=S[a[0]];X=[];Y=[];W=[]
    for s,t,y,sd,_,cr in a[4]:
        x=((t-T0)/P+.5)%1-.5;x*=P;m=np.abs(x)<.12;X+=list(x[m]);Y+=list(y[m]);W+=[1/sd**2]*m.sum()
    X,Y,W=map(np.array,(X,Y,W));b=np.floor(X/(1/288.)).astype(int);u=[j for j in np.unique(b) if (b==j).sum()>1];x=np.array([np.average(X[b==j],weights=W[b==j]) for j in u]);y=np.array([np.average(Y[b==j],weights=W[b==j]) for j in u]);e=np.maximum(np.array([W[b==j].sum()**-.5 for j in u]),.001)
    for lab,Q,ks,L in(('dark companion, P',P,(.32,.35,.4,.6,1.),1.),('twins, 2P',2*P,(.9,1.),.5)):
        for k in ks:
            F.P=Q;sm=np.linspace(-1/288.,1/288.,3)
            def mod(p): return p[3]-L*np.mean([F.lost(F.track(x-p[2]+h,1.,1e-6,0.,p[1]*p[0],1),p[0]/(1+k),p[0]*k/(1+k),.2,.4) for h in sm],0)
            q=min((least_squares(lambda p:(y-mod(p))/e,[r,z,0,0],bounds=([.004,0,-.02,-.02],[.5,1.3,.02,.02]),x_scale=[.02,.1,.002,.002]) for r in(.08,.2) for z in(.2,.6,.85)),key=lambda q:q.cost)
            print(a[0],c,'|',lab,'k',k,'chi2 %.0f/%d (R1+R2)/a %.4f closest %.2f of the sum | (R1+R2)/Mtot^(1/3) %.3f'%(2*q.cost,len(x)-4,q.x[0],q.x[1],q.x[0]*4.2083*Q**(2/3)))
