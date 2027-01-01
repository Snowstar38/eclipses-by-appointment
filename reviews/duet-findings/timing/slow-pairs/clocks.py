"""Which slow pairs leave their clock -> clocks.csv, one row a star; eclipses.csv gets a column use.   python3 clocks.py [eclipses.csv]
One steady clock for both kinds of eclipse, with errors of the timing, a share of the eclipse's length (spots) and a floor of 3 min; single wild eclipses are struck out and counted."""
import os,sys,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';q=pd.read_csv(os.path.expanduser('~/.cache/slow/rows.csv'),low_memory=False).drop_duplicates('row_id').set_index('row_id');sec=pd.read_csv(H+'second.csv').set_index('row')
F=sys.argv[1] if len(sys.argv)>1 else H+'eclipses.csv';d=pd.read_csv(F);d['use']=(d.depth_ppt>6*d.depth_err)&(d.mid_err>0)&(d.mid_err<.06)&(d.chi2<8)&(d.sky_ppt.abs()<30*d.depth_ppt)
# the star's own run of depth and length: throw out what is not the same eclipse
for (r,k),g in d[d.use].groupby(['row','kind']):
    m,w=g.depth_ppt.median(),g.width_h.median();d.loc[g.index[(g.depth_ppt<.4*m)|(g.depth_ppt>2.5*m)|(g.width_h<.5*w)|(g.width_h>1.8*w)],'use']=False
def line(t,k,n,e):
    A=np.c_[k==0,k==1,n].astype(float);A=A[:,A.any(0)];c,*_=np.linalg.lstsq(A/e[:,None],t/e,rcond=None);return t-A@c,c[-1],len(t)-A.shape[1]
O=[]
for r,g in d[d.use].groupby('row'):
    P=q.Puse[r];t,k,n=g.mid.values,g.kind.values,g.lap.values.astype(float);e=np.sqrt(g.mid_err.values**2+.002**2+(.012*g.width_h.values/24)**2+(.35*g.width_h.values/24*np.minimum(3*g.depth_err/g.depth_ppt,1).values)**2)
    nk=len(set(k));
    if len(t)<nk+2 or len(set(n))<3: continue
    res,P_,nd=line(t,k,n,e);c=(res/e)**2;c0=c.sum();b=c0;bad='';
    if len(t)>nk+2 and c0/nd>3:      # one wild point?
        V=[]
        for i in range(len(t)):
            j=np.arange(len(t))!=i
            if len(set(k[j]))<nk or len(set(n[j]))<2: V.append(1e99);continue
            a,_,_=line(t[j],k[j],n[j],e[j]);V.append(((a/e[j])**2).sum())
        i=int(np.argmin(V));b=V[i];bad=f'{g.mid.values[i]:.2f}'
    O.append((r,q.tic[r],q.gaia_g_mag[r],P_,q.gaia_orbit_period_d[r],nk,len(t),nd,round(c0/nd,1),round(b/max(nd-1,1),1),bad,round(float(np.sqrt(np.mean(res**2))*24),2),round(float(np.abs(res).max()*24),2),round(float(np.median(e)*24),2),round(float(np.median(g.width_h)),1),round(float(np.median(g.depth_ppt)),1),round(float(np.ptp(t)),0)))
c=pd.DataFrame(O,columns='row tic g period gaia_period kinds eclipses free chi2 chi2_less_one wild rms_h worst_h err_h width_h depth_ppt span_d'.split()).sort_values('chi2_less_one',ascending=False);c.to_csv(H+'clocks.csv',index=False);d.to_csv(F,index=False)
print(len(c),'stars timed three laps or more; reduced chi2 over 5 with any one eclipse left out:',int((c.chi2_less_one>5).sum()));pd.set_option('display.width',220);pd.set_option('display.max_rows',500)
if __name__=='__main__': print(c[(c.chi2_less_one>4)].to_string(index=False)); print(c.chi2.describe())
