"""clocks.py's and weigh.py's fits for the stars QLP's faulty sectors touch (../pull/clock_faults.py), from what the repository holds and without $EDGE: Gaia's elements from ../apsides/two-orbit-elements.csv, the rest from weigh.csv.
The errors of the wide orbit's angle and date, which those tables lack, are taken from the errors of K2 and e; the same call on unmended times gives weigh.csv's chi-squares to 1 or 2%.
32 more stars have DR4's elements with their own errors from the house: house-outer-orbits.csv (velocities) and, for 24 of them, house-sky-orbits.csv.  Where the sky orbit's period is the surer one its elements stand in, with the velocities' K2 and the end of the axis (omega or omega + 180) that the velocities choose.
python3 refit.py [house]  (40 s; house: only those 32) -> the stars' rows of clocks.csv, weigh.csv and eclipsers.csv, refit-output.txt"""
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd,clocks as C,weigh as W
from multiprocessing import Pool
A=C.H+'../apsides/two-orbit-elements.csv'
def row(a,b):
    se=max(np.nan_to_num(b.eccentricity2_error,nan=.1),.01);sw=np.degrees(min(max(a.sK2/a.K2,se)/max(b.eccentricity2,.05),1.5))
    return dict(tic=int(a.name),source_id=a.source_id,solution_type=a.type,g=a.g_mag,period2=b.period2,period2_error=a.sP2,eccentricity2=b.eccentricity2,eccentricity2_error=b.eccentricity2_error,arg_periastron2=b.arg_periastron2,arg_periastron2_error=sw,t_periastron2=b.t_periastron2,t_periastron2_error=sw/360*b.period2,semi_amplitude_primary2=a.K2,semi_amplitude_primary2_error=a.sK2,significance=a.sig,P1=a.P1,Mp=a.Mpair)
S={'source_id':str};HO=pd.read_csv(C.H+'house-outer-orbits.csv',dtype=S).set_index('tic');SK=pd.read_csv(C.H+'house-sky-orbits.csv',dtype=S).sort_values('period_error').drop_duplicates('tic').set_index('tic')
def house(a):
    t=int(a.name);b=HO.loc[t];r=dict(tic=t,source_id=a.source_id,solution_type=a.type,g=a.g_mag,significance=a.sig,P1=a.P1,Mp=a.Mpair,**{q:b[q] for q in b.index if q.endswith('2') or q.endswith('2_error')})
    if t in SK.index and SK.period_error[t]<b.period2_error and abs(SK.period[t]-b.period2)<3*np.hypot(b.period2_error,.02*b.period2):
        k=SK.loc[t];w=min((k.arg_periastron,k.arg_periastron+180),key=lambda x:abs((x-b.arg_periastron2+180)%360-180))%360
        for q in 'period t_periastron eccentricity'.split(): r[q+'2'],r[q+'2_error']=k[q],k[q+'_error']
        r['arg_periastron2'],r['arg_periastron2_error']=w,k.arg_periastron_error
    return r
def job(j): return C.test(j),W.one(j)
def verdict(r):      # eclipsers.py's rule, and a clock that a leaning third star fits better is not called steady
    if not r.due>4: return 'not judged'
    if r.straight-r.flat>15 and r.flat_50-r.flat>10 and r.explained>.5: return 'follows'
    if r.straight<3*max(r.n,5) and r.asis_0-r.straight>100 and r.swing>15 and r.straight<=r.flat and r.straight<=r.tilt+9: return 'steady'
    return 'open'
if __name__=='__main__':
    import sys;w=pd.read_csv(C.H+'weigh.csv',dtype=S).set_index('tic');k=pd.read_csv(C.H+'clocks.csv',dtype=S).set_index('tic');c=pd.read_csv(C.H+'eclipsers.csv',dtype=S).set_index('tic');e=pd.read_csv(A).set_index('tic');T=pd.read_csv(C.H+'times.csv.gz');T=T[T.tic.isin(w.index)];T=T[(T.tic!=336750115)|(T.btjd>2800)]      # it had no eclipses before 2021 (../tipping/)
    f=pd.read_csv(C.H+'../pull/clock-faults.csv');hit=[t for t in w.index if t in set(f.tic) and (t in HO.index or sys.argv[1:]!=['house'])];J=[(house(w.loc[t]) if t in HO.index else row(w.loc[t],e.loc[t]),T[T.tic==t]) for t in hit]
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
    if sys.argv[1:]!=['house']: open(C.H+'refit-output.txt','w').write('\n'.join(L)+'\n')
    else: open(C.H+'refit-house-output.txt','w').write('\n'.join(L)+'\n')
