"""One row a star for the periods that second_looks.py and second_looks_new.py settle, with the coming eclipses.  -> second-looks-periods.csv, second-looks-table-output.txt, second-looks.png
python3 reviews/duet-findings/edge-on/second_looks_table.py"""
import os,sys,json,pickle,numpy as np,pandas as pd;from datetime import datetime,timedelta
H=os.path.dirname(os.path.abspath(__file__))+'/';DROP={274940690,34636180};WEAK={457542392}      # by eye: no clear repeat; shallow
day=lambda t:(datetime(2014,12,8,12)+timedelta(days=float(t))).strftime('%Y-%m-%d %Hh')
x=pd.read_csv(H+'eclipsers.csv',dtype={'gaia_dr4':str}).drop_duplicates('tic').set_index('tic')
a=pd.read_csv(H+'second-looks.csv',dtype={'gaia_dr4':str});a=a[(a['shift']==0)&(a.miss==0)].assign(where='sectors 1-98')
b=pd.read_csv(H+'second-looks-new.csv',dtype={'gaia_dr4':str}).assign(where='sectors 99-111');d=pd.concat([a,b],ignore_index=True);d=d[~d.tic.isin(DROP)]
f=pd.read_csv(H+'second-looks-forecast.csv');f=f[f.verdict=='seen'].groupby('tic').last()      # a third eclipse on its date sharpens the period
d['t_last'],d['n_last']=d.t2.where(~d.tic.isin(f.index),d.tic.map(f.t_seen)),d.n.where(~d.tic.isin(f.index),d.tic.map(f.n));i=d.tic.isin(f.index);d['n_lap']=np.where(i,d.n_last-np.minimum(d.n,0),abs(d.n));first=np.where(i,np.minimum(d.t0,d.t2),d.t0)
d['P']=np.where(i,(d.t_last-first)/d.n_lap,d.P);d['P_err']=.08*d.w/24/abs(d.n_lap);d['epoch']=np.where(i,d.t_last,np.maximum(d.t0,d.t2));E=[]
for r in d.itertuples():
    n=np.ceil((4404.5-r.epoch)/r.P);t=[r.epoch+(n+j)*r.P for j in range(2)];E.append([day(y) for y in t[:2]]+[round(24*((n+0)*r.P_err+.05*r.w/24),1)])
d[['next','then','next_err_h']]=E
for c in('ra','dec','eccentricity','m1','m2_dark'): d[c]=d.tic.map(x[c])
d['standing']=np.where(d.tic.isin(WEAK),'tentative','solid');d=d.sort_values('P');d=d.rename(columns=dict(w='length_h'));C='tic gaia_dr4 ra dec g kind P P_err epoch depth length_h n_lap where gaia_period gaia_period_error eccentricity m1 m2_dark named_before standing next then next_err_h'.split()
d[C].round(dict(ra=5,dec=5,P=5,P_err=5,epoch=4,depth=4,length_h=2)).to_csv(H+'second-looks-periods.csv',index=False,lineterminator='\n')
if __name__=='__main__' and sys.argv[1:]==['figure']:
    sys.path[:0]=[H+'unseen',H];import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;import second_looks as K;from common import W,S
    R=pickle.load(open(W+'second-looks-cubes.pkl','rb'));ID=[422166628,319245376,378925584,232954007,293246044,209460904,149812566,325992517,112715102,70781997,162208751,118829649];fig,ax=plt.subplots(3,4,figsize=(15,9.5));ax=ax.ravel()
    for u,t in zip(ax,ID):
        r=d[d.tic==t].iloc[0];w=r.length_h/24
        for c,col,k in((r.t0,'#222222',0),(r.t2,'#c2410c',1)):
            for s_,(p,q) in S.items():
                if not p-1<c<q+1: continue
                if s_<99: l=K.qlp.lc(t,s_)
                else: l=R.get((t,s_)); l=None if isinstance(l,str) else l
                if l is None: continue
                y,f=l;f=f/np.median(f);m=abs(y-c)<1.6*w;z=m&(abs(y-c)>.56*w)
                if z.sum()<4: continue
                g=np.polyfit(y[z]-c,f[z],1);v=100*(f[m]/np.polyval(g,y[m]-c));u.plot(24*(y[m]-c),v-k*25*r.depth,'.',c=col,ms=2.2)
        u.set_title(f'TIC {t}: {r.P:.2f} d, {abs(r.n):.0f} lap{"s" if abs(r.n)>1 else ""} apart',fontsize=10);u.set_ylim(100-190*r.depth,100+22*r.depth);u.tick_params(labelsize=8)
        for k in('top','right'): u.spines[k].set_visible(False)
    for u in ax[8:]: u.set_xlabel('hours from the middle')
    for u in ax[::4]: u.set_ylabel('light (%)')
    fig.suptitle('The same eclipse again: the one TESS had seen (black) and its repeat on Gaia\'s date (orange, set lower)',fontsize=12);plt.tight_layout();plt.savefig(H+'second-looks.png',dpi=110);sys.exit()
o=open(H+'second-looks-table-output.txt','w')
def say(*s): print(*s);print(*s,file=o)
z=(d.P-d.gaia_period)/np.hypot(d.gaia_period_error,d.P_err);say(len(d),'stars:',(d['where']=='sectors 1-98').sum(),'in sectors 1-98,',(d['where']!='sectors 1-98').sum(),'in 99-111; periods',round(d.P.min(),2),'to',round(d.P.max(),2),'d, median',round(d.P.median(),1),'; over 100 d:',(d.P>100).sum())
say('Gaia\'s period against the eclipses\': rms',round((z**2).mean()**.5,2),'median |z|',round(z.abs().median(),2),'largest',round(z.abs().max(),2));say('period known better than Gaia by a median factor',round((d.gaia_period_error/d.P_err).median()));say('in no list at hand:',d.named_before.isna().sum())
q=pd.read_csv(H+'second-looks-forecast.csv');say('dates foretold from two eclipses, sectors 99-111:',q.verdict.value_counts().to_dict())
pd.set_option('display.width',250);say(d[d.depth>.05].sort_values('next')[['tic','g','ra','dec','P','depth','length_h','next','next_err_h','then','named_before']].round(3).to_string(index=False))
