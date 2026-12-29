"""The wider orbits: every eclipsing star with a Gaia velocity or edge-on sky orbit at the eclipse period that sample.csv does not hold, and those it holds over 10 d (it read only their last sectors), for eclipse_fit.py.
Catalogue rows take K1 from the release; the uncatalogued stars of edge-on/eclipsers.csv take it from the size of Gaia's orbit on the sky, K1 = 2 pi a1 sin i / (P sqrt(1-e^2)),
which m1 and m2_dark there encode. Kept: depth under 25%, second eclipse under 0.35 of it, and the eclipse at the conjunction where the companion is in front.
Writes wide-sample.csv.   python3 reviews/duet-findings/masses/companions/wide_sample.py   (1 min; needs tess-point)"""
import os,glob,subprocess,warnings,numpy as np,pandas as pd
from tess_stars2px import tess_stars2px_function_entry as TP
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';F=H+'../../';RT=F+'../../';N=lambda x:pd.to_numeric(x,errors='coerce');REF=936.875
def conj(P,e,w,Tp):      # BTJD of the companion in front (A) and behind (B); w of the star Gaia measures, degrees
    o=[]
    for nu in(np.pi/2-np.radians(w),-np.pi/2-np.radians(w)):
        E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));o.append(Tp+REF+P*(E-e*np.sin(E))/2/np.pi)
    return o
C=['period','eccentricity','eccentricity_error','arg_periastron','arg_periastron_error','t_periastron','inclination','semi_amplitude_primary','semi_amplitude_primary_error','semi_major_axis','semi_major_axis_error','parallax','significance'];A=[]
for f in subprocess.run(['git','-C',RT,'ls-files','*.csv'],capture_output=True,text=True).stdout.split('\n'):
    p=RT+f
    if '/companions/' in f or not os.path.isfile(p): continue
    try: h=pd.read_csv(p,nrows=0).columns
    except Exception: continue
    if not {'arg_periastron','eccentricity','period','t_periastron','source_id'}<=set(h): continue
    d=pd.read_csv(p,low_memory=False);A.append(pd.DataFrame({c:N(d[c]) if c in d else np.nan for c in C}).assign(source_id=N(d.source_id).astype('Int64'),src=f))
A=pd.concat(A,ignore_index=True);A=A[A.arg_periastron.notna()&(A.period>0)&A.source_id.notna()]
t=pd.read_csv(RT+'catalogue/systems-table.csv',low_memory=False);old=pd.read_csv(H+'sample.csv');old=set(old[old.eclipse_period_d<10].row_id)
for c in('primary_depth_ppt','secondary_depth_ppt','gaia_K1_kms','gaia_orbit_period_d','eclipse_period_d','gaia_eccentricity','gaia_g_mag','primary_duration_h','tic','tess_mag'): t[c]=N(t[c])
s=t[t.gaia_K1_kms.notna()&t.gaia_orbit_type.astype(str).str.contains('SB1')&(abs(t.gaia_orbit_period_d/t.eclipse_period_d-1)<.01)&(t.primary_depth_ppt<250)&(t.secondary_depth_ppt.fillna(0)<.35*t.primary_depth_ppt)&~t.row_id.isin(old)]
E={}
for f in sorted(glob.glob(RT+'reviews/2026-12-*/host-stars.csv')):
    d=pd.read_csv(f,low_memory=False)
    for r in d.itertuples(): E[int(r.tic)]=(N(r.epoch_btjd),N(r.period_days),N(getattr(r,'duration_h',np.nan)))
j=pd.read_csv(F+'masses/inverted/sides.csv').set_index('row_id')      # epochs of the older rows
R=[]
for r in s.itertuples():
    q=A[A.source_id==int(r.gaia_dr3_source_id)];q=q[abs(q.period/r.eclipse_period_d-1)<.01]
    if not len(q) or (int(r.tic) not in E and r.row_id not in j.index): continue
    if int(r.tic) not in E: E[int(r.tic)]=(j['T0'][r.row_id],j.P[r.row_id],r.primary_duration_h)
    q=q.assign(z=q.semi_amplitude_primary_error.notna()*2+q.eccentricity_error.notna()+3*(abs(q.eccentricity-r.gaia_eccentricity)<.0006)).sort_values('z',ascending=False,kind='stable').iloc[0]
    T0,P,dur=E[int(r.tic)];a,b=conj(q.period,q.eccentricity,q.arg_periastron,q.t_periastron);K=q.semi_amplitude_primary if q.semi_amplitude_primary==q.semi_amplitude_primary else r.gaia_K1_kms
    a1=q.semi_major_axis/q.parallax;Ka=29.7847*a1*np.sin(np.radians(q.inclination))/(q.period/365.25)/np.sqrt(1-q.eccentricity**2) if q.semi_major_axis==q.semi_major_axis else np.nan
    R.append(dict(row_id=r.row_id,tic=int(r.tic),sid=int(r.gaia_dr3_source_id),ra=r.ra_deg,dec=r.dec_deg,g=r.gaia_g_mag,Tmag=r.tess_mag,P=P,T0=T0,dur=dur if dur==dur else r.primary_duration_h,d1=r.primary_depth_ppt/1e3,d2=N(r.secondary_depth_ppt)/1e3,e=q.eccentricity,e_err=q.eccentricity_error,w=q.arg_periastron,w_err=q.arg_periastron_error,K=K,K_err=q.semi_amplitude_primary_error,K_sky=Ka,sky_err=q.semi_major_axis_error/q.semi_major_axis,type=r.gaia_orbit_type,ca=a,cb=b))
x=pd.read_csv(F+'edge-on/eclipsers.csv',dtype={'gaia_dr4':str});o=pd.read_csv(F+'edge-on/unseen/orbits.csv.gz',dtype={'source_id':str}).drop_duplicates('source_id').set_index('source_id')
x['P']=x.P.fillna(x.gaia_period);x=x[(x.depth<.25)&(x.second_depth.fillna(0)<.35*x.depth)&(x.place!='off the star')]
for r in x.itertuples():
    q=o.loc[r.gaia_dr4]
    if q.solution_type!=r.solution_type: continue
    a1=(r.m2_dark**3/(r.m1+r.m2_dark)**2*(q.period/365.25)**2)**(1/3);K=29.7847*a1*np.sin(np.radians(q.inclination))/(q.period/365.25)/np.sqrt(1-q.eccentricity**2)
    R.append(dict(row_id=f'T{r.tic}',tic=r.tic,sid=int(r.gaia_dr4),ra=r.ra,dec=r.dec,g=r.g,P=r.P,T0=r.epoch_btjd,dur=r.hours,d1=r.depth,d2=r.second_depth,e=q.eccentricity,w=q.arg_periastron,K=K,K_err=K/r.significance,K_sky=K,sky_err=1/r.significance,type=r.solution_type,ca=q.conj_a_btjd,cb=q.conj_b_btjd))
s=pd.DataFrame(R)
f=lambda a:(a/s.P+.5)%1-.5
s['dA'],s['dB']=f(s['T0']-s.ca),f(s['T0']-s.cb);s['side']=np.where((abs(s.dA)<.06)&(abs(s.dA)<abs(s.dB)/2.5),'A',np.where((abs(s.dB)<.06)&(abs(s.dB)<abs(s.dA)/2.5),'B','?'))
k=s.row_id.map(j.side);s['side']=np.where(k.notna(),k,s.side)      # the older rows' sides, DR3's time zero among them, are settled in masses/inverted
print(len(s),s.groupby(['type','side']).size().unstack(fill_value=0));i=(s.K_sky.notna())&s.row_id.str[0].ne('T');q=s[i];print('K from the sky over K from velocities:',len(q),(q.K_sky/q.K).describe().round(3).to_dict())
for a,b in((0,.03),(.03,.06),(.06,.1),(.1,.5)): u=q[q.sky_err.between(a,b)];v=(u.K_sky/u.K-1);print(a,b,len(u),round(v.median(),3),'width/err',round(1.4826*np.median(abs(v-v.median()))/u.sky_err.median(),2))
s=s[s.side=='A'].copy();n,_,_,sec,*_=TP(np.arange(len(s)),s.ra.values,s.dec.values);m={}
for a,b in zip(n,sec):
    if b<=98: m.setdefault(int(a),set()).add(int(b))
s['secs']=[' '.join(map(str,sorted(m.get(a,())))) for a in range(len(s))]
s.drop(columns=['ca','cb']).round(6).to_csv(H+'wide-sample.csv',index=False,lineterminator='\n');print(len(s),'rows');print(np.histogram(s.P,[0,4,7,10,20,30,50,100,200,1000])[0]);print(s.groupby(s.row_id.str[0]).size())
