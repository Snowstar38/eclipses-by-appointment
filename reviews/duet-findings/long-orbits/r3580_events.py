"""R3580 (TIC 380673187, 32.553 d): its three TESS eclipses (sectors 46, 50, 91) on one method, full-frame cubes in 3x3 pixels, 20-min bins (sector 91's
200-s frames binned alike), within 0.45 d of each centre, linear or quadratic baseline, one flat fraction for all or a V shape. For each choice: centre, T14, depth, and
the chi2 of one length for all three; then what Gaia DR4's outer orbit (dr4-nss-rows.csv, 1,738 d) allows: the third star's mass, the
light travel, and the largest nodal tilt rate. Same quantities for R3595's
and R3559's. Last, the tilt between the 2021-22 and 2025 lengths and the depth ratio it predicts (two discs, DR4's e and w).
Run from the repository root:  python3 reviews/duet-findings/long-orbits/r3580_events.py > reviews/duet-findings/long-orbits/r3580-events-output.txt   (network; about 1 min)"""
import os,sys,math,numpy as np,pandas as pd
from scipy.optimize import least_squares,brentq
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','timing')];_a,sys.argv=sys.argv,['x']
import cube_retime as CR,retime as RT
sys.argv=_a
from multiprocessing import Pool
EV={46:2573.7612,50:2671.4175,91:3778.2353};P=32.55338
def get(s): r=CR.cube_lc(s,191.577352,5.710374);return s,r[0],r[1]
def seg(t,f,c,w):
    m=np.abs(t-c)<w;t,f=t[m],f[m];f=f/np.median(f);b=np.floor(t*72).astype(int);u=np.unique(b);n=np.array([(b==k).sum() for k in u]);u=u[n>=.6*np.median(n)]
    return np.array([t[b==k].mean() for k in u]),np.array([np.median(f[b==k]) for k in u])
if __name__=='__main__':
    with Pool(3) as p: L={s:(t,f) for s,t,f in p.map(get,EV)}
    for w in(.45,.6):
        S={s:seg(*L[s],c,w) for s,c in EV.items()}
        for deg in(1,2):
            for fr in(.001,.2,.4):
                o=[];tot=0
                for s,(x,y) in S.items():
                    out=np.abs(x-EV[s])>.14;q=np.polyfit(x[out]-EV[s],y[out],deg);sg=np.std(y[out]-np.polyval(q,x[out]-EV[s]))*(out.sum()/(out.sum()-deg-1))**.5
                    z=least_squares(lambda p:RT.fit1(x,y,1,np.exp(p[0]),fr,EV[s]+p[1],deg)[1]/sg,[np.log(.21),0.],x_scale=[.05,.01]);C=np.linalg.inv(z.jac.T@z.jac)*max(1,2*z.cost/(len(x)-deg-4))
                    T=np.exp(z.x[0])*24;p_,r=RT.fit1(x,y,1,np.exp(z.x[0]),fr,EV[s]+z.x[1],deg);o.append((s,EV[s]+z.x[1],C[1,1]**.5*1440,T,T*C[0,0]**.5,p_[0]/p_[1]*1e3,sg*1e3,2*z.cost/(len(x)-deg-4)));tot+=2*z.cost
                T=np.array([a[3] for a in o]);eT=np.array([a[4] for a in o]);m=(T/eT**2).sum()/(1/eT**2).sum()
                tc=np.array([a[1] for a in o]);cy=np.array([0,3,37]);et=np.hypot([a[2] for a in o],.7)/1440;q,_=np.polyfit(cy,tc,1,w=1/et,cov='unscaled');r=(tc-np.polyval(q,cy))*1440
                print(f'window {w} baseline {deg} flat {fr}: '+'  '.join(f's{a[0]} {a[1]:.4f}+-{a[2]:.1f} T14 {a[3]:.2f}+-{a[4]:.2f} h {a[5]:.1f} ppt (rms {a[6]:.1f}, {a[7]:.1f})' for a in o)+f' | one T14: chi2 {(((T-m)/eT)**2).sum():.1f}/2, line O-C {np.round(r,1)} min, fit chi2 {tot:.0f}')
    N=pd.read_csv(os.path.join(H,'dr4-nss-rows.csv'));N=N[(N.solution_type=='Orbital')&(N.period>400)]
    for r,(M1,K1,P1) in zip(N.itertuples(),[{'R3559':(1.7,22.75,29.571),'R3580':(1.1,34.30,32.553),'R3595':(1.4,38.22,35.102)}[x] for x in N.rid]):
        e1={'R3559':.2215,'R3580':.490,'R3595':.162}[r.rid];fm=1.0361e-7*K1**3*P1*(1-e1**2)**1.5;m2=brentq(lambda m:m**3/(M1+m)**2-fm,1e-3,20);M=M1+m2
        a0=r.semi_major_axis/r.parallax;y=r.period/365.25;lo=[]
        for k in(-1,0,1):
            f=lambda m:((y*(1+k*r.period_error/r.period))**2*(M+m))**(1/3)*m/(M+m)-a0*(1+k*r.semi_major_axis_error/r.semi_major_axis);lo.append(brentq(f,1e-3,30))
        m3=lo[1];rate=math.degrees(1.5*math.pi*m3/(M+m3)*P1/r.period**2/(1-r.eccentricity**2)**1.5)*365.25
        print(f'{r.rid}: DR4 {r.period:.0f}+-{r.period_error:.0f} d e {r.eccentricity:.2f} i {r.inclination:.1f}+-{r.inclination_error:.1f} significance {r.significance:.0f}, photocentre {a0:.3f} au; pair {M1}+{m2:.2f}, dark third star {m3:.2f} Msun ({min(lo):.2f}-{max(lo):.2f}); light travel +-{a0*math.sin(math.radians(r.inclination))*8.317:.1f} min, K {a0*1.496e8*2*math.pi/r.period/86400:.1f} km/s; node turns {rate:.3f} deg/yr x cos j, inclination changes by at most that x sin j')
    # R3595: lengths 11.27+-0.09 h (sector 55) and 11.24+-0.08 h (82) of tilt-check.csv, 737 d apart
    v=2*math.pi*60.87/35.102/24;h=11.255/2*v;b=math.sqrt((2.249+.95)**2-h*h);s=math.degrees(.12/2*v*h/b/60.87)/(737/365.25)
    print(f'R3595: impact parameter {b:.2f} Rsun; inclination changes by {math.degrees(.03/2*v*h/b/60.87)/(737/365.25):.3f}+-{s:.3f} deg/yr')
    # tilt: half chord^2 = S^2 - b^2 with S = R1 + R2, b = r cos i, r and speed at the eclipse from DR4's e, w (either conjunction)
    G=(.0891**2*1.75)**(1/3);a=G*215.03*(32.553/32.55)**(2/3);R1=1.26
    def ov(d,k): return 0. if d>=1+k else np.pi*k*k if d<=1-k else k*k*np.arccos((d*d+k*k-1)/(2*d*k))+np.arccos((d*d+1-k*k)/(2*d))-.5*np.sqrt((-d+k+1)*(d+k-1)*(d-k+1)*(d+1+k))
    for lab,sg in(('star 1 behind (w 337 deg)',1),('star 1 in front',-1)):
        for e in(.38,.49,.60):
            y=1+sg*e*math.sin(math.radians(336.8));r=a*(1-e*e)/y;v=2*math.pi*a/32.553/24*y/math.sqrt(1-e*e)
            for R2 in(.4,.65,.9):
                S=R1+R2;c=[S*S-(v*T/2)**2 for T in(5.07,5.86)]
                if min(c)<0: print(f'  {lab} e {e} R2 {R2}: chord longer than the discs allow');continue
                b=[math.sqrt(x) for x in c];d=[ov(x/R1,R2/R1) for x in b];di=math.degrees((b[0]-b[1])/r)
                print(f'  {lab} e {e} R2 {R2}: b {b[0]:.2f} -> {b[1]:.2f} Rsun, cos i {b[0]/r:.4f} -> {b[1]/r:.4f}, tilt {di:.3f} deg in 3.2 yr = {di/3.17:.3f} deg/yr, eclipsed area of star 1 {d[0]/math.pi:.3f} -> {d[1]/math.pi:.3f}, ratio {d[1]/d[0]:.2f}')
    print('  seen: depth ratio 1.19 +- 0.04 (3x3 pixels, flat 0.2)')
