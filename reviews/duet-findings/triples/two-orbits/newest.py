"""Light of the best-judged pairs and the likely quadruples from the full-frame cubes of sectors 99-111, which no fit here has seen -> newest.pkl in ~/.cache/duet-unseen (about 10 min)"""
import os,sys,numpy as np,pandas as pd,clocks as C;sys.path.insert(0,C.H+'../../edge-on/unseen');import common as K
QUADS=[434452777,204698586,167800999,192008625,52368472,456855363,36951305,124651804,265143271,149804746,119547815,408449067,72542478,258507555,423754977]
def jobs():
    w=pd.read_csv(C.H+'weigh.csv');w=w[(w.due>4)&(w.P2>75)];t=pd.read_csv(C.W+'tic.csv').set_index('tic');T=sorted(set(w.tic)|set(QUADS));a,s=K.looks(T,t.ra.reindex(T).values,t.dec.reindex(T).values);return [(int(i),int(x),t.ra[i],t.dec[i]) for i,x in zip(a,s) if 99<=x<=111]
if __name__=='__main__': J=jobs();print(len(J),len({j[0] for j in J}),flush=True);D=K.cubes(J,'two-newest.pkl');print(len(D))
