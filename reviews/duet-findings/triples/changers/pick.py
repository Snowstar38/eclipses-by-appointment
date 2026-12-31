"""Stars whose lost light moves by a quarter or more between two sectors, in both apertures, and whether a loose period explains it (the eclipse is there, at another phase).
python3 pick.py a|b   -> picks-a.csv, vetted-a.csv in the cache (20 s)"""
import os,sys,numpy as np,pandas as pd,depth as D
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-changers/');os.makedirs(C,exist_ok=True)
q=pd.read_csv(C+'rows.csv').set_index('row_id')
d=pd.concat([pd.read_csv(f'{C}depths-{w}.csv') for w in sys.argv[1:]]);d=d[(d.n>0)&(d.d1>-500)&(d.f1>0)&(d.f2>0)&(d.e1<1e3)]
F=9.
for k in '12': d['L'+k]=d['d'+k]*d['f'+k]/1e3;d['E'+k]=d['e'+k]*d['f'+k]/1e3
O=[]
for r,g in d.groupby('row_id'):
    g=g.sort_values('sector')
    if len(g)<2: continue
    M=np.median(g.L1.nlargest(2));M2=np.median(g.L2.nlargest(2));S=[]
    for k,m in(('1',M),('2',M2)):
        L=g['L'+k].values;e=np.hypot(g['E'+k].values,.09*np.abs(L)+.03*max(m,0));i,j=np.triu_indices(len(L),1);z=(L[i]-L[j])/np.hypot(e[i],e[j]);x=np.abs(L[i]-L[j])/np.maximum(np.maximum(L[i],L[j]),1e-9);b=np.argmax(np.abs(z));S+=[abs(z[b]),x[b],np.sign(-z[b])]
    O.append((r,q.Puse[r],q.gaia_g_mag[r],q.gaia_orbit_period_d[r],q.gaia_orbit_type[r],q.confidence[r][0],q.dep[r],len(g),g.t.max()-g.t.min(),g.d1.median(),(g.L1/g.E1).max(),*S,' '.join(f'{int(s)}:{a:.0f}/{b:.0f}' for s,a,b in zip(g.sector,100*g.L1/M,100*g.L2/M2)),' '.join(f'{v:.0f}' for v in g.d1),' '.join(f'{v:.0f}' for v in g.sh1)))
r=pd.DataFrame(O,columns='row P G Pg type c dcat n span d1 snr z1 x1 s1 z2 x2 s2 series ppt shift'.split());r.to_csv(C+f'picks-{sys.argv[1]}.csv',index=False)
ok=r[(r.snr>8)&(r.span>300)];print(len(r),'stars,',len(ok),'clear;  change of 2-sector ratio (robust width):',round(1.48*np.median(abs(ok.x1-0)),3))
x=ok[(ok.z1>3)&(ok.z2>2.5)&(ok.x1>.25)&(ok.x2>.2)&(ok.s1==ok.s2)].sort_values('z1',ascending=False);print(len(x))
x=x.set_index('row')
A={}
for w in sys.argv[1:]: A.update(D.load(f'{C}lc/*-{w}.npz'))
O=[]
for k in x.index:
    q=D.q.loc[k];P,T0=q.Puse,q['T0'];T=q['T14'] if q['T14']==q['T14'] else 2.4*P**.33;h=float(np.clip(T/48,.015,min(.12*P,1.2)));v=[]
    for s,t,z in sorted(A[k],key=lambda a:a[0]):
        t,z=D.clean(t,z)
        if len(t)<150: continue
        m=np.median(z[0]);f=z[0]/m
        near=D.meas(t,f,P,T0,h,min(.12*P,max(.1,1.5*h)));best=(-9,0,0,9)
        for p in P*(1+np.linspace(-3,3,7)*h/27): 
            c=t[len(t)//2];n=round((c-T0)/P);b=D.meas(t,f,p,T0+n*P,h,.5*P)
            if b[0]>best[0]: best=b
        v.append((s,near[0]*m,best[0]*m,best[1]/P,near[3]*m,near[2]))
    if len(v)<2: continue
    M=max(a[1] for a in v if a[5]>0);lo=min((a for a in v if a[5]>0),key=lambda a:a[1]);rec=lo[2]/M
    O.append((k,q.Puse,q.gaia_g_mag,x.Pg[k],q.confidence[0],round(x.d1[k],1),round(x.span[k]),round(lo[1]/M,2),round(rec,2),round(lo[3],2),'clock?' if rec>.7 and abs(lo[3])>.02 and lo[2]>1.4*lo[1] else ('S2/odd' if rec>.5 and lo[2]>1.3*lo[1] else 'fades'),' '.join(f'{a[0]}:{100*a[1]/M:.0f}({100*a[2]/M:.0f}@{a[3]:+.2f})' for a in v)))
o=pd.DataFrame(O,columns='row P G Pg c d1 span low any ph verdict series'.split());o.to_csv(C+f'vetted-{sys.argv[1]}.csv',index=False);print(o.verdict.value_counts().to_dict())
