"""Eclipse clocks and shapes from TESS alone: a mean time a sector, then a straight line with its errors.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/clocks.py <file of rows, or rows>   (writes clk/<row>.json in ~/.cache/duet-uv)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,json; os.environ['OMP_NUM_THREADS']='1'; 
import tess,numpy as np,pandas as pd,re; from scipy.optimize import least_squares; from concurrent.futures import ProcessPoolExecutor
OC=O+'clk/'; os.makedirs(O+'clk',exist_ok=True)
def trap(x,T,fl): return np.clip((T/2-np.abs(x))/(T/2*(1-fl)+1e-9),0,1)
def run(a):
    row,tic,P,T0,T,sp=a; f=O+'clk/'+row+'.json'
    if os.path.exists(f): return json.load(open(f))
    L=tess.lc(int(tic)); rank={'two':0,'spoc':1,'qlp':2}; S={}
    for k,s,t,y in L:
        if s not in S or (rank[k],np.median(np.diff(t))<.0008)<(S[s][0],S[s][3]): S[s]=(rank[k],t,y,np.median(np.diff(t))<.0008)
    out=dict(row=row,tic=int(tic),P0=P,T00=T0,sectors=sorted(S)); 
    for w,ph in (('p',0.),('s',sp)):
        if not ph==ph: continue
        D=[]
        for s,(rk,t,y,_) in sorted(S.items()):
            if np.median(np.diff(t))<.004: n=max(1,int(round(.0069/np.median(np.diff(t)))));m=len(t)//n*n;a=t[:m].reshape(-1,n);ok=np.ptp(a,axis=1)<.02;t,y=a.mean(1)[ok],y[:m].reshape(-1,n).mean(1)[ok]
            n=np.round((t-T0)/P-ph); x=t-T0-(n+ph)*P; h=T/24
            for c in np.unique(n):
                q=(n==c)&(np.abs(x)<1.6*h+.12)
                if (q&(np.abs(x)<h/2)).sum()<4 or (q&(x<-.6*h)).sum()<2 or (q&(x>.6*h)).sum()<2: continue
                o=q&(np.abs(x)>.62*h); p=np.polyfit(x[o],y[o],1) if o.sum()>5 else [0,np.median(y[o])]; D.append((s,c,x[q],y[q]/np.polyval(p,x[q])))
        if not D: continue
        X=np.concatenate([d[2] for d in D]); Y=1-np.concatenate([d[3] for d in D]); I=np.concatenate([np.full(len(d[2]),i) for i,d in enumerate(D)]); sec=np.array([d[0] for d in D]); us=np.unique(sec); si=np.searchsorted(us,sec)[I]
        # global shape + per-sector shift (start: common shift scan)
        d0=max(np.quantile(Y,.95),1e-3); best=min(((np.minimum(((Y-d0*trap(X-g,h,.5))/.01)**2,25).sum(),g) for g in np.linspace(-h,h,41)))[1]
        def res(p): return Y-p[0]*trap(X-p[3:][si],p[1],p[2])
        sc=1.4826*np.median(np.abs(res(np.r_[d0,h,.5,np.full(len(us),best)])))+1e-5
        for it in range(3): 
            r=least_squares(lambda p:res(p)/sc,np.r_[d0,h,.5,np.full(len(us),best)] if it==0 else r.x,loss='soft_l1',bounds=(np.r_[0,h*.3,0,np.full(len(us),-1.5*h-.2)],np.r_[1,h*2.5+.1,.999,np.full(len(us),1.5*h+.2)]),x_scale=np.r_[.01,.01,.1,np.full(len(us),.003)]); sc=1.4826*np.median(np.abs(res(r.x)))+1e-5
        C=np.linalg.pinv(r.jac.T@r.jac); e=np.sqrt(np.diag(C)); N=np.array([np.mean([d[1] for d in D if d[0]==s]) for s in us]); tt=T0+(N+ph)*P+r.x[3:]; te=np.hypot(e[3:],.3/1440)
        out[w]=dict(depth=r.x[0],T=r.x[1]*24,flat=r.x[2],sectors=us.tolist(),N=N.tolist(),t=tt.tolist(),te=te.tolist())
        if len(us)>1:
            A=np.c_[np.ones(len(us)),N]/te[:,None]; cov=np.linalg.inv(A.T@A); b=cov@(A.T@(tt/te)); ch=((tt-b[0]-b[1]*N)**2/te**2).sum(); k=max(1,ch/max(1,len(us)-2)) if len(us)>2 else 1; out[w].update(T0=b[0],P=b[1],cov=(cov*k).tolist(),chi2=ch)
    json.dump(out,open(f,'w')); return out
if __name__=='__main__':
    pass; sys.path.insert(0,'reviews/duet-findings/second-eclipsers'); import search as Z
    cat=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id'); h=pd.read_csv('reviews/duet-findings/infrared/shape-depth.csv').drop_duplicates('row_id').set_index('row_id'); Ep=Z.ephem()
    def num(s): a=[float(q) for q in re.findall(r'[\d.]+',str(s).replace('–',' '))] if str(s)!='nan' else []; return np.mean(a) if a else np.nan
    J=[]
    for r in open(sys.argv[1]).read().split() if os.path.exists(sys.argv[1]) else sys.argv[1:]:
        r=r.split(':')[0]; tic=num(cat.tic[r]); P,T0,T,sp=Ep[int(tic)]; T=num(cat.primary_duration_h[r]) or T
        if r in h.index: T=h['T_p'][r] if h['T_p'][r]==h['T_p'][r] else T; sp=h.sp[r] if h.sp[r]==h.sp[r] else sp
        if (r,) not in [(j[0],) for j in J]: J.append((r,tic,P,T0,T if T==T and T>0 else 4.,sp))
    with ProcessPoolExecutor(3) as ex:
        for o in ex.map(run,J):
            for w in 'ps':
                if w in o: q=o[w]; print(o['row'],w,'d %.4f T %.2f fl %.2f'%(q['depth'],q['T'],q['flat']),'sec',q['sectors'],'P %.7f'%q.get('P',np.nan),'chi2 %.1f'%q.get('chi2',np.nan),flush=True)
