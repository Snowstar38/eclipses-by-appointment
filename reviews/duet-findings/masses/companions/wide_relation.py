"""Do close partners swell red dwarfs?  Weighs the companions of wide-fits.csv exactly as relation.py weighs those of fits.csv and sets the radii at fixed mass against period, 2 to 400 d.
Sky-measured K1 is first corrected for the companion's own light, which pulls the photocentre toward it.
python3 reviews/duet-findings/masses/companions/wide_relation.py > .../wide-relation-output.txt   (writes wide-companions.csv; 20 s)"""
import os,sys,io,contextlib,warnings;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);warnings.filterwarnings('ignore')
import numpy as np,pandas as pd,scipy.optimize as so
import relation as L
def weigh(d,sky=None):
    """d: P,e,e_use set as relation.py; columns lg lrho k sini K Teff"""
    X=np.log10(d.Teff)-4.1;K=d.K.values.copy();rho2=0.;lg0=d.lg.values.copy();sky=np.zeros(len(d),bool) if sky is None else np.asarray(sky)
    for it in range(12):
        F=1.0361e-7*K**3*d.P*(1-d.e_use**2)**1.5/d.sini**3;lg=lg0+np.log10(K/d.K.values)
        r1=np.log10(np.maximum(10**d.lrho-d.k**3*rho2,.3*10**d.lrho));M1=10**(.458+1.430*X+.329*X**2-.042*r1+.067*r1**2+.010*r1**3)
        M2=np.array([so.brentq(lambda m:m**3/(M+m)**2-q,1e-5,90) if np.isfinite(q+M) else np.nan for q,M in zip(F,M1)]);R2=np.sqrt(6.6743e-8*M2*1.98841e33/10**lg)/6.957e10;rho2=M2/R2**3
        if sky.any():
            MG2=np.interp(M2,[.1,.15,.2,.3,.4,.5,.6,.7,.8,.9],[14.5,12.8,12.0,11.0,10.1,9.2,8.2,7.2,6.4,5.7]);l=10**(-.4*(MG2-d.MG));b=l/(1+l);B=M2/(M1+M2);K=np.where(sky,d.K.values*B/np.maximum(B-b,.3*B),d.K.values)
    return M1,M2,R2,lg,K
if __name__=='__main__':
    s=pd.read_csv(H+'wide-sample.csv');f=pd.read_csv(H+'wide-fits.csv');g=pd.read_csv(H+'wide-gaia-dr3.csv').drop_duplicates('source_id')
    d=f[f.note=='ok'].drop(columns='note').merge(s.drop(columns=['P','T0']),on='row_id').merge(g.drop(columns=['b','l']),left_on='sid',right_on='source_id',how='left')
    d['MG']=d.phot_g_mean_mag+5*np.log10(d.parallax/100)-d.ag_gspphot.fillna(0);d['Teff']=d.teff_gspphot.fillna(d.rv_template_teff)
    x=d.Teff-5772;bc=.06+6.731e-5*x-6.647e-8*x**2+2.859e-11*x**3-7.197e-15*x**4;d['R1']=np.sqrt(10**(-.4*(d.MG+bc-4.74)))*(5772/d.Teff)**2
    k=pd.read_csv(H+'wide-dr4-k1.csv').set_index('row_id');old='sky' in sys.argv        # DR4's own K1 (the house's join); 'sky' leaves the photocentre's in place
    if not old: v=d.row_id.isin(k.index);d.loc[v,'K']=d.row_id[v].map(k.K1);d.loc[v,'K_err']=d.row_id[v].map(k.K1_err)
    sky=d.row_id.str[0].eq('T')&(old|~d.row_id.isin(k.index));T_=d.row_id.str[0].eq('T');d['Kf']=(d.K_err/d.K).fillna(.05);ee=d.e_err.fillna(pd.Series(np.where(T_,.6*d.Kf,.03),d.index));e=d.e;c=(e<3*ee);d['e_use']=np.where(c,0,e)
    Fo=np.sqrt(1-e**2)/(1+d.esinw);Fn=np.where(c,1.,Fo);d['lg']+=2*np.log10(Fn/Fo)-np.where(c,.5*np.log10(1-e**2),0);d['lrho']+=3*np.log10(Fn/Fo);d['aR']*=Fn/Fo
    d['es_e']=np.where(c,np.minimum(ee,.03)*.7,np.hypot(ee*np.sin(np.radians(d.w)),e*np.cos(np.radians(d.w))*np.radians(d.w_err).fillna(ee/e.clip(lower=.02))))
    d['M1'],d['M2'],d['R2'],d['lg'],d['Kc']=weigh(d,sky);d['sky']=T_
    d['R1_ratio']=d.R2/d.k/d.R1;d['lg_err']=np.sqrt(d.lg_e**2+(.434*d.Kf)**2+(.868*d.es_e)**2+.01**2)
    d['shape_ok']=(d.lg_e<.06)&(d.b+d.k<1)&(d.beta<2.5)&(d.depth_scatter<.12)&(abs(np.log(d.depth/d.d1))<.3)&(d.type!='OrbitalAlternative')&(d.n_ecl>=1)
    d['good']=d.shape_ok&(d.Kf<.12)&(d.es_e<.08)&d.M2.between(.09,.75);d['dR']=d.R2/L.ref(d.M2)-1;d['dR_err']=np.hypot(1.15*d.lg_err/2,.9*d.Kf)
    print(len(s),'in the sample,',len(d),'fitted,',d.shape_ok.sum(),'with a good shape,',d.good.sum(),'clean');print('losses:',{n:int((~v).sum()) for n,v in dict(lg_e=d.lg_e<.06,graze=d.b+d.k<1,beta=d.beta<2.5,depth=abs(np.log(d.depth/d.d1))<.3,Kf=d.Kf<.12,es=d.es_e<.08,M2=d.M2.between(.09,.75),alt=d.type!='OrbitalAlternative').items()})
    o=L.d[L.d.good&~L.d.row_id.isin(s.row_id)].copy();o['es_e_']=o.es_e;o['sky']=False;o['set']='close';w=d[d.good].copy();w['set']='wide'
    C=['row_id','set','sky','P','M1','M2','R2','R1','R1_ratio','k','dR','dR_err','lg','lg_err','Teff','mh_gspphot','gaia_g_mag','esinw','es_e','Kf','ruwe','b','depth'];o['Teff']=o.Teff;w['gaia_g_mag']=w.g;w['ruwe']=np.nan
    a=pd.concat([o[C],w[C]]);a.to_csv(os.devnull if old else H+'wide-companions.csv',index=False,lineterminator='\n',float_format='%.5g')
    q=a[abs(a.dR)<.3]
    print('radius over the yardstick, minus 1, by period')
    for u,v in((0,4),(4,7),(7,12),(12,20),(20,35),(35,60),(60,120),(120,500)):
        z=q[q.P.between(u,v)];print(f'  {u}-{v} d:'+'; '.join(f' {n} %+.3f +- %.3f (%d)'%L.med(y.dR) for n,y in(('all',z),('M2 .1-.35',z[z.M2<.35]),('.35-.55',z[z.M2.between(.35,.55)]),('.55-.75',z[z.M2>.55]),('velocities',z[~z.sky]),('T rows',z[z.sky]))if len(y)>3)+f'; R1 ratio {z.R1_ratio.median():.3f}, M2 {z.M2.median():.2f}')
    T=lambda w:[('log P',np.log10(w.P.values/10)),('M2',(w.M2.values-.4)/.1),('Teff',(w.Teff.values-6000)/500),('M1',(w.M1.values-1.1)/.1)]
    print('regressions');
    for n,z in(('all',q),('velocities only',q[~q.sky]),('wide sample only',q[q.set=='wide']),('|e sin w| < .1',q[abs(q.esinw)<.1]),('dR_err<.06',q[q.dR_err<.06]),('M2<.35',q[q.M2<.35]),('M2>.35',q[q.M2>=.35]),('R1 ratio .9-1.1',q[q.R1_ratio.between(.9,1.1)]),('G<12',q[q.gaia_g_mag<12])): print(' '+n,end='');L.reg(z,'dR',T(z),.05)
