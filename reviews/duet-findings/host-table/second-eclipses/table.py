"""The second eclipses judged real by eye (look.py), their depth against the main ones by light lost, and Gaia's e and omega against their phase -> second-eclipses.csv, output.txt.   python3 table.py (after find.py, solve.py; 1 min)"""
import glob,sys
from find import *
DROP={'R4612':'triple, two orbits','R4920':'triple','R4777':'known, runs early and late','R4162':'triple, fading','R4727':'known (SPHEREx)','R809':'in the ledger','R726':'wave of the tide','R733':'wave','R743':'wave','R759':'wave','R763':'wave','R3860':'wave','R3942':'wave','R4181':'wave','R735':'main eclipse under an older clock','R822':'main eclipse under an older clock','R4708':'one dip of 1.8 ppt next to a gap'}
H2=os.path.dirname(os.path.abspath(__file__))+"/"
WEAK={'R3534','R3752','R3965','R4012','R4547','R4823','R4356'}
def lost(a):
    r,L=a;S={};O=[]
    for k,s,t,h in L:
        if s not in S:
            Z=find(r,s);b=q.loc[r];y1,y2,bg,g=light(Z[r].astype(float),Z[r+'|xy']);t0=Z['t'];cr=Z['cr'];S[s]=(t0+lk.delay(t0,b.ra_deg,b.dec_deg)-lk.delay(t0,*cr),y1)
        T1,y=S[s];x=abs(T1-t);i=x<max(.12*h/24,.022);o=(x>.65*h/24)&(x<.65*h/24+.4)
        if i.sum() and o.sum()>5: O.append((k,np.median(y[o])-np.median(y[i])))
    v=[[x for k,x in O if k==j] for j in(1,2)];return r,(np.median(v[1])/np.median(v[0]) if v[0] and v[1] else np.nan)
def noted(rows,tic):   # does the review's own prose speak of a second kind of eclipse?
    import re;top=R+'../';O={r:False for r in rows};t={str(tic[r]):r for r in rows}
    for fn in glob.glob(top+'2026-*/**/*.csv',recursive=True)+glob.glob(top+'2026-*/*.csv'):
        for line in open(fn,errors='ignore'):
            if not re.search(r'(other|second|two|both|each|shallow\w*|deep\w*)[^.;,]{0,25}(kind|eclipse|dip|one)|secondary (eclipse|dip)',line,re.I): continue
            for k in set(re.findall(r'[AP]\d{2,3}|R\d{3,5}|\d{6,}',line)):
                r=k if k in O else t.get(k)
                if r and re.search(r'(eclipse|dip)[^.]{0,20}of the other kind|of each kind|two kinds|(other|second|secondary|shallower|shallow second) (eclipse|dip)|deeper but shorter|both (kinds|eclipses)|a second dip',line,re.I) and not re.search(r'no second eclipse|second eclipse and a unique|secondary eclipse and a unique',line,re.I): O[r]=True
    return pd.Series(O)
f=lambda a:(a+.5)%1-.5
def sec(e,w):
    M=lambda nu:(lambda E:E-e*np.sin(E))(2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2)));return ((M(1.5*np.pi-w)-M(.5*np.pi-w))/(2*np.pi))%1
def gaia(rows,P):   # Gaia's e and omega for a row, DR4 before DR3, from any file of the repository
    top=R+'../../';F=[x for p in('**/*.csv','**/*.csv.gz') for x in glob.glob(top+p,recursive=True) if 'second-eclipses' not in x];t=pd.read_csv(top+'catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');ids={}
    for r in rows: ids[str(t.gaia_dr3_source_id[r]).split('.')[0]]=r;ids[str(t.tic[r]).split('.')[0]]=r;ids[r]=r
    A=[];t0=t
    for fn in F:
        try: h=list(pd.read_csv(fn,nrows=0).columns)
        except Exception: continue
        if 'eccentricity' not in h or 'arg_periastron' not in h: continue
        pc=next((c for c in('period','period_days','P') if c in h),None)
        if not pc: continue
        x=pd.read_csv(fn,low_memory=False,dtype=str)
        for c in('source_id','gaia_dr3','gaia_dr4','gaia_dr3_source_id','tic','review_id','row_id'):
            if c not in h: continue
            v=x[c].astype(str).str.replace(r'\.0$','',regex=True)
            for i in x.index[v.isin(list(ids))]:
                g=lambda n:pd.to_numeric(x[n][i],errors='coerce') if n in h else np.nan;r=ids[v[i]]
                if abs(g(pc)/P[r]-1)<.02 and g('arg_periastron')==g('arg_periastron'): A.append((r,g('eccentricity'),g('eccentricity_error'),g('arg_periastron'),g('arg_periastron_error'),('dr4' in fn.lower())|('triples/pull' in fn)|('stacked' in fn)))
    A=pd.DataFrame(A,columns='row e ee w we dr4'.split());return A.sort_values(['dr4','we'],ascending=[False,True]).drop_duplicates('row').set_index('row'),t0
if __name__=='__main__':
    d=pd.read_csv(C+'solve.csv').set_index('row');d=d[~d.index.isin(DROP)].copy();L=[];say=lambda *z:(L.append(' '.join(map(str,z))),print(*z))
    E=pd.read_csv(C+'timed.csv');E=E[E.e<.03]
    with Pool(4) as p: d['lost_ratio']=pd.Series(dict(p.map(lost,[(r,list(zip(g.kind,g.s,g.t,g.h))) for r,g in E[E.row.isin(d.index)].groupby('row')])))
    G,t=gaia(list(d.index),d.P.fillna(d.Ptab));d=d.join(G);d['status']=np.where(d.index.isin(WEAK),'tentative','solid');d['conf']=t.confidence.reindex(d.index);d['tic']=t.tic.reindex(d.index).astype(str).str.split('.').str[0];d['G']=t.gaia_g_mag.reindex(d.index);d['e_table']=t.gaia_eccentricity.reindex(d.index);d['type']=t.gaia_orbit_type.reindex(d.index)
    say(len(d),'rows,',(d.status=='solid').sum(),'solid;',d.conf.value_counts().to_dict(),'; seen in',int(d.n2.sum()),'of',int(d.w2.sum()),'windows;',(d.n2>1).sum(),'seen twice or more; periods',round(d.Ptab.min(),1),'to',round(d.Ptab.max(),1),'d, middle',round(d.Ptab.median(),1))
    d['noted']=noted(list(d.index),d.tic);say('spoken of in the review of the row, with no phase in the table:',int(d.noted.sum()),':',' '.join(d.index[d.noted]))
    x=d[d.lost_ratio>1.1];say(len(x),'where the unrecorded eclipse is the deeper one by a tenth or more:',' '.join('%s (%.1f)'%(r,v) for r,v in x.lost_ratio.sort_values(ascending=False).items()))
    say('  of those not spoken of:',' '.join(r for r in x.lost_ratio.sort_values(ascending=False).index if not d.noted[r]))
    say('middle error of e cos w from the phase:',round((d.ephase*np.pi/2).median(),5));say('off the half-way point by more than 0.03 of a turn:',(abs(d.phase-.5)>.03).sum())
    g=d[d.w.notna()&d.phase.notna()].copy();rng=np.random.default_rng(1);O=[]
    for r,v in g.iterrows():
        ee=v.ee if v.ee==v.ee else .03;we=v.we if v.we==v.we else 8;p=sec(v.e,np.radians(v.w));z=sec(np.clip(rng.normal(v.e,ee,4000),0,.95),np.radians(rng.normal(v.w,we,4000)));sg=1.48*np.median(abs(f(z-p)));a,b=f(v.phase-p),f(v.phase+p);O.append((p,sg,a if abs(a)<abs(b) else b,min(abs(a),abs(b))/np.hypot(sg,1e-3)))
    g[['ph_gaia','s_gaia','miss','pull']]=O;d=d.join(g[['ph_gaia','s_gaia','miss','pull']])
    c=[min(abs(f(x-p)),abs(f(x+p))) for p in g.ph_gaia for x in g.phase];say(len(g),"with Gaia's e and omega: middle miss of the phase",round(g.miss.abs().median(),4),'against',round(np.median(c),3),'with the stars shuffled; within 2 errors',(g.pull<2).sum(),', 3',(g.pull<3).sum(),'; scale',round(1.48*g.pull.median(),2));say('over 3 errors:',' '.join('%s (%.1f: %.3f, Gaia %.3f +- %.3f)'%(r,v.pull,v.phase,v.ph_gaia,v.s_gaia) for r,v in g[g.pull>3].sort_values('pull').iterrows()))
    n=d[d.w.isna()&d.e_table.notna()&d.phase.notna()].copy();mx=lambda e:max(abs(sec(e,np.radians(np.arange(0,360,3)))-.5));n['need']=[abs(v) for v in n.ecosw];say(len(n),"with Gaia's e and no omega at hand; the phase asks for more than Gaia's e in",' '.join('%s (e over %.2f, Gaia %.2f)'%(r,v.need,v.e_table) for r,v in n[[abs(f(p))<.5-mx(e)-.005 for p,e in zip(n.phase,n.e_table)]].iterrows()))
    d['e_min']=d.ecosw.abs();P=d.P.fillna(d.Ptab);T0={r:g.t.iloc[g.ppt.argmax()] for r,g in E[E.kind==2].groupby('row')};import datetime as D
    d['next']=[(D.datetime(1970,1,1)+D.timedelta(days=float(2457000+T0[r]+np.ceil((4407-T0[r])/P[r])*P[r]-2440587.5))).strftime('%Y-%m-%d %H:%M') for r in d.index]
    w=d.reset_index()[['row','tic','G','conf','Ptab','P','eP','phase','ephase','n2','w2','lost_ratio','d1','d2','ecosw','e','w','ph_gaia','s_gaia','pull','next','noted','status']];w.columns='row_id tic gaia_g confidence period_table period period_error second_phase phase_error seconds_seen windows_covered second_over_first main_ppt second_ppt ecosw gaia_e gaia_omega phase_from_gaia phase_from_gaia_error pull next_second_ut noted_in_review status'.split()
    w.round({'period':5,'period_error':5,'second_phase':5,'phase_error':5,'second_over_first':3,'main_ppt':1,'second_ppt':1,'ecosw':4,'gaia_e':3,'gaia_omega':1,'phase_from_gaia':3,'phase_from_gaia_error':3,'pull':1,'gaia_g':2}).to_csv(H2+'second-eclipses.csv',index=False);open(H2+'output.txt','w').write('\n'.join(L)+'\n')
