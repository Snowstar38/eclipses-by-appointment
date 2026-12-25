"""Which known pulsating eclipsing binaries carry orbit-locked modes (tilted_known.py), checked on the pulsation itself, and how often by period. For each locked pair the pulsation is followed through the orbit at the mean
frequency (tilted_wide.curve), and `reversal` is the share of it that follows a cosine (x, line of centres) or sine (y, across it) of the orbital phase with its sign: 1 for a clean reversal, 0.71 for a
single steady line. Combs are left out as in tilted_wide_table.py. A star counts with a pair of reversal 0.85 or more; firm with four sectors or two such pairs.
Writes tilted-known-curves.csv, tilted-known.csv, tilted-known.svg.   Run from the repository root:  python3 reviews/duet-findings/masses/pulsators/tilted_known_table.py > reviews/duet-findings/masses/pulsators/tilted-known-table-output.txt   (cached light curves; 2 min)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H];from tilted_wide import *
import glob,matplotlib;matplotlib.use('Agg');matplotlib.rcParams['svg.hashsalt']='duet';import matplotlib.pyplot as plt
f=lambda n:os.path.join(H,n);PUB={7854182:'TZ Dra',63328020:'TIC 63328020',160268882:'CO Cam',355151781:'HD 74423'}
def one(a):
    t,P,T0,u,v=a;S=sorted({int(os.path.basename(p).split('_')[1]) for p in glob.glob(os.path.join(qlp.CACHE,f'{t:016d}_*'))});return curve((t,P,T0,[s for s in S if s>=27],u,v))
def reversal(c,pole):
    a=(c.amp_ppt*np.exp(1j*np.radians(c.pulsation_phase_deg))).values;T=(np.cos if pole=='x' else np.sin)(2*np.pi*c.phase.values);return abs((a*T).sum())/np.sqrt((abs(a)**2).sum()*(T**2).sum())
if __name__=='__main__':
    z=pd.read_csv(f('tilted-known-pairs.csv'));p_=pd.read_csv(f('tilted-known-periods.csv'));comb=set()
    for t,g in z[(z.scatter_deg<20)&(np.cos(np.radians(z.phase_deg))>.85)].groupby('tic'):
        if any(abs(a-b)<.035 for a in g.f2 for b in g.f1): comb.add(t)
    k=z[z.locked&~z.tic.isin(comb)].copy();k['pole']=np.where(np.cos(np.radians(k.phase_deg))>0,'x','y');k['ratio']=np.minimum(k.A1,k.A2)/np.maximum(k.A1,k.A2)
    with Pool(4) as p: C=p.map(one,[(r.tic,r.P,r.T0,r.f1,r.f2) for r in k.itertuples()],chunksize=1)
    k['reversal']=[reversal(c,q) for c,q in zip(C,k.pole)];pd.concat(C).round(4).to_csv(f('tilted-known-curves.csv'),index=False,lineterminator='\n')
    g_=k[k.reversal>=.85];w=g_.groupby('tic').agg(P=('P','first'),range_ppt=('range',lambda v:1e3*v.iloc[0]),n_pairs=('f1','size'),n_sec=('n','max'),pairs=('f1',lambda s:'; '.join(f'{a:.2f}+{b:.2f} {q}' for a,b,q in zip(s,g_.f2[s.index],g_.pole[s.index]))),amp_ppt=('A2',lambda s:np.maximum(s,g_.A1[s.index]).max()),reversal=('reversal','max'),scatter_deg=('scatter_deg','median')).reset_index()
    w['published']=w.tic.map(PUB).fillna('');w['grade']=np.where((w.n_sec>=4)|(w.n_pairs>=2),'firm','tentative');w.round(4).to_csv(f('tilted-known.csv'),index=False,lineterminator='\n')
    s=p_[p_.status=='searched'];print(len(s),'known pulsating binaries searched;',k.tic.nunique(),'with a locked pair,',len(w),'with one that reverses (',(w.grade=='firm').sum(),'firm ); pairs',(g_.pole=='x').sum(),'x',(g_.pole=='y').sum(),'y; combs left out',len(comb))
    # denominators: stars with at least one line over 11 c/d in half the sectors would be fairer; the plain counts are lower bounds
    B=[.45,.7,1,1.4,2,2.8,4,9];print('\nby orbital period (d): searched | with reversing modes | firm');n=[];m=[];fi=[]
    for a,b in zip(B[:-1],B[1:]): u=s.P.between(a,b);v=w.P.between(a,b);n.append(u.sum());m.append(v.sum());fi.append((v&(w.grade=='firm')).sum());print(f'  {a}-{b}: {n[-1]} | {m[-1]} | {fi[-1]}  ({100*m[-1]/max(n[-1],1):.0f}%)')
    pd.set_option('display.width',260);pd.set_option('display.max_colwidth',170);print();print(w.round({'P':4,'range_ppt':0,'amp_ppt':2,'reversal':2,'scatter_deg':0}).to_string(index=False))
    m,n,fi=map(np.array,(m,n,fi));h,a=plt.subplots(figsize=(5.6,3.2));x=np.arange(len(n));y=m/n;a.bar(x,100*fi/n,color='#2a78d6',width=.7,label='firm');a.bar(x,100*(m-fi)/n,bottom=100*fi/n,color='#a9c8ee',width=.7,label='tentative');a.errorbar(x,100*y,100*np.sqrt(np.maximum(y*(1-y),.01)/n),fmt='none',color='#52514e',lw=1)
    a.set_xticks(x,[f'{p}-{q}\n({k_})' for p,q,k_ in zip(B[:-1],B[1:],n)],fontsize=8);a.set_xlabel('orbital period in days (stars searched)');a.set_ylabel('with modes that reverse (%)');a.legend(frameon=False,fontsize=8);a.spines[['top','right']].set_visible(False)
    h.savefig(f('tilted-known.svg'),bbox_inches='tight',metadata=dict(Date=None));h.savefig('/tmp/tk.png',dpi=110,bbox_inches='tight')
