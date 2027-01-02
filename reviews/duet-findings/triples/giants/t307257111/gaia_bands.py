"""TIC 307257111 in Gaia's three bands, 2014-2019: how deep the twins' eclipses are in each, so how bright and how hot each twin is; and the one time Gaia saw the twins on the giant's face.   python3 gaia_bands.py > gaia-bands-output.txt   (gaia-epochs.csv: DR4 epoch photometry, times as given, not moved to the barycentre of this star beyond Gaia's own)"""
import os,numpy as np,pandas as pd
D=os.path.dirname(os.path.abspath(__file__))+'/';L=np.genfromtxt(D+'light.csv',delimiter=',',names=True);T=np.genfromtxt(D+'times.csv',delimiter=',',names=True)
k=T['err_min']<14;P,T0=np.polyfit(T['n'][k],T['btjd'][k],1,w=1/np.hypot(T['err_min'][k],1));P3,T3=196.0802,1617.05
X=np.arange(-.36,.361,.01);t,y=[],[]
for n,tc in zip(T['n'],T['btjd']):
    i=abs(L['btjd']-tc)<.36;a,b=L['btjd'][i]-tc,L['light'][i];o=abs(a)>.17
    if o.sum()>8: t.append(a);y.append(b/np.polyval(np.polyfit(a[o],b[o],1),a)-1)
t,y=np.concatenate(t),np.concatenate(y);t=np.r_[t,-t];y=np.r_[y,y];S=np.array([np.median(y[abs(t-x)<.012]) for x in X]);S-=np.median(S[abs(X)>.2]);print('TESS depth of the pair\'s eclipses %.4f'%-S.min());S[abs(X)>.17]=0;S/=-S.min()
e=pd.read_csv(D+'gaia-epochs.csv');rng=np.random.default_rng(0)
delay=lambda b: 5.8/1440*np.cos(2*np.pi*(b-T3)/P3)
def get(band):
    q=e[e.band==band];b=q.btjd.values;f=q.flux.values;f=f/np.median(f);p=((b-T3)/P3+.5)%1-.5;front=abs(abs(p)-.5)*P3<2.5;back=abs(p)*P3<2.5;return b[~front&~back],f[~front&~back],b[front],f[front]
def solve(b,f,dt,quad=True):
    n=np.round((b-T0)/P);x=b-T0-n*P-delay(b)-dt;m=np.interp(x,X,S);u=(b-900)/500;A=np.c_[np.ones(len(b)),u,u*u,m];w=np.ones(len(b))
    for _ in range(25): c=np.linalg.lstsq(A*w[:,None],f*w,rcond=None)[0];r=f-A@c;s=1.48*np.median(abs(r));w=np.sqrt(1/(1+(r/(2.5*s))**2))
    return c[3]/c[0],r,s,(np.minimum(r*r,(4*s)**2)).sum()/s**2,m
R={}
for band in('g','bp','rp'):
    b,f,bf,ff=get(band);G=np.arange(-40,40.5,1)/1440;C=[((lambda o:(np.minimum(o[1]**2,(4*s0)**2)).sum()/s0**2)(solve(b,f,g))) if (s0:=solve(b,f,0)[2]) else 0 for g in G];j=int(np.argmin(C));z=solve(b,f,G[j]);B=[]
    for _ in range(200): i=rng.integers(0,len(b),len(b));B.append(solve(b[i],f[i],G[j])[0])
    R[band]=(z[0],np.std(B));near=G[np.array(C)<min(C)+1]*1440;u=(bf-900)/500;print(band,len(b),'depth %.4f +- %.4f'%(z[0],np.std(B)),'scatter %.4f'%z[2],'late by %.0f min (%.0f to %.0f)'%(G[j]*1440,near.min(),near.max()),'| in front of the giant:',' '.join('%+.2f d %.4f'%((((x-T3)/P3)%1-.5)*P3,y) for x,y in zip(bf,ff)),'points in eclipse',(z[4]<-.3).sum())
# one twin's share of the light: TESS sees 2.04% go behind the giant for an eclipse of 1.31%; the same surfaces overlap in every band
g=np.random.default_rng(1);N=20000;k=g.normal(.0204,.0003,N)/.0131;sh={b:g.normal(*R[b],N)*k for b in R};C=1.521;col=C-2.5*np.log10(sh['bp']/sh['rp']);giant=C-2.5*np.log10((1-2*sh['bp'])/(1-2*sh['rp']));G_=10.86-2.5*np.log10(sh['g'])
te=g.normal(4604,80,N);th=5040/te;c0=(.4775-np.sqrt(.4775**2-4*.0344*(th-.5323)))/2/.0344            # the giant's own colour at its temperature (Mucciarelli et al. 2021)
E=np.clip(giant-c0,0,None);AG=1.9*E;dm=5*np.log10(1000/g.normal(.434,.0085,N))-5;M=G_-dm-AG;L=10**((4.74-M-.03)/2.5);T=np.interp(col-E,[.0,.08,.15,.21,.27,.33,.38,.45,.52],[9700,9000,8550,8100,7760,7400,7220,6950,6650]);r=np.sqrt(L)*(5772/T)**2;m=np.interp(L,[6.2,8,10.1,12.6,15.5,19,27],[1.6,1.7,1.8,1.9,2.0,2.1,2.3]);f=lambda x:'%.3g +- %.2g'%(np.median(x),(np.percentile(x,84)-np.percentile(x,16))/2)
print('share of each twin:',{b:f(100*sh[b])+' %' for b in sh},'\ncolour BP-RP twin',f(col),' giant',f(giant),' reddening',f(E),'\neach twin: M_G',f(M),' T',f(T),' L',f(L),' R',f(r),' weight of a young star so bright',f(m));Lg=10**((4.74-(10.86-2.5*np.log10(1-2*sh['g'])-dm-AG)+.22)/2.5);print('giant: L',f(Lg),' R',f(np.sqrt(Lg)*(5772/te)**2))
