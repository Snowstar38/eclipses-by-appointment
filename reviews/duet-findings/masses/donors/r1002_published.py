"""R1002 = TIC 435850195, published as a detached pair with a tidally tilted pulsator (Jayaraman et al. 2024, arXiv 2409.03815: M 1.77 + 0.66 Msun, R 2.16 + 0.62 Rsun, a 6.96 Rsun, i 73.3 deg, q 0.37). Their geometry, held, against the
lobe-filling one on the same folded light (fits/R1002.txt), with the surface brightness and the reflection free, then with r1 and i also free; and the once-an-orbit half-amplitude a star of each size can reflect at most.
Run from the repository root:  python3 reviews/duet-findings/masses/donors/r1002_published.py > reviews/duet-findings/masses/donors/r1002-published-output.txt"""
import os,json,sys,numpy as np
sys.argv=sys.argv[:1];import roche as M
o=json.load(open(os.path.join(M.H,'fits','R1002.json')));t=np.loadtxt(os.path.join(M.H,'fits','R1002.txt'));ph,y,e=t[:,:3].T;a=6.96;q=.37;f2=.62/a/M.rl(q);tie=(o['P'],o['K1'])
print(f"lobe-filling fit: chi2 {o['chi2']:.0f} for {len(ph)}; a1 at K1 {o['K1']}: M1 {o['phys'][0]:.2f} M2 {o['phys'][1]:.2f} R1 {o['phys'][2]:.2f} R2 {o['phys'][3]:.2f}")
p0=[2.16/a,f2,73.3,q,.1,.5,0]
for lab,fix in(('published geometry (r1, r2, i, q held)',{0:p0[0],1:f2,2:73.3,3:q}),('published r2 and q, r1 and i free',{1:f2,3:q}),('published r2, the rest free',{1:f2})):
    b=M.fit(ph,y,e,o['T1'],fix,[p0,[.25,f2,78,q,.05,2.5,0],[.33,f2,72,q,.2,1.5,0]]);m=M.model(b[1],ph,o['T1']);r,c=M.lin(m,ph,y,e);print(f"{lab}: chi2 {b[0]:.0f}, rms {1e3*np.std(r*e):.2f} ppt; r1 {b[1][0]:.3f} i {b[1][2]:.1f} q {b[1][3]:.2f} sb {b[1][4]:.2f} reflection {b[1][5]:.2f}")
for lab,R2,A in(('0.62 Rsun at 6.96',.62,6.96),('the lobe-filling one',o['phys'][3],o['phys'][4])): print(f'a companion of {lab}, returning all it receives as a Lambert sphere (geometric albedo 2/3), swings the light by {1e3*(R2/A)**2*2/3/2:.1f} ppt either side')
z=M.W.loc['R1002'];print(f"observed: cosine {z.c1/1e3:.1f} ppt, of twice the phase {z.c2/1e3:.1f} ppt; tide of q 0.37 at R1/a 0.31: {-1.12*q*(2.16/a)**3*1e3:.1f} ppt")
