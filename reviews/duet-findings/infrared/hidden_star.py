"""A cool eclipsing pair beside a hotter star, weighed by colour: eclipse depths from ZTF's g and r, TESS and NEOWISE's 3.4 and 4.6 microns, with the whole system's Gaia colour, G - Ks and absolute G, against single dwarfs of Pecaut and Mamajek's table.
Two fits: the pair by itself (two dwarfs, the hotter one allowed to have evolved up to 3 mag above the line), and the pair (both on the line) with a third star (allowed the same).  Depths are given 5% (TESS, NEOWISE beside their own errors) and 8% (ZTF); colours 0.05, absolute G 0.15.
Run from the repository root:  python3 reviews/duet-findings/infrared/hidden_star.py [rows]   (after shape_depth.py and hidden_phot.py; needs the pip package MeanStars; prints hidden-star-output.txt)"""
import os,sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from scipy.optimize import least_squares;from MeanStars import MeanStars;D=os.path.dirname(os.path.abspath(__file__))
t=MeanStars().data;num=lambda c:pd.to_numeric(pd.Series(np.array(t[c],dtype=object)),errors='coerce').values.astype(float);M=num('Msun');G=num('M_G');V=num('Mv');bp=num('Bp-Rp');K=V-num('V-Ks');W=K-num('Ks-W1');W2=W-num('W1-W2');I=V-num('V-Ic');R=V-num('V-Rc');gr=num('g-r');grp=num('G-Rp');rad=num('R_Rsun')
gb=G-(.2199-.6365*bp-.1548*bp**2+.0064*bp**3);rb=G-(-.09837+.08592*bp+.1907*bp**2-.1701*bp**3+.02263*bp**4)     # Sloan g and r from Gaia's own relations (Riello et al. 2021)
k=np.isfinite(M)&np.isfinite(G)&np.isfinite(bp)&np.isfinite(W)&np.isfinite(rad)&(M>.1)&(M<3);o=np.argsort(M[k]);X=np.log(M[k][o]);u=np.r_[True,np.diff(X)>1e-6];TT=G-grp                                    # TESS's band lies on RP to 0.05 mag
A={n:v[k][o][u] for n,v in dict(G=G,bprp=bp,K=K,W1=W,W2=np.where(np.isfinite(W2),W2,W),g=gb,r=rb,T=TT,R=rad).items()};X=X[u];mag=lambda b,m:np.interp(np.log(m),X,A[b]);B=('g','r','T','W1','W2')
def model(m,ev,on,S,s3):
    """fluxes of each star in each band; ev magnitudes of brightening on star `on`"""
    return {b:np.array([10**(-.4*(mag(b,q)-(ev if i==on else 0))) for i,q in enumerate(m)]) for b in B+('G','K')}
def pred(q,three):
    if three: m1,r,m3,ev,a=q;m=(m1,m1*r,m3);on=2
    else: m1,r,ev,a=q;m=(m1,m1*r);on=0
    f=model(m,ev,on,None,None);R1=np.exp(np.interp(np.log(m1),X,np.log(A['R'])))*(1 if three else 10**(.2*ev));R2=np.exp(np.interp(np.log(m1*r),X,np.log(A['R'])));ar=min(R1,R2)**2*a;out={}
    for b in B: L=f[b].sum();out['p'+b]=f[b][0]*ar/R1**2/L;out['s'+b]=f[b][1]*ar/R2**2/L
    F=lambda b:f[b].sum();out['MG']=-2.5*np.log10(F('G'));out['GK']=out['MG']+2.5*np.log10(F('K'))
    # Gaia's colour from the stars' own, weighted in G and RP
    rp=sum(10**(-.4*(mag('T',q_)-(ev if i==on else 0))) for i,q_ in enumerate(m));bpf=sum(10**(-.4*(mag('T',q_)+mag('bprp',q_)-(ev if i==on else 0))) for i,q_ in enumerate(m));out['col']=-2.5*np.log10(bpf/rp);out['L']=f;return out
def main(rows):
    d=pd.read_csv(D+'/depth-ratio.csv').set_index('row_id');v=pd.read_csv(D+'/shape-depth.csv').set_index('row_id');v=v[v.dp.notna()&v.w1p.notna()]
    d=d.astype(float);u=[c for c in d.columns if c in v.columns and c!='P'];d=d[~d.index.isin(v.index)].reindex(columns=d.columns);d=pd.concat([d,v[u]])      # depths fitted alike in both bands wherever shape_depth.py has them
    h=pd.read_csv(D+'/hidden-star-phot.csv').set_index('row_id');zt=pd.read_csv(D+'/../ztf/depths/depths.csv').set_index('row');rng=np.random.default_rng(1);O=[]
    for r in rows:
        x=d.loc[r];p=h.loc[r];E=p.ebv if p.ebv==p.ebv else 0;obs=[('MG',p.GAIAmag+5*np.log10(p.plx/100)-2.5*E,.15),('col',p.gaiabp-p.gaiarp-1.3*E,.05),('GK',p.GAIAmag-p.Kmag-2.2*E,.06)]
        for c,dt in(('p',x.dp),('s',x.ds)):
            if dt==dt: obs.append((c+'T',dt,.05*dt+.002))
            for b in('W1','W2'):
                v,e=x[b.lower()+c],x[b.lower()+c+'_e']
                if v==v and e<.5*max(dt,.01): obs.append((c+b,v,np.hypot(e,.05*v)))
        if r in zt.index and zt.snr[r]>12:
            for b in'gr':
                v=zt['depth_'+b][r]/1e3
                if v==v and v>0: obs.append(('p'+b,v,.08*v))
        res=lambda q,three:np.array([(pred(q,three)[n]-v)/e for n,v,e in obs]);best={}
        for three in(0,1):
            lo,hi=((.15,.1,0,.0),(2.5,1.,3,1.)) if not three else ((.15,.1,.3,0,.0),(2.4,1.,2.9,3,1.));b=None
            for i in range(24):
                q0=rng.uniform(lo,hi)
                try: q=least_squares(res,q0,bounds=(lo,hi),args=(three,),loss='soft_l1',f_scale=3.,max_nfev=60)
                except Exception: continue
                if b is None or q.cost<b.cost: b=q
            best[three]=b
        if best[0] is None or best[1] is None: print(r,'no fit');continue
        q=best[1];f=pred(q.x,1);J=q.jac;C=np.linalg.pinv(J.T@J);e=np.sqrt(np.diag(C));s={b:f['L'][b][:2].sum()/f['L'][b].sum() for b in B}
        O.append(dict(row=r,ruwe=p.ruwe,n=len(obs),chi2_pair=2*best[0].cost,chi2_three=2*q.cost,m1=q.x[0],m1_e=e[0],m2=q.x[0]*q.x[1],m3=q.x[2],m3_e=e[2],bright=q.x[3],covered=q.x[4],pair_g=s['g'],pair_T=s['T'],pair_W1=s['W1']));print({a:(round(float(v),2) if not isinstance(v,str) else v) for a,v in O[-1].items()},flush=True)
        if len(rows)<4: print('   ',[(n,round(float(v),3),round(float(pred(best[0].x,0)[n]),3),round(float(f[n]),3)) for n,v,_ in obs])
    return pd.DataFrame(O)
if __name__=='__main__': main(sys.argv[1:] or list(pd.read_csv(D+'/hidden-star-phot.csv').row_id))
