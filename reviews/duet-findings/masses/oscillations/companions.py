"""The companions' sizes: the giant's radius from its oscillations times the square root of the depth with which the companion crosses it.
Each eclipse is measured in every sector that holds it and light on both sides (a straight line through 0.6-1.7 eclipse lengths from the middle; the depth is the median of the middle 40%), the crossing is the deeper of a row's two eclipses (a cool dwarf's own light is lost with under half the depth) unless Gaia DR4's omega says otherwise (lengths.py),
and limb darkening (0.45, 0.20) is taken at the impact parameter the eclipse's length asks for: lengths.py's where DR4 gives omega, the heartbeat's place on the orbit where there is one (heartbeats.py), otherwise over every omega the eccentricity (and the second eclipse's phase, where there is one) allows.  'flat' is the depth at 0.2-0.3 lengths over the middle's: a grazing eclipse has it under about 0.85 and gives a lower limit.  The dwarfs' line: R = 0.0282 + 0.935 M (Schweitzer et al. 2019).
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/companions.py > reviews/duet-findings/masses/oscillations/companions-output.txt   (writes companions.csv)"""
import os,numpy as np,pandas as pd,osc
H=osc.H;D=osc.lights('giants');w=pd.read_csv(H+'/weighed.csv');g=pd.read_csv(H+'/giants.csv').set_index('row_id');L=[l.split() for l in open(H+'/lengths-output.txt')][2:];side={l[0]:' '.join(l[4:-6]) if l[1]!='hump' else ' '.join(l[5:-6]) for l in L};rat={l[0]:float(l[-3]) for l in L}
PS={'R4123':.6401,'R3756':.5000,'R3762':.5,'R4078':.5,'R3947':.514}   # second eclipses seen in the folded light, tabled without a phase; refined below
u=(.45,.20);mean=1-u[0]/3-u[1]/6;I=lambda b:(1-u[0]*(1-np.sqrt(1-b*b))-u[1]*(1-np.sqrt(1-b*b))**2)/mean
_h=pd.read_csv(H+'/heartbeats.csv');_h=_h[(_h.predicted_ptp_ppt>1.2)&(_h.nu_DR4.isna())];HB=dict(zip(_h.row,_h.nu_ecl))
def limb(r,dur,ps,rng=np.random.default_rng(4)):      # mean brightness of the giant under the companion, and the median impact parameter
    a=4.208*(r.M+r.M2)**(1/3)*r.P**(2/3);x=(r.R+r.M2**.9)/a
    if r.row_id in HB: sw=np.array([r.e*np.cos(np.radians(HB[r.row_id]))])      # distance at the eclipse from the heartbeat's shape
    elif ps==ps: c=np.clip(np.pi/2*((ps+.5)%1-.5+(.5 if ps<.5 else -.5)),-r.e,r.e);sw=np.sqrt(max(r.e**2-c*c,0))*np.array([1,-1])
    else: sw=r.e*np.sin(rng.uniform(0,2*np.pi,400))
    T=r.P*24/np.pi*np.arcsin(np.clip(x*(1+sw)/(1-r.e**2),0,1))*np.sqrt(1-r.e**2)/(1+sw);q=dur/T;b=np.sqrt(np.clip(1-q*q,0,1))*(1+r.M2**.9/r.R);v=q<1.15
    b=np.clip(b[v] if v.any() else np.array([0.]),0,.97);return I(b).mean(),np.median(b)
def one(tic,P,T0,ph,dur):
    o=[]
    for s,cam,dt,t,f in D[tic]:
        x=((t-T0)/P-ph+.5)%1-.5;x=x*P*24/dur;f=f.astype(float);k=np.abs(x)<1.7
        if k.sum()<20: continue
        b=k&(np.abs(x)>.6);l,r,c=(b&(x<0)).sum(),(b&(x>0)).sum(),(np.abs(x)<.2).sum();h=.35*dur*3600/dt
        if min(l,r)<h or c<.2*dur*3600/dt: continue
        q=np.polyfit(x[b],f[b],1);z=f/np.polyval(q,x)-1;q=np.polyfit(x[b][np.abs(z[b])<4*np.std(z[b])],f[b][np.abs(z[b])<4*np.std(z[b])],1);z=f/np.polyval(q,x)-1;d=-np.median(z[np.abs(x)<.2])*1e3;e=-np.median(z[(np.abs(x)>.2)&(np.abs(x)<.3)])*1e3;o.append((s,d,e/d))
    return o
def centre(tic,P,T0,ph,dur):      # deepest place within 4% of the phase asked for
    best=(0,ph)
    for q in np.arange(ph-.04,ph+.041,.15*dur/24/P):
        o=one(tic,P,T0,q,dur)
        if o: best=max(best,(np.median([v[1] for v in o]),q))
    return best[1]
R=[]
for r in w[w.M2.notna()&(w.grade!='hump only')&~w.row_id.isin(['R738'])].itertuples():
    q=g.loc[r.row_id]
    if q['T0']!=q['T0']: continue
    E={'tabled':one(r.tic,q.P,q['T0'],0.,q.dur)};p=q.ps if q.ps==q.ps else PS.get(r.row_id,np.nan)
    if p==p: p=centre(r.tic,q.P,q['T0'],p,q.dur);E['second']=one(r.tic,q.P,q['T0'],p,q.dur)
    m={k:(np.median([x[1] for x in v]),np.std([x[1] for x in v])/max(len(v)-1,1)**.5 if len(v)>1 else np.nan,np.median([x[2] for x in v]),len(v)) for k,v in E.items() if v}
    if not m: continue
    s=side.get(r.row_id);k=('tabled' if s=='in front' else 'second' if s=='behind' and 'second' in m else None) if s else max(m,key=lambda k:m[k][0])
    if s=='behind' and k is None: k0='tabled';note='only the companion\'s own eclipse measured'
    else: k0=k;note=''
    if k0 not in m: continue
    d,e,fl,n=m[k0];known=r.row_id in rat and s=='in front';b=min(np.sqrt(max(0,1-min(rat[r.row_id],1)**2))*(1+r.M2**.9/r.R),.97) if known else None
    F,b=(I(b),b) if known else limb(r,q.dur,p);k2=np.sqrt(d/1e3/F);er=np.sqrt((r.R_err/r.R)**2+.03**2+((e/d/2)**2 if e==e else .05**2));o=[v[0] for kk,v in m.items() if kk!=k0]
    R.append(dict(row_id=r.row_id,grade=r.grade,M2=r.M2,M2_err=r.M2_err,depth=d,depth_err=e,flat=fl,eclipses=n,other_depth=o[0] if o else np.nan,side=s or 'by depth',b=b,R2=r.R*k2,R2_err=r.R*k2*er,line=.0282+.935*r.M2,note=note))
c=pd.DataFrame(R).sort_values('M2').round(3);c['over_line']=(c.R2/c.line).round(2);c.to_csv(H+'/companions.csv',index=False);print(c.to_string(index=False))
j=c[(c.M2<.7)&(c.note=='')];f=j[j.flat>.85];x=f.R2/f.line;print('\nunder 0.7 Msun: %d, flat-bottomed %d: R2 over the dwarfs\' line, median %.3f, scatter %.3f (expected %.3f)'%(len(j),len(f),x.median(),1.4826*(x-x.median()).abs().median(),np.median(np.hypot(f.R2_err/f.R2,.93*f.M2_err/f.M2))));f=f[f.b<.8];x=f.R2/f.line;print('of them, crossing inside b = 0.8: %d, median %.3f, scatter %.3f'%(len(f),x.median(),1.4826*(x-x.median()).abs().median()))
