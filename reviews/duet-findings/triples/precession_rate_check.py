"""Check of the quadrupole tilt-rate formula used by precession_budget.py, fourth_body.py, a110_tilt.py and a110_l3.py:
a rebound (IAS15) integration of an A110-like triple (1.25 + 1.10 Msun on 22.04 d, circular; a 0.232-Msun third star on
1,076.5 d at e 0.25) at mutual inclinations 30, 45 and 60 deg, 60 years. The inner orbit's angular-momentum direction is
followed about the total angular momentum: its mean precession rate Omega and cone angle j1 give the largest rate at
which a sky inclination can change, Omega sin j1, set against (3 pi/2)(m3/Mtot) P1/P3^2 (1 - e3^2)^-1.5 cos j sin j and
against the same with an extra M12/Mtot factor.
Run from the repository root:
  python3 reviews/duet-findings/triples/precession_rate_check.py > reviews/duet-findings/triples/precession-rate-check-output.txt"""
import rebound, numpy as np, math
def run(m1,m2,m3,P1,P3,e3,j,years=60):
    s=rebound.Simulation(); s.units=('day','AU','Msun'); s.integrator='ias15'
    s.add(m=m1); s.add(m=m2,P=P1,e=0.0,inc=0.0)
    s.add(m=m3,P=P3,e=e3,inc=math.radians(j),omega=0.3,Omega=0.0,primary=None)
    s.move_to_com()
    ts=np.linspace(0,years*365.25,600); L1=[]
    for t in ts:
        s.integrate(t); a,b=s.particles[0],s.particles[1]
        r=np.array([b.x-a.x,b.y-a.y,b.z-a.z]); v=np.array([b.vx-a.vx,b.vy-a.vy,b.vz-a.vz]); h=np.cross(r,v); L1.append(h/np.linalg.norm(h))
    L1=np.array(L1)
    J=np.zeros(3)
    for p in s.particles: J+=p.m*np.cross([p.x,p.y,p.z],[p.vx,p.vy,p.vz])
    J/=np.linalg.norm(J)
    e1=np.cross(J,[1,0,0]); e1/=np.linalg.norm(e1); e2=np.cross(J,e1)
    ang=np.unwrap(np.arctan2(L1@e2,L1@e1)); rate=np.polyfit(ts/365.25,ang,1)[0]
    j1=np.arccos(np.clip(L1@J,-1,1)).mean()
    return abs(rate), j1
m1,m2,m3,P1,P3,e3=1.25,1.10,0.232,22.04,1076.5,0.25
Mt=m1+m2+m3; M12=m1+m2
for j in (30,45,60):
    rate,j1=run(m1,m2,m3,P1,P3,e3,j)
    test=1.5*math.pi*P1/P3**2*(1-e3**2)**-1.5*365.25*(m3/Mt)*math.cos(math.radians(j))
    print(f'j {j}: numerical max sky rate Omega*sin(j1) = {math.degrees(rate*math.sin(j1)):.4f} deg/yr; '
          f'formula (m3/Mtot) sin j: {math.degrees(test*math.sin(math.radians(j))):.4f}; with extra M12/Mtot: {math.degrees(test*math.sin(math.radians(j))*M12/Mt):.4f}; j1 {math.degrees(j1):.1f}')
