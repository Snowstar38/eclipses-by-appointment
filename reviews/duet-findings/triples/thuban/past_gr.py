"""How firm is 'no eclipse when Thuban marked the pole'?  The same look back with Einstein's turning added (reboundx gr_potential) and with the pair 5% heavier or lighter.  python3 past_gr.py -> past-gr-output.txt"""
import joint as J,numpy as np,reboundx
from multiprocessing import Pool
T=J.T
def f(a):
    q,g,k=a;m=(T.M1,T.M2);T.M1,T.M2=m[0]*k,m[1]*k;th=T.conv(np.array(q));s=T.sim(th[:12]);T.M1,T.M2=m;R=(th[12]+th[13])*T.RS
    if g: x=reboundx.Extras(s);F=x.load_force('gr_potential');F.params['c']=T.CC;x.add_force(F)
    o=[]
    for y in(1900,1800,1000,0,-1000,-2000,-2800):
        s.integrate(J.yr(float(y)));b=s.particles[1].orbit(primary=s.particles[0]);w=b.omega-np.pi;c=abs(np.cos(b.inc))*b.a*(1-b.e**2)/R;o.append((np.degrees(b.inc),c/(1+b.e*np.sin(w)),c/(1-b.e*np.sin(w))))
    return g,k,o
if __name__=='__main__':
    D=J.draws(3).tolist()
    with Pool(4) as p: Z=p.map(f,[(q,g,k) for q in D for g,k in((0,1.),(1,1.),(1,.95),(1,1.05))],chunksize=1)
    print('tilt (deg), and how near the two discs come at the deep eclipse, in units of their radii together (below 1 = eclipse)')
    for g,k,o in Z: print(f"{'with Einstein' if g else 'Newton only  '} pair x{k:.2f}: "+' | '.join(f'{y} {a:.1f} {b:.2f}' for y,(a,b,c) in zip((1900,1800,1000,0,-1000,-2000,-2800),o)))
