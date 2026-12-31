"""Where in TESS's picture the ringing sits, against the main eclipse, sector by sector -> placed-output.txt (1 min; fetches the sectors not in the cache)"""
import ringing as R,shapes as K,numpy as np,glob,sys
from concurrent.futures import ThreadPoolExecutor
h=K.h;f=open(K.H+'placed-output.txt','w')
def say(*a): print(*a);print(*a,file=f)
for r,N in(('R2329',17),('R2782',12),('R1138',11),('R1136',8),('R2223',7)):
    with ThreadPoolExecutor(16) as p: list(p.map(h.lk.fetch1,h.loc(r)))
    q=R.p.loc[r];say(f'{r} {N} a turn: sector, wave (ppt), its place in a beat, centre of the wave and of the eclipse from the star (px)')
    for fn in sorted(glob.glob(f'{h.lk.O}{int(q.tic)}-*.npz'),key=lambda v:int(v[:-4].split('-')[-1])):
        try: t,_,c,bg,(x0,y0),_=h.lk.lc(fn,h.q.ra_deg[r],h.q.dec_deg[r],r=1.6,cad=30)
        except Exception as e: continue
        ok=bg<np.median(bg)+6*1.48*np.median(abs(bg-np.median(bg)))+30;t,c=t[ok],c[:,:,ok];x=((t-q['T0'])/q.P+.5)%1-.5;T=h.q['T14'][r]/24/q.P if h.q['T14'][r]==h.q['T14'][r] else .04
        yy,xx=np.mgrid[:15,:15];ap=np.hypot(xx-x0,yy-y0)<=1.6;F=np.median(c[ap].sum(0));m,r3,p2=K.shape(x,q.e,np.radians(q.w));k=(abs(x)>.62*T+.01)&(abs((x-p2+.5)%1-.5)>.62*T+.01);u=(t-t.mean())/13;seg=t>t[np.argmax(np.diff(t))]
        a=2*np.pi*N*(t-q['T0'])/q.P;V=np.c_[np.cos(a),np.sin(a),m,r3,np.cos(2*np.pi*x),np.sin(2*np.pi*x),np.vander(u,4),seg*1.,seg*u,seg*u*u];S=c[ap].sum(0)[k];w=np.ones(k.sum(),bool)
        for _ in range(4): b=np.linalg.lstsq(V[k][w],S[w],rcond=None)[0];e=S-V[k]@b;sd=1.48*np.median(abs(e[w]));w=abs(e)<4*sd
        Z=np.linalg.lstsq(V[k][w],c[:,:,k][:,:,w].reshape(225,-1).T,rcond=None)[0];C=(Z[0]*b[0]+Z[1]*b[1]).reshape(15,15)/np.hypot(b[0],b[1])
        i=abs(x)<.25*T;o=(abs(x)>.62*T+.005)&(abs(x)<1.5*T+.02);E=np.median(c[:,:,o],2)-np.median(c[:,:,i],2) if i.sum()>2 else np.zeros((15,15))
        def cen(M): g=(np.hypot(xx-x0,yy-y0)<=3.2);j=np.argmax(np.where(g,M,-9e9));py,px=divmod(j,15);g=np.hypot(xx-px,yy-py)<=1.5;v=np.clip(M[g],0,None);return '%+.1f %+.1f'%((xx[g]*v).sum()/v.sum()-x0,(yy[g]*v).sum()/v.sum()-y0)
        say('  ',fn[:-4].split('-')[-1],'%.2f @%+.2f'%(1e3*np.hypot(b[0],b[1])/F,np.arctan2(b[1],b[0])/2/np.pi),'|',cen(C),'|',cen(E) if i.sum()>2 else '-','| rest %.2f'%(1e3*sd/F))
