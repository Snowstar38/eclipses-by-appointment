"""R5807 (TIC 260136404): what its third star is doing to it.  Four solutions of the light (r5807.json, from turning.py's fit) run back 200 and on 3,000 years as three points under gravity.
python3 reviews/duet-findings/triples/turning/r5807.py          -> r5807-output.txt (1 min; needs rebound)
python3 reviews/duet-findings/triples/turning/r5807.py figure   -> r5807.png"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';D=os.path.dirname(os.path.abspath(__file__))+'/';do=sys.argv[1:];sys.argv=['x','none'];sys.path.insert(0,D)
import json,numpy as np,turning as T,rebound;from concurrent.futures import ProcessPoolExecutor
S=T.S;Q=json.load(open(D+'r5807.json'));yr=lambda t:2014.94+np.asarray(t)/365.25;AU=215.032;G=2.9591220828559e-4*AU**3
def far(q):
    """date, stretch, closest approach in solar radii, tilt to the sight line, lean of the two orbits"""
    X=S.Star('R5807');q=np.array(q);R,U,g0=S.path(q,X.TE,X.TE-5,X.TE+5,X.h);i=int(round((X.TE-g0)/X.h));t0=g0+i*X.h;k=(R[i+1]-R[i-1])/(2*X.h);O=[]
    for way,ts in((1,np.r_[np.arange(0,100,1.),np.arange(100,3000,5.)]),(-1,-np.arange(1,200,1.))):
        s=rebound.Simulation();s.G=G;s.integrator='ias15'
        for j in range(3): s.add(m=q[j],x=R[i,j,0],y=R[i,j,1],z=R[i,j,2],vx=k[j,0],vy=k[j,1],vz=k[j,2])
        s.move_to_com()
        for y in ts:
            s.integrate(y*365.25);p=s.particles;x,v=[np.array([getattr(p[2],c)-getattr(p[1],c) for c in w]) for w in(('x','y','z'),('vx','vy','vz'))];M=q[1]+q[2];h=np.cross(x,v);e=np.linalg.norm(np.cross(v,h)/(G*M)-x/np.linalg.norm(x));a=1/(2/np.linalg.norm(x)-(v@v)/(G*M))
            c=[(p[1].m*getattr(p[1],w)+p[2].m*getattr(p[2],w))/M for w in('x','y','z','vx','vy','vz')];X3,V3=[np.array([getattr(p[0],w) for w in z]) for z in(('x','y','z'),('vx','vy','vz'))];H=np.cross(X3-c[:3],V3-c[3:]);O.append((yr(t0)+y,e,a*(1-e),np.degrees(np.arcsin(abs(h[2])/np.linalg.norm(h))),np.degrees(np.arccos(h@H/np.linalg.norm(h)/np.linalg.norm(H)))))
    return np.array(sorted(O))
def season(q):
    X=S.Star('R5807');q=np.array(q);E=[x for x in S.eclipses(X,q,-4000.,12000.) if x[1]*q[8]>.003];return yr([E[0][0],E[-1][0]]),[(x[0],100*q[8]*x[1]) for x in E]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as p: F=list(p.map(far,[q for _,q in Q]));E=list(p.map(season,[q for _,q in Q]))
    if do==['figure']:
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;f,a=plt.subplots(1,3,figsize=(14,4.3));ev=T.EV['R5807']['events']
        for (s,x),c in zip(E[:1],['#2a78d6']):
            x=np.array(x);P=24.3672;ph=((x[:,0]-3070.803)/P+.5)%1-.5;m=abs(ph)<.09
            for k,cc,n in((m,'#2a78d6','main eclipse'),(~m,'#eb6834','second eclipse')): a[0].plot(yr(x[k,0]),x[k,1],color=cc,lw=2);o=[v for v in ev if (v[2]=='A')==(n=='main eclipse')];a[0].plot(yr([v[0] for v in o]),[v[3] for v in o],'o',color=cc,mec='white',ms=6,label=n)
        a[0].set_title('light lost at each eclipse, %',loc='left',fontsize=11);a[0].legend(frameon=False,fontsize=9)
        for x in F: k=(x[:,0]>1900)&(x[:,0]<3000);a[1].plot(x[k,0],x[k,1],lw=1.2);a[2].plot(x[k,0],x[k,2],lw=1.2)
        a[1].set_title('stretch of the pair\'s orbit',loc='left',fontsize=11);a[2].set_title('closest approach of the pair, solar radii',loc='left',fontsize=11);a[2].set_ylim(0)
        for z in a: z.spines[['top','right']].set_visible(False);z.set_xlabel('year')
        a[0].set_xticks(range(2014,2035,4));f.tight_layout();f.savefig(D+'r5807.png',dpi=100);sys.exit()
    L=[];say=lambda s:(print(s),L.append(s))
    for (c,q),x,(s,e) in zip(Q,F,E):
        n=(x[:,0]>2026.5)&(x[:,0]<2027.6);w=x[(x[:,0]>2020)&(x[:,0]<3000)];i=w[:,1].argmax();say(f"chi2 {c}: lone {q[0]:.2f}, pair {q[1]:.2f} + {q[2]:.2f} Msun, radii {q[4]:.2f} + {q[5]:.2f}; wide {q[9]:.0f} d; lean {S.lean(q):.1f}; stretch now {x[n,1].mean():.3f}; eclipses over 0.3% from {s[0]:.1f} to {s[1]:.1f}; stretch to 3000 from {w[:,1].min():.2f} to {w[i,1]:.2f} (in {w[i,0]:.0f}), closest approach then {w[i,2]:.1f} Rsun; first back to an eclipsing tilt under 2.5 deg after 2040: {next((f'{z[0]:.0f}' for z in w if z[0]>2040 and z[3]<2.5),'none')}")
        t=[z for z in e if 4384<z[0]<4640];say('   next: '+', '.join(f'{S.day(z[0]) if hasattr(S,"day") else round(z[0],2)} {z[1]:.1f}%' for z in t[:12]))
    open(D+'r5807-output.txt','w').write('\n'.join(L)+'\n')
