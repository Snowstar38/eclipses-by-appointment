"""R9284 (TIC 260241852): the long flat eclipses every 180.7 d.  Each is timed with a trapezoid on a curved floor, the 8.5-d pair's own eclipses cut out; then a steady clock is set against one in which the bright star, one of the 8.5-d pair, swings from side to side as the pair turns.  What crosses it is weigh.py's matter.
python3 r9284.py > r9284-output.txt   (cubes, 2 min the first time)   -> r9284.csv, r9284.png"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../../edge-on/unseen');from common import *
B=os.path.dirname(os.path.abspath(__file__))+'/';TIC,RA,DE=260241852,93.48172274971849,-55.00565085085076;P,T0=8.4991837,2058.86568
S=(1,2,4,5,6,7,8,9,10,11,12,27,28,29,30,31,32,34,35,36,37,38,39,61,62,64,65,66,67,68,69,87,88,89,93,94,95,96,97,98)
E=cubes([(TIC,s,RA,DE) for s in S],'three-triples.pkl');L={}
for (k,s),v in sorted(E.items()):
    if k!=TIC: continue
    t,y=(np.asarray(z,float) for z in v[:2]);g=np.isfinite(t*y);t,y=t[g],y[g]/np.median(y[g]);b=np.round(t*48);u,i=np.unique(b,return_inverse=True);n=np.bincount(i);L[s]=(np.bincount(i,t)/n,np.array([np.median(y[i==j]) for j in range(len(u))]))
def event(s,x0,span=.6):
    t,y=L[s];own=abs((t-T0+P/2)%P-P/2)<.24;k=(abs(t-x0)<2.0)&~own;t,y=t[k],y[k];n=1.48*np.median(abs(np.diff(y)))/1.41;best=(1e9,)
    for w in np.arange(.3,.76,.03):
        for g in(.15,.3,.45,.6):
            for d in np.arange(-span,span,.02):
                h=np.clip((w-abs(t-x0-d))/(w*g),0,1);A=np.c_[np.ones(len(t)),t-x0,(t-x0)**2,(t-x0)**3,-h];c=np.linalg.lstsq(A,y,rcond=None)[0];q=(np.clip((y-A@c)/n,-5,5)**2).sum()
                if q<best[0]: best=(q,x0+d,w,g,c[-1],len(t))
    w,g=best[2:4];G=np.arange(-.08,.0801,.004);Q=[]
    for d in G: h=np.clip((w-abs(t-best[1]-d))/(w*g),0,1);A=np.c_[np.ones(len(t)),t-x0,(t-x0)**2,(t-x0)**3,-h];c=np.linalg.lstsq(A,y,rcond=None)[0];Q.append((np.clip((y-A@c)/n,-5,5)**2).sum())
    Q=np.array(Q);v=max(1,Q.min()/(best[5]-8));e=np.ptp(G[Q<Q.min()+v])/2;return best[1]+G[Q.argmin()],max(e,.004),best[4],2*w*24,best[0],best[5]
X=[(2,0,1373.),(9,1,1554.8),(29,4,2095.1),(35,5,2277.2),(62,9,2999.5),(89,13,3721.4),(95,14,3902.2)]
if __name__=='__main__':
    R=[(s,k,*event(s,x)) for s,k,x in X];d=pd.DataFrame(R,columns='sector lap btjd err depth hours chi2 points'.split());d['pair_phase']=((d.btjd-T0)/P)%1;d.round(4).to_csv(B+'r9284.csv',index=False);print(d.round(3).to_string(index=False))
    t,k,e=d.btjd.values,d.lap.values,np.hypot(d.err.values,.01);f=2*np.pi*d.pair_phase.values
    def fit(*c):
        A=np.array((np.ones(len(t)),k)+c).T;p=np.linalg.lstsq(A/e[:,None],t/e,rcond=None)[0];return ((t-A@p)/e)@((t-A@p)/e),p,np.sqrt(np.diag(np.linalg.inv((A/e[:,None]).T@(A/e[:,None])))),t-A@p
    for n,c in(('steady clock',()),('pair turning, zero at its own eclipse',(np.sin(f),)),('the same a quarter turn off',(np.cos(f),))): q,p,s,r=fit(*c);print(f'{n}: chi2 {q:.0f} for {len(t)-len(p)}; every {p[1]:.3f} +- {s[1]:.3f} d from BTJD {p[0]:.2f}'+(f'; swing {p[2]:+.3f} +- {s[2]:.3f} d' if c else '')+'; left over (h) '+' '.join(f'{24*z:+.1f}' for z in r))

    # the same swing sets how fast the bright star slides past the third, so how long each passage lasts
    q,p,s,r=fit(np.sin(f));v=1-p[2]*2*np.pi/P*np.cos(f);h=d.hours.values;print('lengths (h): '+' '.join(f'{z:.0f}' for z in h)+f'  scatter {100*np.std(h)/np.mean(h):.0f}%;  times the speed the swing gives: '+' '.join(f'{z:.0f}' for z in h*v)+f'  scatter {100*np.std(h*v)/np.mean(h*v):.0f}%')
    rng=np.random.default_rng(1);C=np.linalg.inv((np.array((np.ones(7),k,np.sin(f)))/e)@(np.array((np.ones(7),k,np.sin(f)))/e).T)
    def when(k,p):
        c=p[0]+k*p[1];x=np.linspace(c-1.2,c+1.2,4801);z=x-c-p[2]*np.sin(2*np.pi*(x-T0)/P);i=np.flatnonzero(np.sign(z[:-1])!=np.sign(z[1:]));return x[i]
    from astropy.time import Time
    print('dates the clock gives, with the light there')
    for n in range(19):
        x=when(n,p);o='';
        for s_,(t,y) in L.items():
            if t[0]<x[0]<t[-1]: o=f's{s_}, '+('timed above' if n in k else f'{(abs(t-x[0])<.5).sum()} half hours within 12 h, scatter {100*np.std(y[abs(t-x[0])<.5]) if (abs(t-x[0])<.5).sum()>3 else np.nan:.1f}%')
        if o or n>14: print(f'  lap {n:2d}  BTJD '+' '.join(f'{z:.2f}' for z in x)+'  '+Time(2457000+x[0],format='jd').iso[:13]+'h  '+o)
    # other drops once a lap: light folded on the wide orbit
    ft,fy=[],[]
    for s_,(t,y) in L.items():
        own=abs((t-T0+P/2)%P-P/2)<.24;m=np.array([np.median(y[(abs(t-z)<2.2)&(abs(t-z)>.7)&~own]) if ((abs(t-z)<2.2)&(abs(t-z)>.7)&~own).sum()>40 else np.nan for z in t]);ft.append(t[~own]);fy.append((y-m)[~own])
    ft,fy=np.concatenate(ft),np.concatenate(fy);a=((ft-p[0])/p[1])%1
    gd=np.isfinite(fy);b=(a[gd]*250).astype(int);st=[(np.median(fy[gd][b==j]),j/250,(b==j).sum(),len(set(np.round((ft[gd][b==j]-p[0])/p[1])))) for j in range(250) if (b==j).sum()>25];print('deepest stretches of the wide orbit, all laps together: '+', '.join(f'{100*m:.2f}% at {z:.3f} ({n_} points, {l_} laps)' for m,z,n_,l_ in sorted(st)[:9])+f'; turns watched {len(st)/250:.0%}')
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    F,x=plt.subplots(1,2,figsize=(12,6),gridspec_kw={'width_ratios':[1.25,1]})
    for j,(s_,n,b,h_) in enumerate(zip(d.sector,d.lap,d.btjd,d.hours)):
        t,y=L[s_];c=p[0]+n*p[1];u=abs(t-b)<1.9;own=abs((t-T0+P/2)%P-P/2)<.2;o=u&~own&(abs(t-b)>h_/40);z=np.polyval(np.polyfit(t[o]-b,y[o],2),t[u]-b);x[0].plot((t[u&~own]-c)*24,100*(y[u]-z)[~own[u]]-6*j,'.',ms=4,color='#2a78d6');x[0].plot((t[u&own]-c)*24,100*(y[u]-z)[own[u]]-6*j,'.',ms=3,color='#c9c9c9');x[0].text(47,-6*j+.4,Time(2457000+b,format='jd').iso[:7],fontsize=9,ha='right')
        x[0].plot([(b-c)*24]*2,[-6*j-5,-6*j-4.4],color='#eb6834',lw=3)
    x[0].axvline(0,color='#888',lw=.8);x[0].set_xlabel('hours from a steady 180.58-day clock');x[0].set_ylabel('light, %, each passage 6% lower');x[0].set_title('Seven passages of the pair and the third star',loc='left',fontsize=11)
    g=np.linspace(0,1,200);x[1].plot(g,24*p[2]*np.sin(2*np.pi*g),color='#888',lw=1.2);x[1].plot(d.pair_phase,24*(t_:=d.btjd.values-p[0]-k*p[1]),'o',color='#eb6834',ms=8);x[1].set_xlabel("where the 8.5-day pair is in its turn");x[1].set_ylabel('hours late');x[1].set_title('Each comes early or late with the pair',loc='left',fontsize=11)
    for z in x: [z.spines[q_].set_visible(False) for q_ in('top','right')]
    F.tight_layout();F.savefig(B+'r9284.png',dpi=110)
