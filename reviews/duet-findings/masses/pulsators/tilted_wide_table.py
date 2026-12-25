"""The stars of tilted_wide.py whose pulsations keep step with the orbit: one line each, with the TIC's temperature and radius, and the pulsation through the orbit for the strongest pair of each.
Left out: combs (three or more lines in a row 2 f_orb apart, all at phase 0: a wave that drifts against the orbit, sampled by the fold). grade: firm with four sectors or two pairs, else tentative.
ratio: the weaker line over the stronger; near 1 the pulsation reverses at the node, well under it a mode is only modulated.   Writes tilted-wide.csv, tilted-wide.svg.
Run from the repository root:  python3 reviews/duet-findings/masses/pulsators/tilted_wide_table.py > reviews/duet-findings/masses/pulsators/tilted-wide-table-output.txt   (network, seconds)"""
import os,sys,numpy as np,pandas as pd,matplotlib;matplotlib.use('Agg');matplotlib.rcParams['svg.hashsalt']='duet';import matplotlib.pyplot as plt
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));f=lambda n:os.path.join(H,n);z=pd.read_csv(f('tilted-wide-pairs.csv'),keep_default_na=False);pos=pd.read_csv(f('tilted-pool.csv')).set_index('tic');k=z[z.locked].copy();c=pd.read_csv(f('tilted-wide-curves.csv'))
comb=set()
for t,g in z[(z.known=='')&(z.scatter_deg<20)&(np.cos(np.radians(z.phase_deg))>.85)].groupby('tic'):
    if any(abs(a-b)<.035 for a in g.f2 for b in g.f1): comb.add(t)
k=k[~k.tic.isin(comb)];k['pole']=np.where(np.cos(np.radians(k.phase_deg))>0,'x','y');k['ratio']=np.minimum(k.A1,k.A2)/np.maximum(k.A1,k.A2)
w=k.groupby('tic').agg(row_id=('row_id','first'),known=('known','first'),P=('P','first'),range_ppt=('range',lambda v:1e3*v.iloc[0]),n_pairs=('f1','size'),n_sec=('n','max'),pairs=('f1',lambda s:'; '.join(f'{a:.2f}+{b:.2f} {p}' for a,b,p in zip(s,k.f2[s.index],k.pole[s.index]))),ratio=('ratio','max'),amp_ppt=('A2',lambda s:np.maximum(s,k.A1[s.index]).max()),scatter_deg=('scatter_deg','median')).reset_index()
w['grade']=np.where((w.n_sec>=4)|(w.n_pairs>=2),'firm','tentative')
if os.path.exists(f('tilted-tic.csv')): T=pd.read_csv(f('tilted-tic.csv'))
else:
    sys.path[:0]=[os.path.join(H,'..','..','clusters')];import tic_photometry as Q
    def one(t):
        for _ in range(3):
            try: return Q.one((t,pos.ra_deg[t],pos.dec_deg[t]))
            except Exception: pass
    with ThreadPoolExecutor(20) as p: T=pd.concat([x for x in p.map(one,[t for t in w.tic if t in pos.index]) if x is not None])
    T.to_csv(f('tilted-tic.csv'),index=False,lineterminator='\n')
T=T.drop_duplicates('ID').set_index('ID');w['Tmag']=w.tic.map(pd.to_numeric(T.Tmag));w['Teff']=w.tic.map(pd.to_numeric(T.Teff));w['R']=w.tic.map(pd.to_numeric(T.rad))
w.round(4).to_csv(f('tilted-wide.csv'),index=False,lineterminator='\n');pd.set_option('display.width',260);pd.set_option('display.max_colwidth',130)
n=w[w.known==''];n=n[n.row_id!='R1002'];print(len(w),'stars;',len(w)-len(n),'published;',len(n),'new, of which',(n.grade=='firm').sum(),'firm;',(n.row_id!='').sum(),'new ones are catalogue rows; combs left out:',sorted(comb));print('pairs, loudest at the conjunctions (x):',(k.pole=='x').sum(),' at the quadratures (y):',(k.pole=='y').sum())
print(w[['tic','row_id','known','Tmag','Teff','R','P','range_ppt','pairs','ratio','amp_ppt','n_sec','scatter_deg','grade']].round({'Tmag':2,'Teff':0,'R':2,'P':4,'range_ppt':0,'ratio':2,'amp_ppt':2,'scatter_deg':0}).to_string(index=False))
q=k.sort_values('ratio',ascending=False).drop_duplicates('tic').merge(w[['tic','grade','P']].rename(columns={'P':'P_'}),on='tic').sort_values(['known','P']);m=7;r=int(np.ceil(len(q)/m));g,ax=plt.subplots(r,m,figsize=(13,1.75*r),sharex=True,gridspec_kw=dict(hspace=.55,wspace=.3))
for a in ax.flat: a.axis('off')
for a,x in zip(ax.flat,q.itertuples()):
    a.axis('on');u=c[(c.tic==x.tic)&((c.f1-x.f1).abs()<1e-3)].sort_values('phase');s=np.sign(np.cos(np.radians(u.pulsation_phase_deg-(0 if x.pole=='x' else 90))));y=u.amp_ppt*np.cos(np.radians(u.pulsation_phase_deg-(0 if x.pole=='x' else np.degrees(np.angle(np.sum(u.amp_ppt**2*np.exp(2j*np.radians(u.pulsation_phase_deg))))/2))))
    if x.pole=='y' and y[u.phase<.5].sum()<0: y=-y
    a.errorbar(np.r_[u.phase,u.phase+1],np.tile(y,2),np.tile(u.err,2),fmt='o',ms=2.5,lw=.8,color='#7a7975' if x.known or x.row_id=='R1002' else '#2a78d6');t=np.linspace(0,2,200);A=np.abs(y).max();a.plot(t,A*(np.cos if x.pole=='x' else np.sin)(2*np.pi*t),color='#c3c2b7',lw=.9,zorder=0);a.axhline(0,color='#e1e0d9',lw=.8,zorder=0);a.set_title(f'{x.known or x.row_id or "TIC %d"%x.tic}{"*" if x.grade!="firm" else ""}\n{x.P:.3f} d, {(x.f1+x.f2)/2:.1f} c/d',fontsize=7.5);a.tick_params(labelsize=6);a.spines[['top','right']].set_visible(False)
g.text(.5,.06,'orbital phase (0 and 1: conjunction)',ha='center',fontsize=9);g.text(.085,.5,'pulsation amplitude, signed (ppt)',va='center',rotation=90,fontsize=9);g.savefig(f('tilted-wide.svg'),bbox_inches='tight',metadata=dict(Date=None));g.savefig('/tmp/tw.png',dpi=110,bbox_inches='tight')
