"""The periods of ../../edge-on/eclipsers.csv asked of the raw light: is there an eclipse in every window they name, and none elsewhere? -> clocks.csv.   python3 clocks.py   (after dips.py on rows-blind.csv)"""
from passes import *
B_=pd.concat([pd.read_csv(C+x) for x in('blind.csv','blind1.csv')]);B_=B_[(B_.sign==1)&(np.hypot(B_.dx,B_.dy)<.8)&(B_.near<8)&(B_.bgppt.abs()<.4*B_.ppt)]
def star(r):
    if not q.known_period[r]: return None
    P,T=q.Puse[r],q['T0'][r];S=series(r)
    if not S: return None
    w=min(max(q['T14'][r] if q['T14'][r]==q['T14'][r] else 5,2.5),20);d0=q.dep[r];T0,T1=min(v[0][0] for v in S.values()),max(v[0][-1] for v in S.values());M=[]
    for n in range(int((T0-T)/P)-1,int((T1-T)/P)+2):
        m=[z for z in(depth(S,T+n*P+x,w) for x in(-.1,-.05,0,.05,.1)) if z]
        if m: M.append(max(m,key=lambda z:z[1]))
    v=np.array([m[1] for m in M]);e=np.array([m[2] for m in M]);b=B_[(B_.row==r)&(B_.sn>15)]
    ph=((b.t-T)/P+.5)%1-.5;off=b[(abs(ph)*P>max(.3,w/24*.7))&(b.ppt>.12*d0)]
    k=[];
    for x in ((off.t-T)/P)%1:
        if not any(abs(((x-y)+.5)%1-.5)*P<.35 for y in k): k.append(x)
    ref=np.median(v[v>.4*np.max(v)]) if len(v) and v.max()>0 else np.nan
    return r,P,q.gaia_orbit_period_d[r],q.gaia_g_mag[r],d0,len(v),int((v>.35*ref).sum()),int(((v<.15*ref)&(e<.12*ref)).sum()),round(ref,1),len(off),len(k),' '.join('%.3f'%x for x in k[:6])
if __name__=='__main__':
    with ProcessPoolExecutor(4) as p: Z=[z for z in p.map(star,list(q.index),chunksize=8) if z]
    d=pd.DataFrame(Z,columns='row P Pg G depth windows hit empty seen_ppt others other_phases phases'.split());d.to_csv(C+'clocks.csv',index=False);pd.set_option('display.width',220);pd.set_option('display.max_rows',500)
    print(len(d),'stars;',d.windows.sum(),'windows;',d.hit.sum(),'hit;',d['empty'].sum(),'empty in',(d['empty']>0).sum());x=d[(d['empty']>0)|(d.other_phases>1)];print(x.sort_values('G').to_string(index=False))
