"""The eclipses that TESS shows, looked for in ZTF's nights (../../ztf/ztf_small.py): every period within four of Gaia's errors, held to all of TESS's dates of the same kind; then the other kind of eclipse at any phase.
python3 ztf_clock.py EVENTS.csv ROWS.csv FOLDER-OF-ZTF-LIGHT out.csv"""
import glob,os,sys,numpy as np,pandas as pd
def prep(fn):
    d=pd.read_csv(fn).drop_duplicates(['band','btjd']);O=[]
    for b,g in d[d.band.isin(['g','r'])].groupby('band'):
        if len(g)<40: continue
        g=g.sort_values('btjd');t=g.btjd.values;f=1-10**(-.4*(g.mag.values-g.mag.median()));m=np.array([np.median(f[abs(t-x)<20]) for x in t]);f=f-m;s=max(1.48*np.median(abs(f-np.median(f))),.006);n=np.floor(t*4).astype(int);u,i=np.unique(n,return_inverse=True);k=np.bincount(i);O.append(np.c_[np.bincount(i,t)/k,np.bincount(i,f)/k,np.sqrt(s*s/k+(.5*s)**2)])
    return np.concatenate(O) if O else np.empty((0,3))
def gain(D,T0,w,dep,P,ph=0.):
    """how much better nights in the eclipse fit a dip than none; points half way down count for neither"""
    x=abs(((D[:,0]-T0)/P-ph+.5)%1-.5)*P;i=x<.38*w;f,s=D[i,1],D[i,2];return np.clip((f/s)**2-((f-dep)/s)**2,-25,25).sum(),i.sum(),f
def scan(D,T0,w,dep,lo,hi,T=()):
    span=max(abs(D[:,0]-T0).max(),300);dP=.06*w*lo/span;B=(-9.,0.,0,0.)
    for P in np.arange(lo,hi,dP):
        c,n,f=gain(D,T0,w,dep,P)
        for t in T: q=abs(((t-T0)/P+.5)%1-.5)*P;c-=min((q/(.06*w))**2,60)
        if n and c>B[0]: B=(c,P,n,f.mean())
    return B
if __name__=='__main__':
    e=pd.read_csv(sys.argv[1]);e=e[(e.rms>0)&(e.left>4)&(e.right>4)];q=pd.read_csv(sys.argv[2]).set_index('row_id');O=[]
    for fn in sorted(glob.glob(sys.argv[3]+'/*.csv')):
        r=os.path.basename(fn)[:-4];D=prep(fn);g=e[e.row==r]
        if len(D)<30 or not len(g): continue
        a=q.loc[r];m=g.loc[(g.ppt/g.rms).idxmax()];w=m.w_h/24;dep=min(m.ppt/1e3,.5);T=g[(g.side==m.side)&(g.t!=m.t)&g.ppt.between(.6*m.ppt,1.7*m.ppt)].t.values;s=max(a.period_error,2e-5*a.period)*4
        b=scan(D,m.t,w,dep,a.period-s,a.period+s,T);ct=sorted(scan(D,m.t+x*a.period,w,dep,a.period-s,a.period+s)[0] for x in(.11,.17,.23,.31,.39,-.11,-.17,-.23,-.31,-.39));o=dict(row=r,g=a.g,gaia_period=a.period,gaia_err=a.period_error,hours=m.w_h,ppt=m.ppt,score=b[0],period=b[1],nights=b[2],ztf_ppt=b[3]*1e3,chance_best=ct[-1],chance_middle=ct[5])
        if b[1]:
            z=[];P=b[1]
            for ph in np.arange(1.2*w/P,1-1.2*w/P,.15*w/P):
                i=abs(((D[:,0]-m.t)/P-ph+.5)%1-.5)*P<.38*w
                if i.sum()>1: W=1/D[i,2]**2;v=(W*D[i,1]).sum()/W.sum();z.append((v*np.sqrt(W.sum())/max(1,np.sqrt(((D[i,1]-v)**2*W).mean())),ph,v*1e3,i.sum()))
            if z: z.sort();o.update(second_phase=z[-1][1],second_ppt=z[-1][2],second_z=z[-1][0],rise_z=-z[0][0],err=.1*w/max(1,abs(D[:,0]-m.t).max()/P))
        O.append(o)
    d=pd.DataFrame(O);d['seen']=(d.nights>2)&(d.score>30)&((d.score>1.5*d.chance_best)|(d.score>60));d.round(5).to_csv(sys.argv[4],index=False);print(d.seen.sum(),'of',len(d));print(d.drop(columns=['gaia_err']).round(3).to_string(index=False))      # score over 60 passes: a shift can land on the other eclipse
