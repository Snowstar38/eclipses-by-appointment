"""How steep the walls of an eclipse are: a trapezoid smeared over the exposure, beside a box with 2.5-min walls (walls-output.txt).
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/walls.py R947 R991 ..."""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import sys,os,numpy as np,pandas as pd,re,pickle; os.environ['OMP_NUM_THREADS']='1'; import tess; from scipy.optimize import least_squares; from concurrent.futures import ProcessPoolExecutor
pass; sys.path.insert(0,'reviews/duet-findings/second-eclipsers')
def run(a):
    r,tic,P,T0,Th=a; f=(O+'box-%s.pkl'%r)
    L=pickle.load(open(f,'rb')) if os.path.exists(f) else tess.lc(int(tic),('two',)); pickle.dump(L,open(f,'wb'))
    if not L: L=[q for q in tess.lc(int(tic),('spoc','qlp')) if np.median(np.diff(q[2]))<.004]
    if not L: return r+' no fast light'
    ex=np.median(np.diff(L[0][2])); h=Th/24; S={}
    for k,s,t,y in L:
        if s not in S or len(t)<len(S[s][0]) : S[s]=(t,y)      # 2-min rather than 20-s
    X=[]
    for s,(t,y) in S.items():
        ex=np.median(np.diff(t)); n=np.round((t-T0)/P); x=t-T0-n*P
        for c in np.unique(n):
            q=(n==c)&(np.abs(x)<1.6*h+.03); o=q&(np.abs(x)>.8*h+.004)
            if o.sum()<12 or q.sum()<20: continue
            p=np.polyfit(x[o],y[o],1); X.append(np.c_[t[q],y[q]/np.polyval(p,x[q])])
    if len(X)<2: return r+' too few'
    t,y=np.concatenate(X).T; x=((t-T0)/P+.5)%1*P-.5*P; sd=1.4826*np.median(np.abs(y[np.abs(x)>.8*h]-1))
    def mod(p):
        P_,T_,d,W,ing=p; x0=((t-T_)/P_+.5)%1*P_-.5*P_; q=0
        for u in np.linspace(-.5,.5,9): q=q+np.clip((W/2+ing/2-np.abs(x0+u*ex))/ing,0,1)
        return 1-d*q/9
    d0=1-np.median(y[np.abs(x)<h*.2]); B=None
    for ing in(.001,.2*h,.6*h):
        for sh in(-.3*h,0,.3*h):
            try: o=least_squares(lambda p:(y-mod(p))/sd,[P,T0+sh,max(d0,.003),h*.8,ing],bounds=([P*(1-3e-5),T0-h-.02,0,.1*h,1e-4],[P*(1+3e-5),T0+h+.02,1,3*h,1.5*h+.01]),x_scale=[1e-6,1e-4,.01,.001,.001],loss='soft_l1',max_nfev=60)
            except Exception as e: continue
            if B is None or o.cost<B.cost: B=o
    o3=least_squares(lambda q:(y-mod([*q,2.5/1440]))/sd,B.x[:4],loss='soft_l1',x_scale=[1e-6,1e-4,.01,.001]); tt=np.concatenate([v[0] for v in S.values()]); yy=np.concatenate([v[1] for v in S.values()]); ph=((tt-B.x[1])/B.x[0]+.5)%1-.5; w=np.abs(np.abs(ph)-.5)*P<.3*B.x[3]; w2=(np.abs(np.abs(ph)-.5)*P>.8*B.x[3])&(np.abs(np.abs(ph)-.5)*P<2*B.x[3]); s2=yy[w2].mean()-yy[w].mean(); se=yy[w2].std()*np.sqrt(1/w.sum()+1/w2.sum())
    return '%-6s P %.4f sec %d  n %d depth %.1f ppt  FWHM %.1f min  ingress %.1f min  (box of 2.5 min worse by %.1f)  second at half %.1f+-%.1f'%(r,P,len(S),len(X),1e3*B.x[2],B.x[3]*1440,B.x[4]*1440,2*(o3.cost-B.cost),1e3*s2,1e3*se)
if __name__=='__main__':
    import search as Z; c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id'); E=Z.ephem(); J=[]
    for r in sys.argv[1:]:
        e=E.get(int(c.tic[r])); v=re.findall(r'[\d.]+',str(c.primary_duration_h[r])); J.append((r,c.tic[r],e[0],e[1],float(v[0]) if v else 1.5))
    with ProcessPoolExecutor(3) as p:
        for o in p.map(run,J): print(o,flush=True)
