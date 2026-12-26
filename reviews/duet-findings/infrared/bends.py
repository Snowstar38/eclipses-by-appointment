"""Do clocks that look off in NEOWISE's first years bend, or is the period only a little out?  Each TESS sector's shift (QLP or SPOC light, shape held from all sectors) set beside NEOWISE's four stretches; a line, then a parabola, through all of them.
Run from the repository root:  python3 reviews/duet-findings/infrared/bends.py R1266 R1102 ...   (after neo_clock.py; `bends.py all`: every row under 8 d whose eclipses NEOWISE times to 9 min or better before September 2017; writes bends.csv, with the period that a straight line through everything gives; `bends.py census` prints bends-output.txt)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool;from scipy.optimize import least_squares
D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D,D+'/../second-eclipsers',D+'/../long-orbits',D+'/../timing',D+'/../yield'];import shape_depth as H,neo_clock as N,qlp,time_offsets as TO
C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');Z=pd.read_csv(D+'/neo-clock.csv').set_index('row_id')
def one(r):
    try:
        x=Z.loc[r];tic=int(N.num(C.tic[r]));P,T0,T=x.P,x['T0'],x.T_h/24;S=qlp.allsec(tic) or H.spoc(tic,99);secs=sorted(S);W=min(max(.5*T+.12,1.2*T),.24*P);rng=min(.5*T,.1*P)
        X=H.tess(tic,P,T0,T);Tp,f=H.shape(X,T)[:2];O=[]
        for s in secs:
            t,y=S[s];k=np.isfinite(y);t=t[k]-TO.correction_min(s,t.mean(),C.ra_deg[r],C.dec_deg[r],tic=tic)/1440;y=y[k]/np.nanmedian(y);ex=.0208 if s<27 else .00694 if s<56 else .00231;n=np.round((t-T0)/P);u=t-T0-n*P;k=np.abs(u)<W;t,y,u,n=t[k],y[k],u[k],n[k];ev=[j for j in np.unique(n) if (np.abs(u[n==j])<T/2).sum()>=max(2,.5*T/ex) and (u[n==j]<-.5*T).sum()>1 and (u[n==j]>.5*T).sum()>1]
            if not ev: continue
            def chi(c,full=False):
                R=[];A=[]
                for j in ev: k=n==j;m=H.trap(u[k]-c,Tp,f,ex);q=np.c_[np.ones(k.sum()),u[k],-m];p=np.linalg.lstsq(q,y[k],rcond=None)[0];R.append(y[k]-q@p);A.append(p[2])
                R=np.concatenate(R);return R
            G=np.linspace(-rng,rng,61);v=[(chi(c)**2).sum() for c in G];c0=G[int(np.argmin(v))];g=np.linspace(c0-T/10,c0+T/10,21);v=np.array([(chi(c)**2).sum() for c in g]);q=np.polyfit(g-c0,v,2);c=c0-q[1]/2/q[0] if q[0]>0 else c0;R=chi(c);s2=(R**2).sum()/max(len(R)-3*len(ev)-1,1);e=np.sqrt(s2/q[0]) if q[0]>0 else np.nan
            if e==e and e<.02: O.append((t.mean(),c*1440,max(e*1440,.3),f's{s}'))
        for i in range(4):
            if x[f'g{i}']>12: O.append((x[f't{i}'],x[f's{i}'],max(x[f'e{i}'],1.5),f'NEO{i}'))
        o=np.array([q[:3] for q in O],float);o=o[np.argsort(o[:,0])];t=(o[:,0]-o[:,0].mean())/365.25;L=[]
        for d in(1,2):
            w=1/np.hypot(o[:,2],.5);p,cv=np.polyfit(t,o[:,1],d,w=w,cov='unscaled');L.append((((o[:,1]-np.polyval(p,t))*w)**2).sum());
        return r,P,O,L,p,np.sqrt(np.diag(cv)),len(o)
    except Exception as ex: return r,repr(ex)[:100]
def census():
    import re;b=pd.read_csv(D+'/bends.csv').set_index('row_id');O=[]
    for r,x in b.iterrows():
        a=np.array([[float(v) for v in re.match(r'([\d.]+):([+-][\d.]+)\(([\d.]+)\)',q).groups()] for q in x.times.split('  ')])
        if len(a)<5: continue
        w=1/np.hypot(a[:,2],1.);t=a[:,0]-a[:,0].mean();c=[(((a[:,1]-np.polyval(np.polyfit(t,a[:,1],d,w=w),t))*w)**2).sum() for d in(1,2)];p,cv=np.polyfit(t,a[:,1],2,w=w,cov='unscaled');p1,c1=np.polyfit(t,a[:,1],1,w=w,cov='unscaled');O.append(dict(row=r,P=x.P,n=len(a),line=c[0]/(len(a)-2),parabola=c[1]/(len(a)-3),gain=c[0]-c[1],curve=2*p[0],curve_e=2*cv[0,0]**.5,min_8yr=p1[0]*8,min_8yr_e=8*c1[0,0]**.5,P_line=x.P*(1+p1[0]/525960),P_line_e=x.P*c1[0,0]**.5/525960))
    o=pd.DataFrame(O);print(len(o),'rows with five or more times (1 min added to every error);',(o.line<2).sum(),'keep one straight clock to a reduced chi2 under 2,',(o.line<4).sum(),'to under 4')
    s=o[(o.line<2.5)&(o.min_8yr.abs()>5*o.min_8yr_e)&(o.min_8yr.abs()>20)];print('straight, but over 20 min per 8 years off the tabled period:');print(s[['row','P','P_line','P_line_e','n','line','min_8yr','min_8yr_e']].round(7).to_string(index=False))
    w=o[(o.gain>40)&(o.line>3)].sort_values('gain',ascending=False);print(len(w),'bend (a parabola better by 40 or more; curve in min a year squared):');print(w[['row','P','n','line','parabola','curve','curve_e']].round(3).to_string(index=False))
if __name__=='__main__' and sys.argv[1:]==['census']: census();sys.exit()
if __name__=='__main__':
    A=sys.argv[1:];A=list(Z.index[(Z.g0>20)&(Z.e0<9)&(Z.P<8)]) if A==['all'] else A;F=D+'/bends.csv';K=[]
    with Pool(int(os.environ.get('NP',3))) as p:
        for q in p.imap_unordered(one,A):
            if len(q)==2: print(*q,flush=True);continue
            r,P,O,L,p_,e,n=q;K.append(dict(row_id=r,P=P,n=n,chi2_line=L[0],chi2_parabola=L[1],curve=2*p_[0],curve_e=2*e[0],slope=p_[1],slope_e=e[1],P_line=P*(1+p_[1]/525960) if n>3 else P,times='  '.join(f'{2014.936+a/365.25:.1f}:{b:+.1f}({c:.1f})' for a,b,c,_ in sorted(O))))
            if len(A)<20: print({k:(round(v,6) if isinstance(v,float) else v) for k,v in K[-1].items()},flush=True)
    o=pd.DataFrame(K);w=pd.read_csv(F) if os.path.exists(F) else o[:0];pd.concat([w[~w.row_id.isin(o.row_id)],o]).sort_values('row_id').round(7).to_csv(F,index=False,lineterminator='\n');print(len(o),'rows')
