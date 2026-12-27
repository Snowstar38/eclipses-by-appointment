"""Gaia DR3 2031283758848615168 (G 13.3, RA 295.8047 +28.2523) and 4255056952441657856: red giants on 276- and 281-d orbits whose light is drawn out by tides and that hide their partners for five and three weeks.
ZTF's green and red light, NEOWISE's two bands, folded; a Roche model (ellc, circular orbit) with one geometry for all bands: r1 = hidden star's radius / a, the giant's share of its lobe, inclination, q = M_giant / M_partner,
and for each band the partner's surface brightness over the giant's, the light the giant returns, and a zero point.  Gaia DR4's K1 (the giant's own velocity) sets the scale: a = K1 P sqrt(1-e^2) / (2 pi sin i) (1 + q).
Errors are the scatter of each band about the fit (the giants flicker by some hundredths).  Needs ellc.
Run from the repository root:  python3 reviews/duet-findings/faint-giants/lobe_giant.py [fetch|show]   (fetch: NEOWISE into ~/.cache/duet-ztf-giants/lobe-wise.csv; show: lobe-giant.png)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../infrared'];C=os.path.expanduser('~/.cache/duet-ztf-giants/')
from scipy.optimize import least_squares;from concurrent.futures import ProcessPoolExecutor
ID={'2031283758848615168':(275.9256,2319.12),'4255056952441657856':(281.346,2328.189)};LAM=dict(g=.476,r=.642,w1=3.35,w2=4.6)
def gaia(i): return pd.read_csv('reviews/2026-12-10-fable51-run107-giants/giants_dr4.csv').set_index('source_id').loc[int(i)]
def lobe(x): c=x**(1/3);return .49*c*c/(.6*c*c+np.log(1+c))
def light(i):
    """band -> BTJD, relative flux; one median a night and band"""
    import wide_giants as W;q=pd.concat([d[d.source_id==int(i)] for d in map(pd.read_parquet,W.shards())]);O={}
    for b in 'gr':
        A=[]
        for _,z in q[q.band==b].groupby('obj'):
            if len(z)>=40: A.append(z)
        m0=np.median(A[int(np.argmax([len(a) for a in A]))].mag);T,F=[],[]
        for z in A:
            n=np.floor(z.t);g=z.groupby(n).agg(t=('t','mean'),m=('mag','median'));T.append(g.t.values);F.append(10**(-.4*(g.m.values-m0)))
        O[b]=(np.concatenate(T),np.concatenate(F),np.concatenate([np.full(len(t),k) for k,t in enumerate(T)]))
    w=pd.read_csv(C+'lobe-wise.csv',dtype=dict(row_id=str));w=w[w.row_id==i]
    for b in('w1','w2'):
        z=w[w[b+'mpro'].notna()];g=z.groupby(np.floor(z.btjd/3)).agg(t=('btjd','mean'),m=(b+'mpro','median'));O[b]=(g.t.values,10**(-.4*(g.m.values-g.m.median())),np.zeros(len(g),int))
    return O
def gd(T,b,l): x=1.4388e4/(l*T);return x/(1-np.exp(-x))*b
def curve(p,ph,l,T,sb,heat):
    import ellc;r1,fill,inc,q=p[:4];u=.75 if l<1 else .25
    return ellc.lc(ph,radius_1=r1,radius_2=fill*lobe(q),sbratio=1/sb,incl=inc,t_zero=0,period=1,q=q,shape_1='sphere',shape_2='roche',ld_1='lin',ld_2='lin',ldc_1=.5 if l<1 else .2,ldc_2=u,gdc_2=gd(T,.08,l),heat_2=heat,grid_1='sparse',grid_2='sparse',verbose=0)
def model(p,O,P,T0,T,grid=None):
    """per band: residuals over error, or the curve on a grid"""
    R=[];out={};k=6
    for b,(t,f,s) in O.items():
        sb,heat=np.exp(p[k]),p[k+1];k+=2;ph=((t-T0-p[4])/(P+p[5])+.5)%1-.5;x=np.linspace(-.5,.5,121);x=np.unique(np.r_[x,np.linspace(-.09,.09,73)]);y=curve(p,x,LAM[b],T,sb,heat);m=np.interp(ph,x,y);z=np.empty(len(t))
        for v in np.unique(s): j=s==v;c=np.sum(m[j]*f[j]/m[j]**2)/j.sum();z[j]=f[j]/(c*m[j])-1
        e=ERR[b];R.append(z/e);out[b]=(ph,z,x,y,t)
    return out if grid else np.concatenate(R)
ERR=dict(g=.05,r=.045,w1=.03,w2=.03)
LO=np.array([.003,.5,60,.1,-3,-2]);HI=np.array([.2,.9999,90,6,3,2])
def fit(a):
    i,q0,inc0,fill0=a;P,T0=ID[i];O=light(i);T=gaia(i).teff_gspphot;x0=np.r_[.06,fill0,inc0,q0,0,0,sum([[np.log(s),.3] for s in(20,14,2.,2.)],[])];lo=np.r_[LO,[-3,0]*4];hi=np.r_[HI,[6,2]*4]
    try: z=least_squares(model,x0,args=(O,P,T0,T),bounds=(lo,hi),loss='soft_l1',x_scale=np.r_[.02,.05,2,.3,.3,.1,[.3,.3]*4],diff_step=2e-3,max_nfev=40)
    except Exception as e: return i,1e9,x0,None
    return i,2*z.cost,z.x,z.jac
def boot(a):
    """the fit again on 20-day blocks of light drawn with replacement, and K1 drawn from Gaia's error"""
    i,p,n=a;P,T0=ID[i];O=light(i);T=gaia(i).teff_gspphot;g=np.random.default_rng(n);Q={}
    for b,(t,f,s) in O.items(): u=np.floor(t/20);k=np.concatenate([np.flatnonzero(u==v) for v in g.choice(np.unique(u),len(np.unique(u)))]);Q[b]=(t[k],f[k],s[k])
    lo=np.r_[LO,[-3,0]*4];hi=np.r_[HI,[6,2]*4];x0=np.clip(p,lo+1e-3*(hi-lo),hi-1e-3*(hi-lo))
    try: z=least_squares(model,x0,args=(Q,P,T0,T),bounds=(lo,hi),loss='soft_l1',x_scale=np.r_[.02,.05,2,.3,.3,.1,[.3,.3]*4],diff_step=2e-3,max_nfev=15)
    except Exception: return None
    x=z.x;s=gaia(i);d=scale(i,x,g.normal(s.k1,s.k1_error));return dict(gaia=i,r_partner=x[0],lobe=x[1],inc=x[2],q=x[3],P=P+x[5],**{f'sb_{b}':np.exp(x[6+2*k]) for k,b in enumerate(O)},**d)
def scale(i,p,K=None):
    s=gaia(i);P,_=ID[i];e=s.eccentricity;K=K or s.k1;a2=K*P*86400/(2*np.pi*np.sin(np.radians(p[2])))/6.957e5;a=a2*(1+p[3]);M=(a/215.032)**3/(P/365.25)**2;m2=M*p[3]/(1+p[3]);return dict(a=a,giant=m2,partner=M-m2,R_giant=p[1]*lobe(p[3])*a,R_partner=p[0]*a)
if __name__=='__main__':
    if 'fetch' in sys.argv: import neowise;f=pd.DataFrame({i:dict(ra_deg=gaia(i).ra,dec_deg=gaia(i).dec) for i in ID}).T;neowise.fetch(list(f.index),12,f).to_csv(C+'lobe-wise.csv',index=False);sys.exit()
    J=[(i,q,inc,fi) for i in ID for q in(.5,1.,2.) for inc,fi in((88,.95),(82,.99))]
    with ProcessPoolExecutor(4) as ex: Z=list(ex.map(fit,J))
    B={}
    for i in ID:
        z=sorted([v for v in Z if v[0]==i],key=lambda v:v[1]);B[i]=z[0];s=gaia(i);O=light(i);out=model(z[0][2],O,*ID[i],s.teff_gspphot,1);print(f'\nGaia {i}: G {s.g:.2f}, {s.teff_gspphot:.0f} K, log g {s.logg_gspphot:.2f}, K1 {s.k1:.1f} +- {s.k1_error:.1f} km/s, e {s.eccentricity:.2f} +- {s.eccentricity_error:.2f}');print('chi2 of the starts',[round(v[1],1) for v in z],'points',{b:len(v[0]) for b,v in O.items()},'scatter',{b:round(1.4826*np.median(np.abs(v[1])),3) for b,v in out.items()})
        for v in z[:4]:
            p=v[2];d=scale(i,p);print('  r_partner/a %.4f  lobe share %.3f  i %.1f  q %.2f'%tuple(p[:4]),'| surface brightness partner/giant',{b:round(float(np.exp(p[6+2*k])),1) for k,b in enumerate(O)},'| returned light',{b:round(float(p[7+2*k]),2) for k,b in enumerate(O)},'|',{k:round(float(x),2) for k,x in d.items()},f'P {ID[i][0]+p[5]:.3f}')
    with ProcessPoolExecutor(4) as ex: Y=pd.DataFrame([v for v in ex.map(boot,[(i,B[i][2],n) for i in ID for n in range(60)]) if v])
    print('\nerrors: 16, 50 and 84 per cent of 60 redrawings of the light in 20-day blocks, with Gaia K1 drawn from its error');[print(i,'\n',g.drop(columns='gaia').quantile([.16,.5,.84]).round(3).to_string()) for i,g in Y.groupby('gaia')]
    if 'show' in sys.argv:
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;plt.rcParams.update({'font.size':11,'text.color':'#0b0b0b','axes.labelcolor':'#52514e','xtick.color':'#52514e','ytick.color':'#52514e'});K=dict(g=('#2e8b57','ZTF green'),r=('#c8402f','ZTF red'),w1=('#4a3aa7','NEOWISE 3.4 μm'))
        fig,ax=plt.subplots(1,2,figsize=(12,4.6),sharey=True,facecolor='#fcfcfb')
        for a,i,n in zip(ax,ID,('276 days: the giant fills its lobe','281 days')):
            O=light(i);out=model(B[i][2],O,*ID[i],gaia(i).teff_gspphot,1)
            for k,b in enumerate(('g','r','w1')):
                ph,z,x,y,_=out[b];y0=np.max(y);m=np.interp(ph,x,y)/y0;off=-.12*k;order=np.argsort(np.r_[x,x+1])
                for d in(0,1): a.plot(ph+d,m*(1+z)+off,'o',ms=3,color=K[b][0],mec='none',alpha=.5);a.plot(x+d,y/y0+off,color=K[b][0],lw=1.4,label=K[b][1] if d==0 else None)
            a.set_xlim(-.3,1.3);a.set_title(f'Gaia {i}, {n}',loc='left',fontsize=11);a.set_facecolor('#fcfcfb');a.grid(axis='y',color='#e4e3df',lw=.7);a.set_axisbelow(True);[a.spines[w].set_visible(False) for w in('top','right','left')];a.tick_params(length=0);a.set_xlabel('orbits from mid-eclipse')
        ax[0].set_ylabel('light (bands set apart)');fig.legend(*ax[0].get_legend_handles_labels(),loc='upper center',ncol=3,frameon=False);fig.tight_layout(rect=(0,0,1,.93));fig.savefig(H+'lobe-giant.png',dpi=110)
