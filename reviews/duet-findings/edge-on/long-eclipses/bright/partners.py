"""Ordinary stars or white dwarfs?  The giants' partners counted by weight, from the eclipses that come and those that do not.
For each weight and period: how many eclipses should have been seen if every partner were an ordinary star, against how many were.
Gaia's K1 gives only weight x sin(tilt).  The true spread of weights is undone from all 89,000 orbits (tilts at random), and each star counts by the chance that its own orbit is the edge-on one.
python3 partners.py EXPORT.csv FOLDER     EXPORT: giants_dr4_bright.csv (house folder); FOLDER: shadow_giants.py's tables S0-1, S0-2 (sectors 99-111) and S1-1, S1-2 (1-98), verdicts verd.csv, place.csv"""
import sys,os,numpy as np,pandas as pd
W=sys.argv[2]+'/';q=pd.read_csv(os.path.expanduser('~/.cache/duet-brightgiant/rows.csv')).set_index('row_id');V=pd.read_csv(W+'verd.csv').set_index('row');off=pd.read_csv(W+'place.csv').groupby('row').off_star.median()
S=[pd.concat([pd.read_csv(W+'S%d-%d.csv'%(k,s)) for k in(0,1)]) for s in(1,2)]
def watched(TH):
    E=0
    for d in S:
        h=d[d.eclipses&(d.zi>TH)&((d.tfound-d.ti).abs()<.5*d.hi/24+.35)&(d.ppti/d.di).between(.35,2.5)&(d.di>.3)];c=d.groupby('row').chance.first();E=E+c.where(c.index.isin(h.row),0)/len(S)
    d=S[0];s=d[(d.z>TH)&d.ppt2.between(.5*d.ppt,1.6*d.ppt)].row.unique();t=pd.DataFrame(dict(E=E)).join(q[['period','eccentricity','g','R1','k1','k1_error','solution_type']]);t['n']=(t.index.isin(s)&(V.eye.reindex(t.index)=='eclipse')&~(off.reindex(t.index)>1)).astype(int);return t
a=pd.read_csv(sys.argv[1],low_memory=False).sort_values('significance',ascending=False).drop_duplicates('source_id');a=a[~a.solution_type.str.startswith('Puls')&(a.k1/a.k1_error>4)&(a.period<2500)]
Y=lambda d:np.log(1.0361e-7*d.k1**3*d.period*(1-d.eccentricity**2)**1.5)/3
ed=np.linspace(-3.2,.9,42);c=.5*(ed[1:]+ed[:-1]);h=ed[1]-ed[0];K=np.zeros((41,41));u=-.5*np.log(1-((np.arange(20000)+.5)/20000)**2)
for j in range(41):
    for s in np.linspace(-h/2,h/2,9): K[:,j]+=np.histogram(c[j]+s-u,ed)[0]/180000
def weight(A,T):
    H=np.histogram(A.Y,ed)[0].astype(float);p=np.full(41,H.sum()/41)
    for _ in range(60): p=p/np.maximum(K.sum(0),1e-3)*(K.T@(H/np.maximum(K@p,1e-9)))
    sm=lambda v:np.convolve(v,[.25,.5,.25],'same');return np.interp(T.Y,c,sm(p)/np.maximum(sm(H),3))
a['Y']=Y(a);snd=lambda d:d.solution_type.str.startswith('Astro')|(d.k1/d.k1_error>20)
def table(t,M1=1.5,sound=True,label='',ec=((0,1),(0,.3),(.3,1)),Ps=((10,40),(40,80),(80,200),(200,1500),(80,1500))):
    mg=np.geomspace(.03,8,4000);Yg=np.log(mg/(M1+mg)**(2/3));t=t.assign(Y=Y(t));t['m']=np.interp(t.Y,Yg,mg);O=[]
    for e0,e1 in ec:
        s=[]
        for lo,hi in Ps:
            f=lambda d:d.period.between(lo,hi)&d.eccentricity.between(e0,e1)&(snd(d) if sound else True);A,T=a[f(a)],t[f(t)];w=weight(A,T)*T.E
            s.append(' '.join('%6.1f %4d'%(w[i].sum(),T.n[i].sum()) for i in(T.m.between(.2,.7),T.m.between(.7,3))))
        print('%-26s e %.1f-%.1f | '%(label,e0,e1)+' | '.join(s))
print('due and seen: partners of 0.2-0.7 Msun, then 0.7-3;  periods 10-40 | 40-80 | 80-200 | 200-1500 | 80-1500 d')
t=watched(9);print(len(t),'giants watched on a date; %.0f eclipsers due by K1 alone at random tilt, %d seen'%(t.E.sum(),t.n.sum()))
table(t,label='sound orbits');table(t,sound=False,label='all orbits',ec=((0,1),))
for M in(1.1,2.1): table(t,M1=M,label='giants of %.1f Msun'%M,ec=((0,1),))
for TH in(7,13,20): table(watched(TH),label='dips over %d times noise'%TH,ec=((0,1),))
table(t[t.R1<5],label='giants under 5 Rsun',ec=((0,1),))
