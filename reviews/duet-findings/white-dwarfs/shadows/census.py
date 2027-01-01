"""How many unseen partners cast no shadow: the stars of ../lens-sample.csv (partners of 0.36-1 Msun within 3.5 deg of edge-on, e < 0.3, 88-1,500 d) should eclipse this often if every partner were an ordinary star, and do this often.
Eclipses are drawn from Gaia's tilt, date and their errors, put into the stars' own full-frame light and looked for by the search that found the real ones (../../circumbinary/raw-search/dips.py).
python3 census.py draw       (3 min, 4 processes; after ../../self-lensing/flashes/stars.py and light.py) -> census-draws.csv.gz in the cache
python3 census.py > census-output.txt"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,glob,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../';CS=[os.path.expanduser(f'~/.cache/duet-{k}light/') for k in('lens','rest')];os.environ['ROWS']=CS[0]+'rows.csv';os.environ['BOXES']='5,8,12,20,32'
sys.path[:0]=[R+'circumbinary/raw-search',R+'triples/tipping',R+'ffi-pixels',R+'novelty'];import dips as DD;from math import erf
SEC={s:(a,b) for s,a,b in json.load(open(R+'edge-on/unseen/sectors.json'))};NDRAW=30;CUT=5.
MT=lambda m:np.polyval([-2.345,.97,-7.533,11.8],np.clip(m,.1,.75))                       # a companion's light, ../../masses/companions/relation-output.txt
def stars():
    q=pd.read_csv(H+'../lens-sample.csv').merge(pd.read_csv(H+'../lens-dates.csv').drop(columns=['source_id','period','eccentricity','inclination']),on='tic');q['row']='Q'+q.tic.astype(str)
    q['a']=4.208*q.period**(2/3)*(q.m1+q.m2_dark)**(1/3);q['s0']=np.hypot(.004,.17/q.significance)*q.period;q['mirror']=q.omega_sign.str.startswith('mirror');q['R2']=q.m2_dark**.9
    q['MT1']=q.Tmag+5*np.log10(q.plx/100) if 'plx' in q else 4.7-10*np.log10(q.m1)*.9-5*np.log10(q.R1/q.m1**.9)*.9    # the star's light: a main-sequence star of its weight, brighter as it swells
    return q.set_index('row')
def area(z,k):
    """share of a uniform disc hidden by one of k times its size at z radii"""
    z=np.abs(np.asarray(z,float));o=np.zeros_like(z);f=z<=abs(1-k);o[f]=min(k*k,1);m=(z>abs(1-k))&(z<1+k);x=z[m];a=np.arccos(np.clip((x*x+k*k-1)/(2*x*k),-1,1));b=np.arccos(np.clip((x*x+1-k*k)/(2*x),-1,1));o[m]=(k*k*a+b-.5*np.sqrt(np.clip((1+k-x)*(x+k-1)*(x-k+1)*(x+k+1),0,None)))/np.pi;return o
def draws():
    q=stars();rng=np.random.default_rng(7);PL={}
    for c in CS:
        for p in('plan.json','plan1.json'):
            for j in json.load(open(c+p)): PL.setdefault(j[0],[]).append((c+('lc/' if j[3]>98 else 'lc1/')+'%d-%d-%d.npz'%tuple(j[3:6]),j[3]))
    O=[]
    for r,x in q.iterrows():
        L=PL.get(r,[])
        for k in range(NDRAW):
            i=np.radians(rng.normal(x.inclination,max(x.inclination_error,.05)));P=rng.normal(x.period,x.period_error);dt=rng.normal(0,x.s0*(3 if rng.random()<.25 else 1));sw=x.eccentricity*np.sin(rng.uniform(0,2*np.pi));front='ab'[int(x.mirror and rng.random()<.5)]
            for side in'ab':
                u=sw if side==front else -sw;rr=x.a*(1-x.eccentricity**2)/(1+u);b=rr*abs(np.cos(i))/x.R1;kk=x.R2/x.R1
                if b>=1+kk: continue
                v=2*np.pi*x.a/P*(1+u)/np.sqrt(1-x.eccentricity**2)/x.R1      # star radii a day
                lt=10**(-.4*(MT(x.m2_dark)-x.MT1));c=x['conj_'+side+'_btjd']+dt
                for f,s in L:
                    if s not in SEC: continue
                    for n in range(int(np.ceil((SEC[s][0]-c)/P)),int((SEC[s][1]-c)/P)+1): O.append((r,k,f,s,c+n*P,side==front,b,kk,v,lt))
    return pd.DataFrame(O,columns='row k file s t front b kr v lt'.split())
def put(a):
    """the draws of one cube: each put into its star's light, searched, and found or not"""
    fn,g=a
    if not os.path.exists(fn): return []
    Z=np.load(fn);t0=Z['t'];O=[];Q=stars()
    for x in g.itertuples():
        if x.row not in Z.files: continue
        q=Q.loc[x.row];xy=Z[x.row+'|xy'];f=Z[x.row].astype(float);t=t0+DD.lk.delay(t0,q.ra,q.dec)-DD.lk.delay(t0,*Z['cr']);y1,y2,bg,gg=DD.light(f,xy);near=(abs(t-x.t)<.1).any()
        z=np.hypot(x.b,x.v*(t-x.t));d=area(z,x.kr)/(1+x.lt) if x.front else area(z,x.kr)/x.kr**2*x.lt/(1+x.lt)*(1 if x.kr<1 else 1)
        if not np.median(y1)>50: O.append((*x[1:],near,0,np.nan,np.nan));continue
        r=np.hypot(DD.xx-xy[0],DD.yy-xy[1]);f=np.where((r<=3.2)[:,:,None],bg+gg*(1-d),f);y1,y2,bg,gg=DD.light(f,xy);y,ok=DD.clean(t,y1/np.median(y1),bg,1e6,-5e5,.2);zz,_=DD.clean(t,y2/np.median(y2),bg,1e6,-5e5,.2);hit=0;sn=dd=np.nan
        for s_,tc,w,dep in DD.dips(t,y,ok,1):
            if abs(tc-x.t)>.45 or hit: continue
            h=w/48;i=(abs(t-tc)<h)&ok;u=(abs(t-tc)>1.2*h)&(abs(t-tc)<2.4*h+.2)&ok
            if not(i.any() and u.any()): continue
            e2=1e3*(np.median(zz[u])-np.mean(zz[i]));sb=(np.mean(bg[i])-np.median(bg[u]))/np.median(y1)*8*1e3;px,py,pp,ps=DD.place(t,gg,tc,w,ok,xy);sn,dd=s_,dep
            hit=int(s_>8 and np.hypot(px,py)<.8 and ps>5 and abs(sb)<.3*dep and .35*dep<e2<2*dep)
        O.append((*x[1:],near,hit,sn,dd))
    return O
if __name__=='__main__' and sys.argv[1:]==['draw']:
    d=draws();print(len(d),'crossings drawn on',d.row.nunique(),'stars');G=[(f,g) for f,g in d.groupby('file')]
    with Pool(4) as p: X=[x for v in p.imap_unordered(put,G,chunksize=4) for x in v]
    o=pd.DataFrame(X,columns=list(d.columns)+['near','hit','sn','dep']);o.to_csv(CS[0]+'census-draws.csv.gz',index=False);print(len(o),o.near.mean(),o.hit.mean(),o[o.near].groupby('front').hit.mean().to_dict())
def found():
    """the dips of the real light that pass the same tests, with their distance from Gaia's dates"""
    d=pd.concat([pd.read_csv(c+f) for c in CS for f in('dips.csv','dips1.csv')]).rename(columns={'h':'w'}).reset_index(drop=True);d['off']=np.hypot(d.dx,d.dy);A=d[d.sign==1].copy()
    k=A[(A.sn>8)&(A.off<.8)&(A.pxsn>5)&(A.bgppt.abs()<.3*A.ppt)&A.ppt26.between(.35*A.ppt,2*A.ppt)].copy();k['near']=[((A.s==r.s)&(A.cam==r.cam)&((A.t-r.t).abs()<.2)&(A.row!=r.row)).sum() for r in k.itertuples()];k=k[k.near<=2]
    b=k.groupby((k.t/.3).round()).row.nunique();k=k[[b[round(t/.3)]<=2 for t in k.t]].copy();q=stars();k['n']=k.groupby('row').row.transform('size')
    for c in('a','b'): k['z'+c]=[((t-q.at[r,f'conj_{c}_btjd'])/q.at[r,'period']+.5)%1-.5 for r,t in zip(k.row,k.t)];k['z'+c]*=k.row.map(q.period)/np.hypot(k.row.map(q.s0),abs(k.t-932)/k.row.map(q.period)*k.row.map(q.period_error))
    return A,k,q
def busy(A,o):
    """how many other stars of the camera dip at the drawn hour"""
    G={k:np.sort(g.t.values) for k,g in A.groupby(['s','cam'])};n=[]
    for r in o.itertuples(): g=G.get((r.s,int(os.path.basename(r.file).split('-')[1])),np.zeros(0));n.append(np.searchsorted(g,r.t+.2)-np.searchsorted(g,r.t-.2))
    return np.array(n)
if __name__=='__main__' and len(sys.argv)==1:
    o=pd.read_csv(CS[0]+'census-draws.csv.gz');A,k,q=found();o['hit']*=busy(A,o)<=2;S0=o.row.map(q.s0);P=o.row.map(q.period);u=[min(abs(((t-q.at[r,f'conj_{c}_btjd'])/q.at[r,'period']+.5)%1-.5)*q.at[r,'period']/np.hypot(q.at[r,'s0'],abs(t-932)/q.at[r,'period']*q.at[r,'period_error']) for c in'ab') for r,t in zip(o.row,o.t)];o['ok']=(o.hit>0)&(np.array(u)<CUT);o['dur']=2*np.sqrt(np.clip((1+o.kr)**2-o.b**2,0,None))/o.v*24
    k['z']=np.where(k.za.abs()<k.zb.abs(),k.za,k.zb);k['tic']=k.row.str[1:].astype(int);c=k[(k.z.abs()<CUT)].copy();c=c.join(q[['period','eccentricity','inclination','inclination_error','m1','m2_dark','R1','Tmag','significance']],on='row');print(len(c),'dips on Gaia dates in',c.row.nunique(),'stars');c.to_csv(CS[0]+'on-dates-raw.csv',index=False)
    pd.set_option('display.width',250);print(c.sort_values('ppt',ascending=False)[['tic','s','t','w','ppt','sn','off','n','za','zb','period','eccentricity','m2_dark','R1','Tmag','near']].round(2).to_string())
    for sh in(.1,.2,.3,.4):
        m=k[k.n<=5];z=[min(abs(((t-q.at[r,f'conj_{c_}_btjd'])/q.at[r,'period']+sh+.5)%1-.5)*q.at[r,'period']/np.hypot(q.at[r,'s0'],abs(t-932)/q.at[r,'period']*q.at[r,'period_error']) for c_ in'ab') for r,t in zip(m.row,m.t)];y=m[np.array(z)<CUT];print('dates moved by',sh,':',y.row.nunique(),'stars; deeper than 1.5% or longer than 5 h and deeper than 0.5%',y[(y.ppt>15)|((y.w>=10)&(y.ppt>5))].row.nunique())
    import re
    v=pd.read_csv(H+'verdicts.csv').set_index('tic');c['verdict']=c.tic.map(v.verdict).fillna('not looked at');print('verdicts:',c.drop_duplicates('tic').verdict.value_counts().to_dict());g=c[c.verdict=='partner'].groupby('row').agg(tic=('tic','first'),dips=('t','nunique'),btjd=('t',lambda x:' '.join('%.2f'%y for y in sorted(x))),hours=('w',lambda x:round(x.median()/2,1)),ppt=('ppt','max'),z=('z',lambda x:round(x.iloc[0],1)),off=('off','median')).join(q[['source_id','ra','dec','Tmag','period','eccentricity','inclination','significance','m1','m2_dark','R1']]).join(v.note,on='tic');g.sort_values('eccentricity').to_csv(H+'eclipsing-partners.csv',index=False)
    x=o[o.ok].drop_duplicates(['row','k']).copy();x=x.join(q[['period','eccentricity','m2_dark','significance','R1']],on='row');a=o.drop_duplicates(['row','k']);n=q.index[q.index.isin(o.row)]
    def line(t,f):
        E=f(x).sum()/NDRAW;N=int(f(g).sum());r=np.random.default_rng(1);e=np.sqrt(N+.5*(N==0));print(f'  {t:32s} stars {int(f(q).sum()):5d}   due {E:5.1f}   seen {N:3d}   eclipsing {N/E:4.2f} +- {max(e,1)/E:4.2f}   dark {1-N/E:5.2f}')
    print('\nstars due to eclipse if every partner were an ordinary star of its weight, and stars that do');line('all',lambda d:d.m2_dark>0)
    for lo,hi in((0,.05),(.05,.1),(.1,.15),(.15,.2),(.2,.25),(.25,.301)): line(f'e {lo}-{hi:.2f}',lambda d:(d.eccentricity>=lo)&(d.eccentricity<hi))
    for lo,hi in((0,.1),(.1,.2),(.2,.301)): line(f'e {lo}-{hi:.1f}',lambda d:(d.eccentricity>=lo)&(d.eccentricity<hi))
    for lo,hi in((.36,.505),(.505,.7),(.7,1.01)):
        for a_,b_ in((0,.15),(.15,.301)): line(f'{lo}-{hi:.2f} Msun, e {a_}-{b_:.2f}',lambda d:d.m2_dark.between(lo,hi)&(d.eccentricity>=a_)&(d.eccentricity<b_))
    for lo,hi in((80,400),(400,700),(700,1000),(1000,1500)):
        for a_,b_ in((0,.15),(.15,.301)): line(f'{lo}-{hi} d, e {a_}-{b_:.2f}',lambda d:d.period.between(lo,hi)&(d.eccentricity>=a_)&(d.eccentricity<b_))
    for lo,hi in((0,50),(50,2000)):
        for a_,b_ in((0,.2),(.2,.301)): line(f'significance {lo}-{hi}, e {a_}-{b_:.2f}',lambda d:d.significance.between(lo,hi)&(d.eccentricity>=a_)&(d.eccentricity<b_))
    from math import comb;r=[(x.eccentricity<.2).sum()/len(x),int((g.eccentricity<.2).sum()),len(g)];print('\nchance of so few below e 0.2, the total given: %.1e'%sum(comb(r[2],j)*r[0]**j*(1-r[0])**(r[2]-j) for j in range(r[1]+1)))
    print('alike in tilt and light? medians below and above e 0.2:',{k:[round(float(m[k].median()),3) for m in(q[q.eccentricity<.2],q[q.eccentricity>=.2])] for k in('inclination_error','significance','Tmag','R1','m2_dark','period')})
    w=pd.read_csv(R+'edge-on/outcomes.csv.gz').drop_duplicates('tic');e=pd.read_csv(R+'edge-on/eclipsers.csv',low_memory=False).drop_duplicates('tic').set_index('tic');pp=pd.to_numeric(w.tic.map(e.P),errors='coerce');w=w[~w.tic.isin(q.tic)&w.cov1.notna()&~((w.outcome=='repeats')&((pp/w.period-1).abs()>.05))&w.period.between(100,1500)].copy();w['due']=w.pe*w.cov1
    print('\na second sample, with nothing in common: the other stars of ../../edge-on/outcomes.csv.gz, 100-1,500 d, every e, with the search and the chances of ../../edge-on/');T=[]
    for lo,hi in((0,.1),(.1,.2),(.2,.3),(.3,.5),(.5,1)):
        for a_,b_,nm in((.36,1,'0.36-1 Msun'),(0,.3,'under 0.3 Msun')):
            y=w[w.m2_dark.between(a_,b_)&(w.eccentricity>=lo)&(w.eccentricity<hi)];N=int((y.outcome!='none').sum());D=y.due.sum();print(f'  e {lo}-{hi}  partner {nm:15s} stars {len(y):4d}   due {D:5.1f}   seen {N:3d}   eclipsing {N/D:4.2f} +- {max(N,1)**.5/D:4.2f}')
            if a_>0: T.append((lo,hi,'second',D,N))
    for lo,hi in((0,.05),(.05,.1),(.1,.15),(.15,.2),(.2,.25),(.25,.301)): i=lambda d:(d.eccentricity>=lo)&(d.eccentricity<hi);T.append((lo,hi,'first',i(x).sum()/NDRAW,int(i(g).sum())))
    for hi in(400,1500):
        for lo_,hi_ in((0,.1),(0,.2),(.2,1)):
            i=lambda d:(d.eccentricity>=lo_)&(d.eccentricity<hi_)&d.period.between(*((88,400) if hi==400 else (400,1500)));y=w[i(w)&w.m2_dark.between(.36,1)];D,N=y.due.sum()+i(x).sum()/NDRAW,int((y.outcome!='none').sum()+i(g).sum());print(f'  both samples, {"88-400 d  " if hi==400 else "400-1500 d"} e {lo_}-{hi_}: due {D:5.1f} seen {N:3d}  eclipsing {N/D:.2f} +- {max(N,1)**.5/D:.2f}')
    pd.DataFrame(T,columns='e_from e_to sample due seen'.split()).round(2).to_csv(H+'census.csv',index=False)
