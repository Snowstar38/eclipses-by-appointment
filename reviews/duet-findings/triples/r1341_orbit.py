"""R1341's outer orbit in switch_photodyn.py's model, found on its last four TESS visits and carried back to 2019.
First, from the repository root:  SINCE=2700 python3 reviews/duet-findings/triples/switch_photodyn.py R1341 scan 35 100 96 900   (3 min)
Then  python3 reviews/duet-findings/triples/r1341_orbit.py extend     adds the 2020 and 2019 eclipses to the best start (writes the hop file for `switch_photodyn.py R1341 light 6`)
      python3 reviews/duet-findings/triples/r1341_orbit.py heldout    the nine best starts at real errors on 2022-24 alone, and what each foretells for 2019-20
      python3 reviews/duet-findings/triples/r1341_orbit.py forecast   depths to 2060, dates, the light left for a fourth star;  figure: r1341-swings.png"""
import os,sys,json,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import switch_photodyn as S
from multiprocessing import Pool
def jig(x,seed): S.SINCE=2700;S.setup('R1341');rng=np.random.default_rng(seed);return np.array(x)+(seed>0)*rng.normal(0,1,20)*S.XS*rng.choice([.5,1.5,4])
def ext(a):
    x=jig(*a)
    for since,te,de,n in((2700,.004,.08,20),(2700,.0012,.04,30),(1900,.004,.08,20),(1900,.0015,.05,20),(0,.004,.08,20),(0,.0015,.05,25)): S.SINCE=since;S.setup('R1341');S.TE,S.DE=te,de;q=S.lsq(x,n);x=q.x
    return float(2*q.cost),[float(v) for v in x]
def held(a):
    x=jig(*a)
    for te,de,n in((.004,.08,20),(.0015,.05,30),(.0015,.05,20)): S.TE,S.DE=te,de;q=S.lsq(x,n);x=q.x
    S.SINCE=0;S.setup('R1341');return float(2*q.cost),[float(v) for v in x],[o for o in S.times(x,full=True) if o[1]<2700]
yr=lambda t:2000+(np.asarray(t)+2457000-2451544.5)/365.25
def best(): S.SINCE=0;S.setup('R1341');return np.array(json.load(open(os.path.join(H,'switch-R1341.json')))['x'])
def forecast():
    x=best();O=S.seasons(x,1000,16500);print('R1341: mean depth of the primary, ppt, by year:',' '.join('%d %.0f'%(a,1e3*np.mean([o[3] for o in O if o[0]>0 and a<=yr(o[1])<a+1])) for a in range(2018,2060)))
    for o in S.seasons(x,4398,4425)+S.seasons(x,4776,4786): print('  %s BTJD %.3f %s UTC  %.0f ppt'%('primary  ' if o[0]>0 else 'secondary',o[1],S.iso(o[1]),1e3*o[3]))
    T=S.times(x,full=True);print('seen minus model, rms: primaries %.1f min (%d), secondaries %.1f min (%d)'%(*(lambda z:(np.std(z),len(z)))([o[2]*1440 for o in T if o[0]>0]),*(lambda z:(np.std(z),len(z)))([o[2]*1440 for o in T if o[0]<0])))
    M=lambda m:np.interp(m,S.MM,S.MT);L1=1-x[17]-x[18];f3=L1*10**(-.4*(M(x[11])-M(x[12])));left=x[18]-f3;mt=M(x[12])-2.5*np.log10(left/L1);print('light: star 1 %.2f, star 2 %.3f, star 3 as a dwarf %.2f, left over %.2f: a fourth star of M_T %.1f, about %.1f Msun; its pull along the line of sight %.2f au/yr2'%(L1,x[17],f3,left,mt,np.interp(-mt,-S.MT,S.MM),2*abs(x[19])/1440*173.1446))
def figure():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    x=best();O=S.seasons(x,1700,5200);P=4.0296;C={1:'#2a78d6',-1:'#eb6834'};F=lambda k,t:1440*(t-np.round((t-(2724.246 if k>0 else 2726.08))/P)*P-(2724.246 if k>0 else 2726.08));fig,ax=plt.subplots(2,1,figsize=(9,6),sharex=True)
    for k,n in((1,'primary'),(-1,'secondary')):
        o=[(yr(q[1]),F(k,q[1]),1e3*q[3]) for q in O if q[0]==k];a,b,c=map(np.array,zip(*o));e=S.EV[S.EV[:,0]==k]
        ax[0].plot(a,b,'-',color=C[k],lw=1.2,label=n+' (model)');ax[1].plot(a,c,'-',color=C[k],lw=1.2);ax[0].plot(yr(e[:,1]),F(k,e[:,1]),'o',ms=5,mfc=C[k],mec='white',mew=.7);ax[1].plot(yr(e[:,1]),1e3*e[:,3],'o',ms=5,mfc=C[k],mec='white',mew=.7)
    ax[0].plot([],[],'o',color='#6b7280',ms=5,label='TESS');ax[0].legend(frameon=False,fontsize=8,ncol=3,loc='lower right',bbox_to_anchor=(1,1.));ax[0].set_ylabel('early or late (min)',fontsize=9,color='#6b7280');ax[1].set_ylabel('eclipse depth (ppt)',fontsize=9,color='#6b7280');ax[1].set_ylim(0,None);ax[0].set_title('R1341: eclipse times against a steady 4.0296-day clock, and depths',loc='left',fontsize=10,color='#1f2328')
    for a in ax:
        a.grid(axis='y',color='#e5e7eb',lw=.7);a.set_axisbelow(True);a.tick_params(labelsize=8,colors='#6b7280')
        for s in('top','right'): a.spines[s].set_visible(False)
    plt.tight_layout();plt.savefig(os.path.join(H,'r1341-swings.png'),dpi=130)
if __name__=='__main__':
    m=sys.argv[1]
    if m in('extend','heldout'):
        T=sorted(json.load(open(f'{S.CDIR}/R1341-scan-900.json')))[:9]
        with Pool(4) as p:
            if m=='extend': Q=sorted(p.map(ext,[(T[0][1],i) for i in range(8)],chunksize=1));json.dump(Q,open(f'{S.CDIR}/R1341-hop.json','w'));[print(S.line(*q),'tilt %.1f'%S.tilt(q[1])) for q in Q]
            else:
                print('R1341 fitted to its 45 eclipses of 2022-24 only; how it foretells the 35 of 2019-20')
                for c,x,O in sorted(p.map(held,[(T[0][1],i) for i in range(6)]+[(q[1],0) for q in T[1:]],chunksize=1),key=lambda q:q[0]):
                    f=lambda k,a,b:'%+.0f +- %.0f min, depth %+.1f ppt'%(*(lambda z:(z.mean(),z.std()))(np.array([o[2]*1440 for o in O if o[0]==k and a<o[1]<b])),np.mean([1e3*(o[3]-o[4]) for o in O if o[0]==k and a<o[1]<b]));print('  outer period %.1f d, chi2 %.1f, tilt %.1f: seen minus foretold, primaries 2019 %s; 2020 %s; secondaries 2019 %s; 2020 %s'%(x[5],c,S.tilt(x),f(1,1700,1800),f(1,1900,2100),f(-1,1700,1800),f(-1,1900,2100)))
    if m=='forecast': forecast()
    if m=='figure': figure()
