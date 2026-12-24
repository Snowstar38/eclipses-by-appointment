"""R4022 (TIC 390450232): whether what crosses the giant is wider than the star it hides half an orbit earlier.  The fit of lightcurve.py, with the crossing body given its own radius and opacity apart from the star's.
Each half of the crossing is also tried apart (leading and trailing radius).  With a TIC number: the same test on that star.  Run from the repository root:  python3 reviews/duet-findings/masses/giants/r4022_occulter.py > reviews/duet-findings/masses/giants/r4022-occulter-output.txt"""
import os,sys,json,pickle,numpy as np;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);AR=sys.argv[1:];sys.argv=sys.argv[:1];import lightcurve as L
from multiprocessing import Pool
from scipy.optimize import least_squares
R=L.R;T=int(AR[0]) if AR else 390450232;r=L.s.loc[T];X=np.array(json.load(open(os.path.join(H,'lightcurve.json')))[str(T)]['light']['x'])
O=L.prep([(s,x,f.astype(float)) for t,s,x,f in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')) if t==T],r)
P2=np.linspace(.36,.64,85)
def cross(p,ro,op,fl=1.):
    """Share of the giant's light a body of half-width ro (in a), flattened by fl, and opacity op takes at P2."""
    q,fill,inc,_,_,y,heat=p[:7];r_=R.surface(q,fill*R.lobe(q));x,yy,z=r_*R.L,r_*R.M_,r_*R.N;e2=(1-x)**2+yy**2+z**2;d3=e2**1.5
    gx=-x/r_**3+q*((1-x)/d3-1)+(1+q)*x;gy=-yy/r_**3-q*yy/d3+(1+q)*yy;gz=-z/r_**3-q*z/d3;g=np.sqrt(gx*gx+gy*gy+gz*gz);nx,ny,nz=-gx/g,-gy/g,-gz/g;dA=r_*r_/np.clip(nx*R.L+ny*R.M_+nz*R.N,.05,1);I=(g/g.mean())**y+heat*np.clip((nx*(1-x)-ny*yy-nz*z)/np.sqrt(e2),0,1)/e2
    s_,c_=np.sin(np.radians(inc)),np.cos(np.radians(inc));o=[]
    for f in P2:
        a=2*np.pi*(f+.5);ca,sa=np.cos(a),np.sin(a);w=np.clip(nx*s_*ca+ny*s_*sa+nz*c_,0,1);w=dA*I*w*(1-.45*(1-w)-.15*(1-w)**2);X_=-x*sa+yy*ca;Y=-x*c_*ca-yy*c_*sa+z*s_;d=np.hypot(X_+sa,(Y+c_*ca)/fl);o.append((w*np.clip((ro-d)/.012+.5,0,1)).sum()/w.sum())
    return op*np.array(o)
def fit(a):
    n,mode,OO,x0,nf,wave=a      # mode 0: the star itself; 1: free radius and opacity; 2: leading and trailing radii; 3: the star and an opaque edge-on disc (half-width, flattening); wave: three and four cycles an orbit left free in each sector
    def resid(v,full=False):
        p=v[:8];base=L.model(p[0],p[1],p[2],1e-4,0,p[5],p[6]);tot=L.model(p[0],p[1],p[2],p[3],p[4],p[5],p[6]);l2=p[4];out=[]
        C=cross(p,p[3],1.) if mode==0 else cross(p,v[8],v[9]) if mode==1 else np.maximum(cross(p,p[3],1.),0)+cross(p,v[8],1.,v[9])*(1-min(1,p[3]*.6/v[8])) if mode==3 else np.where(P2<.5,cross(p,v[8],v[9]),cross(p,v[10],v[9]))
        for sec,t,f in OO:
            ph=((t-r['T0'])/r.P-p[7])%1;h=np.minimum(ph,1-ph);m=np.where(h<.25,np.interp(h,L.PH,tot),np.interp(h,L.PH,base)*(1-l2)*(1-np.interp(ph,P2,C,left=0,right=0))+l2);x=(t-t.mean())/13;A=np.c_[np.ones_like(x),x,x*x,m];A=np.c_[A,np.cos(6*np.pi*ph),np.cos(8*np.pi*ph)] if wave else A;pr=np.zeros((1,A.shape[1]));pr[0,3]=20.;w=1/.006;k=np.ones(len(f),bool)
            for _ in range(3): c,*_r=np.linalg.lstsq(np.r_[A[k]*w,pr],np.r_[f[k]*w,20.],rcond=None);e=f-A@c;k=np.abs(e)<max(.02,4*np.std(e[k]))
            out+=[np.clip(e*w,-4,4)/np.sqrt(len(f)/60),[(c[3]-1)*20]]
        return np.concatenate(out+[[(p[5]-.33)/.08]])
    lo=L.LO+[.02,.02,.02][:0 if mode==0 else 2 if mode in(1,3) else 3];hi=L.HI+[.45,1,.45][:len(lo)-8];xs=L.XS+[.02,.1,.02][:len(lo)-8]
    z=least_squares(resid,np.clip(x0[:len(lo)],np.array(lo)+1e-4,np.array(hi)-1e-4),bounds=(lo,hi),x_scale=xs,max_nfev=nf,diff_step=3e-3);return n,mode,2*z.cost,list(z.x)
def show(q): return '%-44s chi2 %.0f  q %.2f fill %.2f i %.1f star %.3f'%(q[0],q[2],*q[3][:4])+('' if q[1]==0 else '  body %.3f opacity %.2f'%tuple(q[3][8:10]) if q[1]<3 else '  disc half-width %.3f flattening %.2f'%tuple(q[3][8:10]))+(' trailing %.3f'%q[3][10] if q[1]==2 else '')+'  M1 %.2f M2 %.2f'%L.m12(r.f,q[3][0],q[3][2])
if __name__=='__main__' and AR:      # another giant as a control: with a TIC number, only the star against a free body
    x0=list(X);w=np.sin(np.pi*r.dur/24/r.P);Q=[fit(a) for a in [('the star itself',0,O,x0,8,0)]+[('free body',1,O,x0+[a,b],8,0) for a,b in((.12,.2),(.26,.13))]];b=min(Q[1:],key=lambda q:q[2]);n=sum(len(o[1]) for o in O);print('%-6s without %.0f, with a free body %.0f (gain %.0f%%): half-width %.2f, opacity %.2f, its share of the giant %.3f; M1 %.2f -> %.2f'%(r.row_id,Q[0][2],b[2],100*(1-b[2]/Q[0][2]),b[3][8],b[3][9],cross(b[3],b[3][8],b[3][9]).max(),L.m12(r.f,Q[0][3][0],Q[0][3][2])[0],L.m12(r.f,b[3][0],b[3][2])[0]),flush=True)
    sys.exit()
if __name__=='__main__':
    x0=list(X);B=[5.47,.81,89.2,.065,.133,.49,.0,0.,.259,.15];J=[('the star itself',0,O,x0,8,0),('free body',1,O,B,9,0),('free body, larger start',1,O,B[:8]+[.38,.10],9,0),('leading and trailing half-widths',2,O,B+[.259],9,0),('star and edge-on disc',3,O,B[:9]+[.12],9,0),('the star itself, 3 and 4 cycles free',0,O,x0,8,1),('free body, 3 and 4 cycles free',1,O,B,9,1)]+[('q %.1f, free body'%q,1,O,[q,.82,i,.056,.13,.5,0,0,.232,.18],9,0) for q,i in((2.5,82),)]
    if 'leave' in sys.argv or 1:
        S=[('without sector %d'%k[0],m,[o for o in O if o[0]!=k[0]],B if m else x0,5,0) for k in O for m in(0,1)]
    with Pool(4) as p:
        for q in p.imap(fit,J+S): print(show(q),flush=True)
