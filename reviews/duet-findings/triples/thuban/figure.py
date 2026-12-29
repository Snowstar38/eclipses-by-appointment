"""Thuban's eclipse times and Gaia's velocity curve against the third star (each kind's own zero left free) -> thuban.png.  python3 figure.py"""
import json,re,sys,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
import thuban as T
q=np.array([r for r in json.load(open(T.H+'profile.json')) if r[0]==6000][0][2]);C={'primary':'#1f5fa8','secondary':'#c8641b'}
E=T.eclipses(q,1640,3460);obs={'primary':[],'secondary':[]};kind=None
for l in open(T.H+'times-output.txt'):
    if 'straight clock P' in l: kind=l.split()[0]
    m=re.search(r'BTJD ([\d.]+)\s+off the straight clock ([-+\d.]+)',l)
    if m: obs[kind].append((float(m[1]),float(m[2])))
yr=lambda t:2014.9+(np.asarray(t)-0)/365.25 +.04
f,(a,b)=plt.subplots(1,2,figsize=(11,4.3))
for k,name in(('primary','deep eclipse'),('secondary','shallow eclipse')):
    o=np.array(obs[k]);P=51.417495;n=lambda t:np.round((t-o[0,0])/P);l=np.polyfit(n(o[:,0]),o[:,0],1)
    e=np.array([x[0] for x in E if x[1]==k]);e+=np.mean([t-e[abs(e-t).argmin()] for t in o[:,0]]);y=(e-np.polyval(l,n(e)))*1440
    a.plot(yr(e),y,color=C[k],lw=2);a.plot(yr(o[:,0]),(o[:,0]-np.polyval(l,n(o[:,0])))*1440,'o',color=C[k],ms=8,mec='w');a.annotate(name,(yr(e[len(e)//2]),y[len(e)//2]),xytext=(38 if k=='primary' else 0,14 if k=='primary' else -24),textcoords='offset points',color=C[k],fontsize=10,ha='center')
a.axhline(0,color='#999',lw=.8);a.set_ylabel('minutes off a straight clock');a.set_title('Thuban\'s eclipses, seen (dots) and with a third star (lines)',fontsize=10.5)
b.plot(yr(T.TG),T.GZ-T.GZ.mean(),color='#222',lw=2.5,label="Gaia DR4's second orbit")
R=json.load(open(T.H+'three-light.json'))
for j,r in enumerate(R[:3]):
    d=T.gaia(np.array(r[1]))*T.SV;b.plot(yr(T.TG),d+T.GZ-T.GZ.mean(),'--',color='#2a8f5a',lw=1.6,label='third star from the eclipses alone' if j==0 else None)
b.set_ylabel('speed of the pair along our line of sight, km/s');b.legend(frameon=False,fontsize=9);b.set_title('What the eclipses ask of the pair, and what Gaia saw',fontsize=10.5)
for x in(a,b): x.spines[['top','right']].set_visible(False)
f.tight_layout();f.savefig(T.H+'thuban.png',dpi=130)
