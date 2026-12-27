"""How much steeper than their errors the neighbours of the eclipsed stars slope inside a visit; they should be flat.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/control.py"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,glob,numpy as np,pandas as pd
pass; R=[]
for p in sorted(glob.glob(O+'ph/*.csv')):
    d=pd.read_csv(p); F=d.pivot(index='bin',columns='star',values='flux'); C=d.pivot(index='bin',columns='star',values='cts'); G=d.pivot(index='bin',columns='star',values='bg'); ex=d[d.star==0].set_index('bin').ex; t=d[d.star==0].set_index('bin').t; r0=d.groupby('star').detrad.first()
    M=d.groupby('star').masked.sum()/d.groupby('star').cts.sum(); K=[s for s in F.columns if s>0 and M.get(s,1)<.02 and F[s].sum()>150]; g=np.arange(len(F))//5; ok=(ex>20).values; A=lambda s:s[ok].groupby(g[ok]).sum()
    for s in K+[0]:
        o=[k for k in K if k!=s]; f=A(F[s]); v=A(C[s])+A(G[s])*.15; cc=A(F[o].sum(axis=1)); vc=A(C[o].sum(axis=1)); y=f/cc; e=y*np.sqrt(v/f.clip(lower=1)**2+vc/cc**2); x=t[ok].groupby(g[ok]).mean()/3600; x=(x-x.mean()).values
        if len(x)<4: continue
        w=1/e.values**2; m=(y*w).sum()/w.sum(); sl=np.polyfit(x,y/m,1,w=m/e)[0]; se=1/np.sqrt(((x*m/e.values)**2).sum()); R.append(dict(v=os.path.basename(p)[:-4],star=s,cts=f.sum(),sl=sl,se=se,r=r0[s]))
c=pd.DataFrame(R); k=c[(c.star>0)&(c.se<.15)]; print(len(k),'comparison stars; pull width',(k.sl/k.se).std().round(2),'robust',1.4826*(k.sl/k.se).abs().median().round(2)); 
for lo,hi in((0,.03),(.03,.06),(.06,.1),(.1,.15)): q=k[(k.se>=lo)&(k.se<hi)]; print(lo,hi,len(q),'scatter',(1.4826*q.sl.abs().median()).round(3),'std',q.sl.std().round(3),'median se',q.se.median().round(3))
print(k.groupby(pd.cut(k.r,[0,200,250,280,300,330,400])).sl.agg(['size','std','median']).round(3))
print(k.groupby('v').apply(lambda q:pd.Series(dict(n=len(q),pull=(q.sl/q.se).std()))).round(2).T.to_string())
