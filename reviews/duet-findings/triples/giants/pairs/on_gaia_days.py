"""The light of giants with a close pair on the days when Gaia's orbit puts the pair in front or behind: the best level drop near each date.
LIGHT=cache/ python3 on_gaia_days.py pairs.csv out.csv     (pairs.csv: gaia_dr4, pair_d; the cache's rows.csv holds the orbits, see pick.py)"""
import os,sys,json,numpy as np,pandas as pd,inner as I
from multiprocessing import Pool
C=I.C;q=pd.read_csv(C+'rows.csv').drop_duplicates('row_id').set_index('row_id');pr=pd.read_csv(sys.argv[1],dtype={'gaia_dr4':str}).set_index('gaia_dr4').pair_d;q=q[[r[1:] in pr.index for r in q.index]];q['f']=1.0361e-7*q.k1**3*q.period*(1-q.eccentricity**2)**1.5
m=pd.DataFrame(dict(P_fit=q.period,pair_d=[pr[r[1:]] for r in q.index],pair_msun=np.maximum(q.f,.1)*1.8**2,giant_msun=np.maximum(q.f,.1)*1.8**2*.8))
PL={};
for _ in(0,):
    for pl,l in(('plan.json','lc'),('plan1.json','lc1')):
        for j in json.load(open(C+pl)): PL.setdefault(j[0],[]).append(C+l+'/%d-%d-%d.npz'%tuple(j[3:6]))
Pn=[]
for r in m.index:
    o=q.loc[r];P=m.P_fit[r];e=o.eccentricity;w=np.radians(o.arg_periastron);lam=w-2*np.pi*o.t_periastron/o.period
    def tc(nu0):
        nu=nu0-w;E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));M=E-e*np.sin(E);return 936.875+(M-(lam-w))*P/2/np.pi
    Mt=m.pair_msun[r]+m.giant_msun[r];A=4.2083*P**(2/3)*Mt**(1/3);ap=4.2083*m.pair_d[r]**(2/3)*m.pair_msun[r]**(1/3)
    sg=P/2/np.pi*1.5*max(o.k1_error/o.k1,.003)
    for nm,nu0 in(('pair in front',np.pi/2),('pair behind',-np.pi/2)):
        t=tc(nu0);t=t-np.floor((t-1300)/P)*P;rd=A*(1-e*e)/(1+e*np.sin(np.pi/2 if nu0>0 else -np.pi/2)*0+e*np.cos(nu0-w));v=2*np.pi*A/P*np.sqrt(1+e*e+2*e*np.cos(nu0-w))/np.sqrt(1-e*e);dur=2*(o.R+ap/2)/v
        seen=[]
        for k in range(200):
            tt=t+k*P
            if tt>4400: break
            for fn in PL[r]:
                Z=np.load(fn)
                T=Z['t']
                if abs(T-tt).min()<1.2*(sg+dur/2): seen.append((tt,fn));break
        for tt,fn in seen: Pn.append((r,nm,tt,fn,dur,sg))
S=[]
def scr(x):
    r,nm,tt,fn,dur,sg=x;Z=np.load(fn);f=Z[r].astype(float);a,b,bg,g=I.light(f,Z[r+'|xy']);T=Z['t'];a=a/np.median(a);P=m.pair_d[r];k=((T/P/2)%1*30).astype(int);z=I.hp(T,a);pr=np.array([np.median(z[k==j]) if (k==j).any() else 0 for j in range(30)]);a=a-pr[k];ok=bg/np.median(f.sum((0,1)))<9;best=(0,)
    for c in np.arange(tt-sg-.3,tt+sg+.31,.1):
        for d in dur*np.array([.5,.8,1.1]):
            i=abs(T-c)<d/2;l=(T<c-d*.65)&(T>c-d*.65-max(d,1));rr=(T>c+d*.65)&(T<c+d*.65+max(d,1))
            if i.sum()<8 or l.sum()<12 or rr.sum()<12: continue
            dp=min(np.median(a[l]),np.median(a[rr]))-np.median(a[i]);e=np.hypot(I.mad(a[i]),1e-4)*.35+abs(np.median(a[l])-np.median(a[rr]))*.5
            if dp/e>best[0]: best=(dp/e,dp*1e3,c,d)
    return (r,nm,tt,fn)+best if len(best)>1 else None
Pn=[x for x in Pn if m.P_fit[x[0]]>20]
with Pool(4) as p: S=[x for x in p.map(scr,Pn,chunksize=8) if x]
S=pd.DataFrame(S,columns='row side tt fn sn ppt c d'.split());S['P']=S.row.map(m.P_fit);S['pair']=S.row.map(m.pair_d);S['G']=S.row.map(q.g);S['sector']=S.fn.str.split('/').str[-1].str.split('-').str[0];print(len(Pn),len(S));S.drop(columns='fn').round(4).to_csv(sys.argv[2],index=False)
