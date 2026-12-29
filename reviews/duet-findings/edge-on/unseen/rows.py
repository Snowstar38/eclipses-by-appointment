"""The same for the catalogue: rows over 8 d that eclipse on Gaia's own period, with no second eclipse in the table.  Gaia's elements come from the DR3 and DR4 exports in reviews/ and orbits.csv.gz, the epochs from the reviews' tables.
python3 reviews/duet-findings/edge-on/unseen/rows.py    (3 min)   -> rows.csv, rows-output.txt"""
import glob,csv
from common import *
SEEN={47498985:4356.4,92234103:0,100826297:4186.91,149212363:0,243506863:0,299875678:0,318169394:4124.55,381290484:4133.9,446794243:0,447468343:4086.18}
def conj(tp,P,e,om,g): f=np.deg2rad(g-om);E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(f/2));return tp+(E-e*np.sin(E))/2/np.pi*P
fl=lambda v:pd.to_numeric(v,errors='coerce');fr=lambda x:(x+.5)%1-.5
def table():
    R=os.path.normpath(F+'..')+'/';s=pd.read_csv(F+'../../catalogue/systems-table.csv',dtype=str,low_memory=False);s['P']=fl(s.eclipse_period_d);s=s[(abs(fl(s.gaia_orbit_period_d)/s.P-1)<.03)&(s.P>8)&s.secondary_depth_ppt.isna()].drop_duplicates('tic').set_index('tic');E,EP,d4={},{},{}
    for f in sorted(glob.glob(R+'**/*.csv',recursive=True))+[H+'orbits.csv.gz']:
        if f.startswith(H) and not f.endswith('gz'): continue
        try: h=next(csv.reader(open(f))) if f.endswith('csv') else list(orbits().columns)
        except Exception: continue
        l={x.lower():x for x in h};k=[x for x in('tic','source_id') if x in l]
        if {'t_periastron','arg_periastron','period','eccentricity'}<=set(l) and k:
            d=pd.read_csv(f,dtype=str,low_memory=False).rename(columns={v:x for x,v in l.items()});dr4='dr4' in f or f.endswith('gz') or('2026-12' in f and 'dr3' not in f);z=d[['period','t_periastron','eccentricity','arg_periastron']].apply(fl);z['sig']=fl(d.significance) if 'significance' in d else np.nan;z.loc[z.arg_periastron.isna()&(z.eccentricity<.01),'arg_periastron']=90.
            for i in np.flatnonzero(z.iloc[:,:4].notna().all(axis=1)):
                for x in k:
                    v=str(d[x].iat[i]).split('.')[0]
                    if v!='nan': E.setdefault(v,[]).append((dr4,*z.iloc[i]))
        if 'tic' in l and 'epoch_btjd' in l and {'period_days','period','period_d'}&set(l):
            try: d=pd.read_csv(f,dtype=str,low_memory=False).rename(columns={v:x for x,v in l.items()})
            except Exception: continue
            for t,a,p in zip(d.tic.astype(str).str.split('.').str[0],fl(d.epoch_btjd),fl(d[next(x for x in('period_days','period','period_d') if x in l)])):
                if t in s.index and np.isfinite(a) and abs(p/s.P[t]-1)<.002: EP.setdefault(t,(a,p))
            if 'gaia_dr4' in l: d4.update(zip(d.tic,d.gaia_dr4))
    O=[]
    for t,r in s.iterrows():
        c=[x for v in(t,str(r.gaia_dr3_source_id),str(d4.get(t))) for x in E.get(v,[]) if abs(x[1]/r.P-1)<.03]
        if t in EP and c: x=max(c,key=lambda x:(x[0],np.nan_to_num(x[5])));O.append((int(t),r.row_id,float(r.ra_deg),float(r.dec_deg),fl(r.gaia_g_mag),EP[t][1],EP[t][0],x[2]+(936.875 if x[0] else 388.5),x[3],x[4],x[5],fl(r.primary_depth_ppt)/1e3,fl(r.primary_duration_h)))
    return pd.DataFrame(O,columns='tic row ra dec g P epoch tp e om sig depth hours'.split())
if __name__=='__main__':
    L=[];say=lambda *x:(print(*x),L.append(' '.join(map(str,x))));o=table();o['es']=o.e*np.sin(np.deg2rad(o.om));o['g_']=np.maximum(width(o.sig.where(o.sig>5,20)),.015)*o.P;a,b=conj(o.tp,o.P,o.e,o.om,90.),conj(o.tp,o.P,o.e,o.om,270.);da,db=abs(fr((o.epoch-a)/o.P)*o.P),abs(fr((o.epoch-b)/o.P)*o.P);k=np.maximum(2.5*o.g_,.03*o.P);o['w']=np.where((da<k)&~(db<k),'a',np.where((db<k)&~(da<k),'b','?'));o['gap']=np.where(o.w=='b',fr((a-b)/o.P),fr((b-a)/o.P))%1*o.P;o=o[o.w!='?'].set_index('tic')
    D=qlp(o.reset_index()[['tic','ra','dec']],'rows-qlp.pkl');T,Q=looks(o.index,o.ra,o.dec);W_={}
    for t,y in o.iterrows():
        tt=np.concatenate([v[0] for v in D[t].values()]) if t in D else np.array([1e9]);p=fr((tt-y.epoch-y.gap)/y.P)*y.P
        if np.mean([(abs(p-x*y.g_)<.1).any() for x in np.linspace(-1.5,1.5,31)])<.8:
            w=[(int(s),y.epoch+y.gap+n*y.P) for s in Q[T==t] if s>=NEW and s in S for n in range(int((S[s][0]-y.epoch-y.gap)/y.P)-1,int((S[s][0]-y.epoch-y.gap)/y.P)+5)];w=[(s,c) for s,c in w if c+1.5*y.g_>S[s][0] and c-1.5*y.g_<S[s][1]]
            if w: W_[t]=w
    R=cubes([(int(t),s,o.ra[t],o.dec[t]) for t,w in W_.items() for s in sorted({x[0] for x in w})],'rows-cubes.pkl');say(len(o),'rows dated;',len(W_),'with the other date never watched before sector 99 and due since;',len(R),'star-sectors read');Z=[]
    for (t,s),r in R.items():
        if t not in SEEN: continue
        y=o.loc[t];h=y.hours if y.hours==y.hours else 6.;d=dips(*clean(*r,h),h);x0=SEEN[t]
        for s1,c in W_[t]:
            z=[x for x in d if abs(x[0]-c)<2.5*y.g_ and(not x0 or abs(x[0]-x0)<1)]
            if s1==s and z:
                x=max(z,key=lambda x:x[1]);T1,f=r;q=abs(T1-x[0])<2.5;u=f[q]/np.nanpercentile(f[q],75);dp=np.nanpercentile(u,75)-np.nanmedian(u[np.argsort(u)[:max(3,int(.03*q.sum()))]]);Z.append((t,y.row,y.g,y.P,dict(a='partner in front',b='partner behind')[y.w],y.depth,y.es,s,x[0],dp,c,y.g_,(x[0]-c)/y.g_,place(t,s,x[0],h)))
    z=pd.DataFrame(Z,columns='tic row g P seen_first first_depth e_sin_w sector btjd depth due due_err off_sigma offset_px'.split()).sort_values(['row','btjd']).round(dict(P=4,first_depth=4,e_sin_w=3,btjd=2,depth=3,due=2,due_err=2,off_sigma=2,offset_px=2));z.to_csv(H+'rows.csv',index=False);say(z.to_string(index=False));open(H+'rows-output.txt','w').write('\n'.join(L)+'\n')
