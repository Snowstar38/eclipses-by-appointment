"""TIC 178010808 and 452860649: a close pair, and one longer dip on the date of Gaia's wide orbit -> triples-output.txt.   python3 triples.py"""
from sheet import *;import json
from quiet_table import trap,o
PL=json.load(open(C+'plan.json'))+json.load(open(C+'plan1.json'));L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a))
def pdm(T,Y,G_):
    b=[]
    for P in G_:
        k=((T/P)%1*40).astype(int);n=np.bincount(k,minlength=40);m=np.bincount(k,Y,40)/np.maximum(n,1);b.append(((Y-m[k])**2).sum())
    return np.array(b)
if __name__=='__main__':
    for t,ev,lo,hi in((178010808,1512.717,.6,1.1),(452860649,2870.798,1.6,4.4)):
        r='Q%d'%t;T=[];Y=[];S_=[]
        for j in PL:
            if j[0]!=r: continue
            a,y,y2,bg=lc(r,j[3],j[4],j[5]);ok=bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+.1;z=y/rmed(a,y,ok,2.);ok&=np.isfinite(z);T.append(a[ok]);Y.append(z[ok]);S_.append(j[3])
        N=np.concatenate(T);V=np.concatenate(Y);cut=abs(N-ev)>.6;n,v=N[cut],V[cut]
        i=np.argmax([len(x) for x in T]);x,y=T[i],Y[i];w=abs(x-ev)>.6;G_=1/np.arange(1/hi,1/lo,2e-4);P=G_[pdm(x[w],y[w],G_).argmin()]
        for st in(1e-5,1e-6): G_=1/(1/P+np.arange(-400,401)*st*(1 if st>5e-6 else 1));P=G_[pdm(n,v,G_).argmin()]
        P2=2*P;k=lambda p:np.array([np.median(v[((n/p)%1*30).astype(int)==j]) for j in range(30)]);f=k(P);q_=np.sort(f)
        # the pair's own light folded off, the longer dip measured
        s=[i for i,a in enumerate(T) if a[0]<ev<a[-1]][0];ph=((n/P)%1*60).astype(int);m=np.array([np.median(v[ph==j]) for j in range(60)]);res=Y[s]/m[((T[s]/P)%1*60).astype(int)];z=trap(T[s],res,np.ones(len(res),bool),ev,.5);g=o.loc[t]
        say('TIC',t,'sectors',sorted(S_),'pair %.5f d (or twice), folded depth %.0f ppt; dip BTJD %.3f, %.1f h, %.0f ppt with the pair folded off'%(P,1e3*(1-f.min()),*z))
        for c in('conj_a_btjd','conj_b_btjd'):
            nn=round((ev-g[c])/g.period);say('   Gaia',c,'%.3f +- %.2f d x %d: dip %+.2f d from it'%(g.period,g.period_error,nn,ev-g[c]-nn*g.period))
        seen=[]
        for w_ in range(-60,60):
            e=z[0]+w_*g.period
            for a,y_ in zip(T,Y):
                if w_ and a[0]+.4<e<a[-1]-.4: seen.append('%.1f (+-%.1f)'%(e,abs(w_)*g.period_error))
        say('   other laps on watched days:',seen or 'none');D_=__import__('datetime')
        w_=int(np.ceil((4391-z[0])/g.period));say('   next',[(D_.datetime(2014,12,8,12)+D_.timedelta(days=float(z[0]+x*g.period))).strftime('%Y-%m-%d %Hh')+' +-%.1f d'%(x*g.period_error) for x in(w_,w_+1,w_+2)])
        im=[('%d'%t,T[s][abs(T[s]-ev)<3],Y[s][abs(T[s]-ev)<3],[]),('pair off',T[s][abs(T[s]-ev)<3],res[abs(T[s]-ev)<3],[])];from look import draw;draw(im,os.path.expanduser('~/tr%d.png'%t),1200,170)
    open(H+'triples-output.txt','w').write('\n'.join(L)+'\n')
