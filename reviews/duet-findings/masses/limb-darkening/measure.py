"""How dark the edges of the catalogue's stars are, from the red dwarfs that cross them.
The folded primary eclipses of companions/eclipse_fit.py (QLP, up to eight sectors) are fitted again with the star's limb darkening free: k, speed, h1 and h2 on a grid of impact parameters, a quadratic baseline solved along.
h1 = I(mu 2/3) and h2 = h1 - I(mu 1/3) are Maxted's (2023, arXiv 2212.09117) numbers, the two that a transit measures almost independently; quadratic law u2 = 4.5 (h1 + h2 - 1), u1 = 3 h2 - u2.  h2 has a prior of +-0.05 about Claret's (2017)
value, h1 none.  Each b is weighted by its chi2 and the width of its solution; the chi2 is scaled as in eclipse_fit.py.
FREE=1 lets any other light in the aperture float (+-0.5), so that only the shape of the eclipse's floor speaks; INJL=x hides a share x of foreign light in the injected eclipses.
Modes: (none) the clean companions with b < 0.6 -> stars.csv;  hosts  the ten planet hosts that Maxted measured with TESS -> planet-hosts.csv;  control  planet-hosts-sample.csv (planet_hosts.py) -> control.csv;  inject  known h1 put back into 120 stars' own residuals -> inject.csv
Run from the repository root:  python3 reviews/duet-findings/masses/limb-darkening/measure.py [hosts|inject]"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','companions'))
import eclipse_fit as E,numpy as np,pandas as pd,math,pickle;from scipy.optimize import least_squares;from scipy.interpolate import LinearNDInterpolator;from multiprocessing import Pool
E.PROFILE=True;FREE=int(os.environ.get('FREE','0'));INJL=float(os.environ.get('INJL','0'));CA=os.path.expanduser('~/.cache/limb-profiles.pkl')
c=pd.read_csv(os.path.join(H,'claret2017-tess.csv'));c['h1']=1-c.aLSM/3-c.bLSM/9;c['h2']=c.aLSM/3+c.bLSM/3;IT=LinearNDInterpolator(np.c_[c.Teff/1000,c.logg,c.Z],c[['h1','h2']].values)
def model(T,g,z=0.): return IT(np.clip(T,3600,9400)/1000,np.clip(g,3.51,4.99),np.clip(z,-.99,.49))
def uu(h1,h2): u2=4.5*(h1+h2-1);return 3*h2-u2,u2
def fit(q,T,g,l2=None):
    G,w,dm=q['G'],q['w'],q['dm'];l2=q['l2'] if l2 is None else l2;m1,m2=model(T,g);SL=.5 if FREE else 1e-5
    def lin(A,m): B=np.c_[np.ones(len(A)),A[:,0]/(12*w),(A[:,0]/(12*w))**2]*(1-m)[:,None]/A[:,2:3];y=A[:,1]/A[:,2];co,*_=np.linalg.lstsq(B,y,rcond=None);return y-B@co
    def mod(p,b,A,sm): return E.tr(A[:,0],p[0],b,p[1],*uu(p[2],p[3]),sm)/(1+l2)*(1-p[4])
    f=lambda p,b,sc=1.:np.r_[np.concatenate([lin(A,mod(p,b,A,sm))/sc for A,sm in G]),(p[3]-m2)/.05,p[4]/SL]
    N=sum(len(A) for A,_ in G);k0=math.sqrt(dm/1.15);Z=[];p0=None
    for b in np.r_[np.arange(0,.7,.07),np.arange(.7,1.01,.06)]:
        s=[k0,2*math.sqrt(max((1+k0)**2-b*b,.05))/(w*24),float(m1),float(m2),0.];z=min((least_squares(f,a,args=(b,),x_scale=[.01,.02*s[1],.03,.03,.03 if FREE else 1e-6],bounds=([.005,.01,.4,-.3,-.6],[1.4,50,1.15,.7,.6]),max_nfev=25) for a in([p0,s] if p0 is not None and b<.1 else [p0 or s])),key=lambda v:v.cost);p0=list(z.x);Z.append((b,z))
    c2=np.array([2*z.cost for _,z in Z]);i=c2.argmin();rc=max(1,c2.min()/(N-3*len(G)-4-FREE));rr=[]
    for A,sm in G: r=lin(A,mod(Z[i][1].x,Z[i][0],A,sm));r=r/np.std(r);n=len(r)//5;rr.append(r[:n*5].reshape(-1,5).mean(1)*5**.5)
    be=max(1,np.std(np.concatenate(rr)));sc=rc*be**2;C=[]
    for b,z in Z: J=z.jac.copy();J[:-2]/=sc**.5;C.append(np.linalg.pinv(J.T@J))
    bb=np.array([b for b,_ in Z]);X=np.array([z.x for _,z in Z]);lw=-.5*(c2-c2.min())/sc+.5*np.log([max(np.linalg.det(v[2:,2:]),1e-14) for v in C]);fb=np.linspace(0,bb[-1],300);L=np.interp(fb,bb,lw);W=np.exp(L-L.max());W/=W.sum()
    o=dict(b=(W*fb).sum(),chi=c2.min()/N,beta=be,b_e=math.sqrt((W*fb**2).sum()-(W*fb).sum()**2))
    for n,j in(('k',0),('v',1),('h1',2),('h2',3),('l3',4)): y=np.interp(fb,bb,X[:,j]);v=np.interp(fb,bb,[a[j,j] for a in C]);m=(W*y).sum();o[n]=m;o[n+'_e']=math.sqrt((W*(v+(y-m)**2)).sum())
    o['best']=(Z[i][0],Z[i][1].x);o['mod1'],o['mod2']=float(m1),float(m2);return o
LC={}          # companion's share of the light beside the star's, from its mass where no second eclipse is tabled
def star(a):
    r,T,g=a
    try:
        q=PR[r];o=fit(q,T,g,LC.get(r));o.update(row_id=r,n=q['n'],depth=q['dm']);return o
    except Exception as ex: return dict(row_id=r,note=repr(ex)[:80])
def inj(a):
    r,T,g,h=a;q=PR[r];o=fit(q,T,g);b,p=o['best'];p=np.r_[p[:4],0];G=[];rng=np.random.default_rng(abs(hash(r))%2**32)
    for A,sm in q['G']:
        m=E.tr(A[:,0],p[0],b,p[1],*uu(p[2],p[3]),sm)/(1+q['l2']);B=np.c_[np.ones(len(A)),A[:,0],A[:,0]**2]*(1-m)[:,None];co,*_=np.linalg.lstsq(B/A[:,2:3],A[:,1]/A[:,2],rcond=None);R=A[:,1]-B@co
        m2=E.tr(A[:,0],p[0],b,p[1],*uu(h,o['mod2']),sm)/(1+q['l2'])*(1-INJL);D=A.copy();D[:,1]=(1-m2)+np.roll(R,rng.integers(8,len(R)-8));G.append((D,sm))
    z=fit(dict(q,G=G),T,g);return dict(row_id=r,h1_in=h,h1=z['h1'],h1_e=z['h1_e'],h2_in=o['mod2'],h2=z['h2'],h2_e=z['h2_e'],b_in=b,b=z['b'])
def profiles(ids):
    P=pickle.load(open(CA,'rb')) if os.path.exists(CA) else {};m=[i for i in ids if i not in P]
    if m:
        E.fetch(m)
        with Pool(4) as p:
            for o in p.imap_unordered(E.job,m,chunksize=2): P[o['row_id']]=o
        pickle.dump(P,open(CA,'wb'))
    return {i:P[i] for i in ids if 'G' in P.get(i,{})}
HOSTS=[('HD 271181',179317684,4.23112,6495,4.20,.901,.009,.17,.02),('KELT-23',458478250,2.255288,5899,4.46,.86,.01,.17,.01),('KELT-24',349827430,5.551493,6509,4.25,.893,.002,.142,.007),('TOI-1181',229510866,2.103195,6121,4.23,.875,.006,.18,.02),('TOI-1268',142394656,8.157728,5290,4.52,.860,.009,.20,.02),
 ('TOI-1296',219854185,3.944373,5603,4.10,.85,.01,.18,.02),('WASP-18',100100827,.941452,6599,4.43,.875,.005,.15,.01),('WASP-62',149603524,4.411953,6355,4.39,.889,.003,.133,.009),('WASP-100',38846515,2.849382,6877,4.19,.88,.02,.14,.01),('WASP-126',25155310,3.288801,5746,4.33,.864,.005,.20,.02)]
if __name__=='__main__':
    md=sys.argv[1] if len(sys.argv)>1 else ''
    if md=='hosts':
        D=pd.DataFrame(HOSTS,columns='name tic P Teff logg h1_pub h1_pub_e h2_pub h2_pub_e'.split()).set_index('name');dur={'HD 271181':4.6,'KELT-23':2.3,'KELT-24':4.3,'TOI-1181':4.1,'TOI-1268':4.0,'TOI-1296':5.0,'WASP-18':2.2,'WASP-62':3.8,'WASP-100':3.8,'WASP-126':3.5}
        import qlp
        S=pd.DataFrame(dict(tic=D.tic,eclipse_period_d=D.P,gaia_K1_kms=1.,gaia_eccentricity=0.,Teff=D.Teff,d1=.01,d2=np.nan,dur=pd.Series(dur),w=np.nan));S['secs']=[' '.join(str(s) for s in qlp.allsec(int(t),range(27,96))) for t in D.tic];E.S=S;PR=profiles(list(D.index));A=[(r,D.Teff[r],D.logg[r]) for r in PR]
    elif md=='control':
        D=pd.read_csv(os.path.join(H,'planet-hosts-sample.csv')).set_index('ID');import qlp;T14=D.period*24/np.pi*np.arcsin(np.clip(1.05/(4.2083*D.hoststar_mass**(1/3)*D.period**(2/3)/D.hoststar_radius),0,.9))
        S=pd.DataFrame(dict(tic=D.index,eclipse_period_d=D.period,gaia_K1_kms=1.,gaia_eccentricity=0.,Teff=D.hoststar_temperature,d1=.01,d2=np.nan,dur=T14,w=np.nan),index=D.index);S['secs']=[' '.join(str(s) for s in qlp.allsec(int(t),range(56,96))) for t in D.index];E.S=S;PR=profiles(list(D.index));A=[(r,D.hoststar_temperature[r],D.logg_host[r]) for r in PR]
    else:
        C=pd.read_csv(os.path.join(H,'..','companions','companions.csv')).set_index('row_id');C=C[(C.b<.6)&(C.b_e<.25)&(C.k<.35)&(C.dR.abs()<.2)];S=E.S;g=4.4377+np.log10(C.M1)-2*np.log10((C.M1/10**C.lrho)**(1/3));PR=profiles(list(C.index));MT=np.interp(C.M2,[.1,.2,.3,.4,.5,.6,.7],[12.,10.3,9.6,8.8,8.0,7.1,6.2]);LC.update({r:10**(-.4*(m-(S.MG[r]-.45))) for r,m in zip(C.index,MT) if not(PR.get(r,{}).get('l2',0)>0) and S.MG[r]==S.MG[r]});A=[(r,S.Teff[r],g[r]) for r in PR]
    print(len(A),'profiles',flush=True)
    if md=='inject':
        rng=np.random.default_rng(2);A=[A[i] for i in rng.permutation(len(A))[:120]];A=[(r,T,g,float(model(T,g)[0])+d) for (r,T,g),d in zip(A,rng.choice([-.03,0,.03],len(A)))]
    with Pool(4) as p: O=pd.DataFrame(p.map(inj if md=='inject' else star,A,chunksize=1)).set_index('row_id')
    if 'best' in O: O=O.drop(columns='best')
    if md=='hosts': O=O.join(D)
    elif md=='control': O['Teff']=D.hoststar_temperature;O['logg']=D.logg_host;O['mh']=D.hoststar_metallicity;O['P']=D.period;O['name']=D.name
    elif md=='': O['Teff']=[S.Teff[r] for r in O.index];O['logg']=g.reindex(O.index);O['k_fixed']=C.k.reindex(O.index)
    O.round(5).to_csv(os.path.join(H,dict(hosts='planet-hosts.csv',control='control.csv',inject='inject.csv').get(md,'stars.csv').replace('.csv','-free-light.csv' if FREE else '.csv')),lineterminator='\n');pd.set_option('display.width',250)
    if md not in('','control'): print(O.round(3).to_string())
