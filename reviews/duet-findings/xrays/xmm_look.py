"""What XMM-Newton adds: luminosities beside eROSITA's, X-rays inside and outside the eclipses that an observation happened to cover, and A87's climb.
Run from the repository root:  python3 reviews/duet-findings/xrays/xmm_look.py > reviews/duet-findings/xrays/xmm-look-output.txt"""
import os,numpy as np,pandas as pd;from scipy.optimize import minimize;H=os.path.dirname(os.path.abspath(__file__));U=H+'/../'
s=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id');x=pd.read_csv(H+'/xmm.csv').set_index('row_id');k=pd.read_csv(U+'old-stars/kinematics.csv').dropna(subset=['row_id']).drop_duplicates('row_id').set_index('row_id');st=pd.read_csv(H+'/stars.csv').set_index('row_id');d=pd.read_csv(H+'/detected.csv').set_index('row_id')
x['plx']=k.parallax.reindex(x.index).fillna(st.plx.reindex(x.index));x['MG']=x.G+5*np.log10(x.plx/100);C=4*np.pi*(3.0857e21/x.plx)**2;x['L']=np.log10(x.soft*C);x['Lh']=np.log10(np.where(x.hard>2*x.hard_e,x.hard*C,np.nan));x['Lbol']=33.583-.4*(x.MG-4.74);x['R']=x.L-x.Lbol;x['ero']=d.logLX.reindex(x.index)
print(f'{len(x)} rows, {x.L.notna().sum()} with a parallax; log L_X (0.2-2 keV) {x.L.min():.1f} to {x.L.max():.1f}, highest L_X/L_bol (no bolometric correction) {x.R.max():.1f}; {len(set(x.index)-set(st.index))} off the half of the sky eROSITA has opened')
print(x[['P','G','MG','L','Lh','R','ero','fvar','n_obs']].sort_values('L',ascending=False).round(2).to_string())
q=(x.ero-x.L).dropna();print('eROSITA minus XMM, dex:',' '.join(f'{i} {v:+.2f}' for i,v in q.items()),f'; median {q.median():+.2f}')
v=pd.read_csv(H+'/xmm-light.csv.gz');w=v[(v.eV<2000)].dropna(subset=['phase']);print('\ninside against outside an eclipse, 0.2-2 keV net counts an hour')
for r,c in(('R2306','primary'),('R2255','second'),('R948','second'),('R2646','second')):
    g=w[w.row_id==r];P=float(s.eclipse_period_d[r]);W=float(s.primary_duration_h[r]);z=((g.phase-(c=='second')*.5+.5)%1-.5)*P*24;o=[]
    for m in(np.abs(z)<.35*W,np.abs(z)>.55*W): a=g[m];S=(a.source==1).sum();B=(a.source==0).sum()/16.25;t=a.btjd.mul(288).floordiv(1).nunique()/12;o+=[(S-B)/t,np.sqrt(S+B/16.25)/t,t]
    print(f'  {r} {c} ({W} h, {float(s.primary_depth_ppt[r])/10:.1f}% deep primary): {o[0]:.0f} +- {o[1]:.0f} over {o[2]:.1f} h inside, {o[3]:.0f} +- {o[4]:.0f} over {o[5]:.1f} h outside; ratio {o[0]/o[3]:.2f} +- {np.hypot(o[1]/o[0],o[4]/o[3])*o[0]/o[3]:.2f}')
l=v[(v.row_id=='A87')&(v.cam=='PN')&(v.eV<8000)];t0=l.btjd.min();T=(l.btjd.max()-t0)*24;h=(l.btjd-t0)*24;n=70;ed=np.linspace(0,T,n+1);X=(ed[1:]+ed[:-1])/2;c=lambda m,e:np.histogram(h[m],e)[0]
S=c(l.source==1,ed);Q=c(l.source==0,ed)/16.25
def fit(nm,f,p0):
    g=lambda p:(lambda m:np.sum(m-S*np.log(m)))(np.maximum(f(p),1e-6)+Q+1e-9);r=min((minimize(g,np.array(p0)*k,method='Nelder-Mead',options=dict(maxiter=9000,maxfev=9000)) for k in(1,.7,1.3)),key=lambda r:r.fun);m=f(r.x)+Q;print(f'  {nm}: chi2 {np.sum((S-m)**2/m):.1f} for {n-len(p0)}, parameters {np.round(r.x,2).tolist()}')
print(f'\nA87, pn camera, {T:.1f} h from phase {l.phase[l.btjd.idxmin()]:.2f} to {l.phase[l.btjd.idxmax()]:.2f}')
fit('level + S-shaped rise (level, rise, scale h, middle h)',lambda p:p[0]+p[1]/(1+np.exp(-(X-p[3])/p[2])),[25,220,1.5,14]);fit('level + exponential',lambda p:p[0]+p[1]*np.exp((X-T)/p[2]),[25,190,4]);fit('exponential',lambda p:p[0]*np.exp((X-T)/p[1]),[190,4]);fit('level + a patch turned into view (cosine)',lambda p:p[0]+p[1]*np.maximum(0,np.cos(2*np.pi*(X/53.68-p[2]))),[25,250,.35])
e=np.linspace(0,T,8)
for lo,hi in((200,1000),(1000,2000),(2000,8000)): m=l.eV.between(lo,hi);print(f'  {lo/1000}-{hi/1000} keV net counts/h',((c(m&(l.source==1),e)-c(m&(l.source==0),e)/16.25)/(T/7)).round(1).tolist())
N=(c(l.source==1,np.array([0,T/4,T-3,T]))-c(l.source==0,np.array([0,T/4,T-3,T]))/16.25)/np.array([T/4,T*3/4-3,3]);mean=((l.source==1).sum()-(l.source==0).sum()/16.25)/T;f=(x.soft+x.hard)['A87']*C['A87'];print(f'  first quarter {N[0]:.0f}/h, last 3 h {N[2]:.0f}/h; mean {mean:.0f}/h = {f:.2g} erg/s (0.2-12 keV), so {f*N[2]/mean:.2g} at the end and {f*(1-N[0]/mean)*T*3600:.2g} erg above the first quarter')
