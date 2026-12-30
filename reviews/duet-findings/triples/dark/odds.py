"""For each hidden pair around ordinary (not giant) stars: how well does Gaia's wobble suit a third star that shines as its mass should, and one that gives no light (0.45-1.4 Msun, as white dwarfs weigh)?
Both kinds of triple are held to the star's absolute magnitude, its colour (0.08 mag) and to a pair that gives at least 0.85 of the light its eclipses take.   python3 odds.py  (1 min) -> odds.csv
odds: mean likelihood of the wobble among dark ones over that among ordinary ones (even odds beforehand; above 10 is worth a look).  dark_mass: the third body's if dark."""
import numpy as np,pandas as pd,wobble as W
from wobble import *
def lib(dark,n=3_000_000,seed=2):
    g=np.random.default_rng(seed);m1=np.exp(g.uniform(np.log(.3),np.log(2.3),n));m2=np.maximum(m1*g.uniform(.1,1,n)**.7,.102);m3=g.uniform(.45,1.4,n) if dark else np.maximum(np.exp(g.uniform(np.log(.102),np.log(2.3),n)),.102)
    top=m1 if dark else np.maximum(m1,m3);k=g.uniform(0,1.5,n)*np.clip((top-.8)/.15,0,1);e=g.normal(0,.2,(3,n));M3=[mag(m)+e[i]-k*(m==top) for i,m in enumerate((m1,m2,m3))]
    if dark: M3[2]=M3[2]*0+30
    L=np.array([10**(-.4*x) for x in M3]);S=L.sum(0);cl=np.array([col(m)+.10*k*(m==top) for m in (m1,m2,m3)]);c=-2.5*np.log10((L*10**(-.4*(.5*cl))).sum(0)/(L*10**(-.4*(-.5*cl))).sum(0));M=m1+m2+m3;o=np.argsort(S);f=m3/M;b=L[2]/S
    return {k_:v[o].astype(np.float32) for k_,v in dict(MG=-2.5*np.log10(S),a=M**(1/3)*(f-b),pair=1-b,m3=m3,mp=m1+m2,c=c,s1=np.minimum(L[0],L[1])/S).items()}
def weigh(B,r,share=None):
    lo,hi=r.MG0-2.5*1.6*r.ebv-.1,r.MG0-2.5*.5*r.ebv+.1;s=slice(*np.searchsorted(-B['MG'],[-hi,-lo]));d=share if share is not None else .85*r.depths;AG=np.clip(r.MG0-B['MG'][s],0,None);cobs=(r.gaiabp-r.gaiarp)-AG/2.5*1.3
    w=(B['pair'][s]>=min(.98,d))*(np.exp(-.5*((B['c'][s]-cobs)/.08)**2) if np.isfinite(cobs).all() else 1.);a=np.abs(B['a'][s])*K*r.period**(2/3);e=np.hypot(r.a0_err,.02*r.a0);return w,np.exp(-.5*((a-r.a0)/e)**2)/e,s
if __name__=='__main__':
    d=table().sort_values('significance',ascending=False).drop_duplicates('review_id');d=d[~((d.colour>.95)&(d.MG<3.3))&(d.MG>1.5)];A,D=lib(False),lib(True);R=[]
    for r in d.itertuples():
        (w,l,s),(w2,l2,s2)=weigh(A,r),weigh(D,r)
        if w.sum()<30 or w2.sum()<30: R.append((np.nan,)*6);continue
        u=w2*l2;o=(u.sum()/w2.sum())/max((w*l).sum()/w.sum(),1e-12);v=w*l;z=D['m3'][s2];q=np.argsort(z);cs=np.cumsum(u[q]);m=np.interp(np.array([.5,.16,.84])*cs[-1],cs,z[q]) if cs[-1]>0 else [np.nan]*3;R.append((o,*m,(v*A['m3'][s]).sum()/max(v.sum(),1e-30),(v*(1-A['pair'][s])).sum()/max(v.sum(),1e-30)))
    d[['odds','dark_mass','dark_lo','dark_hi','ordinary_mass','ordinary_light']]=np.array(R);c='review_id tic gaia_dr4 tier ra_deg dec_deg sectors period_days period eccentricity inclination significance a0 a0_err parallax gaia_g_mag MG colour ebv depth_ppt secondary_depth_ppt depths dr4_K1 clock odds dark_mass dark_lo dark_hi ordinary_mass ordinary_light'.split();x=d[c].sort_values('odds',ascending=False);x.round(4).to_csv(H+'odds.csv',index=False,lineterminator='\n')
    pd.set_option('display.width',290,'display.max_columns',40);x['sectors']=x.sectors.astype(str).str.count(' ')+1;print(len(d),'stars;',(d.odds>10).sum(),'with odds over 10;',(d.odds<.1).sum(),'under 0.1');print(x.drop(columns=['gaia_dr4','ra_deg','dr4_K1']).round(3).head(45).to_string(index=False))
