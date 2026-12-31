"""When the 64.5-day planet crosses the bright star from 2018 to 2030, with the spread of 60 draws of the joint fit -> forecast.csv.   python3 forecast.py"""
from full import *;import datetime
def cr(p): q,b,mb=unpack(p);m_,inn_,*_=bodies(q);M=np.r_[m_,mb*ME];e=np.hypot(b[1],b[2]);X=crossings(M,state(M,inn_,[(b[0],e,np.arctan2(b[2],b[1]),np.arccos(np.clip(b[3],-1,1)),b[4],b[5])]),1815.,5900.);return X
if __name__=='__main__':
    J_=json.load(open(H+'full.json'));p=np.array(J_['p']);C=np.array(J_['C']);p[19]=0;A=cr(p);g=np.random.default_rng(1);w,v=np.linalg.eigh(C);D=[]
    for _ in range(60):
        x=p+v@(np.sqrt(np.clip(w,0,None))*g.normal(size=20));r=fr(x);
        if r@r>J_['chi2']+60: continue
        X=cr(x);D.append([X[abs(X[:,0]-a).argmin()] for a in A[:,0]])
    D=np.array(D);print(len(D),'draws kept');import csv;wr=csv.writer(open(H+'forecast.csv','w'),lineterminator='\n');wr.writerow('btjd utc err_h height height_err length_h'.split())
    for i,a in enumerate(A):
        if a[1]/R[0]>1+p[18]: continue
        h=a[1]/R[0];L_=2*np.sqrt(max((1+p[18])**2-h*h,0))*R[0]/a[2]*24;u_=datetime.datetime(2014,12,8,12)+datetime.timedelta(days=float(a[0]));row=(round(a[0],3),u_.strftime('%Y-%m-%d %H:%M'),round(float(D[:,i,0].std())*24,2),round(h,3),round(float((D[:,i,1]/R[0]).std()),3),round(L_,1));wr.writerow(row)
        if a[0]>4380 and a[0]<5200: print(*row)
