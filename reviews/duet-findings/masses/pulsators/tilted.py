"""Tidally tilted pulsations: pairs of frequencies a whole number of orbital frequencies apart whose phases stay locked to the orbit. For every pulsating host under 13 d (pulsators.csv), all QLP sectors
to 98 at 10 min or faster, prepared by search.py: up to 12 peaks a sector, those that recur kept; each pair within 0.03 c/d of n f_orb (n 1-4) is refitted at exactly that spacing in every sector, and the
phase difference read at the primary conjunction. A pair split by rotation, or two unrelated modes, drifts from sector to sector; a mode carried round by the orbit does not, and its phase difference is 0 (loudest at the
eclipses) or 180 deg (loudest at quadrature). Then the pulsation's amplitude and phase through the orbit for the locked pairs (mean frequency held, other peaks taken out, 16 bins).
Writes tilted-pairs.csv, tilted-curves.csv, tilted.svg.   Run from the repository root:  python3 reviews/duet-findings/masses/pulsators/tilted.py > reviews/duet-findings/masses/pulsators/tilted-output.txt   (network; 1 min)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,numpy as np,pandas as pd,search as S
H=S.H;W=S.W;rows=[r for r in pd.read_csv(os.path.join(H,'pulsators.csv')).query('n_good>0 and P<13').row_id if r in W.index or r in S.C.index]
def eph(r): s=S.C if r in S.C.index else W;return float(s.P[r]),float(s['T0'][r])
def sectors(r): _,_,_,s,*_=S.S2P(0,float(S.T.ra_deg[r]),float(S.T.dec_deg[r]));return [int(x) for x in s if x<=98 and x!=80]
def lsq(t,y,fs):
    X=np.column_stack([g(2*np.pi*f*t) for f in fs for g in(np.sin,np.cos)]+[np.ones(len(t))]);c=np.linalg.lstsq(X,y,rcond=None)[0];return c[:-1:2]+1j*c[1:-1:2],y-X@c
def peaks(t,y,fm,n=12):
    y=y.copy();F=[]
    for _ in range(n):
        f,a=S.spec(t,y,fm);j=a.argmax();sn=S.sn(f,a,j)
        if sn<4.5: break
        z=np.polyfit(f[max(j-1,0):j+2],a[max(j-1,0):j+2],2);F.append((-z[1]/2/z[0] if z[0]<0 else f[j],a[j],sn));y=lsq(t,y,[F[-1][0]])[1]
    return F
def light(r):
    T0=eph(r)[1];L=[(s,S.load(r,s)) for s in sectors(r)];return [(s,x[0]-T0,x[1],x[2]) for s,x in L if x and x[2]<.03]
def pairs(r):
    P,_=eph(r);fo=1/P;L=light(r);K=sorted([(*k,s) for s,t,y,dt in L for k in peaks(t,y,min(100.,.46/dt))],key=lambda x:-x[2]);U=[]
    for f0,am,sn,s in K:
        m=[u for u in U if abs(u[0]-f0)<.035]
        if m: m[0][1]+=1
        else: U.append([f0,1])
    U=[u[0] for u in U if len(L)<3 or u[1]>=max(2,.3*len(L))][:16];out=[]
    for u in U:
        for v in U:
            for n in(1,2,3,4):
                if abs(v-u-n*fo)>.03: continue
                R=[]
                for s,t,y,dt in L:
                    if .475/dt<v: continue
                    b=1/np.ptp(t);h=n*fo/2;ot=[k for k in U if abs(k-u)>.035 and abs(k-v)>.035 and k<.5/dt];y1=lsq(t,y,ot)[1] if ot else y
                    m=(u+v)/2+max(((abs(lsq(t,y1,[(u+v)/2-h+e,(u+v)/2+h+e])[0])**2).sum(),e) for e in np.linspace(-.7,.7,29)*b)[1]
                    c,res=lsq(t,y,[m-h,m+h]+[k for k in ot if min(abs(k-m+h),abs(k-m-h))>.9*b]);sg=1.4826*np.median(np.abs(res))*np.sqrt(2/len(t))
                    if min(abs(c[0]),abs(c[1]))>3*sg: R.append((s,t.mean(),np.angle(c[1]/c[0]),np.hypot(sg/abs(c[0]),sg/abs(c[1])),abs(c[0]),abs(c[1])))
                if len(R)<2: continue
                s,tm,psi,e,a1,a2=map(np.array,zip(*R));m=np.angle((np.exp(1j*psi)/e**2).sum());d=np.angle(np.exp(1j*(psi-m)));w=1/np.hypot(e,.05)**2;X=np.c_[np.ones(len(tm)),tm-tm.mean()];C=np.linalg.inv(X.T@(X*w[:,None]));k=C@(X.T@(w*d));q=((d-X@k)**2*w).sum()/max(len(tm)-2,1)
                out.append(dict(row_id=r,tic=int(S.T.tic[r]),P=P,f1=u,f2=v,n=n,A1=np.median(a1),A2=np.median(a2),n_sec=len(R),span_d=np.ptp(tm),phase_deg=np.degrees(m),scatter_deg=np.degrees(np.sqrt((d**2).mean())),drift_cd=k[1]/2/np.pi if len(R)>2 else np.nan,drift_err=np.sqrt(C[1,1]*max(q,1))/2/np.pi if len(R)>2 else np.nan,sectors=' '.join(f'{int(i)}:{np.degrees(p):+.0f}' for i,p in zip(s,psi))))
    return out
def curve(a,nb=16):
    r,u,v=a;P,_=eph(r);fo=1/P;Z=np.zeros(nb,complex);Q=np.zeros(nb)
    for s,t,y,dt in light(r):
        if .475/dt<v: continue
        b=1/np.ptp(t);h=round((v-u)/fo)*fo/2;ot=[k[0] for k in peaks(t,y,min(100.,.46/dt),14) if min(abs(k[0]-u),abs(k[0]-v))>.9*b];y1=lsq(t,y,ot)[1] if ot else y
        m=(u+v)/2+max(((abs(lsq(t,y1,[(u+v)/2-h+e,(u+v)/2+h+e])[0])**2).sum(),e) for e in np.linspace(-.7,.7,57)*b)[1];c,res=lsq(t,y,[m-h,m+h]+ot)
        y2=y-sum(k.real*np.sin(2*np.pi*f*t)+k.imag*np.cos(2*np.pi*f*t) for k,f in zip(c[2:],ot));rot=np.exp(-1j*np.angle(c[0]+c[1]));i=((t/P)%1*nb).astype(int)
        for k in range(nb):
            g=i==k
            if g.sum()>=25: sg=np.std(res[g])*np.sqrt(2/g.sum());Z[k]+=lsq(t[g],y2[g],[m])[0][0]*rot/sg**2;Q[k]+=1/sg**2
    with np.errstate(all='ignore'): return pd.DataFrame(dict(row_id=r,f1=round(u,4),f2=round(v,4),phase=(np.arange(nb)+.5)/nb,amp_ppt=abs(Z/Q),err=Q**-.5,pulsation_phase_deg=np.degrees(np.angle(Z/Q))))[Q>0]
if __name__=='__main__':
    with S.ThreadPoolExecutor(60) as p: list(p.map(lambda a:S.qlp.get(*a),[(int(S.T.tic[r]),s) for r in rows for s in sectors(r)]))
    with S.Pool(4) as p:
        z=pd.DataFrame([o for L in p.imap(pairs,rows) for o in L]);D=pd.read_csv(os.path.join(H,'..','donors','donors.csv')).set_index('row_id').cls;z['companion']=[D.get(r,'') for r in z.row_id]
        z['locked']=(z.scatter_deg<20)&(abs(np.sin(np.radians(z.phase_deg)))<.3)&(z.n==2)&(z.row_id!='R907');z.round(6).to_csv(os.path.join(H,'tilted-pairs.csv'),index=False,lineterminator='\n')
        k=z[z.locked];c=pd.concat(p.map(curve,list(zip(k.row_id,k.f1,k.f2))));c.round(4).to_csv(os.path.join(H,'tilted-curves.csv'),index=False,lineterminator='\n')
    print(f'{len(rows)} pulsating hosts; {len(z)} pairs a whole number of orbital frequencies apart (within 0.03 c/d) in {z.row_id.nunique()} of them');pd.set_option('display.width',250)
    print('\nlocked (n = 2, phase within 17 deg of 0 or 180, scatter under 20 deg):');print(k[['row_id','tic','P','companion','f1','f2','A1','A2','n_sec','span_d','phase_deg','scatter_deg','drift_cd','drift_err']].round({'P':4,'f1':3,'f2':3,'A1':2,'A2':2,'span_d':0,'phase_deg':0,'scatter_deg':0,'drift_cd':6,'drift_err':6}).to_string(index=False))
    o=z[~z.locked];print('\nthe rest (R907 is a 0.75-d pair whose lines sit 0.19 c/d either side of the orbit\'s harmonics, not pulsations):');print(o[['row_id','P','f1','f2','n','n_sec','phase_deg','scatter_deg']].round(3).to_string(index=False))
    print('\nsectors of the locked pairs, phase difference in degrees');[print(' ',r.row_id,round(r.f1,2),round(r.f2,2),'|',r.sectors) for r in k.itertuples()]
