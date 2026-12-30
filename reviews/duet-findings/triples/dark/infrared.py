"""Red dwarfs or a dark star?  Two red dwarfs that share the third body's weight give little visible light but much at 2.2 microns.  G-Ks of each star against the line of the hosts of like colour (dust under 0.15 mag), beside what a white dwarf (nothing) or two like dwarfs would add.
python3 infrared.py > infrared-output.txt"""
import numpy as np,pandas as pd
from wobble import *
LK=np.array([(.102,9.4),(.162,7.9),(.23,7.2),(.27,6.9),(.37,6.2),(.44,5.8),(.50,5.5),(.57,5.15),(.63,4.9),(.70,4.6),(.78,4.25),(.87,3.9),(.985,3.4),(1.08,3.1),(1.18,2.75),(1.33,2.35),(1.6,1.9),(2.3,1.)]);K_=lambda m:np.interp(np.log(m),np.log(LK[:,0]),LK[:,1]);f=lambda x:10**(-.4*x)
t=table().sort_values('significance',ascending=False).drop_duplicates('review_id').set_index('review_id');t['gk']=t.gaia_g_mag-t.Kmag-2.2*t.ebv;k=t.colour.between(.5,1.6)&(t.MG>3)&t.gk.notna()&(t.ebv<.15);c=np.polyfit(t.colour[k],t.gk[k],3)
for _ in range(5): r=t.gk-np.polyval(c,t.colour);j=k&(abs(r-r[k].median())<.15);c=np.polyfit(t.colour[j],t.gk[j],3)
t['ir']=t.gk-np.polyval(c,t.colour);sc=1.48*np.median(abs(t.ir[k]-t.ir[k].median()));print('%d hosts, scatter about their line %.3f mag'%(k.sum(),sc))
for row,m3 in(('R5558',(1.03,1.19,1.40)),('R9004',(.59,.71,.89)),('R5515',(.82,1.23,1.6))):
    q=t.loc[row];base=(q.gaia_g_mag-q.Kmag-2.2*q.ebv);e=[]
    for m in m3:
        g=2*f(mag(m/2)-q.MG);kk=2*f(K_(m/2)-(q.MG-base));dc=1.0857*g*(1-10**(-.4*(col(m/2)-q.colour)))      # the pair's own colours are what is left when the dwarfs are taken away
        cl=q.colour-dc*.8;e.append(2.5*np.log10((1)/(1-kk))-2.5*np.log10(1/(1-g))-np.polyval(np.polyder(c),q.colour)*dc*.8)
    print('%s: seen %+.3f; two like dwarfs of %s Msun together would make it %s'%(row,t.ir[row],' / '.join('%.2f'%m for m in m3),' / '.join('%+.3f'%x for x in e)))
