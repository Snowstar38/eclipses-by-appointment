"""R801: the white dwarf beside the pair, from its FUV light (GALEX) and G magnitude (Gaia DR3 2253708741967579008) at the pair's distance.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/r801.py > reviews/duet-findings/ultraviolet/r801-output.txt"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import numpy as np,cooling as wdfit
T=wdfit.tab(); R=[]
for m,g in T.items():
    g=g[(g.Teff>10000)&(g.Teff<60000)]
    for t in np.arange(12000,45000,200):
        F,G,A=[np.interp(t,g.Teff,g[b]) for b in('FUV','G3','Age')]
        for E in np.arange(0,.0481,.008):
            for d in(-1,0,1):
                mu=5*np.log10(1000/(2.53+d*.02))-5; R.append((((F+mu+7.25*E-17.925)/.08)**2+((G+mu+2.4*E-18.911)/.05)**2+d*d+((E-.025)/.02)**2,m,t,E,A,np.interp(t,g.Teff,g.NUV)+mu+7.15*E))
R=np.array(R); w=np.exp(-.5*(R[:,0]-R[:,0].min())); pm={.4:.05,.5:.15,.6:.5,.7:.18,.8:.07,.9:.03,1.0:.02,1.2:.02}; 
for lab,pr in(('flat',np.ones(len(R))),('field white dwarfs mass',np.array([pm[round(x,1)] for x in R[:,1]]))): q=w*pr; q/=q.sum(); m=[(q*R[:,i]).sum() for i in range(1,6)]; s=[np.sqrt((q*(R[:,i]-m[i-1])**2).sum()) for i in range(1,6)]; print(lab,'M %.2f+-%.2f T %.0f+-%.0f E %.3f age %.0f+-%.0f Myr NUV %.2f'%(m[0],s[0],m[1],s[1],m[2],m[3]/1e6,s[3]/1e6,m[4]))
for m in T: k=R[:,1]==m; j=R[k][R[k][:,0].argmin()]; print(m,'chi2 %.1f T %.0f age %.0f Myr'%(j[0],j[2],j[4]/1e6),end=' | ')
f=1.0361e-7*33.47**3*28.999*(1-.128498**2)**1.5; print('\nf %.4f'%f,[(m1,round(float(next(x for x in np.arange(.2,3,.001) if x**3/(m1+x)**2>=f)),2)) for m1 in(1.0,1.15,1.3)],'sep au',2.16*1000/2.514)
