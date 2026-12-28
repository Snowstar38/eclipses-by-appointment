"""Which orbits DR4 lacks, by period and by the way they turn, against a forecast from the scanning law.
For orbits facing every way with the sample's eccentricities, sigma(a0) comes from the Fisher matrix of all twelve parameters, and the number kept goes as sigma^-1.5 (sizes spread as a power law).
An orbit is thrown out when cos(k psi) and sin(k psi) of the scan angle, beside the five astrometric terms, explain more than THR of its motion along scan.
python3 reviews/duet-findings/orientations/holes.py table    cuts dr4-turning.csv.gz from the house's export of DR4's orbits ($YARD, yardstick.part*.csv.gz)
python3 reviews/duet-findings/orientations/holes.py          forecast, fit of THR, latitudes, figure (1 min on 4 cores; needs healpy)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,healpy as hp,pandas as pd,sys,glob
from concurrent.futures import ProcessPoolExecutor
from scanlaw import *
H=os.path.dirname(os.path.abspath(__file__))+'/';AL=1.5;NS=4
def table():
    from astropy.coordinates import SkyCoord;import astropy.units as u
    t=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.expanduser(os.environ['YARD'])+'/*.gz'))],ignore_index=True);t['snr']=t.a0_mas/t.a0_mas_error;t=t[t.solution_type.isin(['Orbital','AstroSpectroSB1'])].sort_values('snr').drop_duplicates('source_id',keep='last')
    e=eclip(t.source_id.values);d=pd.DataFrame(dict(logp=np.floor(np.log(t.period)/.005).astype(int),lat=np.floor(np.degrees(np.arcsin(e[:,2]))/5).astype(int),spectro=(t.solution_type=='AstroSpectroSB1').astype(int),m=e[:,2],c=np.cos(np.radians(t.inclination))))
    d['mc'],d['mm'],d['cc'],d['against']=d.m*d.c,d.m**2,d.c**2,(d.m*d.c>0).astype(int);d=d[(t.snr.values>5)&(t.period.values>20)&(t.period.values<3000)]
    g=d.groupby(['logp','lat','spectro']).agg(n=('c','size'),mc=('mc','sum'),mm=('mm','sum'),cc=('cc','sum'),against=('against','sum')).reset_index().round(4);g.to_csv(H+'dr4-turning.csv.gz',index=False,compression=dict(method='gzip',mtime=0));print(len(g),g.n.sum())
def eclip(ids):
    from astropy.coordinates import SkyCoord;import astropy.units as u
    th,ph=hp.pix2ang(1024,ids//2**39,nest=True);c=SkyCoord(ph*u.rad,(np.pi/2-th)*u.rad).barycentrictrueecliptic;return np.c_[np.cos(c.lat.rad)*np.cos(c.lon.rad),np.cos(c.lat.rad)*np.sin(c.lon.rad),np.sin(c.lat.rad)]
def one(a):
    ix,n,per,no,K,thr=a;t,z,L=GG;rng=np.random.default_rng(1000+ix);tc,sn,cs,w,D=visits(n,t,z,L);r=np.sqrt(w);Q,_=np.linalg.qr(D*r[:,None]);psi=np.arctan2(sn,cs);X=np.c_[np.sin(K*psi),np.cos(K*psi)]*r[:,None];Q3,_=np.linalg.qr(X-Q@(Q.T@X));out=[]
    for p0 in per:
        p=np.full(no,p0);e=np.clip(rng.beta(1.6,2.4,no),0,.9);ph,O,o=rng.uniform(0,2*np.pi,(3,no));c=(rng.permutation(no)+rng.random(no))/no*2-1;T=thiele(c,O,o);f,X,Y=signal(tc,sn,cs,p,e,ph,T);h=1e-4
        y=f*r;y=y-(y@Q)@Q.T;rho=((y@Q3)**2).sum(1)/(y*y).sum(1)
        g=[(signal(tc,sn,cs,p*(1+h*p0/2000),e,ph,T)[0]-f)/h,(signal(tc,sn,cs,p,e,ph+h,T)[0]-f)/h,(signal(tc,sn,cs,p,e+h,ph,T)[0]-f)/h]
        B=np.stack([X*cs,X*sn,Y*cs,Y*sn,*g],2)*r[None,:,None];B=B-np.einsum('oq,nqk->nok',Q,np.einsum('oq,nok->nqk',Q,B));M=np.einsum('noi,noj->nij',B,B);M=M+1e-9*np.trace(M,axis1=1,axis2=2)[:,None,None]*np.eye(7);C=np.linalg.inv(M)[:,:4,:4]
        J=np.stack([(a0(T+h*np.eye(4)[q])-a0(T-h*np.eye(4)[q]))/2/h for q in range(4)],1);s=np.einsum('ni,nij,nj->n',J,C,J)**(-AL/2)
        out.append([[(s*(rho<q)).sum(),(s*c*(rho<q)).sum(),(s*(.5+.5*np.sign(np.round(c*n[2],9)))*(rho<q)).sum(),(s*(abs(c)<.15)*(rho<q)).sum(),(s*c*c*(rho<q)).sum()] for q in thr])
    return np.array(out)
def go(per,K=3,thr=(9,.3),no=60,nu0=2.):
    global GG
    GG=axis(nu0);x=np.array(hp.pix2vec(NS,np.arange(12*NS**2))).T
    with ProcessPoolExecutor(4) as p: return x,np.array(list(p.map(one,[(i,v,per,no,K,thr) for i,v in enumerate(x)],chunksize=6)))
def summed(x,R,W): return (W[:,None,None]*R[...,0]).sum(0),(W[:,None,None]*x[:,2][:,None,None]*R[...,1]).sum(0)/(W[:,None,None]*x[:,2][:,None,None]**2*R[...,0]).sum(0)
def main():
    G=pd.read_csv(H+'dr4-turning.csv.gz');G['p']=np.exp((G.logp+.5)*.005);x0=np.array(hp.pix2vec(NS,np.arange(12*NS**2))).T
    dens=G.groupby('lat').n.sum();lat=np.degrees(np.arcsin(x0[:,2]));b=np.floor(lat/5).astype(int);W=dens.reindex(b).fillna(0).values/pd.Series(b).map(pd.Series(b).value_counts()).values
    def seen(a,b,g=G): q=g[(g.p>a)&(g.p<b)];return q.n.sum()/np.log(b/a),q.mc.sum()/q.mm.sum(),(q.cc.sum()/q.n.sum())**.5/q.mm.sum()**.5,q.n.sum()
    ed=np.exp(np.arange(np.floor(np.log(40)/.005),np.log(620)/.005,2)*.005);near=((ed>44)&(ed<50.5))|((ed>86)&(ed<104));ed1=ed[near];mid=ed1*np.exp(.005);O=np.array([seen(a,a*np.exp(.01)) for a in ed1])
    print('Fit of the threshold to the turning sense alone, 44-50 and 86-104 d,',len(ed1),'bins; chi2 with no handedness at all %.0f'%((O[:,1]/O[:,2])**2).sum())
    TH=(9,.5,.4,.35,.3,.25,.2,.15);best={}
    for K,nu in((3,2.),(3,0.),(3,4.),(2,2.),(4,2.),(5,2.)):
        x,R=go(mid,K,TH,no=30,nu0=nu);n,s=summed(x,R,W);c=(((s-O[:,1:2])/O[:,2:3])**2).sum(0);print(f'  harmonic {K} start {nu:.0f}:',' '.join(f'{"none" if a>1 else a}:{b:.0f}' for a,b in zip(TH,c)))
    pc=ed*np.exp(.005);x,R=go(pc,3,(9,.3),no=30);n,s=summed(x,R,W);V=np.array([seen(a,a*np.exp(.01)) for a in ed]);q=(pc>100)&(pc<130)
    flat=np.poly1d(np.polyfit(np.log(pc)[((pc<45)|((pc>56)&(pc<62))|((pc>79)&(pc<87))|((pc>102)&(pc<170))|((pc>210)&(pc<320))|(pc>430))],np.log(V[:,0])[((pc<45)|((pc>56)&(pc<62))|((pc>79)&(pc<87))|((pc>102)&(pc<170))|((pc>210)&(pc<320))|(pc>430))],3));full=np.exp(flat(np.log(pc)));m=n/np.median(n[q],0)[1]
    ew=(W[:,None,None]*R[...,3]).sum(0);ew=ew/np.median(ew[q],0)[1]
    T=pd.DataFrame(dict(period=pc,n=V[:,3].astype(int),share_seen=V[:,0]/full,share_forecast=m[:,1],share_forecast_no_filter=m[:,0],share_forecast_edge_on=ew[:,1],turning=V[:,1],turning_err=V[:,2],turning_forecast=s[:,1],turning_forecast_no_filter=s[:,0])).round(4);T.to_csv(H+'holes.csv',index=False)
    print('\nperiods     orbits  share of the smooth run seen / forecast (without filter; edge-on orbits)   turning seen / forecast (without filter)   lost')
    for a,b in((40,45.5),(45.5,49),(52.5,55),(56,61),(61,65),(73,78),(79,87),(88,93),(93,101),(104,130),(175,195),(210,300),(325,345),(345,360),(360,372),(372,390),(390,410),(430,600)):
        k=(pc>a)&(pc<b);u=seen(a,b);w=T[k];g=lambda c:np.average(w[c],weights=full[k]);print(f'{a:6}-{b:<5}{u[3]:8d}   {w.n.sum()/(full[k]*.01).sum():.2f} / {g("share_forecast"):.2f} ({g("share_forecast_no_filter"):.2f}; {g("share_forecast_edge_on"):.2f})   {u[1]:+.3f}+-{u[2]:.3f} / {g("turning_forecast"):+.3f} ({g("turning_forecast_no_filter"):+.3f})   {(full[k]*.01).sum()-w.n.sum():.0f}')
    print('\nshare turning against the parallax, by distance from the ecliptic: seen, forecast, forecast without the filter')
    for a,b in((46,48.5),(89.5,93),(93,98.5),(103,130),(360,372)):
        x,R=go(np.linspace(a,b,9),3,(9,.3),no=60);R=R.sum(1)
        for u,v in((0,20),(20,40),(40,55),(55,70),(70,90)):
            k=(abs(lat)>=u)&(abs(lat)<v);w=W[k][:,None];f=(w*R[k][...,2]).sum(0)/(w*R[k][...,0]).sum(0);g=G[(G.p>a)&(G.p<b)&((G.lat*5+2.5).abs()>=u)&((G.lat*5+2.5).abs()<v)];nn=g.n.sum();print(f'  {a}-{b} d, {u}-{v} deg: {g.against.sum()/nn:.2f}+-{.5/nn**.5:.2f} ({nn})  {f[1]:.2f}  {f[0]:.2f}')
    print('\nonly the orbits that velocities bear out (AstroSpectroSB1):',' '.join(f'{a}-{b} {seen(a,b,G[G.spectro==1])[1]:+.2f}+-{seen(a,b,G[G.spectro==1])[2]:.2f}' for a,b in((46,48.5),(89.5,93),(93,98.5),(103,130))))
    figure(T)
def figure(T):
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    f,ax=plt.subplots(2,1,figsize=(10,6.4),sharex=True,gridspec_kw=dict(hspace=.08));P=T.period;k=np.ones(3)/3;sm=lambda y:np.convolve(np.pad(y,1,'edge'),k,'valid')
    ax[0].step(P,sm(T.share_seen),color='#555',lw=1,where='mid',label='Gaia DR4');ax[0].plot(P,sm(T.share_forecast),color='#c2410c',lw=1.8,label='forecast from the scanning law');ax[0].set_ylabel('orbits, share of the smooth run');ax[0].legend(frameon=False,loc='lower left',bbox_to_anchor=(.36,.02));ax[0].set_ylim(0,1.45)
    w=1/T.turning_err**2;y=sm(T.turning*w)/sm(w);e=(1/(3*sm(w)))**.5;ax[1].errorbar(P,y,e,fmt='.',color='#555',ms=3,lw=.7);ax[1].plot(P,sm(T.turning_forecast),color='#c2410c',lw=1.8);ax[1].axhline(0,color='#999',lw=.6);ax[1].set_ylabel('turning: + against the parallax, - with it');ax[1].set_xscale('log');ax[1].set_xticks([47,63,92,130,183,250,365,500]);ax[1].set_xticklabels([47,63,92,130,183,250,365,500]);ax[1].minorticks_off();ax[1].set_xlabel('orbital period (days)');ax[1].set_ylim(-.75,.75)
    for a in ax: a.spines[['top','right']].set_visible(False)
    ax[0].set_title('The orbits that Gaia DR4 lacks, and which way the rest turn',loc='left');f.savefig(H+'holes.png',dpi=130,bbox_inches='tight')
if __name__=='__main__': (table if sys.argv[1:]==['table'] else main)()
