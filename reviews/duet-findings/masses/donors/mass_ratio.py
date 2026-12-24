"""How well the light curve alone fixes q = M2/M1 of the lobe-filling companions, with no mass assumed: roche.py's model with q stepped and everything else free (fill held at the lobe, 0.995,
and free), from the best fits in fits/. For each q the hot star's mass follows from Gaia's K1. Writes q-profile.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/donors/mass_ratio.py R3350 ... > reviews/duet-findings/masses/donors/mass-ratio-output.txt   (about 1 min for 20 rows)"""
import sys,os,json,numpy as np,pandas as pd
ids=sys.argv[1:];sys.argv=sys.argv[:1];import roche as M
from multiprocessing import Pool
Q=[.06,.08,.10,.12,.14,.16,.18,.2,.23,.26,.3,.35,.4,.5,.65,.85]
def job(r):
    o=json.load(open(os.path.join(M.H,'fits',r+'.json')));t=np.loadtxt(os.path.join(M.H,'fits',r+'.txt'));ph,y,e=t[:,0],t[:,1],t[:,2];p=o['p'];L=[]
    for held in(1,0):
        s0=None
        for q in sorted(Q,key=lambda v:abs(np.log(v/p[3]))):
            near=[x for x in L if x[0]==held];st=[list(p)]+([min(near,key=lambda x:abs(np.log(x[1]/q)))[4]] if near else [])
            st=[[*a[:1],.995 if held else a[1],*a[2:]] for a in st];st.append([.2,.97,66,.2,.12,.4,0])
            z=M.fit(ph,y,e,o['T1'],{3:q,1:.995} if held else {3:q},st);m=M.phys(z[1],o['P'],o['K1']);L.append((held,q,z[0],m[0],list(z[1]),m[1],m[2],m[3]))
    return r,o,L
if __name__=='__main__':
    R=[]
    with Pool(4) as p:
        for r,o,L in p.imap(job,ids):
            for held in(1,0):
                g=sorted([x for x in L if x[0]==held],key=lambda x:x[1]);c=np.array([x[2] for x in g]);sc=max(1,c.min()/(o['n']-9));ok=[x for x in g if (x[2]-c.min())/sc<9]
                b=g[int(c.argmin())];print(f"{r} {'lobe' if held else 'free'}: best q {b[1]:.2f} chi2 {b[2]:.0f}, M1 {b[3]:.2f} M2 {b[5]:.3f} R1 {b[6]:.2f} R2 {b[7]:.2f}; within 9: q {ok[0][1]:.2f}-{ok[-1][1]:.2f}, M1 {min(x[3] for x in ok):.2f}-{max(x[3] for x in ok):.2f}, M2 {min(x[5] for x in ok):.2f}-{max(x[5] for x in ok):.2f} | "+' '.join(f'{x[1]}:{x[2]:.0f}' for x in g),flush=True)
                R+=[dict(row_id=r,lobe=held,q=x[1],chi2=x[2],fill=x[4][1],inc=x[4][2],r1=x[4][0],M1=x[3],M2=x[5],R1=x[6],R2=x[7]) for x in g]
    pd.DataFrame(R).round(4).to_csv(os.path.join(M.H,'q-profile.csv'),index=False,lineterminator='\n')
