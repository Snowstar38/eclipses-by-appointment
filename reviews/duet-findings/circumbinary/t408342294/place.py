"""Where the light goes missing in each dip, against the pair's own main eclipse in the same sector: the eclipse's difference image, shifted, is fitted to the dip's. Also the dip's depth in four apertures.   python3 place.py -> place-output.txt"""
from lcs import *
E=((43,2474.762,.085),(59,2914.965,.10),(59,2928.243,.11),(70,3230.995,.055));L=[];say=lambda x:(L.append(x),print(x))
def diff(t,c,ok,tc,h,g=.03,side=.35):
    i=ok&(abs(t-tc)<h-g);o=ok&(abs(t-tc)>h+g)&(abs(t-tc)<h+side)
    A=np.c_[np.ones(o.sum()),t[o]-tc,(t[o]-tc)**2];M=c[:,:,o].reshape(225,-1).T;q=np.linalg.lstsq(A,M,rcond=None)[0];B=np.c_[np.ones(i.sum()),t[i]-tc,(t[i]-tc)**2]
    r=M-A@q;D=(B@q-c[:,:,i].reshape(225,-1).T).mean(0);e=r.std(0)*np.sqrt(1/i.sum()+3/o.sum());return D.reshape(15,15),e.reshape(15,15)
if __name__=='__main__':
    for s,tc,h in E:
        t,y,c,bg,xy,R=light(s,10.);ok=np.isfinite(y);main=[T0+n*P for n in range(int((t[0]-T0)/P)-1,int((t[-1]-T0)/P)+2) if t[0]+.6<T0+n*P<t[-1]-.6]
        X=[]
        for m in main:
            if ((t>m-.45)&(t<m-.1)).sum()<30 or ((t<m+.45)&(t>m+.1)).sum()<30 or (abs(t-m)<.05).sum()<8: continue
            X.append(diff(t,c,ok,m,.08,.05)[0])
        K=np.mean(X,0);D,e=diff(t,c,ok,tc,h);w=R<3.2;gy,gx=np.gradient(K);A=np.c_[K[w],-gx[w],-gy[w],np.ones(w.sum())]/e[w][:,None];q,_,_,_=np.linalg.lstsq(A,D[w]/e[w],rcond=None);C=np.linalg.inv(A.T@A);res=D[w]/e[w]-A@q;f=max(1,(res**2).sum()/(w.sum()-4))**.5
        dx,dy=q[1]/q[0],q[2]/q[0];ex,ey=np.sqrt(C[1,1])*f/abs(q[0]),np.sqrt(C[2,2])*f/abs(q[0])
        yy,xx=np.mgrid[:15,:15];rr=np.hypot(xx-xy[0],yy-xy[1]);med=np.median(c,2);ap=' '.join('%.1f px %.2f'%(r,1e3*D[rr<=r].sum()/med[rr<=r].sum()) for r in(1.1,1.6,2.1,2.6,3.2))
        say(f's{s} {tc:.3f}: offset from the eclipses {dx:+.3f} +- {ex:.3f}, {dy:+.3f} +- {ey:.3f} px (chi2/dof {f*f:.1f}, {len(X)} eclipses); depth ppt by aperture {ap}; sky change {1e3*(np.median(bg[abs(t-tc)<h])-np.median(bg[(abs(t-tc)>h+.04)&(abs(t-tc)<h+.3)]))/np.median(y):+.3f} ppt a pixel')
    open(H+'place-output.txt','w').write('\n'.join(L)+'\n')
