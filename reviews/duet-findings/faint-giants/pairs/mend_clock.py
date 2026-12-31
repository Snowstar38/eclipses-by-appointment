"""QLP's clock faults (sectors 14, 15, 80 and the second half of 85) taken out of the giants' pairs' eclipse times, and the clocks they touch fitted again on Gaia's orbits.
mend_clock.py measure  QLP's times against the full-frame cubes, star by star: clock-faults.csv (minutes QLP is late)
mend_clock.py fit      clock-points.csv (mended there once: the column `mend` is what was taken out, min) and the touched rows of giants-with-pairs.csv; the raw times are fitted beside them as the control
The orbit columns of clock-points.csv are the draw within Gaia's errors that suits the times best, not Gaia's own orbit; never test a clock on them."""
import os,sys,types,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../../timing',H+'../../triples/pull'];BAD=[14,15,80,85]
def points():
    d=pd.read_csv(H+'clock-points.csv');g=pd.read_csv(H+'giants-with-pairs.csv').drop_duplicates('source_id').set_index('source_id');d['tic']=g.tic.reindex(d.source_id).values.astype(int);return d
def measure():
    m=types.ModuleType('tess_stars2px');m.tess_stars2px_function_entry=None;sys.modules.setdefault('tess_stars2px',m)      # the camera and CCD come from QLP's own header
    import qlp_cube_clock as C;C._mods();Q=C.Q;L=[];d=points()
    def place(tic,ra,dec,trySector=None):
        b=open(Q.fetch(trySector,int(tic)),'rb').read();h,o=Q._hdr(b,0);h2,_=Q._hdr(b,o);h={**h2,**h};return [[tic],0,0,[trySector],[int(h['CAMERA'])],[int(h['CCD'])],[0]]
    C.t2p=place
    for t,s in d[d.sector.isin(BAD)][['tic','sector']].drop_duplicates().values:
        p=Q.fetch(int(s),int(t))
        if p: h,_=Q._hdr(open(p,'rb').read(),0);L+=C.measure(int(t),int(s),float(h['RA_OBJ']),float(h['DEC_OBJ'])) or []
    c=pd.DataFrame(L)[['tic','sector','orbit','camera','ccd','t_from','t_to','tmid_btjd','offset_s','slope_s_per_d','rms_s','n']].round(5);c.to_csv(H+'clock-faults.csv',index=False);print(len(c),'half sectors measured')
def offsets(d):
    c=pd.read_csv(H+'clock-faults.csv');T={k:v for k,v in c.groupby(['tic','sector'])};o=np.zeros(len(d))
    for i,r in enumerate(d.itertuples()):
        q=T.get((r.tic,r.sector))
        if q is None: continue
        x=q.iloc[np.maximum(np.maximum(q.t_from-r.t,r.t-q.t_to),0).values.argmin()];o[i]=(x.offset_s+x.slope_s_per_d*(r.t-x.tmid_btjd))/60
    return o
def fit():
    os.environ.setdefault('GP','/tmp/none');import oc,post
    d=points()
    if 'mend' not in d: d['mend']=offsets(d).round(3);d['late']=(d.late-d.mend).round(3)
    u=pd.read_csv(H+'../../../2026-12-10-fable51-run107-giants/giants_dr4.csv');G=pd.read_csv(H+'giants-with-pairs.csv');R=[]
    for sid,x in d.groupby('source_id'):
        if x['mend'].abs().max()<1: continue
        j=G.index[G.source_id==sid][0];w=u[u.source_id==sid];w=w.iloc[(w.period-G.giant_period[j]).abs().argmin()];r=types.SimpleNamespace(**w.to_dict());Z={}
        for n,y in(('raw',x.late+x['mend']),('mended',x.late)):
            O=np.c_[x.sector,x.t,y/1440,x.err/1440,np.ones(len(x))];Dm=oc.delay(x.t.values,r);l=oc.line(O,Dm);o,_,F=post.star((({**l,'source_id':sid},O,Dm),r));Z[n]=o;o['best']=F['best']
            R.append(dict(source_id=sid,tic=x.tic.iloc[0],times=len(x),clock=n,giant_period=round(w.period,1),err=round(w.period_error,1),steady=round(l['raw0'],1),swing=round(l['raw'],1),k=round(l['k'],2),k_err=round(l['ek'],2),**{q:round(o[q],2) for q in('chi_best','k_lo','k_mid','k_hi','Mg_lo','Mg_mid','Mg_hi','Mp_lo','Mp_mid','Mp_hi')}))
        o=Z['mended'];b=o['best'];d.loc[x.index,['giant_period','e','w','Tp','K1']]=b[2:].round(6)
        for c,v in dict(k=o['k'],k_err=o['ek'],chi2_steady=o['raw0'],chi2_swing=o['raw'],**{q:o[q] for q in('k_lo','k_mid','k_hi','Mg_lo','Mg_mid','Mg_hi','Mp_lo','Mp_mid','Mp_hi')}).items(): G.loc[j,c]=round(v,1 if 'chi' in c else 2)
    pd.set_option('display.width',300);R=pd.DataFrame(R);print(R.to_string(index=False));return d,G
if __name__=='__main__':
    if sys.argv[1]=='measure': measure()
    else:
        d,G=fit()
        if 'dry' not in sys.argv: d.drop(columns='tic').to_csv(H+'clock-points.csv',index=False);G.to_csv(H+'giants-with-pairs.csv',index=False)
