"""What share of the white dwarfs that should cross show their lens: the stars' odds (flash.py) put together, on Gaia's dates and on shifted ones, light upright and upside down -> stack-output.txt
python3 stack.py [inj]"""
import sys,os,numpy as np,pandas as pd
C=os.path.expanduser('~/.cache/duet-quietlight/');T='-inj' if 'inj' in sys.argv else '';H=os.path.dirname(os.path.abspath(__file__))+'/'
def table():
    d=pd.read_csv(C+f'flash{T}.csv');s=pd.read_csv(C+'stars.csv',usecols=['row_id','omega_sign','set','tic','M','source_id']).set_index('row_id');d['mirror']=d.row.map(s.omega_sign).str.startswith('mirror');d['set']=d.row.map(s['set']);d['tic']=d.row.map(s.tic);v=pd.read_csv(H+'../../white-dwarfs/shadows/verdicts.csv').tic.tolist()+OUT;print('left out, they eclipse or hold a pair:',d[d.tic.isin(v)].row.nunique(),'; without a number:',int(d.lnB.isna().sum()));return d[~d.tic.isin(v)&d.lnB.notna()]
def like(x,f): b=np.minimum(x.lnB.values,LIM);w=x.pf.values*np.where(x.mirror,.5,1);return np.log1p(f*w*(np.exp(b)-1)).sum()
LIM=20;OUT=[63448792,243291292,100196036,259232393,243291292,1511057635,312419340];FF=np.r_[0,np.arange(.02,1.001,.02)]
def fit(x):
    L=np.array([like(x,f) for f in FF]);i=L.argmax();k=FF[L>L.max()-.5];return FF[i],k.min(),k.max(),L.max()
if __name__=='__main__':
    d=table();wd=(d.eccentricity<.25)&d.m2_dark.between(.36,.75);print('stars with light in a window',d[d['shift']==0].row.nunique())
    for nm,c in(("partners of 0.36-0.75 Msun, e < 0.25",wd),("the rest",~wd)):
        x=d[c];y=x[(x['shift']==0)&(x.up==1)];w=y.pf*np.where(y.mirror,.5,1);print(f'\n{nm}: {y.row.nunique()} stars; crossings covered {(w*y.cover).sum():.1f}; with a pulse due at S/N over 3: {(w*y.cover*(y.snr_due>3)).sum():.1f}')
        for up in(1,-1):
            for sh in sorted(x['shift'].unique()):
                for sd in('a','b'):
                    y=x[(x['shift']==sh)&(x.up==up)&((x.side==sd)|(x.mirror&(sd=='a')))]
                    if sd=='b' and sh>0: continue
                    if sd=='b': y=y[~y.mirror]
                    if len(y)<5: continue
                    f,a,b,L=fit(y);print(f"  {'light upright    ' if up==1 else 'light upside down'} shift {sh:.2f} {'partner in front' if sd=='a' else 'partner behind  '} n {len(y):5d} share {f:.2f} ({a:.2f}-{b:.2f}) ln L over none {L:6.2f}   stars over lnB 1, 2, 3, 5: {[int((y.lnB>k).sum()) for k in(1,2,3,5)]}")
