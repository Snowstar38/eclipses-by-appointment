"""How long will the catalogue's eclipsing pairs with a Gaia DR4 third star go on eclipsing?
A third star turns the pair's plane about the triple's total angular momentum; an eclipsing pair is one caught while its plane points at us.
For each row with a DR4 astrometric outer orbit (stable, significance >= 5) the unknowns are drawn many times and the plane is turned forward and back:
  the node difference, uniform but weighted by the tilt distribution of triples (tilt_law.py: 78% within a half-normal of 11.5 deg x (P3 / 500 d)^0.74, 22% isotropic);
  the pair's mass (2 Msun, 0.2 dex), the third star's from the light centre's size (dark, or up to half again heavier with light of its own);
  the impact parameter now, uniform to 0.95 of R1 + R2, with R1 + R2 following from the measured duration;
  and each draw is weighted by how well it gives the row's measured change of duration (precession-budget.csv, precession-cube.csv, additions-duration-sweep.csv), where there is one.
The rate is the quadrupole one for a circular pair (precession_rate_check.py); tilts of 39-141 deg also change the pair's shape, which is left out.
Run: python3 reviews/duet-findings/triples/last_eclipses.py > reviews/duet-findings/triples/last-eclipses-output.txt   (writes last-eclipses.csv)
SIG=lo changes the least significance; FAL=f,s sets one share and width for every period."""
import os,math,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));R=lambda f:pd.read_csv(os.path.join(H,f));N=60000;T0=2022.5;SIG=float(os.environ.get('SIG',5));FAL=os.environ.get('FAL','law');LAW=lambda P:(.78,min(11.5*(P/500)**.74,60.)) if FAL=='law' else tuple(float(v) for v in FAL.split(','))   # tilt_law.py
S=dict(R1857=4.3,R755=4.5,R776=3.0,R1692=7.0,R3227=2.3)   # hours, from the switching pairs' own entries
def table():
    a=pd.concat([R('dr4-additions-outer-orbits.csv'),R('dr4-older-outer-orbits.csv'),R('dr4-outer-ltte.csv').rename(columns=dict(P_ecl='eclipse_period_d',P_out='period',e='eccentricity',i='inclination',a0_mas='semi_major_axis',plx='parallax'))]).drop_duplicates('row_id')
    a=a[(a.solution_type!='OrbitalAlternative')&(a.significance>=SIG)&(a.eccentricity<.95)];Y=2.8*1.1**.4*(1+a.eccentricity)**.4*(1-a.eccentricity)**-1.2*.7;a=a[a.period/a.eclipse_period_d>Y**1.5/1.1**.5]
    t=pd.read_csv(os.path.join(H,'..','..','..','catalogue','systems-table.csv'),low_memory=False).set_index('row_id').primary_duration_h
    b=R('precession-budget.csv').set_index('row_id');c=R('precession-cube.csv').set_index('row_id');d=R('additions-duration-sweep.csv').set_index('review_id');O=[]
    for r in a.itertuples():
        k=r.row_id;T=float(pd.to_numeric(S.get(k,b.T14_h.get(k,t.get(k,np.nan))),errors='coerce'));v,e=np.nan,np.nan
        if k in b.index:
            x=b.loc[k];v,e=x.drift_pct_yr,max(1.2*x.drift_pct_err,.02)
            if k in c.index and np.isfinite(c.cube_drift.get(k,np.nan)):
                y=c.loc[k];dq,eq,dc,ec=float(y.qlp_drift),float(y.qlp_err),float(y.cube_drift),float(y.cube_err)
                if abs(dq-dc)>3*math.hypot(eq,ec) and dq: s=v/dq;v,e=dc*s,max(abs(dq-dc)*abs(s),e)
        elif k in d.index and d.epochs.get(k,0)>=2:
            z=np.array([[float(q) for q in w.split('|')] for w in d.loc[k,'epoch_btjd|T14_h|err_h|depth_ppt'].split()]);x=(z[:,0]-z[:,0].mean())/365.25
            if np.ptp(x)>.5: s=np.hypot(1.12*z[:,2],.018*z[:,1])/z[:,1].mean();w=1/s**2;xm=(w*x).sum()/w.sum();v=100*(w*(x-xm)*z[:,1]/z[:,1].mean()).sum()/(w*(x-xm)**2).sum();e=100/math.sqrt((w*(x-xm)**2).sum())
        if np.isfinite(T): O.append(dict(row_id=k,P1=r.eclipse_period_d,P3=r.period,e3=r.eccentricity,i3=r.inclination,si3=max(1.,min(20.,r.inclination_error if np.isfinite(r.inclination_error) else 3.)),aph=r.semi_major_axis/r.parallax,T14=T,drift=v,edrift=e))
    return pd.DataFrame(O)
def draw(r,rng):
    FA,SA=LAW(r.P3);TN=math.erf(90/SA/math.sqrt(2))
    M=2*10**rng.normal(0,.2,N);q=np.full(N,.2)
    for _ in range(40): q=np.clip(r.aph/((M/(1-q))*(r.P3/365.25)**2)**(1/3),.01,.6)
    q=np.clip(q*rng.uniform(1,1.5,N),.01,.6);Mt=M/(1-q);x=rng.uniform(0,.95,N)*rng.choice([-1,1],N);rho=math.pi*r.T14/24/r.P1/np.sqrt(1-x*x);c1=x*rho;ok=(rho<.6);c1=np.clip(c1,-.99,.99)
    i3=np.radians(np.clip(r.i3+rng.normal(0,r.si3,N),0,180));D=rng.uniform(-math.pi,math.pi,N);s1=np.sqrt(1-c1*c1);cm=np.clip(s1*np.sin(i3)*np.cos(D)+c1*np.cos(i3),-1,1);im=np.degrees(np.arccos(cm));f=np.minimum(im,180-im)
    w=(1-FA)*.5+FA*np.where(im<90,math.sqrt(2/math.pi)/SA/TN*np.exp(-.5*(im/SA)**2),0)*57.2958/np.maximum(np.sin(np.radians(im)),.01)   # tilt density over an isotropic node's
    W0=1.5*math.pi*q*r.P1/r.P3**2*(1-r.e3**2)**-1.5*365.25   # rad/yr
    a1=(M*(r.P1/365.25)**2)**(1/3);a3=(Mt*(r.P3/365.25)**2)**(1/3);m2=.4*M;L1=(M-m2)*m2/M*np.sqrt(M*a1);L3=M*q*np.sqrt(Mt*a3*(1-r.e3**2))   # q Mt times M / Mt
    n1=np.stack([s1,0*s1,c1]);n3=np.stack([np.sin(i3)*np.cos(D),np.sin(i3)*np.sin(D),np.cos(i3)]);J=L1*n1+L3*n3;Jn=np.linalg.norm(J,axis=0);j=J/Jn;om=-W0*cm*Jn/L3
    par=(n1*j).sum(0);A=par*j[2];u=n1-par*j;v=np.cross(j.T,u.T).T;B=np.hypot(u[2],v[2]);th=np.arctan2(-v[2],u[2])   # cos i1(t) = A + B cos(om t + th)
    dc=v[2]*om;dr=-100*c1*dc/(rho**2-c1**2)
    w=np.where(ok,w,0)*(np.exp(-.5*((dr-r.drift)/r.edrift)**2)+1e-12 if np.isfinite(r.drift) else 1.)
    return dict(w=w/w.sum(),A=A,B=np.maximum(B,1e-9),om=om,th=th,rho=rho,im=im,f=f,q=q)
def leave(d,sign=1):
    """Years from T0 to the pair's last eclipse of this season, forward or back; inf where the plane never leaves."""
    out=np.full(N,np.inf);s=np.sign(d['om'])*sign;s[s==0]=1
    for e in(1,-1):
        z=(e*d['rho']-d['A'])/d['B'];k=np.abs(z)<1;a=np.arccos(np.clip(z,-1,1))
        for t in(a,-a): g=np.mod(s*(t-d['th']),2*math.pi)/np.maximum(np.abs(d['om']),1e-12);out=np.where(k,np.minimum(out,g),out)
    return out
def duty(d):
    """Share of a turn during which the pair eclipses."""
    g=lambda c:np.arccos(np.clip((c-d['A'])/d['B'],-1,1))/math.pi
    return np.clip(g(-d['rho'])-g(d['rho']),1e-3,1)
def wq(x,w,p): o=np.argsort(x);c=np.cumsum(w[o]);return [float(x[o][min(np.searchsorted(c,v),len(x)-1)]) for v in p]
if __name__=='__main__':
    T=table();rng=np.random.default_rng(1);O=[]
    for r in T.itertuples():
        d=draw(r,rng);f=leave(d);b=leave(d,-1);w=d['w'];pr=lambda y:float(w[f<y-T0].sum());O.append(dict(row_id=r.row_id,P1_d=round(r.P1,4),P3_d=round(r.P3,1),i3=round(r.i3,1),drift_pct_yr=round(r.drift,3),drift_err=round(r.edrift,3),n_eff=int(1/(w**2).sum()),p_off_by_2027=pr(2027),p_off_by_2050=pr(2050),p_off_by_2100=pr(2100),p_off_by_2500=pr(2500),p_never=float(w[np.isinf(f)].sum()),half_off_year=round(T0+wq(f,w,[.5])[0],0),tilt=round(wq(d['f'],w,[.5])[0],1),duty=float((w*duty(d)).sum()),per_seen=float((w/duty(d)).sum()),p_off_2018_26=float(w[(b<4)|(f<4)].sum())))
    O=pd.DataFrame(O);O.round(4).to_csv(os.path.join(H,'last-eclipses.csv'),index=False)
    print('%d rows; %d with a measured change of duration'%(len(O),np.isfinite(O.drift_pct_yr).sum()))
    known=['R755','R776','R1857','R2916','R1003'];print('seen off at some time in 2018-2026: expected %.1f; the catalogue has %s among these rows'%(O.p_off_2018_26.sum(),', '.join(k for k in known if k in set(O.row_id))))
    U=O[~O.row_id.isin(known)]
    for y in(2050,2100,2500): print('gone by %d: %.1f expected of the %d not known to switch (%.0f%%)'%(y,U['p_off_by_%d'%y].sum(),len(U),100*U['p_off_by_%d'%y].mean()))
    print('never leave: %.0f%%;  share of a turn spent eclipsing, mean %.2f;  pairs in all for each one seen %.1f (median row %.1f)'%(100*O.p_never.mean(),O.duty.mean(),O.per_seen.mean(),O.per_seen.median()))
    print('first to go:');print(O.sort_values('p_off_by_2050',ascending=False).head(25)[['row_id','P1_d','P3_d','i3','drift_pct_yr','drift_err','n_eff','p_off_by_2027','p_off_by_2050','p_off_by_2100','half_off_year','tilt','p_off_2018_26']].round(3).to_string(index=False))
