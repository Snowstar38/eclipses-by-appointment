"""The companions' own brightness at 3.4 microns against their masses (companion_glow.py), beside single red dwarfs: masses to absolute Ks by Mann et al. (2019), Ks - W1, W1 - W2, colours and temperatures by Pecaut & Mamajek's table (2022 April; pip package MeanStars).
Run from the repository root:  python3 reviews/duet-findings/infrared/glow_relation.py   > reviews/duet-findings/infrared/glow-relation-output.txt   (writes glow-relation.csv)"""
import os,sys,re,numpy as np,pandas as pd,scipy.optimize as so,MeanStars;D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import companion_glow as G
# single dwarfs
S=[l.split() for l in open(os.path.join(os.path.dirname(MeanStars.__file__),'EEM_dwarf_UBVIJHK_colors_Teff.txt')) if re.match(r'^(G[0-9]|K[0-9]|M[0-6])',l) and len(l.split())>30]
N='SpT Teff logT BCv logL Mbol R Mv BV BtVt GV BpRp GRp MG by UB VRc VIc VKs JH HK MJ MK KW1 W12 W13 W14 gr iz zY Msun'.split();S=pd.DataFrame([l[:31] for l in S],columns=N)
for c in N[1:]: S[c]=pd.to_numeric(S[c],errors='coerce')
S=S.sort_values('MK');S['W12']=S.W12.interpolate();S['MT']=S.MG-.00522555*S.BpRp**3+.0891337*S.BpRp**2-.633923*S.BpRp+.0324473
A=(-.642,-.208,-8.43e-4,7.87e-3,1.42e-4,-2.13e-4);mass=lambda k:10**sum(a*(np.asarray(k)-7.5)**i for i,a in enumerate(A))
_k=np.linspace(4.0,10.5,1300);_m=mass(_k);MK=lambda m:np.interp(-np.asarray(m,float),-_m,_k);tab=lambda c,k:np.interp(k,S.MK[S[c].notna()],S[c][S[c].notna()])
MW1=lambda m:MK(m)-tab('KW1',MK(m));MW2=lambda m:MW1(m)-tab('W12',MK(m));MT=lambda m:tab('MT',MK(m));TEFF=lambda m:tab('Teff',MK(m));RK=lambda k:1.9515-.3520*k+.01680*k*k   # radius: Mann et al. 2015
_w=_k-tab('KW1',_k);M_of_W1=lambda w:np.interp(w,_w,_m);K_of_W1=lambda w:np.interp(w,_w,_k)
mad=lambda x:1.4826*np.median(np.abs(x-np.median(x)))
def wm(x,e,s0=None):
    """Mean with an extra scatter chosen by likelihood, 3.5-sigma outliers dropped; mean, error, scatter, n."""
    x,e=np.asarray(x,float),np.asarray(e,float);k=np.abs(x-np.median(x))<3.5*np.hypot(e,.25)
    f=lambda q:.5*np.sum((x[k]-q[0])**2/(e[k]**2+q[1]**2)+np.log(e[k]**2+q[1]**2));q=min((so.minimize(f,[np.median(x[k]),s],method='Nelder-Mead') for s in(.05,.2)),key=lambda r:r.fun).x;return q[0],np.sum(1/(e[k]**2+q[1]**2))**-.5,abs(q[1]),int(k.sum())
def table():
    z=pd.read_csv(D+'/companion-glow.csv').merge(G.R.reset_index(),on='row_id');dm=5*np.log10(z.parallax/100)
    for b,f in(('w1',MW1),('w2',MW2)):
        s=z[b+'_s'].clip(lower=1e-4);z['M'+b]=z[b+'mag']+dm-2.5*np.log10(s);z['e'+b]=1.0857*z[b+'_e']/s;z['d'+b]=z['M'+b]-f(z.M2)
    z['sd1']=z.w1_s/z.w1_e;z['MT2']=z.Tmag+dm-.75*z.ag_gspphot.fillna(0)-2.5*np.log10(z.sec_depth.clip(lower=1e-5));z['eMT']=1.0857*z.sec_err/z.sec_depth
    z['phase_ok']=(z.sn>5)|(z.e_use==0);z['use']=z.phase_ok&(z.w1_ns>=2)&((z.w1_p-.95).abs()<np.maximum(.2,2*z.w1_pe))&(z.w1_pe<.25)&(z.w1_e<.03)&(z.parallax/z.parallax_error>20)
    return z
def weigh(z):
    """Masses from the companion's light alone (W1 and W2 together): M2, then the host's from Gaia's mass function, then R2 from the surface gravity that K1 and the eclipse's shape give; none uses the host's temperature or a stellar model."""
    w=1/(z.ew1**2+.03**2);v=1/(z.ew2**2+.03**2);v=v.where(z.Mw2.notna()&(z.w2_ns>=2),0);Kp=np.array([K_of_W1(a) for a in z.Mw1]);K2=z.Mw2+tab('W12',Kp)+tab('KW1',Kp);k=(w*Kp+v*K2.fillna(0))/(w+v);z['MKL']=k;z['eMK']=np.sqrt(1/(w+v))
    z['M2L']=mass(k);sl=np.abs(mass(k+.01)-mass(k-.01))/.02;z['eM2L']=np.hypot(sl*z.eMK,.022*z.M2L)
    f=z.M2**3/(z.M1+z.M2)**2;z['M1L']=np.sqrt(z.M2L**3/f)-z.M2L;h=lambda m,q:np.sqrt(m**3/q)-m;z['eM1L']=np.hypot(h(z.M2L+z.eM2L,f)-z.M1L,1.5*z.Kf*(z.M1L+z.M2L))
    z['R2L']=np.sqrt(6.6743e-8*z.M2L*1.98841e33/10**z.lg)/6.957e10;z['eR2L']=z.R2L*np.sqrt((.5*z.eM2L/z.M2L)**2+(1.1513*z.lg_err)**2);z['Rsingle']=RK(k);z['R1L']=z.R2L/z.k;return z
if __name__=='__main__':
    z=table();z['Kf']=(z.K_err/z.K_src).fillna(.03);z=weigh(z);u=z[z.use];print(len(z),'rows measured,',len(u),'usable;',(u.sd1>5).sum(),'second eclipses over 5 sigma in W1; primary depth over the TESS shape: median %.3f, scatter %.3f'%(u.w1_p.median(),mad(u.w1_p)))
    print('all usable rows with RUWE under 1.4, bright or not: magnitudes fainter (+) than a single dwarf of the same mass, with a normal scatter, by likelihood on the measured light itself (W1; W2)')
    u=u[u.ruwe<1.4];zz=np.linspace(-4,4,81);ww=np.exp(-zz*zz/2);ww/=ww.sum()
    def pop(i,b,f):
        x=u[i&u[b+'_s'].notna()&(u[b+'_e']<.05)];e0=10**(-.4*(f(x.M2)-x[b+'mag']-5*np.log10(x.parallax/100))).values;s_,e=x[b+'_s'].values,x[b+'_e'].values
        ll=lambda m,g:np.log((np.exp(-.5*((s_[:,None]-e0[:,None]*10**(-.4*(m+g*zz)))/e[:,None])**2)*ww).sum(1)+1e-9).sum()
        M=np.arange(-.6,1.2,.01);S_=np.arange(.02,.6,.02);L=np.array([[ll(m,g) for m in M] for g in S_]);p=np.exp(L-L.max());pm=p.sum(0);pm/=pm.sum();m=(pm*M).sum();return '%+.3f +- %.3f, scatter %.2f, %d'%(m,((pm*(M-m)**2).sum())**.5,S_[np.unravel_index(L.argmax(),L.shape)[0]],len(x))
    al=np.ones(len(u),bool);t5=(u.sn>5).values
    for n,i in [('all',al),('second eclipse seen by TESS (so its phase is known), as in every line below',t5)]+[(f'M2 {l}-{h}',t5&u.M2.between(l,h).values) for l,h in((.09,.3),(.3,.4),(.4,.5),(.5,.6),(.6,.76))]+[(f'P {l}-{h}',t5&u.P.between(l,h).values) for l,h in((0,4),(4,6),(6,10),(10,60))]+[(f'host {l}-{h} K',t5&u.Teff.between(l,h).values) for l,h in((4000,5700),(5700,6100),(6100,8000))]: print(f'     {n}: {pop(i,"w1",MW1)}; {pop(i,"w2",MW2)}')
    q=u[(u.sd1>4)].copy();print('companion fainter (+) or brighter (-) than a single dwarf of its mass, mag: mean +- error, scatter beyond the errors, n')
    for b in('w1','w2'):
        o=q[np.isfinite(q['d'+b])&(q['e'+b]<.4)];print(' ',b,'all: %+.3f +- %.3f, %.3f, %d'%wm(o['d'+b],o['e'+b]))
        for c,B in(('M2',((.1,.35),(.35,.45),(.45,.55),(.55,.65),(.65,.76))),('P',((0,4),(4,7),(7,12),(12,60))),('ruwe',((0,1.1),(1.1,1.4),(1.4,20))),('Teff',((4000,5800),(5800,6300),(6300,8000)))):
            for l,h in B:
                i=o[o[c].between(l,h)]
                if len(i)>4: print(f'     {c} {l}-{h}: %+.3f +- %.3f, %.3f, %d'%wm(i['d'+b],i['e'+b]))
    c=q[(q.ruwe<1.4)&(q.eMK<.25)].copy();ref=lambda m:RK(MK(m));print('scatter of the radii about one mass-radius line: masses from K1 %.3f, masses from light %.3f'%(mad(np.log(c.R2/c.M2**.95)),mad(np.log(c.R2L/c.M2L**.95))));print(len(c),'rows with RUWE under 1.4 and the light to 0.25 mag')
    for n,x,e in(("companion's mass from its light over the mass from K1 and the host's temperature",c.M2L/c.M2-1,c.eM2L/c.M2),("host's mass likewise",c.M1L/c.M1-1,c.eM1L/c.M1),("companion's radius over a single dwarf's of its light",c.R2L/c.Rsingle-1,np.hypot(c.eR2L/c.Rsingle,.33*c.eMK*0)),("host's radius over Gaia's",c.R1L/c.R1-1,c.eR2L/c.R2L)): print('  %s: %%+.3f +- %%.3f, scatter %%.3f, %%d'%n%wm(x,e))
    o=q[(q.ruwe<1.4)&(q.sn>5)].copy();o['dc']=o.MT2-o.Mw1-(tab('MT',o.MKL)-o.MKL+tab('KW1',o.MKL));o['ec']=np.hypot(o.eMT,o.ew1);print('colour, TESS minus W1, redder (+) than a single dwarf of its infrared light: %+.3f +- %.3f, scatter %.3f, %d'%wm(o.dc,o.ec))
    for l,h in((.2,.45),(.45,.6),(.6,.8)): i=o[o.M2L.between(l,h)];print(f'     {l}-{h} Msun: colour %+.3f +- %.3f, %.3f, %d'%wm(i.dc,i.ec),'; radius over a single dwarf\'s %+.3f +- %.3f, %.3f, %d'%wm(i.R2L/i.Rsingle-1,i.eR2L/i.Rsingle))
    U=pd.concat([pd.read_csv(f'{G.C}/published-{n}.csv') for n in('2312.11339','2502.09267','2610.18338')]).drop_duplicates('name');print('published companions, radius over a single dwarf\'s of the same mass (medians):',', '.join(f'{l}-{h}: %+.3f (%d)'%((lambda x:(np.median(x.R2/RK(MK(x.M2))-1),len(x)))(U[U.M2.between(l,h)])) for l,h in((.1,.2),(.2,.3),(.3,.45),(.45,.75))))
    if 'figure' in sys.argv:
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;F,ax=plt.subplots(1,2,figsize=(11,4.6));ink,blue,gr='#1f2933','#2563eb','#9aa5b1';j=u[t5&(u.w1_e/u.w1_s.clip(lower=1e-3)<.5)];a=ax[0];m=np.linspace(.1,.74,200)
        a.errorbar(j.M2,j.Mw1,yerr=j.ew1.clip(upper=1),fmt='o',ms=4,color=blue,ecolor='#bfd3fb',lw=1,label='companions, from their eclipses');a.plot(m,MW1(m),color=ink,lw=1.8,label='single red dwarfs');a.invert_yaxis();a.set_xlabel('mass from the host\'s swing (Suns)');a.set_ylabel('absolute magnitude at 3.4 microns');a.legend(frameon=False,fontsize=9);a.set_title('Companions shine like single dwarfs of their mass',loc='left',fontsize=10.5)
        a=ax[1];a.errorbar(c.M2L,c.R2L,xerr=c.eM2L,yerr=c.eR2L,fmt='o',ms=4,color=blue,ecolor='#bfd3fb',lw=1);k=np.linspace(4.2,7.8,100);a.plot(mass(k),RK(k),color=ink,lw=1.8);a.set_xlabel('mass from infrared light (Suns)');a.set_ylabel('radius from the eclipse (Suns)');a.set_title('... and are a few per cent smaller',loc='left',fontsize=10.5)
        for a in ax: a.grid(alpha=.2);a.spines[['top','right']].set_visible(False)
        plt.tight_layout();plt.savefig(D+'/companion-glow.png',dpi=110)
    print(q[['row_id','P','M1','M2','R2','w1_s','w1_e','Mw1','dw1','ew1','dw2','ew2','ruwe','M2L','eM2L','M1L','eM1L','R2L','eR2L','Rsingle','R1L','R1','mh_gspphot']].sort_values('dw1').round(3).to_string())
    z['use']&=z.ruwe<1.4;z=z[['row_id','tic','P','T0','ruwe','Teff','sec_depth','sn','w1mag','w1_s','w1_e','w1_ns','w1_p','w1_pe','w2mag','w2_s','w2_e','Mw1','ew1','dw1','Mw2','ew2','dw2','M1','M2','R2','M2L','eM2L','M1L','eM1L','R2L','eR2L','Rsingle','use']]
    z.round(5).to_csv(D+'/glow-relation.csv',index=False,lineterminator='\n')
