"""Eclipse lengths against the ringing giants' own sizes, for the long-orbit rows whose Gaia DR4 e, omega and periastron time are in long-orbits/dr4-nss-rows.csv.
The tabled eclipse is put on one side of the orbit by DR4's clock; an edge-on eclipse there lasts T_max for R1 from the oscillations (weighed.csv) and R2 = M2^0.9.  T_obs/T_max = sqrt(1 - b^2/(1+k)^2), so it cannot pass 1.
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/lengths.py > reviews/duet-findings/masses/oscillations/lengths-output.txt"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));w=pd.read_csv(H+'/weighed.csv').set_index('row_id');g=pd.read_csv(H+'/giants.csv').set_index('row_id');n=pd.read_csv(H+'/../../long-orbits/dr4-nss-rows.csv');n=n[n.solution_type.isin(['AstroSpectroSB1','SB1'])&n.semi_amplitude_primary.notna()|(n.solution_type=='AstroSpectroSB1')]
rng=np.random.default_rng(2);out=[]
for i in w.index[w.M2.notna()]:
    k=n[n.rid==i]
    if not len(k) or g.dur[i]!=g.dur[i]: continue
    k=k.sort_values('period_error').iloc[0]
    if k.arg_periastron!=k.arg_periastron: continue
    P=g.P[i];N=3000;e=np.clip(k.eccentricity+rng.normal(size=N)*k.eccentricity_error,0,.95);om=np.radians(k.arg_periastron+rng.normal(size=N)*k.arg_periastron_error);tp=936.875+k.t_periastron
    def phase(nu,e): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return (E-e*np.sin(E))/2/np.pi
    ph=(g['T0'][i]-tp)/P;m=[np.median((phase(x-om,e)-ph+.5)%1-.5) for x in(np.pi/2,3*np.pi/2)];s=(1,-1)[int(abs(m[1])<abs(m[0]))]
    M=w.M[i]*(1+rng.normal(size=N)*w.M_err[i]/w.M[i]);R=w.R[i]*(M/w.M[i])**.5*(1+rng.normal(size=N)*.02);a=4.208*(M+w.M2[i])**(1/3)*P**(2/3);sinw=s*np.sin(om);r=(1-e*e)/(1+e*sinw);x=(R+w.M2[i]**.9)/a/r;T=P*24/np.pi*np.arcsin(np.clip(x,0,1))*np.sqrt(1-e*e)/(1+e*sinw)
    q=g.dur[i]/T;out.append((i,w.grade[i],P,k.eccentricity,'behind' if s==-1 else 'in front',m[(1-s)//2]*P,g.dur[i],np.median(T),np.median(q),q.std(),np.median(q)/((w.R_sunref[i]/w.R[i])*(w.M_sunref[i]/w.M[i])**(-1/3))))
d=pd.DataFrame(out,columns='row grade P e companion clock_off_d T_obs_h T_max_h ratio err ratio_sunref'.split()).round(3);print("'companion': where the companion is at the tabled eclipse, on DR4's clock");print(d.to_string(index=False))
