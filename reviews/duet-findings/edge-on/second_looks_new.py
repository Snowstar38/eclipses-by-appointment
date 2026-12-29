"""Same question in TESS's newest images (sectors 99-111, the full-frame cubes): first the stars that second_looks.py gave a period, on dates written down before any frame is opened (second-looks-forecast.csv);
then the rest, on Gaia's dates.  python3 reviews/duet-findings/edge-on/second_looks_new.py > reviews/duet-findings/edge-on/second-looks-new-output.txt   (writes second-looks-new.csv; 4 min)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'unseen',H];import warnings;warnings.filterwarnings('ignore')
import second_looks as K;from common import *;H=os.path.dirname(os.path.abspath(__file__))+'/'
DROP={274940690}      # not a repeat to the eye
if __name__=='__main__':
    d=pd.read_csv(H+'second-looks.csv',dtype={'gaia_dr4':str});d=d[(d['shift']==0)&(d.note=='ok')].copy();E=pd.read_csv(H+'eclipsers.csv').drop_duplicates('tic').set_index('tic');g=d[(d.miss==0)&~d.tic.isin(DROP)];rest=d[~d.tic.isin(g.tic)];T,Q=looks(d.tic,d.ra,d.dec);F1=[];J=[]
    for r in g.itertuples():
        sP=.1*r.w/24/abs(r.n);
        for s in sorted(int(x) for x in Q[T==r.tic] if x>=NEW and x in S):
            for n in range(int((S[s][0]-r.t0)/r.P)-1,int((S[s][1]-r.t0)/r.P)+2):
                c=r.t0+n*r.P
                if S[s][0]-.2<c<S[s][1]+.2: F1.append((r.tic,s,n,c,abs(n)*sP,r.w,r.depth));J.append((int(r.tic),s,r.ra,r.dec))
    f=pd.DataFrame(F1,columns='tic sector n t_forecast err length_h depth'.split());f.to_csv(H+'second-looks-forecast.csv',index=False,lineterminator='\n',float_format='%.9g');W=[]
    for r in rest.itertuples():
        for s in sorted(int(x) for x in Q[T==r.tic] if x>=NEW and x in S):
            for n in range(int((S[s][0]-r.t0)/r.gaia_period)-1,int((S[s][1]-r.t0)/r.gaia_period)+2):
                c=r.t0+n*r.gaia_period;h=min(3*r.gaia_period_error*abs(n)+.3*r.w/24,.15*r.gaia_period)
                if S[s][0]<c+h and c-h<S[s][1]: W.append((r,s,n,c,h));J.append((int(r.tic),s,r.ra,r.dec))
    J=sorted(set(J));print(len(f),'dates of',f.tic.nunique(),'stars with a period;',len(W),'looks at',len({w[0].tic for w in W}),'others;',len(J),'star-sectors',flush=True)
    if sys.argv[1:]==['plan']: sys.exit()
    C=cubes(J,'second-looks-cubes.pkl');print(len(C),'read')
    def L(t,s):
        if (t,s) not in C: return None
        a,y=C[(t,s)];y=np.asarray(y,float);o=np.isfinite(a)&np.isfinite(y)&(y>.02)&(y<2);return [(s,a[o],y[o]/np.median(y[o]),1.)]
    O=[]
    for r in f.itertuples():
        l=L(r.tic,r.sector)
        if l is None: O.append((*r[1:],None,None,None,'no frames'));continue
        w=r.length_h/24;ing=g.set_index('tic').ing[r.tic];b,cv,sh=K.scan(l,r.t_forecast-.45*w-r.err,r.t_forecast+.45*w+r.err,w,ing);O.append((*r[1:],*( (b[1],b[2],b[0]) if b else (None,)*3),'gap' if b is None or sh<.5 else 'seen' if b[0]>7 and b[2]>.55*r.depth else 'NOT SEEN'))
    o=pd.DataFrame(O,columns=list(f.columns)+['t_seen','depth_seen','sn','verdict']);o['late_min']=(o.t_seen-o.t_forecast)*1440;print(o.round(4).to_string());o.to_csv(H+'second-looks-forecast.csv',index=False,lineterminator='\n',float_format='%.9g')
    def ok(b,r): return b and b[0]>8 and .7<b[2]/r.depth<1.35 and b[4]<.2*r.depth
    R=[];cn=ck=lk=0
    for r,s,n,c,h in W:
        l=L(int(r.tic),s)
        if l is None: continue
        w=r.w/24;b,cv,sh=K.scan(l,c-h,c+h,w,r.ing);lk+=b is not None
        for q in(-1,1):      # control: windows of the same length beside this one, in the same frames
            x=c+q*(2*h+1.5*w)
            if l[0][1][0]<x-h and x+h<l[0][1][-1]: u,_,_=K.scan(l,x-h,x+h,w,r.ing);cn+=u is not None;ck+=bool(ok(u,r))
        if ok(b,r): R.append((r.tic,r.gaia_dr4,r.g,r.kind,s,n,b[1],b[2],b[0],(b[1]-r.t0)/n,r.gaia_period,r.gaia_period_error,r.t0,r.depth,r.w,r.ing,r.named_before))
    R=pd.DataFrame(R,columns='tic gaia_dr4 g kind sector n t2 depth2 sn P gaia_period gaia_period_error t0 depth w ing named_before'.split());print(f'looks with light {lk}: {len(R)} dips of the known shape and depth, {R.tic.nunique()} stars; windows beside them {cn}: {ck}')
    N=R.sort_values('n',key=abs).groupby('tic').agg(**{c:(c,'last') for c in R.columns if c!='tic'},seen=('n','size')).reset_index();N['dsig']=(N.P-N.gaia_period)/N.gaia_period_error;M=[]
    on={t:set(Q[T==t].astype(int)) for t in N.tic};sec=lambda r:[s for s,(a,b) in S.items() if s<NEW and s in on[r.tic] and any(a<r.t0+j*r.P<b for j in range(int((a-r.t0)/r.P)-1,int((b-r.t0)/r.P)+2))]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(48) as p: list(p.map(lambda a:K.qlp.get(*a),[(int(r.tic),s) for r in N.itertuples() for s in sec(r)]))
    for r in N.itertuples():      # is any date of the new period empty in the older light?
        secs=sec(r);miss=hit=0;w=r.w/24
        for l in K.light(r.tic,secs):
            for j in range(int((l[1][0]-r.t0)/r.P)-1,int((l[1][-1]-r.t0)/r.P)+2):
                if j==0: continue
                u=[v for v in(K.dip(l[1],l[2],r.t0+j*r.P+q*w,w,r.ing) for q in(-.25,-.12,0,.12,.25)) if v]
                if u: v=max(u,key=lambda v:v[0]);hit+=v[0]>.6*r.depth;miss+=(v[0]<=.6*r.depth)&(v[0]+4*v[1]<.5*r.depth)&(v[2]<.2*r.depth)
        M.append((hit,miss))
    N['older_hits'],N['empty']=zip(*M);N.to_csv(H+'second-looks-new.csv',index=False,lineterminator='\n',float_format='%.9g');pd.set_option('display.width',250);print(N[['tic','g','kind','sector','n','seen','P','gaia_period','dsig','t0','t2','depth','depth2','sn','w','older_hits','empty','named_before']].round(4).to_string())
