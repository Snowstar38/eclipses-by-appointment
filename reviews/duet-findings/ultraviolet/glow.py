"""Near-ultraviolet excess of cool dwarfs against orbital period (glow-output.txt, glow.csv).
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/glow.py   (after excess.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,numpy as np,pandas as pd; pass; z=pd.read_csv(O+'uv.csv').set_index('row_id'); q=z[(z.nuv_magerr<.12)&(z.nuv_mag>15)&(z.E_bv<.06)&(z.bp_rp>.72)&(z.bp_rp<1.25)&z.MG.notna()&z.P.gt(0)].copy()
b=q.bp_rp-1.31*.86*q.E_bv; q['y']=q.nuv_mag-7.15*q.E_bv-(q.G-2.4*q.E_bv); q['b']=b; q=q[(q.MG>np.interp(q.b,[.7,.8,1.,1.25],[2.9,3.6,4.8,6.0]))]
l=q[q.P>15]; c=np.polyfit(l.b,l.y,2); 
for _ in range(4): r=l.y-np.polyval(c,l.b); l=l[r.abs()<3*1.4826*r.abs().median()]; c=np.polyfit(l.b,l.y,2)
q['r']=np.polyval(c,q.b)-q.y; print(len(q),'dwarfs; reference',len(l)); g=q.groupby(pd.cut(q.P,[0,1,2,3,4.5,6.5,9,13,20,35,1000])).r; print(pd.DataFrame(dict(n=g.size(),median=g.median(),err=g.apply(lambda x:1.253*x.std()/len(x)**.5))).round(3).to_string())
for lo,hi in((.72,.85),(.85,1.0),(1.0,1.25)): k=q[(q.b>=lo)&(q.b<hi)]; g=k.groupby(pd.cut(k.P,[0,3,6,12,1000])).r; print(lo,hi,[(int(a),round(m,2),round(e,2)) for a,m,e in zip(g.size(),g.median(),g.apply(lambda x:1.253*x.std()/max(1,len(x))**.5))])
e=q[(q.P>4)&(q.P<13)&q.e.notna()]; print('4-13 d: e<.05',e[e.e<.05].r.median().round(3),(e.e<.05).sum(),' e>.15',e[e.e>.15].r.median().round(3),(e.e>.15).sum()); q[['P','e','b','MG','y','r']].to_csv(O+'act.csv')
