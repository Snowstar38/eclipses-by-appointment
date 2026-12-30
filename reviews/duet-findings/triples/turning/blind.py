"""What the light alone foretold of DR4's wide orbits (blind-forecast.csv: fits of eight pairs made before their DR4 tilt, dates and wobble were seen; the calendar's columns) beside DR4's own (../pull/orbits-fainter.csv.gz).   python3 blind.py > blind-output.txt"""
import os,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__))+'/';c=pd.read_csv(D+'blind-forecast.csv');c=c[~c.gaia_orbit_used];o=pd.read_csv(D+'../pull/orbits-fainter.csv.gz').set_index('review_id');near=lambda t,P,x:t+P*np.round((x-t)/P)-x
print('days: the pair in line with the third star, in front and behind, light against DR4 (DR4 cannot tell which is which; the better reading)')
for (k,g) in c.groupby('row',sort=False):
    r=o.loc[k];e=np.hypot(r.period/2/np.pi*3*2**.5/r.significance,abs(2700-937)/r.period*r.period_error)
    for q in g.itertuples():
        z=min(([near(r[a],r.period,q.pair_in_front_btjd),near(r[b],r.period,q.pair_behind_btjd)] for a,b in(('conj_a_btjd','conj_b_btjd'),('conj_b_btjd','conj_a_btjd'))),key=lambda v:np.hypot(*v))
        print('%s %-16s of %4.0f d: %+5.0f %+5.0f (DR4 good to some %.0f)   tilt %4.1f, DR4 %4.1f +- %.1f   wobble %.2f au, DR4 %.2f +- %.2f   e %.2f, DR4 %.2f +- %.2f'%(k,q.fit,r.period,*z,e,q.tilt3,abs(90-r.inclination),r.inclination_error,q.wobble_au,r.semi_major_axis/r.parallax,r.semi_major_axis_error/r.parallax,q.e3,r.eccentricity,r.eccentricity_error))
