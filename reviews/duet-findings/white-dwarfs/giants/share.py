"""Which red giants have a white dwarf beside them?  Gaia DR4's sky orbits give each orbit's tilt, so the velocities give the true mass function f = m2^3/(M1+m2)^2, and white dwarfs, all near one weight, pile up in it.
In each range of periods log f is split into one bell curve (white dwarfs) and the spread that orbits of e > 0.5 show at the same periods, let lean by one slope; centre and width come from e < 0.15 and are then held.
python3 share.py > output.txt   (1 min; cells.csv, map.svg)   numpy, pandas.  Input ../../gaia-errors/orbits-sizes/sizes.csv.gz; the hot white dwarfs beside Sun-like stars are ../spun-stretched.csv.gz and ../spun-sample.csv.gz."""
import os,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';b=np.arange(-3,.61,.1);c=(b[1:]+b[:-1])/2
d=pd.read_csv(H+'../../gaia-errors/orbits-sizes/sizes.csv.gz');d=d[d.f>0];d['x']=np.log10(d.f);d['e']=d.eccentricity
def pick(fe): return d[(d.f_e/d.f<fe)&(abs(d.ratio-1.06)<4*d.r_e+.25)]
PB=[(250,350),(350,500),(500,700),(700,900),(900,1100),(1100,1350),(1350,1700),(1700,2200),(2200,3000)];EB=[0,.03,.06,.1,.14,.18,.22,.26,.3,.35,.4,.5]
hist=lambda x:np.histogram(x,b)[0].astype(float)
def shape(x): T=hist(x);return np.convolve(np.r_[T[0],T,T[-1]],[.25,.5,.25],'valid')+.3
def fit(h,T,mu,s,free,it=250):
    w,k=.5,0.
    for _ in range(it):
        B=T*np.exp(k*(c+1));B/=B.sum();G=np.exp(-.5*((c-mu)/s)**2);G/=G.sum();r=w*G/(w*G+(1-w)*B);n=(h*r).sum();w=n/h.sum()
        if free: mu=(h*r*c).sum()/n;s=max(np.sqrt((h*r*(c-mu)**2).sum()/n),.06)
        q=h*(1-r);z=(B*c).sum();k=np.clip(k+.5*((q*c).sum()/max(q.sum(),1e-9)-z)/((B*c*c).sum()-z*z),-1.5,1.5)
    return mu,s,w,k
rng=np.random.default_rng(1)
def cell(x,T,mu,s,n=40):
    h=hist(x);w=fit(h,T,mu,s,False)[2];return w,np.std([fit(rng.multinomial(int(h.sum()),h/h.sum()).astype(float),T,mu,s,False,120)[2] for _ in range(n)])
def table(g,e0=.5,n=40):
    O=[];R={}
    for p in PB:
        q=g[g.period.between(*p)];T=shape(q.x[q.e>e0]);mu,s,w,k=fit(hist(q.x[q.e<.15]),T,-1.5,.2,True);J=[fit(rng.multinomial(int(hist(q.x[q.e<.15]).sum()),hist(q.x[q.e<.15])/hist(q.x[q.e<.15]).sum()).astype(float),T,mu,s,True,120)[0] for _ in range(20)] if n else [0];R[p]=(mu,np.std(J),s,T)
        for a,z in zip(EB[:-1],EB[1:]):
            y=q.x[q.e.between(a,z,inclusive='left')]
            if len(y)>=50: w,er=cell(y,T,mu,s,n) if n else (fit(hist(y),T,mu,s,False)[2],0);O.append((*p,a,z,len(y),w,er))
    return pd.DataFrame(O,columns='P_from P_to e_from e_to giants share err'.split()),R
def edge(t,p):   # e at which the share falls to half of its height at e < 0.14
    q=t[t.P_from==p[0]];m=(q.e_from+q.e_to)/2;y=q.share.values;top=np.average(y[(q.e_to<=.14)],weights=q.giants[q.e_to<=.14]);y=y/top;i=[j for j in range(1,len(y)) if y[j]<.5 and y[j-1]>=.5 and m.iloc[j]>.08];j=i[-1] if i else None
    return (top,np.nan) if j is None else (top,m.iloc[j-1]+(y[j-1]-.5)/(y[j-1]-y[j])*(m.iloc[j]-m.iloc[j-1]))
def hot():
    h=pd.concat([pd.read_csv(H+'../spun-stretched.csv.gz'),pd.read_csv(H+'../spun-sample.csv.gz').query('eccentricity<.1')]).drop_duplicates('source_id');return h
if __name__=='__main__':
    g=pick(.25);t,R=table(g);t.round(4).to_csv(H+'cells.csv',index=False,lineterminator='\n')
    print(len(d),'giants with a joint orbit;',len(g),'kept: mass function good to a quarter, sky and velocity orbits of one size\n\nperiod     giants | centre of log f, width | share of white dwarfs at e<0.14, e where it has halved | other cuts: f to 15%, to 40%, ordinary orbits e>0.6 | closest approach there, AU (2.3 Msun)')
    V=[table(pick(.15),n=0)[0],table(pick(.4),n=0)[0],table(g,.6,n=0)[0]]
    for p in PB:
        a,e=edge(t,p);v=[edge(x,p) for x in V];P=np.sqrt(p[0]*p[1]);print(f'{p[0]:5d}-{p[1]:5d} {g.period.between(*p).sum():6d} | {R[p][0]:.3f} +- {R[p][1]:.3f} {R[p][2]:.2f} | {a:.2f} {e:.3f} | '+'  '.join('%.2f %.3f'%x for x in v)+f' | {(2.3*(P/365.25)**2)**(1/3)*(1-e):.2f}')
    print('\nshares, by e from',EB)
    for p in PB: q=t[t.P_from==p[0]];print(f'{p[0]:5d}-{p[1]:5d}',' '.join('%.2f+-%.2f'%z for z in zip(q.share,q.err)))
    print('white dwarfs in all cells: %.0f of %d giants of 250-3,000 d and e < 0.5 (%.2f); at e > 0.1 %.0f'%((t.share*t.giants).sum(),t.giants.sum(),(t.share*t.giants).sum()/t.giants.sum(),(t.share*t.giants)[t.e_from>=.1].sum()))
    print('\nby closest approach (AU, 2.3 Msun): share (giants)');g=g.assign(q=(2.3*(g.period/365.25)**2)**(1/3)*(1-g.e));QB=[0,1,1.4,1.6,1.8,2,2.2,2.5,3,4]
    for p in PB[2:]: q=g[g.period.between(*p)];print(f'{p[0]:5d}-{p[1]:5d}',' '.join((lambda y:f'{cell(y,R[p][3],*R[p][:3:2],n=0 or 20)[0]:.2f} ({len(y)})' if len(y)>60 else '--')(q.x[q.q.between(u,v)]) for u,v in zip(QB[:-1],QB[1:])))
    print('\ncentre of log f by e, left free (width, share)');
    for p in PB[2:]:
        q=g[g.period.between(*p)];print(f'{p[0]:5d}-{p[1]:5d}','  '.join('%.2f %.2f %.2f'%fit(hist(q.x[q.e.between(u,v)]),R[p][3],-1.5,.2,True)[:3] for u,v in((0,.04),(.04,.09),(.09,.15),(.15,.22),(.22,.3))))
    h=hot();E=[0,.05,.1,.15,.2,.25,.3,.35,.4,.5,.75];print('\nhot white dwarfs seen in the far ultraviolet (M_FUV < 11.2) beside Sun-like stars, partners of 0.36-0.66 Msun or so: seen of looked at, by e from',E)
    for p in((400,700),(700,900),(900,1100),(1100,1700),(1700,2700)):
        z=h[h.period.between(*p)];print(p,' '.join(f'{(y.MF<11.2).sum()}/{len(y)}' for u,v in zip(E[:-1],E[1:]) for y in [z[z.eccentricity.between(u,v,inclusive="left")]]))
    print('weight of the giant that meets the ridge, for a white dwarf of the weight found beside Sun-like stars at that period (../ridges.csv, mean of both kinds):');r=pd.read_csv(H+'../ridges.csv').fillna(0)
    for p in PB: q=r[r.P.between(*p)];m=((q.light*q.light_share+q.heavy*q.heavy_share)*q.n).sum()/((q.light_share*(q.light>0)+q.heavy_share)*q.n).sum();print(f'   {p[0]}-{p[1]} d: {m:.3f} -> {np.sqrt(m**3/10**R[p][0])-m:.2f} Msun' if len(q) else '')
    # the map
    X=lambda P:90+760*np.log(P/250)/np.log(12);Y=lambda e:480-e*840;s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 560" font-family="sans-serif"><rect width="900" height="560" fill="white"/><text x="90" y="28" font-size="18" font-weight="bold">Share of red giants whose partner is a white dwarf</text><text x="90" y="48" font-size="13" fill="#555">Each cell: 50 giants or more. Dots: hot white dwarfs seen in the ultraviolet beside Sun-like stars.</text>']
    for r_ in t.itertuples():
        v=min(max(r_.share,0),.85)/.85;col='rgb(%d,%d,%d)'%tuple(np.array([247,247,250])*(1-v)+np.array([29,78,137])*v);x0,x1,y0,y1=X(r_.P_from),X(r_.P_to),Y(r_.e_to),Y(r_.e_from);s.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1-x0:.1f}" height="{y1-y0:.1f}" fill="{col}" stroke="white"/><text x="{(x0+x1)/2:.1f}" y="{(y0+y1)/2+4:.1f}" font-size="11" text-anchor="middle" fill="{"white" if v>.5 else "#333"}">{100*max(r_.share,0):.0f}%</text>')
    for q in h[(h.MF<11.2)&h.period.between(250,3000)&(h.eccentricity<.5)].itertuples(): s.append(f'<circle cx="{X(q.period):.1f}" cy="{Y(q.eccentricity):.1f}" r="3.2" fill="#e07a1f" stroke="white" stroke-width=".7"/>')
    for v in(250,500,1000,2000,3000): s.append(f'<text x="{X(v):.0f}" y="500" font-size="13" text-anchor="middle">{v:,}</text>')
    for v in(0,.1,.2,.3,.4,.5): s.append(f'<text x="80" y="{Y(v)+4:.0f}" font-size="13" text-anchor="end">{v}</text>')
    s.append('<text x="470" y="528" font-size="14" text-anchor="middle">Orbit, days</text><text transform="translate(38,270) rotate(-90)" font-size="14" text-anchor="middle">Stretch of the orbit, e</text></svg>');open(H+'map.svg','w').write('\n'.join(s))
