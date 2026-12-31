"""How far the pairs lean from their third stars, read from how many of them change: every star with a wide Gaia orbit is given a lean, its pair's plane is turned at gravity's rate (to the first order, about the triple's whole spin),
and the sectors that census.py really read are looked at; only cases that eclipse there count.  Gaia's tilt of the wide orbit is held, the azimuth and the phase are random.
python3 flatness.py      (needs pick.py a, b and census.py; 1 min) -> flatness-output.txt, flatness.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,ctypes,numpy as np,pandas as pd
from multiprocessing import Pool
from depth import H,C,q
import fit3 as F
LEAN=np.array([.05,.15,.3,.5,.75,1,1.5,2,3,5,7,10,14,20,30,45,60,75,85.]);N=1000;FULL=.85      # FULL: share of true changes that the census finds
p=pd.concat([pd.read_csv(C+f'picks-{w}.csv') for w in 'ab']);p=p[(p.snr>8)&(p.span>700)&(p.Pg>3*p.P)].copy();ch=set(pd.read_csv(H+'changers.csv').row);p['ch']=p.row.isin(ch);p['yr']=p.Pg**2/p.P/365.25;p=p[p.yr<3000]
sig=F.orb.significance.reindex(p.row).values;p=p[(p.c=='c')&(sig>10)&(p.Pg>7*p.P)]      # confirmed rows, third stars that Gaia sees well
S=pd.concat([pd.read_csv(f'{C}depths-{w}.csv') for w in 'ab']);S=S[S.n>0].groupby('row_id').t.apply(lambda t:np.sort(t.values))
def lost(b,R1,R2,j):      # deeper of the two eclipses, share of the pair's light
    f=b.ravel();R1,R2=R1.ravel(),R2.ravel();L1=R1**2/(R1**2+j*R2**2);L2=1-L1;out=[]
    for Rf,Rb,L in((R1,R2,L1),(R2,R1,L2)): d=np.ascontiguousarray(f/Rf);k=np.full(len(d),Rb/Rf);z=np.empty(len(d));F.Lb.hidv(F.p_(d),F.p_(k),len(d),F.cd(.4),F.p_(z));out.append(L*z)
    return np.maximum(*out).reshape(b.shape)
def star(a):
    """for every lean: the weight of cases seen to eclipse, and of those that change by a quarter"""
    row,P1,P3,e,inc,ei,seed,mode=a;g=np.random.default_rng(seed);t=(S[row]-S[row].mean())/365.25;r=np.zeros((len(LEAN),2));m1=np.exp(g.normal(0,.2,N));m2=m1*g.uniform(.5,1,N);m3=m1*g.uniform(.5,1.2,N);
    if mode=='light': m3=m1*.4
    if mode=='heavy': m3=m1*1.8
    m12=m1+m2;M=m12+m3;R1=m1**.9;R2=m2**.9;big=1.15;R1=R1*big;R2=R2*big;a1=4.2083*(m12*P1*P1)**(1/3);G1=m1*m2/m12*np.sqrt(m12*a1);a3=4.2083*(M*P3*P3)**(1/3);G2=m12*m3/M*np.sqrt(M*a3*(1-e*e))
    i3=np.radians(inc+g.normal(size=N)*ei) if np.isfinite(inc) else np.arccos(g.uniform(-1,1,N));n3=np.array([np.sin(i3),0*i3,np.cos(i3)]);x=np.array([-np.cos(i3),0*i3,np.sin(i3)]);y=np.array([0*i3,1+0*i3,0*i3])
    for l,L in enumerate(np.radians(LEAN)):
        f=g.uniform(0,2*np.pi,N);n1=np.cos(L)*n3+np.sin(L)*(np.cos(f)*x+np.sin(f)*y);J=G1*n1+G2*n3;G=np.linalg.norm(J,axis=0);J=J/G;w=2*np.pi*.75*m3/M*P1/(P3**2)*365.25*np.cos(L)/(1-e*e)**1.5*G/G2      # turns a year x 2 pi
        c=(n1*J).sum(0);par=c*J;per=n1-par;cr=np.cross(J.T,per.T).T;th=w[:,None]*t[None];ci=par[2][:,None]+per[2][:,None]*np.cos(th)+cr[2][:,None]*np.sin(th);b=abs(ci)*a1[:,None];s=(R1+R2)[:,None];d=lost(b,np.broadcast_to(R1[:,None],b.shape),np.broadcast_to(R2[:,None],b.shape),.7)
        top=d.max(1);seen=top>DM;z=d*(1+.055*g.normal(size=d.shape));chg=(z.max(1)-z.min(1))/np.maximum(z.max(1),1e-9)>CUT;r[l]=seen.mean(),(seen&chg).mean()
    return r
DM,CUT=.03,.27
def table(mode=''):
    o=F.orb.reindex(p.row);J=[(r,P,Pg,min(e if np.isfinite(e) else .3,.9),i,max(ei if np.isfinite(ei) else 3,1.),k,mode) for k,(r,P,Pg,e,i,ei) in enumerate(zip(p.row,p.P,p.Pg,o.eccentricity,o.inclination,o.inclination_error))]
    with Pool(4) as pool: return np.array(pool.map(star,J,chunksize=40))
B=[0,30,100,300,1000,3000];lab=['under 30','30-100','100-300','300-1,000','1,000-3,000']
def like(R,wt,sel):
    w=wt[None]*np.where(True,R[sel][:,:,0],0);pc=(wt[None]*R[sel][:,:,1]).sum(1)/np.maximum(w.sum(1),1e-12)*FULL;pc=np.clip(pc,.002,.995);c=p.ch.values[sel];return np.where(c,np.log(pc),np.log(1-pc)).sum(),pc
def weights(kind,s):
    E=np.r_[0,np.sqrt(LEAN[1:]*LEAN[:-1]),90];f=np.r_[np.linspace(0,.05,3000),np.linspace(.0501,np.pi/2,4000)];d=np.sin(f)*np.exp((np.cos(f)-1)/np.radians(s)**2) if kind=='bell' else np.sin(f);c=np.r_[0,np.cumsum((d[1:]+d[:-1])/2*np.diff(f))];c/=c[-1];return np.diff(np.interp(np.radians(E),f,c))
BW=[.05,.1,.2,.3,.5,.75,1,1.5,2,3,4,6,8,12,17,25]
def two(R,iso,sel):      # a bell of leans with a share thrown at random: best, and what lies within 2 in log L
    A=[(like(R,(1-f)*weights('bell',s)+f*iso,sel)[0],f,s) for f in np.arange(0,1.001,.02) for s in BW];l,f,s=max(A);k=[a for a in A if a[0]>l-2];return l,f,s,min(a[1] for a in k),max(a[1] for a in k),min(a[2] for a in k),max(a[2] for a in k)
def one(R,sel): A=[(like(R,weights('bell',s),sel)[0],s) for s in np.geomspace(.05,60,60)];l,s=max(A);k=[a[1] for a in A if a[0]>l-2];return l,s,min(k),max(k)
def over(R,wt,sel,deg):      # share of the eclipsing pairs seen that lean by more than deg
    w=(wt[None]*R[sel][:,:,0]);w=w/np.maximum(w.sum(1),1e-12)[:,None];return w[:,LEAN>deg].sum(1).mean()
if __name__=='__main__':
    O=[];say=lambda *a:(print(*a,flush=True),O.append(' '.join(map(str,a))));iso=weights('iso',0);ybin=pd.cut(p.yr,B,labels=lab);PB=[0,150,300,600,1000,3000];pbin=pd.cut(p.Pg,PB,labels=['under 150 d','150-300 d','300-600 d','600-1,000 d','over 1,000 d'])
    say(len(p),'confirmed pairs with a third star that Gaia sees at over 10 sigma and P3^2/P1 under 3,000 yr;',int(p.ch.sum()),'change')
    for mode in('','light','heavy'):
        R=table(mode);say(f"\nthird stars {dict(light='of 0.4 of the main star',heavy='of 1.8 times the main star').get(mode,'of 0.5-1.2 of the main star')}")
        if not mode:
            say('share that changes by a quarter in the sectors read, if every pair leans by (deg), and as seen:');say('  P3^2/P1, yr   stars  seen   '+' '.join(f'{v:4g}' for v in LEAN));A=[]
            for b in lab: s=(ybin==b).values;rr=FULL*R[s,:,1].sum(0)/np.maximum(R[s,:,0].sum(0),1e-9);say(f'  {b:12s} {s.sum():5d}  {p.ch[s].mean():.3f}  '+' '.join(f'{v:4.2f}' for v in rr));A.append([b,s.sum(),int(p.ch[s].sum()),round(p.ch[s].mean(),4),*rr.round(3)])
            pd.DataFrame(A,columns=['years','stars','changing','seen']+[f'lean{v:g}' for v in LEAN]).to_csv(H+'flatness.csv',index=False)
        fast=(p.yr<1000).values;l,s1,a,b=one(R,fast);say(f'  one bell of leans: {s1:.2f} deg ({a:.2f}-{b:.2f}), log L {l:.1f}; all at random {like(R,iso,fast)[0]:.1f}')
        l2,f2,s2,fa,fb,sa,sb=two(R,iso,fast);W=(1-f2)*weights('bell',s2)+f2*iso;say(f'  a bell and a share at random: share {f2:.2f} ({fa:.2f}-{fb:.2f}), bell {s2:g} deg ({sa:g}-{sb:g}), log L {l2:.1f}; of the pairs that eclipse {100*over(R,W,fast,5):.0f}% lean over 5 deg, {100*over(R,W,fast,20):.0f}% over 20')
        for nm,wt in(('one bell',weights('bell',s1)),('bell + random',W)): say(f'    {nm} foretells:',', '.join(f'{b} yr {100*like(R,wt,(ybin==b).values)[1].mean():.1f}% (seen {100*p.ch[(ybin==b).values].mean():.1f})' for b in lab))
        if mode: continue
        say('  by the third star\'s period, clocks under 1,000 yr:')
        for nm in pbin.cat.categories:
            s=(pbin==nm).values&fast
            if s.sum()<20: continue
            l,s1,a,b=one(R,s);l2,f2,s2,fa,fb,sa,sb=two(R,iso,s);W=(1-f2)*weights('bell',s2)+f2*iso;say(f'    {nm}: {s.sum()} stars, {int(p.ch[s].sum())} change ({100*p.ch[s].mean():.0f}%; at random {100*like(R,iso,s)[1].mean():.0f}%); one bell {s1:.2f} ({a:.2f}-{b:.2f}) at {l:.1f}; bell {s2:g} ({sa:g}-{sb:g}) + random {f2:.2f} ({fa:.2f}-{fb:.2f}) at {l2:.1f}')
    open(H+'flatness-output.txt','w').write('\n'.join(O).strip()+'\n')
