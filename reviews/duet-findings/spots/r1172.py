"""R1172 (TIC 17000977), the one row with a clean wave whose leans say it turns against its orbit: the same test on TESS-SPOC's own light (sectors 24, 51, 78; 51 is ruined in QLP), each flux column, sector by sector.
Run from the repository root:  python3 reviews/duet-findings/spots/r1172.py > reviews/duet-findings/spots/r1172-output.txt   (20 s; network)"""
from spin import *
import urllib.request,io;from astropy.io import fits
from measure import one,cut;from waves import prep,model,power
o=table().set_index('row_id');r=o.loc['R1172'].copy();r['row_id']='R1172';W=r.W;phs=[(0.,W),(r.phase if r.phase==r.phase else .5,r.W2 if r.W2==r.W2 else W)]
R={}
for s in(24,51,78): R[s]=fits.open(io.BytesIO(urllib.request.urlopen(f'https://stpubdata.s3.amazonaws.com/mast/hlsp/tess-spoc/s{s:04d}/target/0000/0000/1700/0977/hlsp_tess-spoc_tess_phot_0000000017000977-s{s:04d}_tess_v1_lc.fits',timeout=60).read()))[1].data
for c in('SAP_FLUX','PDCSAP_FLUX'):
    L=[]
    for s,d in R.items():
        t=np.array(d['TIME'],float);f=np.array(d[c],float);k=np.isfinite(t)&np.isfinite(f)&(d['QUALITY']==0);t,f=t[k],f[k];L.append((s,t,f/np.median(f),np.median(np.diff(t))))
    E=[]
    for s,g in prep(L,r):
        G=4.113*np.linspace(.92,1.08,17);P=G[power(g,G)[0].argmax()];co,_,q,l,w,_=model(g,P)
        for kd,ph,ww,ta,cc in((0,0.,W,r.tau,r.c),(1,phs[1][0],phs[1][1],r.tau2 if r.tau2==r.tau2 else r.tau,r.c)):
            for s_,n,x,y,ex,t0 in cut([z for z in L if z[0]==s],r.P,r['T0'],ph,ww,phs):
                m=np.median(y);z=one(x,y/m,ww,ta,cc,ex)
                if z: a=w*(t0+z[1]/1440);E.append(dict(kind=kd,sector=s,n=n,t=t0,D=z[0],shift=z[1],shift_e=z[3],lean=z[2],lean_e=z[4],rho=z[5],s=np.array([-np.sin(a),np.cos(a),-2*np.sin(2*a),2*np.cos(2*a)])@co/l,se=0.,quality=q))
    E=pd.DataFrame(E);print('\n'+c);print(E[E.kind==0].drop(columns=['kind','se','rho']).round(4).to_string(index=False))
    for kd,n in((0,'primary'),(1,'second')):
        e=E[(E.kind==kd)&(E.lean_e<1)]
        if len(e)>4: print(n,'all sectors',{k:round(float(v),3) for k,v in fit(e).items() if k in('n','ratio','err','chi2')})
        for s in(24,51,78):
            v=e[e.sector==s]
            if len(v)>3: print('   sector',s,{k:round(float(u),3) for k,u in fit(v).items() if k in('n','ratio','err','chi2')})
