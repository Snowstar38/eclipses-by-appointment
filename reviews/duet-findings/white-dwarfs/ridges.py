"""Two kinds of white dwarf among the unseen partners of Sun-like stars on round orbits, from Gaia DR4 alone (round-orbits.csv.gz; the partner's weight taken as if it were dark, from the size of the light's orbit, the parallax and DR4's weight for the star).
Each range of periods is split into two bell curves and the smooth spread of partners that stretched orbits (e 0.3-0.7, stretched-orbits.csv.gz) show at the same periods.
python3 reviews/duet-findings/white-dwarfs/ridges.py > reviews/duet-findings/white-dwarfs/ridges-output.txt   (40 s; writes ridges.csv, ridges.png)"""
import os,warnings;warnings.filterwarnings('ignore');os.environ.setdefault('OMP_NUM_THREADS','1');import numpy as np,pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm,gaussian_kde
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';R=pd.read_csv(H+'round-orbits.csv.gz');S=pd.read_csv(H+'stretched-orbits.csv.gz');g=np.linspace(.2,.85,326);R=R[R.m2_dark.between(.2,.85)];S=S[S.m2_dark.between(.2,.85)]
def rappaport(P): M=np.linspace(.2,.8,6001);return np.interp(P,1.3e5*M**6.25/(1+4*M**4)**1.5,M)    # Rappaport et al. 1995
def fit(a):
    lo,hi,ma,mb,seed,e1=a;q=R[R.period.between(lo,hi)&R.m1.between(ma,mb)&(R.eccentricity<e1)];h=S[S.period.between(lo*.8,hi*1.25)&S.m1.between(ma,mb)].m2_dark;b=gaussian_kde(h.sample(min(len(h),3000),random_state=0),.12)(g);b/=np.trapezoid(b,g);x=q.m2_dark.values
    if seed: x=np.random.default_rng(seed).choice(x,len(x))
    b=np.interp(x,g,b);N=lambda c,s:norm.pdf(x,c,s)/(norm.cdf(.85,c,s)-norm.cdf(.2,c,s))
    def L(p):
        m,s,n,t=p[:4];w=np.exp([p[4],p[5],0]);w/=w.sum()
        return 1e9 if not(.3<m<.52 and .5<n<.72 and .012<s<.05 and .012<t<.1 and n>m+.05) else -np.log(w[0]*N(m,s)+w[1]*N(n,t)+w[2]*b+1e-9).sum()
    Z=[minimize(L,[m,.03,n,.035,0,0.],method='Nelder-Mead',options=dict(maxiter=1500,xatol=1e-3,fatol=1e-2,initial_simplex=np.array([m,.03,n,.035,0,0.])+np.vstack([np.zeros(6),np.diag([.015,.01,.015,.01,-1,1.])]))) for m,n in(((.40,.58),(.46,.58),(.40,.64)) if not seed else ((.44,.59),))];p=min(Z,key=lambda z:z.fun).x;w=np.exp([p[4],p[5],0]);w/=w.sum()
    return [q.period.median(),len(x),*p[:4],*w]
B=[(60,130),(130,200),(200,300),(300,400),(400,470),(470,540),(540,620),(620,700),(700,780),(780,870),(870,970),(970,1100),(1100,1250),(1250,1500),(1500,1800),(1800,2300)]
if __name__=='__main__':
    print(f'{len(R)} round orbits (e < 0.1; 0.08 in the fits), stars of 0.8-1.3 Msun, orbit good to 4%, parallax to 2.5%')
    M=[(.8,.9),(.9,1.),(1.,1.1),(1.1,1.2),(1.2,1.3)];PP=[(400,560),(560,700),(700,870),(870,1100)];J=[(*b,.8,1.3,0,.08) for b in B]+[(*b,.8,1.3,k,.08) for b in B for k in range(1,9)]+[(*p,*m,0,.08) for p in PP for m in M]
    with ProcessPoolExecutor(4) as ex: O=list(ex.map(fit,J,chunksize=2))
    n=len(B);T=[];print(' period     n | lighter kind: centre, own width, share | heavier kind | the rest | theory for a stripped first-branch giant (Rappaport et al. 1995)')
    for i in range(n):
        r=O[i];s=np.std(np.array(O[n+8*i:n+8*i+8]),0);has=r[6]>3*s[6] and r[6]>.03;T.append((*B[i],round(r[0]),r[1],*[round(v,3) for v in(r[2] if has else np.nan,s[2] if has else np.nan,r[3] if has else np.nan,r[6],s[6],r[4],s[4],r[5],r[7],s[7],r[8],rappaport(r[0]))]))
        print(f'{r[0]:6.0f} {r[1]:6d} | '+(f'{r[2]:.3f} +- {s[2]:.3f}  {r[3]:.3f}' if has else '          none        ')+f'  {r[6]:.2f} +- {s[6]:.2f} | {r[4]:.3f} +- {s[4]:.3f}  {r[5]:.3f}  {r[7]:.2f} +- {s[7]:.2f} | {r[8]:.2f} | {rappaport(r[0]):.3f}')
    T=pd.DataFrame(T,columns='P_from P_to P n light light_err light_width light_share light_share_err heavy heavy_err heavy_width heavy_share heavy_share_err rest theory'.split());T.to_csv(H+'ridges.csv',index=False,lineterminator='\n');k=T.light.notna()&T.P.between(400,1100);print('lighter kind less theory, 400-1,100 d:',(T.light-T.theory)[k].round(3).tolist())
    print('share of each kind by the visible star\'s weight (lighter, heavier, rest)')
    for i,p in enumerate(PP): print('  ',p,'d:  '+'   '.join('%.1f-%.1f: %.2f %.2f %.2f'%(*m,*O[n*9+5*i+j][6:]) for j,m in enumerate(M)))
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;st=pd.read_csv(H+'stripping.csv');plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    f,a=plt.subplots(1,2,figsize=(12.5,5.2),sharey=True);X=np.logspace(np.log10(150),np.log10(2500),70);Y=np.arange(.25,.8,.0075)
    for ax,d,t in((a[0],R,f'Round orbits (e under 0.1), {len(R):,}'),(a[1],S,f'Stretched orbits (e 0.3 to 0.7), {len(S):,}')):
        ax.hist2d(d.period,d.m2_dark,bins=[X,Y],cmap='Blues');ax.set_xscale('log');ax.set_xticks([200,500,1000,2000],['200','500','1,000','2,000']);ax.minorticks_off();ax.set_xlabel('Orbital period (days)');ax.set_title(t,loc='left',fontsize=12)
    l=st[(st.Z==.008)&(st.star==1.2)&(st.branch=='first giant branch')&(st.period>200)];a[0].plot(l.period,l.core,color='#c2410c',lw=2);a[0].annotate('theory: giants stripped\nbefore helium lights',(600,.429),(700,.335),color='#c2410c',arrowprops=dict(arrowstyle='-',color='#c2410c'));a[0].axhline(.59,color='#15803d',lw=1.5,ls='--');a[0].text(160,.6,'barium above this line',color='#15803d',va='bottom');a[0].set_ylabel('Weight of the unseen partner (Suns)');plt.tight_layout();plt.savefig(H+'ridges.png',dpi=110)
