"""How much likelier a white dwarf's lens makes each star's light than no lens, on the dates Gaia's orbit gives and, as a control, on dates moved by a fifth of a turn or more.
python3 flash.py [inj]     after scan.py -> ~/.cache/duet-quietlight/flash[-inj].csv"""
import os,sys,pickle,numpy as np,pandas as pd;from multiprocessing import Pool
C=os.path.expanduser('~/.cache/duet-quietlight/');INJ=sys.argv[1:]==['inj']
K=np.array([.5,.65,.8,1,1.25,1.5]);KW=np.array([.08,.15,.27,.27,.15,.08]);LW=np.array([.56,.28,.16]);SH=(0,.2,.28,.36,.44,.52,.60,.68,.76,.84)
rs=lambda x:1.4826*np.nanmedian(np.abs(x-np.nanmedian(x)))
def prep(rec):
    """height / variance and 1 / variance of each box, the noise being the larger of the sector's own spread of boxes and the local scatter"""
    y,e,y2,bb=rec[:,0].astype(float),rec[:,1].astype(float),rec[:,2].astype(float),rec[:,3].astype(float);o=[]
    for i in range(3):
        n=np.isfinite(y[i])
        if n.sum()<40: o.append((np.zeros(y.shape[1]),)*2);continue
        r=max(rs(y[i]),np.nanquantile(abs(y[i]),.68),5e-5);E=r*np.maximum(1,e[i]/np.nanmedian(e[i]));r2=max(rs(y2[i]),1e-9);d=y2[i]-y[i];bad=(abs(d)>np.maximum(4*rs(d),.5*abs(y[i])+3*rs(d)))|(abs(bb[i])>6*rs(bb[i]))
        w=np.where(n&~bad,1/E**2,0);o.append((np.where(w>0,np.nan_to_num(y[i])*w,0),w))
    return np.array(o)       # 3 x 2 x hours
def seen(D,c,P,l):
    """days on which the best box fell in light"""
    o=[]
    for g0,L,R in D:
        for m in range(int(np.ceil((g0-c)/P)),int((g0+L/24-c)/P)+1):
            i=int(round((c+m*P-g0)*24))
            if 0<=i<L and R[l,1,i]>0: o.append(c+m*P)
    return sorted(o)
def star(a,up=1):
    q,X=a;o=[];A=q['amp'];sig=np.hypot(.004,.17/q['significance'])*q['period'];D=[(x[3],x[4],prep(x[7])*np.array([up,1])[None,:,None]) for x in X];t0=min(x[3] for x in X);t1=max(x[3]+x[4]/24 for x in X);P0=q['period'];M=q['omega_sign'].startswith('mirror')
    n0=(t0-932)/P0;n1=(t1-932)/P0;sp=q['period_error'];nP=int(min(np.ceil(2*sp*max(abs(n1),1)/(q['dur']/24*.5)),12)) if abs(n1-n0)>1 else 0;Ps=P0+np.arange(-nP,nP+1)*(2*sp/max(nP,1));Pw=np.exp(-.5*((Ps-P0)/max(sp,1e-9))**2);Pw/=Pw.sum();s0=np.hypot(sig,0 if nP else sp*max(abs(n0),abs(n1)))
    w=np.median([np.median(R[1,1][R[1,1]>0]) if (R[1,1]>0).any() else 0 for *_,R in D]);hrs=sum((R[1,1]>0).sum() for *_,R in D)
    if A*np.sqrt(w*max(1,hrs/24/P0))<1.2: return o        # no lens here could be told from noise
    de=np.arange(-5*s0,5*s0+1/24,(2 if q['dur']>12 else 1)/24.);dw=.75*np.exp(-.5*(de/s0)**2)+.25/3*np.exp(-.5*(de/s0/3)**2);dw/=dw.sum()      # how eclipsers of known clock fall round Gaia's date (dates.py)
    for sh in SH:
        for side in ('ab' if sh==0 or M else 'a'):
            c=q['conj_'+side+'_btjd']+sh*P0;S=np.zeros((len(Ps),3,len(de)));W=np.zeros_like(S);N=np.zeros((len(Ps),3,len(de)))
            for j,P in enumerate(Ps):
                n=np.arange(np.floor((t0-c-5*s0)/P),np.ceil((t1-c+5*s0)/P)+1)
                for g0,L,R in D:
                    for m in n:
                        x=c+m*P
                        if x+de[-1]<g0 or x+de[0]>g0+L/24: continue
                        i=np.rint((x+de-g0)*24).astype(int);k=(i>=0)&(i<L);S[j][:,k]+=R[:,0][:,i[k]];W[j][:,k]+=R[:,1][:,i[k]];N[j][:,k]+=R[:,1][:,i[k]]>0
            if not W.any(): continue
            LL=np.minimum(K[:,None,None,None]*A*S-.5*(K[:,None,None,None]*A)**2*W,300);B=(np.exp(LL)*KW[:,None,None,None]*Pw[None,:,None,None]*LW[None,None,:,None]*dw).sum()
            sn=np.where(W>0,S/np.sqrt(np.maximum(W,1e-9)),0)+np.log(np.maximum(dw,1e-9)/dw.max())*.15;j,l,d=np.unravel_index(sn.argmax(),sn.shape);w=W[j,l,d]
            o.append((q['row_id'],up,sh,side,np.log(B),(W[len(Ps)//2,1]>0)@dw,A*np.sqrt(np.average(W[len(Ps)//2,1],weights=dw)),sn[j,l,d],S[j,l,d]/w if w else np.nan,1/np.sqrt(w) if w else np.nan,N[j,l,d],c+de[d],Ps[j],de[d]/s0,l,' '.join('%.2f'%z for z in seen(D,c+de[d],Ps[j],l))))
    return o
def both(a): return star(a)+star(a,-1)
if __name__=='__main__':
    s=pd.read_csv(C+'stars.csv').set_index('row_id',drop=False).rename_axis(None);s=s[(s.amp>5e-5)&(s.R1<4)&(s.period>15)];G={}
    for b in('lc','lc1'):
        f=C+f'scan-{b}{"-inj" if INJ else ""}.pkl'
        if os.path.exists(f):
            for x in pickle.load(open(f,'rb')):
                if x[0] in s.index: G.setdefault(x[0],[]).append(x)
    J=[(s.loc[k].to_dict(),v) for k,v in G.items()]
    with Pool(4) as p: O=[y for x in p.imap_unordered(both,J,chunksize=8) for y in x]
    d=pd.DataFrame(O,columns='row up shift side lnB cover snr_due sn height err n t P dsig len days'.split()).merge(s[['row_id','period','eccentricity','inclination','pf','amp','dur','m2_dark','R1','significance','solution_type']],left_on='row',right_on='row_id').drop(columns='row_id');d.to_csv(C+f'flash{"-inj" if INJ else ""}.csv',index=False)
    print(len(G),'stars')
