"""The least mass of every third body that Gaia DR4's astrometric outer orbits give the catalogue's eclipsing pairs, and which could be brown dwarfs.
A dark third body moves the pair, and with it the photocentre, by a0 = a12: m3^3/(M12 + m3)^2 = (a0/parallax)^3/P^2.  M12 is 1.4 times the main-sequence mass at DR4's parallax and G
(no extinction; 0.6-1.6 Msun for star 1), and 2 Msun where G is missing.  A luminous third body moves the light less than the pair, so each a0 also has a near-twin solution, listed as m3_twin with the
share of the G light it would give (main-sequence masses and light).  Writes census.csv.  Run from the repository root:
  python3 reviews/duet-findings/triples/substellar/census.py > reviews/duet-findings/triples/substellar/census-output.txt"""
import os,numpy as np,pandas as pd
from scipy.optimize import brentq
H=os.path.dirname(os.path.abspath(__file__));T=os.path.join(H,'..');L=os.path.join(T,'..','long-orbits')
C='row_id solution_type period period_error eccentricity inclination inclination_error semi_major_axis semi_major_axis_error parallax significance gof'.split()
F=[os.path.join(T,'dr4-older-outer-orbits.csv'),os.path.join(T,'dr4-additions-outer-orbits.csv'),os.path.join(L,'dr4-nss-rows.csv'),os.path.join(L,'stacked','dr4-nss-rows.csv')]
o=pd.concat([pd.read_csv(f,low_memory=False).rename(columns={'rid':'row_id'}).reindex(columns=C) for f in F],ignore_index=True)
c=pd.read_csv(os.path.join(T,'..','..','..','catalogue','systems-table.csv')).set_index('row_id');o['P_pair']=o.row_id.map(c.eclipse_period_d);o['tic']=o.row_id.map(c.tic);o['G']=o.row_id.map(c.gaia_g_mag)
o=o[(o.period/o.P_pair>4)&o.semi_major_axis.notna()].drop_duplicates(['row_id','solution_type']).copy();o['MG']=o.G+5*np.log10(o.parallax/100)
m=np.array([.08,.10,.16,.23,.37,.44,.5,.59,.64,.70,.78,.82,.88,.98,1.0,1.06,1.18,1.33,1.46,1.6]);g=np.array([17,15.2,13.3,12.0,10.5,9.7,9.2,8.2,7.6,7.0,6.2,5.9,5.55,5.0,4.65,4.4,4.01,3.4,2.99,2.6]);Lg=lambda x:np.where(x<.08,0,10**(-.4*np.interp(x,m,g)))
def row(r):
    M1=1/1.4*2 if not np.isfinite(r.MG) else float(np.interp(r.MG,g[::-1],m[::-1]).clip(.6,1.6));M12=1.4*M1;a=r.semi_major_axis/r.parallax;P=r.period/365.25;f=a**3/P**2
    m3=brentq(lambda x:x**3/(M12+x)**2-f,1e-5,200);q=np.linspace(.3,1.6*M1,3000);M=M12+q;b=Lg(q)/(Lg(q)+Lg(M1)+Lg(.4*M1));s=np.abs((M*P*P)**(1/3)*(q/M-b))-a
    j=np.flatnonzero((s[:-1]>0)&(s[1:]<=0)|(s[:-1]<=0)&(s[1:]>0));return M12,m3,q[j[0]] if len(j) else np.nan,b[j[0]] if len(j) else np.nan
o[['M12','m3_dark','m3_twin','twin_light']]=[row(r) for r in o.itertuples()];o['a0_rel_err']=o.semi_major_axis_error/o.semi_major_axis
o=o.sort_values('m3_dark');o.round(5).to_csv(os.path.join(H,'census.csv'),index=False,lineterminator='\n')
print(len(o),'outer orbits of',o.row_id.nunique(),'rows; least third mass (dark):',', '.join(f'{(o.m3_dark<x).sum()} under {x}' for x in(.075,.1,.2,.5)),'; with a0 known to 20% and significance over 5:',(o.m3_dark.lt(.075)&o.a0_rel_err.lt(.2)&o.significance.gt(5)).sum(),'under 0.075')
k=o[o.m3_dark<.12];print(k[['row_id','tic','solution_type','P_pair','period','eccentricity','inclination','semi_major_axis','a0_rel_err','significance','gof','MG','M12','m3_dark','m3_twin','twin_light']].round(3).to_string(index=False))
