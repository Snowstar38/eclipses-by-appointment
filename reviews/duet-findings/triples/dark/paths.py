"""The hidden pair's light where Gaia has both paths of the lit star, on the sky (a0) and from velocities (a1): share = mass share x (1 - a0/a1), beside what two like dwarfs or one star of the companion's weight would give.
The lit star's mass from its brightness and colour; K1 good to 1.5%.  short: how far the pair's light falls under 0.6 of two dwarfs', in errors (R5122 stands out).   python3 paths.py > paths-output.txt"""
import numpy as np,pandas as pd,wobble as W
from wobble import *
d=table().sort_values('significance',ascending=False).drop_duplicates('review_id');d=d[d.solution_type.str.startswith('AstroSpectroSB1')&d.dr4_K1.notna()].copy()
print(len(d)); d['a1']=d.dr4_K1*d.period*np.sqrt(1-d.eccentricity**2)*86400/(2*np.pi)/1.495979e8/np.sin(np.radians(d.inclination))
d['ratio']=d.a0/d.a1; d['giant']=(d.colour>.95)&(d.MG<3.3)
print(d.groupby('giant').ratio.describe(percentiles=[.05,.16,.5,.84,.95]).round(3))
q=d[~d.giant].copy()
# lone star's mass from its magnitude (all the light), MS or up to 1.5 mag evolved
m1=np.array([np.exp(np.interp(-x,-MS[:,1],np.log(MS[:,0]))) for x in q.MG]); m1=np.minimum(m1,np.array([np.interp(c,MS[::-1,2],MS[::-1,0]) if np.isfinite(c) else 9 for c in q.colour])*1.08)
q['m1']=m1; x=np.linspace(.02,5,2000); fm=q.a1**3/(q.period/365.25)**2; q['m2']=[np.interp(f,x**3/(m+x)**2,x) for f,m in zip(fm,m1)]; q['share2']=(q.m2/(q.m1+q.m2))*(1-q.ratio)
two=2*10**(-.4*mag(q.m2/2)); one=10**(-.4*mag(q.m2)); L=10**(-.4*q.MG); q['share_two_dwarfs']=two/L; q['share_one']=one/L
print(q.sort_values('m2',ascending=False)[['review_id','tic','period_days','period','eccentricity','inclination','significance','MG','colour','dr4_K1','a0','a0_err','a1','ratio','m1','m2','share2','share_two_dwarfs','share_one','depth_ppt','secondary_depth_ppt','clock','eclipsing_member']].round(3).head(60).to_string(index=False))
q['err']=(q.m2/(q.m1+q.m2))*np.hypot(q.a0_err/q.a0,.015); q['short']=(q.share_two_dwarfs*.6-q.share2)/q.err
z=q[(q.MG>1.5)&(q.m1<1.6)&(q.ratio>.5)]; print(z.sort_values('short',ascending=False)[['review_id','tic','dec_deg','sectors','period_days','period','eccentricity','inclination','significance','gaia_g_mag','MG','colour','dr4_K1','ratio','m1','m2','share2','err','share_two_dwarfs','short','depth_ppt','secondary_depth_ppt','duration_h','clock']].round(3).head(40).to_string(index=False))
