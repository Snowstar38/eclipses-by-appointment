"""Four of the giants, their pairs' eclipses and clocks with the sealed forecasts; how the share of pairs rises with the partner's weight; the masses: giants-with-pairs.png"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import re,numpy as np,pandas as pd,oc,coh,pairs;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from types import SimpleNamespace as SN
W=pairs.W;H=pairs.H;tab=pairs.table();TB=pd.read_csv(H+'giants-with-pairs.csv').set_index('source_id')
late={}
for l in open(H+'blind-output.txt'):
    m=re.match(r'(\d+) s(\d+) t ([\d.]+) seen\s+([+-][\d.]+) \+-\s+([\d.]+)\s+size [\d.]+\s+with Gaia\s+([+-][\d.]+) \+- [\d.]+\s+line\s+([+-][\d.]+)',l)
    if m: late.setdefault(int(m[1]),[]).append([float(m[j]) for j in(3,4,5,6,7)])
C=pd.read_csv(H+'clock-points.csv')
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False});fig=plt.figure(figsize=(12,8.2));gs=fig.add_gridspec(3,4,height_ratios=[1,1,1.15],hspace=.5,wspace=.32)
show=[3028303619908586496,5619487763594576384,5615752585156756352,5610209637802662272]
for j,i in enumerate(show):
    c=C[C.source_id==i];o=c.iloc[0];g=SN(period=o.giant_period,eccentricity=o.e,arg_periastron=o.w,t_periastron=o.Tp,k1=o.K1);sw=lambda t:o.k*oc.delay(np.asarray(t,float),g)*1440
    t,l,y,s=coh.joined(coh.light(W+'lcall/qlp.npz',i));x=((t-sw(t)/1440-o['T0'])/o.P+.25)%1;x0=0;nb=120;q=(x*nb).astype(int);m=np.bincount(q,l,nb)/np.bincount(q,minlength=nb);x0=np.argmin(m)/nb-.25;a=fig.add_subplot(gs[0,j]);u=(np.arange(nb)/nb-.25-x0+.25)%1-.25;a.plot(u,100*m,'.',ms=3,color='#334');a.set_title(f"Gaia {str(i)[:6]}…, pair of {o.P:.3f} d",fontsize=9.5);a.set_xlabel('turn of the pair');a.set_ylabel('light, %') if j==0 else 0
    a=fig.add_subplot(gs[1,j]);w=1/np.hypot(c.err,.5);r=c.late-sw(c.t);X=np.c_[np.ones(len(c)),c.t-3000];p=np.linalg.lstsq(X*w.values[:,None],r*w,rcond=None)[0];f=lambda t:p[0]+p[1]*(np.asarray(t)-3000);tt=np.linspace(c.t.min()-30,4400,500);yr=lambda t:2014.94+np.asarray(t)/365.25
    a.plot(yr(tt),sw(tt),color='#3b6fd4',lw=1.3);a.errorbar(yr(c.t),c.late-f(c.t),c.err,fmt='o',ms=3,color='#334',lw=.8)
    z=np.array(late[i]);a.errorbar(yr(z[:,0]),z[:,1]-f(z[:,0]),z[:,2],fmt='s',ms=5,mfc='#e0672f',mec='w',ecolor='#e0672f',lw=1);a.plot(yr([3650,*z[:,0]]),np.r_[z[0,4],z[:,4]]-f([3650,*z[:,0]]),'--',color='#999',lw=1)
    a.set_xlabel('year');a.set_title(f"giant's own orbit {o.giant_period:.0f} d",fontsize=9.5);a.set_ylabel('eclipses late, min') if j==0 else 0
a=fig.add_subplot(gs[2,:2]);b=pairs.searched();b=b[b.kind!='big'];cool=b.Tg<5600;E=[(.2,.4),(.65,.95),(.95,1.2),(1.2,1.6),(1.6,2.2),(2.2,3),(3,5)]
for lo,hi in E:
    k=b[cool&(b.m60>=lo)&(b.m60<hi)];n=k.on.sum();N=len(k);a.errorbar([np.sqrt(lo*hi)],[100*n/N],[[100*(n**.5)/N],[100*(n**.5)/N]],xerr=[[np.sqrt(lo*hi)-lo],[hi-np.sqrt(lo*hi)]],fmt='o',ms=6,color='#3b6fd4');a.annotate(f'{n}/{N:,}',(np.sqrt(lo*hi),100*n/N),xytext=(-10,-15) if lo==.95 else (-8,10) if lo<1.6 else (7,-13) if lo<3 else (-6,-24),textcoords='offset points',fontsize=8,color='#555')
a.axvspan(2.05,5.3,color='#e0672f',alpha=.08,lw=0);a.text(2.15,.07,'too heavy to be\none unevolved star',color='#b5501f',fontsize=8.5);a.set_xscale('log');a.set_yscale('log');a.set_ylim(.05,25);a.set_xticks([.3,.5,1,2,3,5],['0.3','0.5','1','2','3','5']);a.minorticks_off();a.set_xlabel("weight of the giant's unseen partner, Suns (giant 1.2, tilt 60°)");a.set_ylabel('giants with an eclipsing pair on them, %')
a=fig.add_subplot(gs[2,2:]);o=TB[(TB.clock=='follows Gaia')&(TB.partner_least>.95)]
a.errorbar(o.Mg_mid,o.Mp_mid,xerr=[o.Mg_mid-o.Mg_lo,o.Mg_hi-o.Mg_mid],yerr=[o.Mp_mid-o.Mp_lo,o.Mp_hi-o.Mp_mid],fmt='o',ms=4.5,color='#334',lw=.6,ecolor='#aab');a.plot([.2,8],[.2,8],':',color='#999');a.set_xlim(0.2,8);a.set_ylim(.4,6);a.set_xscale('log');a.set_yscale('log');a.set_xticks([.3,.5,1,2,4],['0.3','0.5','1','2','4']);a.set_yticks([.5,1,2,4],['0.5','1','2','4']);a.minorticks_off();a.set_xlabel('giant, Suns (times sin³ of the tilt)');a.set_ylabel('pair, Suns (times sin³ of the tilt)')
fig.savefig(H+'giants-with-pairs.png',dpi=120,bbox_inches='tight');print(len(o))
