"""The quiet stars' eclipses, measured and sorted: on Gaia's own orbit, or a closer pair's -> new-eclipsers.csv.   python3 quiet_table.py   (after quiet_dates.py; weak ones struck out by eye in OUT)"""
from sheet import *;import datetime
OUT={682491,99381250,139727814,47316976,302438042,356710041,346036916,100941484,156108810,87422067}
# pairs closer than Gaia's orbit, by eye and by the dips' own beat; the last four show the dip on Gaia's date as well
CLOSE={322717016,347470755,434692078,113462344,357358259,373693175,126843446,4735737,255342505,10961250,179582003,448200955,178010808,452860649}
o=pd.read_csv(H+'../../edge-on/unseen/orbits.csv.gz');k=pd.read_csv(H+'../../edge-on/outcomes.csv.gz')[['tic','source_id']];o=o.merge(k,on='source_id').drop_duplicates('tic').set_index('tic')
def trap(t,y,ok,c,w0):
    H_=min(1.3*w0+.45,2.6);i=ok&(abs(t-c)<H_);t,y=t[i],y[i];b=None
    if len(t)<20: return None
    for w in w0*np.array([.4,.55,.7,.85,1,1.2,1.45,1.75,2.1,2.5,3.,3.6]):
        for x in np.arange(c-.3*w-.04,c+.3*w+.041,max(.01,w/14)):
            for g in(.08,.2,.35,.5):
                h=np.clip((w/2-abs(t-x))/(g*w),0,1);A=np.c_[np.ones(len(t)),t-c,-h];s=np.linalg.lstsq(A,y,rcond=None)[0];z=((y-A@s)**2).sum()
                if b is None or z<b[0]: b=(z,x,w,s[2])
    return b[1],b[2]*24,b[3]*1e3
def one(r):
    t=int(r[1:]);a=o.loc[t];g=K[K.row==r].sort_values('t');E=[]
    for x in g.itertuples():
        T,y,y2,bg=lc(r,int(x.s),int(x.cam),int(x.ccd));z=trap(T,y,bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+.2,x.t,x.w/24)
        if z: E.append(z+(int(x.s),))
    if not E: return None
    cls='closer pair' if t in CLOSE else "Gaia's orbit";P=np.nan;V=[]
    for e in E:
        c=min(((abs(e[0]-a[n]-round((e[0]-a[n])/a.period)*a.period),n[5],round((e[0]-a[n])/a.period),e[0]-a[n]-round((e[0]-a[n])/a.period)*a.period) for n in('conj_a_btjd','conj_b_btjd')));V.append(c)
    m=E[int(np.argmax([e[2] for e in E]))];v=V[int(np.argmax([e[2] for e in E]))]
    if cls!='closer pair':
        for side in 'ab':
            q_=[(e[0],c[2]) for e,c in zip(E,V) if c[1]==side]
            if len(q_)>1 and q_[-1][1]!=q_[0][1]:
                cand=(q_[-1][0]-q_[0][0])/(q_[-1][1]-q_[0][1])
                if abs(cand-a.period)<5*a.period_error+.002*a.period: P=cand
    Pn=P if P==P else a.period;pe=.002 if P==P else a.period_error;n=int(np.ceil((4390.5-m[0])/Pn));nx=m[0]+n*Pn;return dict(tic=t,gaia_dr4=a.source_id,ra=a.ra,dec=a.dec,g=round(q.gaia_g_mag[r],2),kind=cls,gaia_period=round(a.period,4),gaia_period_error=round(a.period_error,4),eccentricity=round(a.eccentricity,3),period=round(P,4) if P==P else '',epoch_btjd=round(m[0],3),length_h=round(m[1],1),depth_ppt=round(m[2],1),sector=m[3],side='partner in front' if v[1]=='a' else 'partner behind',off_gaia_date_d=round(v[3],2),dips=len(E),all_dips=' '.join('%.2f'%e[0] for e in E[:12]),next_utc='' if cls=='closer pair' else (datetime.datetime(2014,12,8,12)+datetime.timedelta(days=float(nx))).strftime('%Y-%m-%d %Hh'),next_err_d='' if cls=='closer pair' else round(n*pe,2))
if __name__=='__main__':
    R_=[r for r in D[D.earlier==''].row if int(r[1:]) not in OUT]
    with Pool(4) as p: Z=[z for z in p.map(one,R_) if z]
    d=pd.DataFrame(Z);u=(d.kind!='closer pair')&(d.period=='')&(abs(d.off_gaia_date_d)/d.gaia_period>.08);d.loc[u,'kind']='off its date';d.loc[u,['next_utc','next_err_d']]='';d=d.sort_values(['kind','g'],ascending=[False,True]);d.to_csv(H+'new-eclipsers.csv',index=False);pd.set_option('display.width',250);pd.set_option('display.max_rows',300);print(d.kind.value_counts());
    x=d[d.kind=="Gaia's orbit"];f=abs(x.off_gaia_date_d)/x.gaia_period;print('off Gaia date in turns: median %.4f; within .02: %d of %d'%(f.median(),(f<.02).sum(),len(x)),'; seen twice or more on one side',(x.period!='').sum(),'; P>100:',(x.gaia_period>100).sum(),'P>365:',(x.gaia_period>365).sum(),'G<10:',(x.g<10).sum())
