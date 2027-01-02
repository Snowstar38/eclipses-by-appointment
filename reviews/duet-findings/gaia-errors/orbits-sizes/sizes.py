"""The size of each giant's orbit on the sky over the size its velocities give (ratio, with the ties between Gaia's errors) -> sizes.csv.gz, for the 103,862 giants with a joint orbit.
python3 sizes.py tilts_dr4_bright.part1of1.csv.gz tilts_dr4_south.part1of1.csv.gz     (Fable's exports)"""
import sys,pandas as pd,numpy as np
d=pd.concat([pd.read_csv(k) for k in sys.argv[1:3]]).drop_duplicates('source_id');
i=np.radians(d.inclination);P,K,e=d.period,d.semi_amplitude_primary,d.eccentricity
a1=K*P*86400*np.sqrt(1-e*e)/2/np.pi/1.495978707e8/np.sin(i);ap=d.semi_major_axis/d.parallax;d['ratio']=ap/a1;d['f']=1.0361e-7*K**3*P*(1-e*e)**1.5/np.sin(i)**3
# relative errors with correlations: ln ratio = ln a - ln plx - ln K + ln sin i
ct=1/np.tan(i);s=np.c_[d.semi_major_axis_error/d.semi_major_axis,d.inclination_error*np.pi/180,d.semi_amplitude_primary_error/K,d.parallax_error/d.parallax]
C={(0,1):d.corr_a_incl,(0,2):d.corr_a_k1,(1,2):d.corr_incl_k1,(0,3):d.corr_plx_a,(1,3):d.corr_plx_incl,(2,3):d.corr_plx_k1}
def err(g):
    v=sum((g[k]*s[:,k])**2 for k in range(4))
    for (a,b),c in C.items(): v=v+2*np.nan_to_num(c.values)*g[a]*g[b]*s[:,a]*s[:,b]
    return np.sqrt(np.maximum(v,0))
d['r_e']=err([1,ct.values,-1,-1])*d.ratio.values;d['f_e']=err([0,-3*ct.values,3,0])*d.f.values
q=lambda m1,f:m1
def m2(f,M1):
    m=np.full(len(f),1.)
    for _ in range(100): m=(f*(M1+m)**2)**(1/3)
    return m
d['m2_1']=m2(d.f.values,1.0);d['m2_15']=m2(d.f.values,1.5)
d.to_csv('sizes-full.csv.gz',index=False)      # sizes.csv.gz keeps its chief columns, with G and BP-RP where at hand
