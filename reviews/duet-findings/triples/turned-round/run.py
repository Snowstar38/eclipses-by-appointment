"""Six hidden pairs on stretched orbits that turn (R5383, R5395, R5417, R5677, R7063, R5725): how fast, what turns them, and which way round their third stars go.
events.npz: the light round each eclipse (QLP to sector 98, full-frame images of 2026 for R5417).  solutions.json: the fits.
python3 reviews/duet-findings/triples/turned-round/run.py            what follows from solutions.json -> output.txt (1 min)
python3 reviews/duet-findings/triples/turned-round/run.py fit ROW    polishes that row's solutions on all its light (1-3 min)
python3 reviews/duet-findings/triples/turned-round/run.py errors     R5383's errors, by drawing its eclipses again (4 min) -> r5383-draws.csv
python3 reviews/duet-findings/triples/turned-round/run.py figure     -> turned-round.png"""
from stars import *;import json
from concurrent.futures import ProcessPoolExecutor
EV=dict(np.load(D9+'events.npz'));SOL=json.load(open(D9+'solutions.json'));TIC=dict(R5383=376106882,R5395=358188068,R5417=451513640,R5677=192559062,R7063=65970773,R5725=121781362)
def eclipses(k,last=200):
    s,kind,mid,a,b,ex=EV[k+'_e'].T;t,y,g=EV[k+'_l'].T;i=[j for j in range(len(s)) if s[j]<=last];return [(int(s[j]),int(kind[j]),mid[j],t[int(a[j]):int(b[j])],y[int(a[j]):int(b[j])],ex[j]) for j in i],np.concatenate([g[int(a[j]):int(b[j])] for j in i])
def two(k):
    q=SOL[k]['two'];O,g=eclipses(k,q.get('last',200));F=Fit(O,q['Tr'],deg=q.get('deg',1));F.sg=g.copy();return F,np.array(q['p'])
def three(k,n):
    q=SOL[k][n];O,g=eclipses(k,q.get('last',200));F=Tri(O,TIC[k],q['M12'],q['q'],q['tide'],T0=q['T0'],flip=q['flip']);F.sg=g.copy();F.jk=(1.2,q.get('jk',.15));old=F.res
    def res(p,parts=False):
        r=old(p,parts);z=r[1] if parts else (r:=r.copy());z[-3]*=.2/q['qe'];return r
    F.res=res;return F,np.array(q['p'])
def k2(P,M,q,e,turn,r1,r2):
    """mean inner structure constant of two stars from the turning (deg a year) that is theirs; q: star 2's mass over star 1's; spins at the pace of the closest approach (Hut 1981)"""
    a=M**(1/3)*(P/365.25)**(2/3)*215.032;N=365.25/P;gr=3*M/a/4.7114e5/(1-e*e);g=(1+1.5*e*e+e**4/8)/(1-e*e)**5;f=1/(1-e*e)**2;s=((1+7.5*e**2+45/8*e**4+5/16*e**6)/((1-e*e)**1.5*(1+3*e*e+3/8*e**4)))**2
    c=r1**5*(15*q*g+s*(1+q)*f)+r2**5*(15/q*g+s*(1+1/q)*f);return (turn/360/N-gr)/c,a,gr*N*360
def held(k,F,p,first):
    """minutes by which eclipses of later sectors miss"""
    g=times();g=g[(g.tic==TIC[k])&(g.sector>=first)];F.tM=4420;X,V,t0,h,a=F.orbit(p);o=[]
    for i,z in enumerate(kinds(g)): c=conj(X,V,t0,h,i);r=np.array([(x-c[abs(c-x).argmin()])*1440 for x in z.btjd]);o.append((np.median(r),len(r)))
    return o
def draw(seed):
    F,p=two('R5383');O=F.O;g=np.random.default_rng(seed);I=[]
    for s in F.S:
        for q in(0,1): i=[j for j,o in enumerate(O) if o[0]==s and o[1]==q];I+=list(g.choice(i,len(i)))
    G_=Fit([O[i] for i in I],F.Tr,deg=2);G_.sg=np.concatenate([F.sg[F.i[i]:F.i[i+1]] for i in I]);c,p=G_.fit(p*np.r_[np.ones(3),1+.05*g.normal(),np.ones(len(p)-4)],n=12);r1=p[5]/(1+np.exp(p[6]));return dict(esinw=p[3],e=np.hypot(p[2],p[3]),turn=np.degrees(p[4]),r1=r1,r2=p[5]-r1)
def orbit_words(F,p): return f"lean {lean(p,F.w):.1f} deg, third star {p[11]:.2f} of the pair's mass, tides and relativity {p[10]:+.2f} deg a year, pair e {np.hypot(p[2],p[3]):.3f}, off Gaia's orbit by "+' '.join(f'{x:+.1f}' for x in p[12:17])+' sigma (P Tp e w i)'
if __name__=='__main__':
    c=sys.argv[1] if len(sys.argv)>1 else 'show'
    if c=='fit':
        for k in sys.argv[2:]:
            for n,q in SOL[k].items():
                F,p=two(k) if n=='two' else three(k,n)
                for _ in range(3): x,p=F.fit(p,n=8)
                print(k,n,'chi2 %.1f -> %.1f'%(q.get('chi2',0),x),flush=True)
                if x<q.get('chi2',1e9) or q.get('chi2',0)==0: s=json.load(open(D9+'solutions.json'));s[k][n].update(p=[float('%.9g'%v) for v in p],chi2=round(float(x),1));json.dump(s,open(D9+'solutions.json','w'),indent=0)
        sys.exit()
    if c=='errors':
        with ProcessPoolExecutor(4) as ex: pd.DataFrame(list(ex.map(draw,range(24)))).round(5).to_csv(D9+'r5383-draws.csv',index=False,lineterminator='\n')
        sys.exit()
    if c=='figure': import figure;figure.main();sys.exit()
    L=[];say=lambda *z:(print(*z,flush=True),L.append(' '.join(map(str,z))))
    say('Two stars, their orbit turning steadily')
    for k in SOL:
        if 'two' not in SOL[k]: continue
        F,p=two(k);r1=p[5]/(1+np.exp(p[6]));say(f"{k}: {len(F.O)} eclipses, {len(F.t)} points, chi2 {(F.raw(p)**2/F.sg**2).sum():.0f}; e {np.hypot(p[2],p[3]):.3f}, e sin w {p[3]:+.3f}, turns {np.degrees(p[4]):+.2f} deg a year; radii {r1:.4f} {p[5]-r1:.4f} of the distance, tilt {np.degrees(np.arccos(p[7])):.1f}, light {p[8]:.4f} {p[9]:.4f}")
    d=pd.read_csv(D9+'r5383-draws.csv');K=[k2(2.778848,5.16,1.,*d.loc[i,['e','turn','r1','r2']]) for i in d.index];K=np.array(K);say(f"R5383 drawn again {len(d)} times: turning {d.turn.mean():.2f} +- {d.turn.std():.2f} deg a year, once round in {360/d.turn.mean():.0f} years, relativity {K[0,2]:.2f} of it; radii {(d.r1*K[0,1]).mean():.2f} {(d.r2*K[0,1]).mean():.2f} suns; k2 {K[:,0].mean():.5f} +- {K[:,0].std():.5f}, log {np.log10(K[:,0].mean()):.3f} +- {(K[:,0].std()/K[:,0].mean()/2.303):.3f}")
    F,p=two('R5383');F1=Fit(F.O,F.Tr,deg=1);F1.sg=F.sg;x,q=F1.fit(p,n=30);r1=q[5]/(1+np.exp(q[6]));say('   with straight baselines: turning %.2f, log k2 %.3f'%(np.degrees(q[4]),np.log10(k2(2.778848,5.16,1.,np.hypot(q[2],q[3]),np.degrees(q[4]),r1,q[5]-r1)[0])))
    say('\nThree stars on Gaia\'s wide orbit')
    for k in SOL:
        for n in SOL[k]:
            if n=='two': continue
            F,p=three(k,n);a,b=F.res(p,True);say(f"{k}, {n}: chi2 {2*(9*(np.sqrt(1+np.r_[a,b]**2/9)-1)).sum():.0f}, light {(a**2).sum():.0f} of {len(a)} points, priors {(b**2).sum():.1f}; {orbit_words(F,p)}")
            f=dict(R5417=99,R5677=99,R7063=108).get(k)
            if f and SOL[k][n].get('last',200)<99: h=held(k,F,p,f);say('   2026, in no fit: first eclipses late by %.1f min (%d), second by %.1f (%d)'%(*h[0],*h[1]))
            if k=='R5395' and n!='across': r=p[6]/(1+np.exp(p[7]));z=k2(2.878824,9.3,1.,np.hypot(p[2],p[3]),p[10],r,p[6]-r);say('   k2 %.4f; radii %.2f %.2f suns; relativity %.2f deg a year'%(z[0],r*z[1],(p[6]-r)*z[1],z[2]))
    A_,B_=[three('R5417',n) for n in('against','with')];rho=lambda z:18*(np.sqrt(1+z*z/9)-1);D=rho(B_[0].raw(B_[1])/B_[0].sg)-rho(A_[0].raw(A_[1])/A_[0].sg);F=A_[0];d=np.array([D[i:j].sum() for i,j in zip(F.i[:-1],F.i[1:])]);g=np.random.default_rng(1);z=np.array([d[g.integers(0,len(d),len(d))].sum() for _ in range(20000)]);s=np.array([o[0] for o in F.O])
    say(f"\nR5417, against the pair or with it, eclipse by eclipse: {(d>0).sum()} of {len(d)} fit better going against, chi2 better by {d.sum():.0f} +- {z.std():.0f}; by sector "+' '.join(f'{q}: {d[s==q].sum():.0f}' for q in F.S))
    from datetime import datetime,timedelta
    for n in('against','with'):
        F,p=three('R5417',n);F.tM=9600;X,V,t0,h,a=F.orbit(p);d=X[:,1]-X[:,0];r1=p[6]/(1+np.exp(p[7]));say('R5417 '+n)
        for i in(0,1):
            c=conj(X,V,t0,h,i);j=((c-t0)/h);j0=j.astype(int);w=(j-j0)[:,None];v=(1-w)*d[j0]+w*d[j0+1];q=np.hypot(v[:,0],v[:,1])/a;R=(r1,p[6]-r1)[::1-2*i];dp=np.array([(p[8],p[9])[i]*lost(y/R[0],R[1]/R[0],.25,X_,W_) for y in q])*100;o=np.flatnonzero(c>4396.5)[:3]
            say('   '+('first','second')[i]+' eclipses:',', '.join((datetime(2014,12,8,12)+timedelta(days=float(c[y]))).strftime('%Y-%m-%d %H:%M')+' (%.2f%%)'%dp[y] for y in o),'; depth',' '.join('%d: %.2f%%'%(y,np.interp((y-2014.94)*365.25,c,dp)) for y in(2019,2023,2027,2031,2035)),'; last','%.0f'%(2014.94+c[dp>0].max()/365.25))
    open(D9+'output.txt','w').write('\n'.join(L)+'\n')
