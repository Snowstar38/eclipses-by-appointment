"""What R2916's pair does next under each solution of its light (r2916-solutions.json, from `switch_photodyn.py R2916 light`):
the primary's depth, the secondary's phase, the pair's eccentricity, by year (point masses, 16 steps an orbit: read nothing past e 0.5).
Run: python3 reviews/duet-findings/triples/r2916_future.py > reviews/duet-findings/triples/r2916-future-output.txt"""
import os,json,math,numpy as np
import switch_photodyn as S
A=S.A;S.setup('R2916');yr=lambda t:2000+(t+2457000-2451544.5)/365.25
for q in json.load(open(os.path.join(S.H,'r2916-solutions.json'))):
    p=np.array(q['x']);x,v,m=A.state(p,False);h=.2;Tm=26000;X,V=A.track(x,v,m,h,int(Tm/h));t=A.T0R+h*np.arange(len(X))
    d=np.linalg.norm(X[:,1]-X[:,0],axis=1)
    r=X[:,1]-X[:,0];u=V[:,1]-V[:,0];mu=S.A.G*(m[0]+m[1]);sm=1/(2/d-(u**2).sum(1)/mu);L=np.cross(r,u);ec=np.sqrt(np.maximum(0,1-(L**2).sum(1)/mu/sm))   # osculating
    w=int(round(p[0]*3/h));n=len(d)//w;e=np.median(ec[:n*w].reshape(n,w),1);ty=yr(t[:n*w].reshape(n,w).mean(1))
    E=[np.array([[o[1],o[2],o[3]] for o in S.seasons(p,1000,14000,9.) if o[0]==k]) for k in(1,-1)]
    print('chi2 %.1f, tilt %.1f deg, m3 %.2f, masses %.2f %.2f'%(q['chi2'],S.tilt(p),p[11],p[12],p[13]))
    for Y in(2019,2021,2023,2025,2027,2029,2031,2033,2035,2040,2045,2050):
        i=np.abs(ty-Y).argmin();s=''
        for F in E:
            k=np.abs(yr(F[:,0])-Y)<.25;s+=' %5.1f'%(1e3*F[k,2].mean()) if k.any() else '     -'
        k=np.abs(yr(E[0][:,0])-Y)<.25;ph=[]
        for T in E[0][k,0]:
            u=E[1][:,0]-T;u=u[(u>0)&(u<p[0])]
            if len(u): ph.append(u[0]/p[0])
        print('  %d  depths, ppt%s  secondary at phase %s  e %.4f'%(Y,s,'%.4f'%np.mean(ph) if ph else '-',e[i]))
    for g in(.01,.1,.5): j=np.where(e>g)[0];print('  e passes %.2f in %s'%(g,'%.0f'%ty[j[0]] if len(j) else 'none by %.0f'%ty[-1]))
