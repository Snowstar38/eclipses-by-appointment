"""Slow crossings, a day to three days long, which a 2-d running median removes: every QLP sector of the fetch.py cache with the pair's own eclipses cut out, boxes of 20, 30, 45 and 65 h against straight lines through the day on either side.
Scored by the depth over the scatter of the same boxes in the star's sector and over its side days' own misfit; rises are the null.  Dips under scattered light (background off by 1.5 times its scatter), within 0.4 d of a gap, or shared by more than 3 rows in the sector are dropped.  Writes long-dips.csv.gz.
Run from the repository root:  python3 reviews/duet-findings/circumbinary/long_dips.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import dips as D
def again(L,own,z,w,s0):
    """The same box, w hours at the same phase of the pair in every other cycle that the light covers: the list of its depths (ppt)."""
    P=own[0];O=[]
    for s,t,c in L:
        f=c['F'].astype(float)
        for n in range(int(np.ceil((t[0]-z)/P)),int(np.floor((t[-1]-z)/P))+1):
            u=t-z-n*P;i=np.abs(u)<w/80;k=(np.abs(u)>w/48)&(np.abs(u)<w/48+.8)
            if n and i.sum()>.5*w and (k&(u<0)).sum()>12 and (k&(u>0)).sum()>12: O.append(1e3*float(np.mean(np.polyval(np.polyfit(u[k],f[k],1),u[i])-f[i])))
    return O
def one(a):
    tic,L,own=a;O=[]
    for s,t,c in L:
        m=D.mask(t,*own);f=c['F'].astype(float);tt,y,b=t[~m],f[~m],c['SAP_BKG'][~m] if 'SAP_BKG' in c else np.zeros((~m).sum())
        if len(tt)<400: continue
        bs=1.4826*np.median(np.abs(b-np.median(b)))+1e-9;g=np.arange(tt[0]+1.6,tt[-1]-1.6,.1);R=[]
        q=tt-tt.mean();cs=lambda v:np.r_[0,np.cumsum(v)];C=[cs(v) for v in(np.ones(len(q)),q,q*q,y,q*y,y*y,b)];ix=lambda v,side:np.searchsorted(tt,v,side)
        for w in(20,30,45,65):
            hw=w/48;i0,i1,l0,l1,r0,r1=(ix(g+v,'left') for v in(-.6*hw,.6*hw,-hw-1.,-hw,hw,hw+1.));n=lambda c,a,z:c[z]-c[a];N,X1,X2,Y1,XY,Y2,B=[n(c,l0,l1)+n(c,r0,r1) for c in C];ni=i1-i0;ok=(ni>1.1*w*.6)&(l1-l0>=30)&(r1-r0>=30)
            if ok.sum()==0: continue
            with np.errstate(all='ignore'):
                de=N*X2-X1**2;sl=(N*XY-X1*Y1)/de;ic=(Y1-sl*X1)/N;v=np.maximum(Y2-ic*Y1-sl*XY,0)/N;d=ic+sl*n(C[1],i0,i1)/ni-n(C[3],i0,i1)/ni;R+=[r for r,k in zip(zip(np.full(len(g),w),g,1e3*d,1e3*np.sqrt(v),(n(C[6],i0,i1)/ni-B/N)/bs,np.abs(n(C[6],l0,l1)/(l1-l0)-n(C[6],r0,r1)/(r1-r0))/bs),ok) if k]
        if len(R)<20: continue
        R=np.array(R);sd=1.4826*np.median(np.abs(R[:,2]))+.05
        for sg in(1,-1):
            q=sg*R[:,2]/np.hypot(sd,R[:,3]);j=q.argmax()
            if q[j]>3: o=again(L,own,R[j,1],R[j,0],s) if sg>0 and q[j]>5 else [];ph=((R[j,1]-own[1])/own[0])%1;O.append((tic,s,sg,R[j,1],R[j,0],sg*R[j,2],q[j],R[j,3],R[j,4],R[j,5],min(ph,1-ph)*own[0],len(o),float(np.median(o)) if o else np.nan))
    return O
if __name__=='__main__':
    J=[(k,v,D.E[k]) for k,v in D.data().items()];J.sort(key=lambda j:-len(j[1]))
    with Pool(4) as p: R=[x for r in p.imap_unordered(one,J,chunksize=4) for x in r]
    d=pd.DataFrame(R,columns='tic sector sign time width_h depth_ppt score side_ppt dbkg bkg_step days_from_eclipse covered other_med_ppt'.split());d.insert(0,'row_id',d.tic.map(D.S.C.reset_index().drop_duplicates('tic').set_index('tic').row_id));d['shared']=[((d.sector==s)&(d.sign==g)&((d.time-t).abs()<.5)).sum()-1 for s,g,t in zip(d.sector,d.sign,d.time)]
    d.round(3).to_csv(os.path.join(H,'long-dips.csv.gz'),index=False);k=d[(d.dbkg.abs()<1.5)&(d.bkg_step<1.5)&(d.shared<=3)];print(len(J),'rows;',len(d),'over 3;',{g:[int(((k.sign==g)&(k.score>x)).sum()) for x in(3,5,8,12)] for g in(1,-1)},'clean dips and rises over 3, 5, 8, 12')
