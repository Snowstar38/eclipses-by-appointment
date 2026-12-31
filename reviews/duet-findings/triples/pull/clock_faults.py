"""QLP's clock runs minutes wrong in sectors 14, 15 and 80 and in parts of 83 and 85 (../../timing/README.md).  The error of each hidden pair's star-sector there, frame by frame against the full-frame cubes
(../../timing/qlp_cube_clock.py's measure; camera and CCD from the light curve's own header), and mend(), which takes it out of eclipse times read from QLP light.
TGLC light, used where QLP has none, keeps its own time and is left as it is.
  python3 clock_faults.py    every star-sector there of times.csv.gz, ../dark/times-fainter.csv.gz and ../two-orbits/times.csv.gz -> clock-faults.csv (1 min; network)
  python3 clock_faults.py check   do the mended times follow Gaia's wide orbits better than QLP's own?  the same points both ways -> clock-faults-output.txt (30 s)
Those three tables hold mended times: pull.save() mends what it writes."""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';BAD=(14,15,80,83,85);TABLES=('times.csv.gz','../dark/times-fainter.csv.gz','../two-orbits/times.csv.gz');_C=None;KEEP=set()
def table():
    global _C
    if _C is None: x=pd.read_csv(H+'clock-faults.csv');KEEP.update(zip(*[x[x.match=='no QLP light'][c] for c in('tic','sector')]));_C={k:g[['t_from','t_to','tmid_btjd','offset_s','slope_s_per_d']].values for k,g in x[x.offset_s.notna()].groupby(['tic','sector'])}
    return _C
def mend(T):
    """times (columns tic, sector, btjd, err_d) with QLP's clock error taken out; a star-sector there that could not be measured is left out"""
    table();T=T.copy();b=T.btjd.values.copy();ok=np.ones(len(T),bool);bad=T.sector.isin(BAD).values;tic=T.tic.values;sec=T.sector.values
    for i in np.flatnonzero(bad):
        a=table().get((int(tic[i]),int(sec[i])))
        if a is None: ok[i]=(int(tic[i]),int(sec[i])) in KEEP;continue
        g=np.maximum(np.maximum(a[:,0]-b[i],b[i]-a[:,1]),0);r=a[g.argmin()];b[i]-=(r[3]+r[4]*(b[i]-r[2]))/86400
    T['btjd']=b;return T[ok]
def spoil(T):
    """mend() undone: the times as QLP's light gives them"""
    a=mend(T);b=T.copy();b.loc[a.index,'btjd']=2*T.btjd.loc[a.index]-a.btjd;return b
def check():
    sys.path[:0]=[H+'../dark'];import fourth as D,photometry as F;from concurrent.futures import ProcessPoolExecutor
    C='sector cycle btjd err_d depth chi2'.split();T=pd.concat([pd.read_csv(H+f) for f in(TABLES[0],TABLES[1],'../dark/times-new.csv.gz')],ignore_index=True);f=pd.read_csv(H+'clock-faults.csv');hit=set(f[f.offset_s.abs()>15].tic);T=T[T.tic.isin(hit)];d=F.hosts();d=d.sort_values('significance',ascending=False);d=d[~d.index.duplicated()&(d.solution_type!='SB1')&d.tic.isin(hit)];X=[]
    for t in(spoil(T),T):
        Z={k:D.U.prep(*(g[g.second==i][C].values for i in(0,1))) for k,g in t.groupby('tic')};J=[(r,Z[int(r.tic)]) for _,r in d.iterrows() if Z.get(int(r.tic)) is not None and len(Z[int(r.tic)][0])>7]
        with ProcessPoolExecutor(4) as p: X.append(pd.DataFrame([o for o in p.map(D.one,J,chunksize=4) if o]).set_index('review_id'))
    x=pd.DataFrame(dict(pair_d=X[1].pair_d,wide_d=X[1].wide_d,sectors=X[1].bins,unmended=X[0].orbit,mended=X[1].orbit)).dropna();x['gain']=x.unmended-x.mended;L=[f'{len(x)} stars with a faulty sector, chi-square on DR4\'s orbit: better by over 4 mended {(x.gain>4).sum()}, worse by over 4 {(x.gain<-4).sum()}; middle {x.unmended.median():.1f} -> {x.mended.median():.1f}',x.sort_values('gain',ascending=False).round(1).to_string()];print(L[0]);print('\n'.join(L[1].split('\n')[:14]));open(H+'clock-faults-output.txt','w').write('\n'.join(L)+'\n')
if __name__=='__main__':
    if sys.argv[1:]==['check']: check();sys.exit()
    from concurrent.futures import ThreadPoolExecutor as TP
    R=H+'../../../../';os.chdir(R);sys.path[:0]=[H+'../../timing'];import types
    if 'tess_stars2px' not in sys.modules: m=types.ModuleType('tess_stars2px');m.tess_stars2px_function_entry=None;sys.modules['tess_stars2px']=m
    import qlp_cube_clock as C;C._mods();Q=C.Q
    def place(tic,ra,dec,trySector=None):          # stands in for tess-point: the light curve's own camera and CCD
        p=Q.fetch(trySector,int(tic))
        if not p: return [[]]*7
        d=open(p,'rb').read();h,o=Q._hdr(d,0);h2,_=Q._hdr(d,o);h={**h2,**h};return [[tic],0,0,[trySector],[int(h['CAMERA'])],[int(h['CCD'])],[0]]
    C.t2p=place
    T=pd.concat([pd.read_csv(H+f) for f in TABLES]);J=[(int(t),int(s)) for t,s in T[T.sector.isin(BAD)][['tic','sector']].drop_duplicates().values];print(len(J),'star-sectors',flush=True)
    with TP(16) as p: P=dict(zip(J,p.map(lambda j:Q.fetch(j[1],j[0]),J)))
    def one(j):
        if not P[j]: return [dict(tic=j[0],sector=j[1],orbit=0,match='no QLP light')]
        h,_=Q._hdr(open(P[j],'rb').read(),0)
        try: r=C.measure(*j,float(h['RA_OBJ']),float(h['DEC_OBJ']))
        except Exception as e: r=None;print(j,repr(e)[:90])
        return r or [dict(tic=j[0],sector=j[1],orbit=0,match='not measured')]
    C._mods();ccd=lambda j:(lambda h:(j[1],int(h['CAMERA']),int(h['CCD'])))({**Q._hdr((d:=open(P[j],'rb').read()),(o:=Q._hdr(d,0))[1])[0],**o[0]})
    with TP(12) as p: list(p.map(lambda k:C.cube(*k),sorted({ccd(j) for j in J if P[j]})))      # each CCD once, before its stars
    with TP(12) as p: L=[x for r in p.map(one,J) for x in r]
    x=pd.DataFrame(L);x['tic']=x.tic.astype(int);x=x.sort_values(['sector','camera','ccd','tic','orbit']);x.to_csv(H+'clock-faults.csv',index=False,float_format='%.7g',lineterminator='\n');print(x.groupby(['sector','camera']).offset_s.agg(['count','median','min','max']).round(0));print(x.drop_duplicates(['tic','sector']).groupby(['sector','match']).size())
