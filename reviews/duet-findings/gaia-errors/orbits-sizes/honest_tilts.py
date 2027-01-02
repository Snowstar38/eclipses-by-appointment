"""Are Gaia DR4's tilts honest?  Giants seen to eclipse must be edge-on to within the room that the stars' sizes leave (omega unknown, every one tried); what widening k of Gaia's printed error do they ask for?"""
import os,sys,math,numpy as np,pandas as pd
T=os.environ.get('TILTS','tilts_dr4_bright.part1of1.csv.gz');E=os.environ.get('ECL',os.path.dirname(os.path.abspath(__file__))+'/../../edge-on/long-eclipses/bright/eclipsing-bright-giants.csv')
b=pd.read_csv(T);e=pd.read_csv(E);m=e[(e.status=='solid')].merge(b,left_on='gaia',right_on='source_id');P=m.period_y
Phi=lambda z:.5*(1+np.vectorize(math.erf)(z/2**.5))
m2=m.companion_msun;R2=np.where(m2<1,m2**.9,m2**.75);a=4.208*P**(2/3)*(1.5+m2)**(1/3);wv=(np.arange(24)+.5)/24*2*np.pi;ec=m.eccentricity.values[:,None];lim2=np.degrees(np.arcsin(np.clip(((m.giant_rsun*1.05+R2)/a).values[:,None]*(1+ec*np.sin(wv))/(1-ec**2),0,1)));lim=pd.Series(lim2.max(1),index=m.index);x=m.inclination-90;s=m.inclination_error
print(len(m),'solid eclipsers with a tilt; printed error median %.2f deg, room %.2f'%(s.median(),lim.median()))
xx=x.values[:,None]
def L(k,f): w=s.values[:,None]*k;p=(Phi((lim2-xx)/w)-Phi((-lim2-xx)/w)).sum(1)/(2*lim2.sum(1));return np.log((1-f)*p+f*.5*np.sin(np.radians(m.inclination))*np.pi/180).sum()
K=np.arange(.6,2.6,.02);F=np.arange(0,.2,.005);Z=np.array([[L(k,f) for f in F] for k in K]);W=np.exp(Z-Z.max());pk=W.sum(1)/W.sum();pf=W.sum(0)/W.sum();mk=(K*pk).sum();mf=(F*pf).sum()
print('widening %.2f +- %.2f; share simply wrong %.3f +- %.3f'%(mk,((K-mk)**2*pk).sum()**.5,mf,((F-mf)**2*pf).sum()**.5))
z=np.maximum(abs(x)-lim,0)/s;print('outside the room by over 1, 2, 3, 5 printed errors:',[int((z>q).sum()) for q in(1,2,3,5)])
for l,h in((0,1.5),(1.5,3),(3,5),(5,20)):
    i=(s>=l)&(s<h);print('  printed error %g-%g deg: %d, over 2 errors out %d'%(l,h,i.sum(),(z[i]>2).sum()))
print(m[z>3][['gaia','g_x' if 'g_x' in m else 'g','period_y','inclination','inclination_error','eccentricity','giant_rsun','depth_ppt','eclipses_seen','off_gaia_turn']].to_string())
