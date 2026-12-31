"""clocks.py's and weigh.py's fits for the stars QLP's faulty sectors touch (../pull/clock_faults.py), from what the repository holds and without $EDGE: Gaia's elements from ../apsides/two-orbit-elements.csv, the rest from weigh.csv.
The errors of the wide orbit's angle and date, which those tables lack, are taken from the errors of K2 and e; the same call on unmended times gives weigh.csv's chi-squares to 1 or 2%.
python3 refit.py  (30 s) -> the 30 stars' rows of clocks.csv, weigh.csv and eclipsers.csv, refit-output.txt.  Stars touched whose elements are not at hand keep their old rows and are named there."""
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd,clocks as C,weigh as W
from multiprocessing import Pool
A=C.H+'../apsides/two-orbit-elements.csv'
def row(a,b):
    se=max(np.nan_to_num(b.eccentricity2_error,nan=.1),.01);sw=np.degrees(min(max(a.sK2/a.K2,se)/max(b.eccentricity2,.05),1.5))
    return dict(tic=int(a.name),source_id=a.source_id,solution_type=a.type,g=a.g_mag,period2=b.period2,period2_error=a.sP2,eccentricity2=b.eccentricity2,eccentricity2_error=b.eccentricity2_error,arg_periastron2=b.arg_periastron2,arg_periastron2_error=sw,t_periastron2=b.t_periastron2,t_periastron2_error=sw/360*b.period2,semi_amplitude_primary2=a.K2,semi_amplitude_primary2_error=a.sK2,significance=a.sig,P1=a.P1,Mp=a.Mpair)
def job(j): return C.test(j),W.one(j)
def verdict(r):      # eclipsers.py's rule
    if not r.due>4: return 'not judged'
    if r.straight-r.flat>15 and r.flat_50-r.flat>10 and r.explained>.5: return 'follows'
    if r.straight<3*max(r.n,5) and r.asis_0-r.straight>100 and r.swing>15 and r.straight<=r.flat: return 'steady'
    return 'open'
if __name__=='__main__':
    S={'source_id':str};w=pd.read_csv(C.H+'weigh.csv',dtype=S).set_index('tic');k=pd.read_csv(C.H+'clocks.csv',dtype=S).set_index('tic');c=pd.read_csv(C.H+'eclipsers.csv',dtype=S).set_index('tic');e=pd.read_csv(A).set_index('tic');T=pd.read_csv(C.H+'times.csv.gz');T=T[T.tic.isin(w.index)]
    f=pd.read_csv(C.H+'../pull/clock-faults.csv');hit=[t for t in w.index if t in set(f.tic)];J=[(row(w.loc[t],e.loc[t]),T[T.tic==t]) for t in hit if t in e.index]
    with Pool(4) as p: R=p.map(job,J)
    L=[];say=lambda *a:(print(*a),L.append(' '.join(map(str,a))));old=c.clock.copy();ow=w.copy()
    for a,b in R:
        t=b['tic']
        if a: k.loc[t,[q for q in a if q in k and q not in('tic','source_id')]]=pd.Series({q:float('%.5g'%v) if isinstance(v,(float,np.floating)) else v for q,v in a.items() if q in k and q not in('tic','source_id')})
        w.loc[t,[q for q in b if q in w and q not in('tic','source_id')]]=pd.Series({q:float('%.5g'%v) if isinstance(v,(float,np.floating)) else v for q,v in b.items() if q in w and q not in('tic','source_id')})
        if t in c.index:
            for q in 'n swing due straight asis_0 flat flat_50 tilt share share_fit'.split(): c.loc[t,q]=w.loc[t,q]
            m=max(c.n[t]-3,1);c.loc[t,'explained']=round(1-max(c.flat[t]-m,0)/(c.straight[t]-m),6);c.loc[t,'clock']=verdict(c.loc[t])
    k.reset_index().to_csv(C.H+'clocks.csv',index=False);w.reset_index().to_csv(C.H+'weigh.csv',index=False);c.reset_index().to_csv(C.H+'eclipsers.csv',index=False)
    say('clocks against the second orbit:',c.clock[c.period2.notna()].value_counts().to_dict());x=pd.DataFrame(dict(P=w.P1,P2=w.P2,n=w.n,straight=w.straight,flat_unmended=ow.flat,flat=w.flat,flat_50=w.flat_50,tilt=w.tilt)).join(pd.DataFrame(dict(was=old,clock=c.clock)));say(x.loc[[b['tic'] for _,b in R]][w.due>3].sort_values('P2').round(1).to_string())
    z=k[(k.P2>300)&(k.due>4)];n=1/z.ek**2;say(f'\ndelay over Gaia\'s for {len(z)} stars over 300 d: median {z.k.median():.2f}')
    r=[t for t in hit if t not in e.index];say('touched, elements not at hand, old rows kept:',' '.join(map(str,r)));open(C.H+'refit-output.txt','w').write('\n'.join(L)+'\n')
