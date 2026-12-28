"""The long eclipses met on Gaia's dates by the lens search (lens_dates.py): a trapezoid on a slope fitted to each, against the central length its DR4 orbit foretells.  on-dates-light.npz: BTJD and light (QLP, 30 min).  Writes on-dates.csv."""
import os,numpy as np,pandas as pd;from scipy.optimize import curve_fit
D=os.path.dirname(os.path.abspath(__file__))+'/';Z=np.load(D+'on-dates-light.npz')
# tic: DR4 id, G-star Tmag, period, error, nearest line-up on Gaia's orbit carried to the eclipse, its error, R1, central length (h)
G={423613859:(6196793314478492928,11.84,509.721,.94,3774.23,5.8,1.44,17.7),464547403:(6435056526443660928,13.73,574.751,1.51,1668.47,3.9,.84,11.8),275226438:(1965855567028109312,13.15,992.715,4.16,3390.78,11.6,1.53,23.9),
 79934985:(5533131669365604736,10.42,379.419,.51,2977.38,3.2,1.71,19.2),116102051:(1344827309181739008,12.04,407.667,.51,2729.41,2.9,1.55,16.9)}
f=lambda t,c,d,T,q,a,b:(1+a+b*(t-c))*(1-d*np.clip((T/2-abs(t-c))/(q*T/2),0,1));O=[]
for k in Z.files:
    i,s=map(int,k.split('_'));t,y=Z[k].T;c=t[y.argmin()];p,C=curve_fit(f,t,y,[c,1-y.min(),.9,.6,.01,0],maxfev=9999,bounds=([c-.5,0,.1,.05,-.1,-.1],[c+.5,1,2.5,1,.1,.1]));e=np.sqrt(np.diag(C));g=G[i];due=g[4]+round((p[0]-g[4])/g[2])*g[2]
    O.append(dict(tic=i,gaia_dr4=g[0],Tmag=g[1],gaia_period_d=g[2],gaia_period_error=g[3],sector=s,mid_btjd=round(p[0],4),mid_error=round(max(e[0],.001),4),depth_pct=round(100*p[1],2),length_h=round(24*p[2],1),foretold_central_h=g[7],late_d=round(p[0]-due,2),foretold_error_d=g[5]))
d=pd.DataFrame(O);d.to_csv(D+'on-dates.csv',index=False);print(d.drop(columns='gaia_dr4').to_string(index=False));a=d[d.tic==79934985].mid_btjd.values;print('TIC 79934985 period',round((a[1]-a[0])/2,3),'next',[round(a[1]+k*(a[1]-a[0])/2,2) for k in(1,2,3,4)])
