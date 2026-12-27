"""Gaia DR4's eleven usable velocities of R4763 (from the house) against the orbit its eclipse clock gives: do they follow the third star?  gamma and one scale are fitted; every star's motion is tried, and the outer phase is shifted as a control.
Run from the repository root:  python3 reviews/duet-findings/triples/compact/r4763_velocities.py > reviews/duet-findings/triples/compact/r4763-velocities-output.txt   (10 s)"""
from r4777_velocities import *
F,m,T,W=track('R4763');d=pd.read_csv(D+'r4763-dr4-epoch-rv.csv');d=d[(d.rv_validity_flag.astype(str)=='True')&d.radial_velocity.notna()];t=d.obs_time_rv.values-1802.5;v=d.radial_velocity.values;w=1/np.hypot(d.radial_velocity_error.values,3)
M=m[0]+m[1];print('masses taken',np.round(m,2),'; swings (km/s) star 1 %.0f, star 2 %.0f, third %.0f'%tuple(np.ptp(W[:,i])/2 for i in(0,1,2)))
def f(x):
    A=np.c_[np.ones(len(t)),x];p=np.linalg.lstsq(A*w[:,None],v*w,rcond=None)[0];C=np.linalg.inv((A*w[:,None]).T@(A*w[:,None]));c=(((v-A@p)*w)**2).sum();return c,p,np.sqrt(np.diag(C)*max(1,c/(len(t)-2))),A@p
print('one steady velocity: chi2 %.0f for %d'%(f(np.zeros(len(t))+1e-9*t)[0],len(t)))
for i,n in((0,'star 1'),(1,'star 2'),(2,'third star')): c,p,e,y=f(np.interp(t,T,W[:,i]));print(f'{n}: chi2 {c:.0f}, scale {p[1]:+.2f} +- {e[1]:.2f}, gamma {p[0]:.0f}')
print('third star, outer phase shifted (d): chi2',' '.join('%d:%.0f'%(s,f(np.interp(t+s,T,W[:,2]))[0]) for s in range(-28,29,4)));[print('%7.1f %6.1f %5.1f %6.1f'%x) for x in zip(t,v,1/w,y)]
