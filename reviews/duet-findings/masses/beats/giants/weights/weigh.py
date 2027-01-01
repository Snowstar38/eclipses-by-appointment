"""Both stars weighed with no model of a star: the beats give the hidden star's orbit, Gaia DR4's velocities the giant's, its sky orbit the tilt.
The sky orbit is that of the middle of the light, smaller than the giant's by the hidden star's share of the light:  a0 = a1 - share (a1 + a2).
KIC 5620305 takes its swing and orbit from Kepler's light (../kepler/kic5620305).   python3 weigh.py > weigh-output.txt   (a few seconds; weights.csv)"""
import warnings;warnings.filterwarnings('ignore')
import os,pandas as pd,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/'
t=pd.read_csv(H+'dr4-rows.csv',dtype={'source_id':str});t=t[t.solution_type=='AstroSpectroSB1'].set_index('source_id')
c=pd.read_csv(H+'beats.csv',dtype={'gaia_dr4':str}).set_index('gaia_dr4');c=c[c.index.isin(t.index)]
AU=1.495978707e8;cs=299792.458;rng=np.random.default_rng(1);n=40000;O=[];KEP={'2053495985311146880':(643.40,6.5,15.539,.442,811.084,.541)}
for g,r in c.iterrows():
    o=t.loc[g];N=lambda a,e:a+e*rng.standard_normal(n);P,e=o.period,o.eccentricity;K=N(o.semi_amplitude_primary,o.semi_amplitude_primary_error)
    a1s=o.semi_amplitude_primary*P*86400*np.sqrt(1-e*e)/2/np.pi;a1=K*P*86400*np.sqrt(1-e*e)/2/np.pi/AU;er=np.sqrt(r.err_light**2+r.err_sectors**2+r.err_orbit**2);a2=N(r.ratio,er)*a1s/AU
    if g in KEP: sw,es,K1,eK,P,_=KEP[g];e=.541;K=N(K1,eK);a1=K*P*86400*np.sqrt(1-e*e)/2/np.pi/AU;a2=N(sw,es)*cs/AU;er=.023
    S=np.sin(np.radians(N(o.inclination,o.inclination_error)));A=a1+a2;M=A**3/(P/365.25)**2/S**3;m1=M*a2/A;m2=M*a1/A;a0=N(o.semi_major_axis,o.semi_major_axis_error)/N(o.parallax,o.parallax_error);b=(a1/S-a0)*S/A;q=lambda v:np.nanpercentile(v,[16,50,84])
    x=q(m1),q(m2),q(b),q(a2/a1);B=o;O.append(dict(gaia_dr4=g,ra=B.ra,dec=B.dec,G=B.g,bp_rp=B.bp_rp,parallax=o.parallax,period=P,e=e,tilt=o.inclination,sectors=r.sectors,waves=r.waves,ratio=x[3][1],ratio_err=(x[3][2]-x[3][0])/2,giant=x[0][1],giant_err=(x[0][2]-x[0][0])/2,hidden=x[1][1],hidden_err=(x[1][2]-x[1][0])/2,light_share=x[2][1],light_share_err=(x[2][2]-x[2][0])/2,gain_steady=r.gain_steady,gain_wrong=r.gain_wrong,gain_quarter=r.gain_quarter,best_other=min(r.best_minus,r.best_none),err_sectors=r.err_sectors,a0_over_a1=np.median(a0*S/a1),F=(np.median(a1/S))**3/(P/365.25)**2))
d=pd.DataFrame(O)
# reddening from the blend's colour: clump giant 1.08, late A star .32 (+-.1 -> +-.2 mag)
b=d.light_share.clip(.005,.9);B_=(1-b)*10**(-.4*.42*1.08)+b*10**(-.4*.42*.32);R_=(1-b)*10**(.4*.58*1.08)+b*10**(.4*.58*.32);d['A_G']=(1.95*(d.bp_rp+2.5*np.log10(B_/R_))).clip(0).round(2)
MG=d.G+5*np.log10(d.parallax/100)-d.A_G;d['M_G_giant']=MG-2.5*np.log10(1-b);d['M_G_hidden']=np.where(d.light_share>0,MG-2.5*np.log10(b),np.nan)
d['weighed']=(d.ratio_err<.3)&(d.gain_steady>25)&(d.gain_wrong>25)&(d.ratio>.3)&(d.best_other>20)&(d.gain_quarter>15)&(d.light_share>3*d.light_share_err)
L0=lambda m:(.39704170*m**5.5+8.527626*m**11)/(.00025546+m**3+5.432889*m**5+5.563579*m**7+.7886606*m**8+.00586685*m**9.5)   # a star new on the main sequence (Tout et al. 1996)
d['M_G_if_single']=4.72-2.5*np.log10(L0(d.hidden.clip(.3,6)));d['dimmer']=d.M_G_hidden-d.M_G_if_single
d['doubt']=(d.giant-2.5*d.giant_err>3.3)&(d.M_G_giant>-.5);d['weighed']&=~d.doubt      # a giant so heavy would shine far more: the sky orbit is in doubt
d=d.sort_values('ratio_err')
# how far the weight could be off, in magnitudes of a single star's light
d['dimmer_err']=np.hypot(1.086*4.5*d.hidden_err/d.hidden,.25);d['two_stars']=d.weighed&((d.dimmer+.54)/d.dimmer_err>3.5)
if __name__=='__main__':
    d.drop(columns=['weighed','two_stars','doubt']).assign(status=np.where(d.two_stars,'weighed; too dim for one star',np.where(d.weighed,'weighed',np.where(d.doubt,'orbit in doubt','not weighed')))).round(4).to_csv(H+'weights.csv',index=False,lineterminator='\n');pd.set_option('display.width',250);w=d[d.weighed]
    print(len(d),'giants with beats, velocities and a sky orbit;',len(w),'weighed')
    print(w['gaia_dr4 G period e tilt sectors waves ratio ratio_err giant giant_err hidden hidden_err light_share light_share_err A_G M_G_giant M_G_hidden dimmer dimmer_err two_stars'.split()].round(3).to_string(index=False))
    for nm,k in(('ratio','ratio_err'),('giant','giant_err'),('hidden','hidden_err')):
        for l,v in(('all',w),('one star hidden',w[~w.two_stars])): print('%s, %s: middle %.2f, two thirds within %.2f to %.2f'%(nm,l,v[nm].median(),*np.percentile(v[nm],[16,84])))
    print('ratio below 1: %d, by two errors %d'%((w.ratio<1).sum(),(w.ratio+2*w.ratio_err<1).sum()));x=w[~w.two_stars&(w.ratio_err<.15)];print('a single hidden star is brighter than a new star of its weight by %.2f mag (middle of %d), scatter %.2f'%(-x.dimmer.median(),len(x),1.48*abs(x.dimmer-x.dimmer.median()).median()))
    print('errors under 10%%: giant %d, hidden star %d'%((w.giant_err/w.giant<.1).sum(),(w.hidden_err/w.hidden<.1).sum()));print('\nno light from the partner (the middle of the light is the giant):');print(d[(d.a0_over_a1>.9)]['gaia_dr4 G period e a0_over_a1 ratio ratio_err gain_steady gain_wrong'.split()].round(3).to_string(index=False))
