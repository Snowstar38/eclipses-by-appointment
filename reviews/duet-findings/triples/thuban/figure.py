"""Thuban's third star in four pictures -> thuban.png.  python3 figure.py   (after joint.py best and past)"""
import json,re,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
import thuban as T,joint as J
q=np.array(json.load(open(T.H+'joint.json'))['best']);C={'primary':'#1f5fa8','secondary':'#c8641b'}
Y=lambda t:2000+(np.asarray(t)+2457000-2451545.)/365.25
f,A=plt.subplots(2,2,figsize=(11,8));a,b,c,d=A.ravel()
E=T.eclipses(q,1640,3460);obs={'primary':[],'secondary':[]};kind=None
for l in open(T.H+'times-output.txt'):
    if 'straight clock P' in l: kind=l.split()[0]
    m=re.search(r'BTJD ([\d.]+)\s+off the straight clock ([-+\d.]+)',l)
    if m: obs[kind].append((float(m[1]),float(m[2])))
for k,name,dy in(('primary','deep eclipse',14),('secondary','shallow eclipse',-26)):
    o=np.array(obs[k]);P=51.417495;n=lambda t:np.round((t-o[0,0])/P);l=np.polyfit(n(o[:,0]),o[:,0],1);e=np.array([x[0] for x in E if x[1]==k]);e+=np.mean([t-e[abs(e-t).argmin()] for t in o[:,0]]);y=(e-np.polyval(l,n(e)))*1440
    a.plot(Y(e),y,color=C[k],lw=2);a.plot(Y(o[:,0]),(o[:,0]-np.polyval(l,n(o[:,0])))*1440,'o',color=C[k],ms=8,mec='w');a.annotate(name,(Y(e[len(e)//2]),y[len(e)//2]),xytext=(30,dy),textcoords='offset points',color=C[k],ha='center')
a.axhline(0,color='#999',lw=.8);a.set_ylabel('minutes off a straight clock');a.set_title("Its eclipses run early and late",fontsize=11)
r,k,vc=J.velocity(q,full=True);t=J.V[:,0];i=np.argsort(t);b.errorbar(Y(t),vc-vc.mean()+(r-r.mean())*J.VE,J.VE,fmt='o',ms=5,color='#222',mec='w',elinewidth=1,label="Gaia's 41 velocities, the 51-day swing removed")
g=np.linspace(-150,3500,90);s=T.sim(T.conv(q)[:12]);v=[]
for x in g[::-1]: s.integrate(x);p=s.particles;v.append((T.M1*p[0].vz+T.M2*p[1].vz)/(T.M1+T.M2)*1731.46)
b.plot(Y(g[::-1]),np.array(v)-vc.mean(),color='#2a8f5a',lw=2,label='the third star, from everything');b.set_ylabel('speed of the pair along our line of sight, km/s');b.legend(frameon=False,fontsize=8.5,loc='lower left');b.set_ylim(-3.6,2.2);b.set_title('The pair swings toward us and away',fontsize=11)
o=np.array(json.load(open(T.H+'three-light.json'))[0][1])
for x,mk,lb in((o,'^','foretold from eclipses alone'),(q,'s','fitted to everything')):
    _,m,_=J.sky(x,full=True)
    for j,cc in((2,'#1f5fa8'),(0,'#c8641b')): c.plot(*(m[j]-m[1]),mk,ms=10,mfc='none' if mk=='s' else cc,mec=cc,mew=1.8,label=lb if j==2 else None)
for (n,p,e),cc,w in((J.PM[2],'#1f5fa8','Gaia, 2016'),(J.PM[0],'#c8641b','Hipparcos, 1991')):
    z=np.array(p)-J.PM[1][1];c.errorbar(*z,xerr=e[0],yerr=e[1],fmt='o',color=cc,ms=8,capsize=3);c.annotate(w,z,xytext=(12,-12 if 'G' in w else 12),textcoords='offset points',color=cc)
c.plot(0,0,'+',color='#999',ms=16);c.annotate('no third star',(0,0),xytext=(-8,10),textcoords='offset points',ha='right',color='#777');c.invert_xaxis();c.set_xlabel('east, thousandths of an arcsecond a year');c.set_ylabel('north');c.legend(frameon=False,fontsize=8.5,loc='center left');c.set_title('Its path across the sky bends (seen: with error bars)',fontsize=11);c.set_aspect('equal','datalim')
R=np.load(T.H+'past.npz')['R'];y=R[0,:,0];d.fill_between(y,np.percentile(R[:,:,1],5,0),np.percentile(R[:,:,1],95,0),color='#2a8f5a',alpha=.35,lw=0);d.plot(y,np.median(R[:,:,1],0),color='#2a8f5a',lw=2);d.axhline(90,color='#999',lw=.8);d.axvspan(1829,2809,color='#f0c94a',alpha=.35,lw=0);d.annotate('eclipses seen\nfrom Earth\n1829–2809',(2319,68),ha='center',va='bottom',fontsize=9);d.plot(-2830,np.interp(-2830,y,np.median(R[:,:,1],0)),'*',ms=17,color='#1f5fa8',mec='w');d.annotate('pole star, about 2830 BC',(-2830,77.2),xytext=(0,24),textcoords='offset points',color='#1f5fa8',ha='left')
d.set_xlim(-3050,4000);d.set_ylim(67,112);d.set_ylabel('tilt of the pair\'s orbit, degrees (90 = edge-on)');d.set_title('The third star tips the pair in and out of eclipse',fontsize=11);d.set_xlabel('year')
for x in A.ravel(): x.spines[['top','right']].set_visible(False)
f.tight_layout();f.savefig(T.H+'thuban.png',dpi=120)
