"""two-orbits.png: clocks of three triples and three quadruples on Gaia's second orbit.   python3 .../figure.py"""
import pickle,numpy as np,pandas as pd,clocks as C,weigh as Wg,quadruples as U,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
Q=C.Q;plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#888','xtick.color':'#555','ytick.color':'#555'})
d=pd.read_csv(C.H+'times.csv.gz');w=pd.read_csv(C.H+'weigh.csv').set_index('tic');x=C.rows().set_index('tic',drop=False);J=pickle.load(open(C.W+'quad.pkl','rb'));f,A=plt.subplots(2,3,figsize=(12,6.6));BL,OR='#2a6fbb','#d1602a'
for a,t in zip(A[0],(418292424,199978284,1201430)):
    r=x.loc[t].to_dict();r['Mp']=w.Mpair[t];s=Wg.Star(r,d[d.tic==t]);z=s.flat();p=z.x;q=s.q*(1+p[4]*s.sK/s.K);y=s.model(p,q,0,0);c,rr,_=Q.rob(s.Z,s.t-y,s.e,12);o=(s.t-s.Z@c)*1440;P=s.P+p[0]*s.sP;T=s.T;ph=((s.t-T)/P)%1
    k=s.e<np.percentile(s.e,85);a.plot(ph[k],o[k],'.',ms=4,color=BL,alpha=.6);t0=s.t;g=np.linspace(0,1,300);n0=np.round((np.median(t0)-T)/P);s.t=T+(n0+g)*P;m=s.model(p,q,0,0)*1440;s.t=t0;a.plot(g,m-np.interp(ph,g,m).mean()+o.mean(),color='#333',lw=1.2);a.set_title(f'TIC {t}: {r["P1"]:.2f} d in {P:.0f} d',loc='left');a.set_ylabel('eclipses late (min)')
for a,t in zip(A[1],(192008625,434452777,167800999)):
    j,O,P=J[t];tb=O[:,1];y=lambda q:C.orbit(q,j['P2'],j['T2'],j['e2'],np.radians(j['w2']),j['K2'])*1440
    c=j['line'];o=(tb-j['t0']-(c[0]+c[1]*j['n']))*1440;ph=((tb-j['T2'])/j['P2'])%1;g=np.linspace(0,1,300);gy=y(j['T2']+g*j['P2']);a.errorbar(ph,o,yerr=O[:,2]*1440,fmt='o',ms=4,color=OR,lw=1);a.plot(g,-j['ratio']*gy,color=OR,lw=1.3);a.plot(g,gy,color=BL,lw=1.3);a.text(.98,.97,'hidden pair',color=OR,transform=a.transAxes,ha='right',va='top');a.text(.98,.90,'bright pair',color=BL,transform=a.transAxes,ha='right',va='top')
    if (d.tic==t).any():
        r=x.loc[t].to_dict();n,tA,eA,Z=C.data(d[d.tic==t]);pl=Wg.pull(tA,j['P2'],j['T2'],j['e2'],np.radians(j['w2']),r['P1'],0,0)/(1+j['ratio']);yA=y(tA)/1440+pl;c,rr,_=Q.rob(Z,tA-yA,eA,12);a.errorbar(((tA-j['T2'])/j['P2'])%1,(tA-Z@c-pl)*1440,yerr=eA*1440,fmt='s',ms=3.5,color=BL,lw=1)
    B={192008625:.29414,434452777:.89984,167800999:.79276}[t];a.set_title(f'TIC {t}: {x.period[t] if t in x.index else 32.518:.2f} d and {B:.3f} d in {j["P2"]:.0f} d',loc='left');a.set_ylabel('late (min)');a.set_xlabel('turns of Gaia\'s second orbit');m=max(abs(gy).max()*max(j['ratio'],1)*1.35,8);a.set_ylim(-m,m)
plt.tight_layout();plt.savefig(C.H+'two-orbits.png',dpi=110)
