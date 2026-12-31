"""TIC 219205407 shows one eclipse a turn.  Do its readings foretell a second one that TESS's light, taken at any phase, denies?  Each reading's second eclipses, looked for on their own dates in the cubes' light (cut.py fetch).
python3 second_check.py -> second-check-output.txt; readings that fail are dropped from solutions.json"""
import json,glob,re,numpy as np,cut as Q,stars as A
t0=219205407;ra,de=Q.STAR[t0][:2];LC=[]
for fn in sorted(glob.glob(f'{Q.O}{t0}-*.npz')):
    t,f,c,bg,_,_=Q.lc(fn,ra,de,cad=10);m=np.median(bg);k=bg<m+4*1.48*np.median(abs(bg-m));LC.append((int(re.findall(r'-(\d+)\.',fn)[0]),t[k],f[k]))
s=A.s=A.S(t0);js=A.HERE+'solutions.json';ALL=json.load(open(js));keep=[];O=[]
for c,x in ALL[str(t0)]:
    W=A.path(np.array(x),2018,2027);T,D=W[1];num=den=0;n=0;mx=0
    for sec,t,f in LC:
        for tc,d in zip(T,D):
            if d<5e-4 or not t[0]<tc<t[-1]: continue
            u=t-tc;i=abs(u)<.017;o=(abs(u)>.06)&(abs(u)<.2)
            near=min(abs(W[0][0]-tc))
            if i.sum()<3 or (o&(u<0)).sum()<4 or (o&(u>0)).sum()<4 or near<.3: continue
            p=np.polyfit(u[o],f[o],1);r=f/np.polyval(p,u);e=np.std(r[o])/i.sum()**.5+3e-4;y=1-r[i].mean();w=(.6*d/e)**2;num+=w*y/(.6*d);den+=w;n+=1;mx=max(mx,d)
    a,ea=(num/den,den**-.5) if n else (np.nan,np.nan);ok=not (n and 1-a>4*ea and den>20);keep+= [[c,x]] if ok else [];O.append(f'reading {c:.0f}, lean {A.lean(np.array(x)):.0f}: {n} second eclipses due under TESS, to {1e3*mx:.0f} ppt; seen over foretold {a:.2f} +- {ea:.2f} -> '+('kept' if ok else 'denied'));print(O[-1],flush=True)
open(A.HERE+'second-check-output.txt','w').write('\n'.join(O)+'\n');ALL[str(t0)]=keep;json.dump(ALL,open(js,'w'),indent=0)
