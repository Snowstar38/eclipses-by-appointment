"""Catalogue rows in star clusters: Gaia DR3 source ids matched to the member lists of the Unified Cluster Catalogue (Perren et al. 2023; github.com/ucc23/ucc, assets/, checkout of June 2026).
For each match: proper motion and parallax against the members' median, and height above the members' own colour-magnitude sequence.
Run:  python3 membership.py <path to a ucc checkout>   (writes members.csv)"""
import sys,os,glob,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));U=sys.argv[1]
M=pd.concat([pd.read_csv(f,dtype={'Source':str}) for f in glob.glob(U+'/assets/members/*.gz')]);C=pd.read_csv(glob.glob(U+'/assets/clusters_*.csv.gz')[0]);C['key']=C.fnames.str.split(';').str[0]
S=pd.read_csv(os.path.join(H,'..','..','..','catalogue','systems-table.csv'),dtype=str);J=S.merge(M,left_on='gaia_dr3_source_id',right_on='Source').merge(C,left_on='name',right_on='key',suffixes=('','_c'))
print(len(M),'members of',M.name.nunique(),'clusters;',J.row_id.nunique(),'of',len(S),'rows matched');O=[]
for _,r in J.iterrows():
    m=M[(M.name==r['name'])&(M.Source!=r.Source)];b=m[m.Gmag<16];mad=lambda x:1.4826*np.nanmedian(np.abs(x-np.nanmedian(x)))
    z=[(float(r[c])-np.nanmedian(b[c]))/np.hypot(max(mad(b[c]),.03),r['e_'+c]) for c in('pmRA','pmDE','Plx')]
    x=r['BP-RP'];n=m[(np.abs(m['BP-RP']-x)<max(.05,.04*x))&(m.probs>.5)];s=np.sort(n.Gmag)
    rv=m.RV[(m.e_RV<3)];d=np.nanmedian(n.Gmag)-r.Gmag if len(n)>=5 else np.nan
    O.append(dict(row_id=r.row_id,tic=r.tic,gaia_dr3=r.Source,ra_deg=r.ra_deg,dec_deg=r.dec_deg,G=r.Gmag,bp_rp=x,period_d=r.eclipse_period_d,depth_ppt=r.primary_depth_ppt,cluster=r.Name,age_Myr=r.age,met=r.met,Av=r.av,cluster_pc=r.dist_plx_pc,n_members=r.N_membs,cluster_quality=r.UTI,duplicate_share=r.P_dup,prob=r.probs,z_pmra=z[0],z_pmdec=z[1],z_plx=z[2],mag_above_sequence=d,n_sequence=len(n),rv=r.RV,rv_err=r.e_RV,cluster_rv=np.nanmedian(rv) if len(rv)>3 else np.nan,n_rv=len(rv)))
O=pd.DataFrame(O).sort_values('cluster_quality',ascending=False).round(3);O.to_csv(os.path.join(H,'members.csv'),index=False);pd.set_option('display.width',260);print(O.drop(columns=['gaia_dr3','ra_deg','dec_deg','met']).to_string(index=False))
