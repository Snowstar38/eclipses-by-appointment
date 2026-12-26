"""R1087's eclipse clock from TESS's full-frame cubes (sectors 14-86) and NEOWISE's stretches (bends.csv): one time a sector from both eclipses folded together, then an outer orbit's light travel.
Run from the repository root:  python3 reviews/duet-findings/infrared/r1087_clock.py [orbit]   (writes r1087-times.csv; needs tess-point; `orbit` only fits)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,math,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor;from scipy.optimize import least_squares
D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D,D+'/../novelty'];TIC,RA,DE=198241502,249.692808,65.391244;Z=pd.read_csv(D+'/neo-clock.csv').set_index('row_id').loc['R1087'];P,T0,T=Z.P,Z['T0'],1.761/24;sh=pd.read_csv(D+'/shape-depth.csv').set_index('row_id').loc['R1087']
def sector(a):
    import tess_cube as K;s,cam,ccd,col,row=a
    try:
        c=K.cached_cutout(s,cam,ccd,int(round(row))-1-3,int(round(col))-1-3,7,'r1087');f=c['flux'];t=(c['TSTART']+c['TSTOP'])/2;q=c.get('DQUALITY',c.get('QUALITY',np.zeros(len(t))));bg=np.median(np.r_[f[0],f[-1],f[:,0],f[:,-1]],0);y=f[2:5,2:5].sum((0,1))-9*bg;k=np.isfinite(y)&np.isfinite(t)&(t>1000)&(q==0)&(bg<np.median(bg)+6*1.4826*np.median(np.abs(bg-np.median(bg))));t,y=t[k],y[k]/np.median(y[k]);ex=np.median(c['TSTOP']-c['TSTART']);X=[]
        for h,dep in((0,1.),(.5015,sh.ds/sh.dp)):
            for n in range(int((t[0]-T0)//P),int((t[-1]-T0)//P)+2):
                x=t-(T0+(n+h)*P);k=np.abs(x)<.17
                if k.sum()<8 or (x[k]<-.06).sum()<2 or (x[k]>.06).sum()<2: continue
                M=np.c_[np.ones(k.sum()),x[k]];Q=np.linalg.qr(M)[0];r=1-y[k]/np.median(y[k]);X.append((x[k],r-Q@(Q.T@r),dep,Q))
        def chi(d,full=False):
            A=B=C=0.
            for x,r,dep,Q in X: m=trap(x-d,T,sh.f_p,ex)*dep;m=m-Q@(Q.T@m);A+=(m*m).sum();B+=(m*r).sum();C+=(r*r).sum()
            return C-B*B/A,B/A,C,A
        g=np.arange(-.05,.0501,.0014);v=np.array([chi(d)[0] if chi(d)[1]>0 else 9e9 for d in g]);j=int(v.argmin());w=slice(max(j-6,0),j+7);p=np.polyfit(g[w]-g[j],v[w],2);d=g[j]-p[1]/2/p[0];n=sum(len(x) for x,*_ in X)-2*len(X)-2;s2=v.min()/n;return s,round(float(t.mean()),2),round(d*1440,2),round(float(np.sqrt(s2/p[0]))*1440,2),round(chi(d)[1]*1e3,1),len(X)
    except Exception as e: return s,repr(e)[:80]
def trap(x,T,f,ex): o=(np.arange(7)+.5)/7-.5;return np.clip((T/2-np.abs(x[:,None]+o*ex))/(T/2*(1-f)+1e-9),0,1).mean(1)
if __name__=='__main__' and 'orbit' not in sys.argv:
    from tess_stars2px import tess_stars2px_function_entry as F;o=F(TIC,RA,DE);J=[(int(s),int(a),int(b),c,r) for s,a,b,c,r in zip(o[3],o[4],o[5],o[6],o[7]) if s<=111]
    with ProcessPoolExecutor(4) as p: R=sorted(p.map(sector,J))
    [print(r) for r in R];pd.DataFrame([r for r in R if len(r)>2],columns=['sector','btjd','late_min','err_min','depth_ppt','eclipses']).to_csv(D+'/r1087-times.csv',index=False,lineterminator='\n')
def light():
    import neo_clock as N,shape_depth as H;sys.path.insert(0,D+'/../ztf');import ztf_lc as ZL;f=D+'/r1087-light.csv'
    if not os.path.exists(f):
        e=N.load();e=e[e.row_id=='R1087'];O=[]
        for b in('w1','w2'): m=e[b+'mpro'].values;y=1-10**(-.4*(m-np.nanmedian(m)));s=np.hypot(e[b+'sigmpro'].values/1.0857,.01);k=np.isfinite(y)&np.isfinite(s)&(np.abs(y)<.4);O+=[(b,t,v,u) for t,v,u in zip(e.btjd.values[k],y[k],s[k])]
        for q in ZL.lightcurves(RA,DE,3.):
            if q['sep']<2 and len(q['t'])>30: m=np.asarray(q['mag']);y=1-10**(-.4*(m-np.median(m)));s=1.4826*np.median(np.abs(y));k=np.abs(y)<.4;O+=[('z'+q['filter'],t,v,max(s,.006)) for t,v in zip(np.asarray(q['t'])[k],y[k])]
        pd.DataFrame(O,columns=['band','btjd','drop','err']).sort_values('btjd').round(5).to_csv(f,index=False,lineterminator='\n')
    return pd.read_csv(f)
def ltt(q,t):
    A,P2,h,k,Tp=q;e=min(math.hypot(h,k),.95);w=math.atan2(k,h);M=((t-Tp)/P2%1)*2*math.pi;E=M+e*np.sin(M)
    for _ in range(12): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(math.sqrt(1+e)*np.sin(E/2),math.sqrt(1-e)*np.cos(E/2));return A*(1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)/1440
if __name__=='__main__' and 'orbit' in sys.argv:
    R=pd.read_csv(D+'/r1087-times.csv');L=light();print(L.groupby('band').size().to_dict());B=[b for b in('w1','w2','zg','zr','zi') if (L.band==b).sum()>50];LT=[L[L.band==b][['btjd','drop','err']].values for b in B]
    def fold(t,late,dP,d0): ph=t-T0-late-d0/1440;PP=P+dP;return (ph+.5*PP)%PP-.5*PP,(ph-.5015*PP+.5*PP)%PP-.5*PP,PP
    def lres(late,dP,d0,full=False):
        o=[];G=[]
        for b,(t,y,s) in zip(B,[a.T for a in LT]):
            x1,x2,_=fold(t,late(t),dP,d0);tr=lambda x:np.clip((T/2-np.abs(x))/(T/2*(1-sh.f_p)+1e-9),0,1);M=np.c_[tr(x1),tr(x2),np.ones(len(t))];w=1/s
            for _ in range(4): c=np.linalg.lstsq(M*w[:,None],y*w,rcond=None)[0];r=(y-M@c)/s;w=1/s/np.sqrt(1+(r/3)**2)
            z=max(1.4826*np.median(np.abs(r)),.5);r=r/z;o.append(r/np.sqrt(1+(r/4)**2));G.append((b,np.round(c[:2]*1e3,1)))
        return (np.concatenate(o),G) if full else np.concatenate(o)
    tt,dl,er=R.btjd.values,R.late_min.values,np.hypot(R.err_min.values,.8)
    def res(p): late=lambda t:ltt(p[:5],t);n=np.round((tt-T0)/P);return np.r_[(dl-(late(tt)*1440+p[6]+n*p[5]*1440))/er,lres(late,p[5],p[6])]
    base=lambda d:min((least_squares(lambda p:np.r_[(dl-(np.polyval(np.r_[p[2:],0,0],(tt-2700)/1000)+p[1]+np.round((tt-T0)/P)*p[0]*1440))/er,lres(lambda t:np.polyval(np.r_[p[2:],0,0],(t-2700)/1000)/1440,p[0],p[1])],[g,0]+[0]*d,x_scale=[1e-6,1]+[3]*d) for g in(-8e-6,-4e-6,0,4e-6)),key=lambda q:q.cost)
    a,b=base(0),base(1);print('one line: chi2 %.1f; a line and a parabola: %.1f (%d points)'%(2*a.cost,2*b.cost,len(a.fun)));Q=[]
    for P2 in np.geomspace(1500,9000,13):
        for e,w in((.2,0),(.2,2),(.2,4),(.6,.5),(.6,2.6),(.6,4.7)):
            for f in(.2,.7):
                p0=[15.,P2,e*math.cos(w),e*math.sin(w),2700-f*P2,-1e-6,-3.]
                try: q=least_squares(res,p0,x_scale=[3,200,.1,.1,100,2e-6,3],bounds=([.5,1000,-.9,-.9,-12000,-3e-5,-90],[120,20000,.9,.9,9000,3e-5,90]),max_nfev=40);Q.append((2*q.cost,q.x,q.jac))
                except Exception: pass
    Q.sort(key=lambda q:q[0]);seen=[]
    for c,x,J in Q:
        if any(abs(x[1]/y[1]-1)<.08 and abs(c-d)<2 for d,y in seen): continue
        seen.append((c,x));C=np.sqrt(np.diag(np.linalg.pinv(J.T@J)));fm=(x[0]*60*299792.458/1.495978707e8)**3/(x[1]/365.25)**2
        if len(seen)<=8: print('chi2 %.1f  half-swing %.1f +- %.1f min  P2 %.0f +- %.0f d  e %.2f  w %.0f  periastron %.0f  P %.7f  f(m) %.3f Msun'%(c,x[0],C[0],x[1],C[1],math.hypot(x[2],x[3]),math.degrees(math.atan2(x[3],x[2]))%360,x[4]%x[1],P+x[5],fm))
    x=seen[0][1];r,G=lres(lambda t:ltt(x[:5],t),x[5],x[6],True);print('depths (ppt, both eclipses):',G);n=np.round((tt-T0)/P);print('TESS seen less model (min):',np.round(dl-(ltt(x[:5],tt)*1440+x[6]+n*x[5]*1440),1))
