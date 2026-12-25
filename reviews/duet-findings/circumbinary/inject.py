"""How often the dip search would have seen a planet that circles both stars: planets put into the real light curves and sent through dips.py's own boxes and cuts.
Hosts: dwarfs (M_G 2.5-9, from old-stars/kinematics.csv) with an eclipse clock.  Star 1 from M_G on the main sequence, star 2 from Gaia's K1 where there is one, else from the deeper eclipse's depth.  Planet: circular orbit round the pair's centre, period uniform in log from the edge of stability (1.1 times Holman & Wiegert 1999) to 300 d, tilted from the pair by a Rayleigh angle of --tilt degrees (default 1.5) at a random node.
Writes inject-<radius>.csv: one line a system: planet's transits inside covered light, and whether the search keeps one.
Run from the repository root:  python3 reviews/duet-findings/circumbinary/inject.py <radius in Jupiter radii> [tilt]"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,math,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import dips as D
AU=215.03
MG=np.array([2.5,2.9,3.3,3.8,4.35,4.75,5.3,5.85,6.4,7.0,7.6,8.2,9.0]);MM=np.array([1.65,1.5,1.4,1.25,1.12,1.03,.95,.88,.8,.73,.68,.62,.53])
rad=lambda M:np.where(np.asarray(M)<1.,np.asarray(M)**.9,np.asarray(M)**1.2)
def m2k(K,e,P,M1):
    f=1.0361e-7*(1-e*e)**1.5*K**3*P;q=.3*M1
    for _ in range(60): q=(f*(M1+q)**2)**(1/3)
    return q
def hosts():
    k=pd.read_csv(os.path.join(H,'..','old-stars','kinematics.csv'));k=k[k.row_id.notna()].drop_duplicates('row_id').set_index('row_id');C=D.S.C;O={}
    for r in C.index:
        t=int(C.tic[r])
        if t not in D.E or r not in k.index or not 2.5<k.M_G[r]<9: continue
        num=lambda v:float(str(v).split('–')[0].split()[0]) if str(v)[:1].isdigit() else np.nan
        P=D.E[t][0];M1=float(np.interp(k.M_G[r],MG,MM));R1=float(rad(M1));d1,d2=num(C.primary_depth_ppt[r])/1e3,num(C.secondary_depth_ppt[r])/1e3;K=C.gaia_K1_kms[r];e=C.gaia_eccentricity[r]
        if not d1>0: continue
        kr=min(1.,math.sqrt(d1));M2=min(M1,m2k(K,e if e==e else 0,P,M1)) if K==K and K>0 else min(M1,max(.1,(kr*R1)**(1/.9)));R2=max(.1,float(rad(M2)));J=min(1.,d2/d1) if d2==d2 else .02;L2=J*(R2/R1)**2;O[t]=dict(row_id=r,P=P,M1=M1,M2=M2,R1=R1,R2=R2,L2=L2/(1+L2),e=min(.6,e) if e==e else 0.)
    return O
def planet(t,h,T0,Rp,rng,tilt):
    """Light left (1 = all) of the pair at times t, with the transits' mid-times."""
    M=h['M1']+h['M2'];mu=h['M2']/M;e=h['e'];ab=(M*(h['P']/365.25)**2)**(1/3)*AU;lim=1.1*(1.6+5.1*e-2.22*e*e+4.12*mu-4.27*e*mu-5.09*mu*mu+4.61*e*e*mu*mu);Pmin=h['P']*lim**1.5
    if Pmin>300: return None
    Pp=math.exp(rng.uniform(math.log(Pmin),math.log(300)));ap=(M*(Pp/365.25)**2)**(1/3)*AU
    ti=math.radians(tilt)*math.sqrt(-2*math.log(rng.uniform()));no=rng.uniform(0,2*math.pi);bi=rng.uniform(-1,1)*.5*(h['R1']+h['R2'])/ab;cp=bi+ti*math.cos(no);th=2*math.pi*t/Pp+rng.uniform(0,2*math.pi);x=ap*np.cos(th);z=ap*np.sin(th);y=z*cp+x*0;ph=2*math.pi*(t-T0)/h['P'];front=z>0;om=ti*math.sin(no)
    X,Y=x-y*om,y+x*om;loss=np.zeros(len(t));dep=0
    for s,m,R,L in((-1,mu,h['R1'],1-h['L2']),(1,1-mu,h['R2'],h['L2'])):      # star 2 in front of star 1 at T0
        xs=s*ab*m*np.sin(ph);zs=s*ab*m*np.cos(ph);d=np.hypot(X-xs,Y-zs*bi);k=Rp*.10045/R;u=np.clip(d/R,0,None);hid=np.clip((1+k-u)/(2*k),0,1)*min(k,1)**2*np.where(u<1,1.18-.45*(1-np.sqrt(np.clip(1-u*u,0,1))),.75);loss+=np.where(front,hid,0)*L
    return Pp,loss
def one(a):
    tic,L,h,Rp,tilt,seed=a;rng=np.random.default_rng(seed+tic%1000003);T0=D.E[tic][1];r=dict(tic=tic,row_id=h['row_id'],P=h['P'],n_sec=len(L),Pp=np.nan,transits=0,kept=0,best_sn=0.,depth=0.)
    al=np.concatenate([t for _,t,_ in L]);q=planet(al,h,T0,Rp,rng,tilt)
    if q is None: return r
    r['Pp']=q[0];loss=q[1];i0=0
    for s,t,c in L:
        l=loss[i0:i0+len(t)];i0+=len(t)
        if l.max()<2e-4: continue
        m=D.mask(t,*D.E[tic]);v=l>.3*l.max();g=np.split(np.where(v)[0],np.where(np.diff(t[v])>.3)[0]+1);g=[x for x in g if len(x) and (~m[x]).mean()>.6];r['transits']+=len(g)
        if not g: continue
        B=D.boxes(t,c['F'].astype(float)*(1-.9*l),m)
        if B is None: continue
        pk=D.peaks(B,0);up=D.peaks(B,1,1);opp=max(5.5,up[0][0] if up else 0)
        for sn,tc,w,dep,sd in pk:
            if any(t[x[0]]-.15<tc<t[x[-1]]+.15 for x in g):
                r['best_sn']=max(r['best_sn'],sn);r['depth']=max(r['depth'],dep);r['kept']+=int(sn>7 and sn>1.3*opp)
    return r
if __name__=='__main__':
    Rp=float(sys.argv[1]);tilt=float(sys.argv[2]) if len(sys.argv)>2 else 1.5;ho=hosts();DD=D.data();J=[(k,v,ho[k],Rp,tilt,7) for k,v in DD.items() if k in ho]
    with Pool(int(os.environ.get('NP','4'))) as p: d=pd.DataFrame(p.map(one,J,chunksize=8))
    d.round(4).to_csv(os.path.join(H,f'inject-{Rp:g}-{tilt:g}.csv'),index=False);print(f'{Rp} RJ, tilt {tilt}: {len(d)} hosts; expected finds if every host had one, by pair period:');b=pd.cut(d.P,[0,4,7,10,15,20,40,1000]);print(d.assign(tr=d.transits>0,k=d.kept>0,allowed=d.Pp.notna()).groupby(b,observed=True)[['allowed','tr','k']].sum().join(d.groupby(b,observed=True).size().rename('hosts')))
