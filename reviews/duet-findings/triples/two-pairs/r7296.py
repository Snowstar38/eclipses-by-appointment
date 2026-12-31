"""R7296 (TIC 65008848): the lone dips of 2019 and 2025 and a third under one of the 14-day pair's second eclipses keep one clock.
python3 r7296.py > r7296-output.txt   (needs circumbinary/raw-search/light.py's light)"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../../circumbinary/raw-search');from events import *
S=series('R7296');P1,T1=14.0683701,3785.86908
t,y,ok=S[91]
def norm(s,c,H=.75):
    t,y,ok=S[s];i=ok&(abs(t-c)<H);o=i&(abs(t-c)>.33);return t[i]-c,y[i]/np.polyval(np.polyfit(t[o]-c,y[o],1),t[i]-c)
G=np.arange(-.7,.7,.02);tm=np.mean([np.interp(G,*norm(s,c)) for s,c in((66,3103.2835),(66,3117.3515),(91,3778.563),(92,3806.698),(92,3820.768),(93,3834.836),(93,3848.904))],0)
c=3792.6305   # where the second eclipse belongs
i=ok&(abs(t-c)<1.0);x=t[i]-c;v=y[i]/np.interp(x,G,tm,left=1,right=1)
yy=y.copy();yy[i]=v
print('with the usual second eclipse divided out:',tt(t,yy,ok,3792.5,7/24))
for s,c0 in((13,1658.896),(93,3838.909)): print(s,tt(*S[s],c0,7/24))
e=[(0,tt(*S[13],1658.896,7/24)),(46,tt(t,yy,ok,3792.5,7/24)),(47,tt(*S[93],3838.909,7/24))]
n=np.array([k for k,_ in e]);T=np.array([z[0] for _,z in e]);er=np.array([max(z[1],.002) for _,z in e]);A=np.c_[np.ones(3),n]/er[:,None];q=np.linalg.lstsq(A,T/er,rcond=None)[0];cv=np.linalg.inv(A.T@A);print('clock',q[0],q[1],'+-',cv[1,1]**.5,'left (min)',(T-A@q*er)*1440 if 0 else (T-(q[0]+q[1]*n))*1440)
P3,T3=q[1],q[0]
for k in(1,2,3,4):
    print('period /',k,'windows with light:')
    for s,(t,y,ok) in S.items():
        for m in range(int((t[0]-T3)/(P3/k)),int((t[-1]-T3)/(P3/k))+2):
            c=T3+m*P3/k
            for ph,nm in((0,'main'),):
                i=ok&(abs(t-c)<.12);o=ok&(abs(t-c)>.2)&(abs(t-c)<.45);f1=min(abs((c-T1)/P1-round((c-T1)/P1)),abs((c-T1)/P1-.4808-round((c-T1)/P1-.4808)))*P1
                if i.sum()>5 and o.sum()>8: print('  s%d %.2f lost %.1f ppt%s'%(s,c,1e3*(np.median(y[o])-np.mean(y[i])),' (the 14-d pair eclipses %.2f d away)'%f1 if f1<.7 else ''))
# the other eclipse of the 46-d pair: light left when the 14-d pair is cut, folded
R=[]
for s,(t,y,ok) in S.items():
    f=lambda ph:abs((t-T1)/P1-ph-np.round((t-T1)/P1-ph))*P1
    g=ok&(f(0)>.2)&(f(.4808)>.32);b=rmed(t,y,g,1.6);z=1e3*(y/b-1)
    for u,w,h in zip(t,z,g):
        if h and w==w: R.append((((u-T3)/P3)%1,w,s))
R=np.array(R);h=np.floor(R[:,0]*46.38*4);print('phase watched: %.0f%%'%(100*len(np.unique(h))/(46.38*4)));B=[(np.median(R[h==k,1]),k/4/46.38,(h==k).sum(),set(R[h==k,2].astype(int))) for k in np.unique(h) if (h==k).sum()>4];print('lowest quarter-days:',[(round(a,1),round(b,3),c,d) for a,b,c,d in sorted(B)[:8]])
