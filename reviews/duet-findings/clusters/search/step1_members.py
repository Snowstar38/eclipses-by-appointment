"""Step 1. Members (probability 0.5 and up, G < 13.7) of the well-defined clusters within 520 pc in the Unified Cluster Catalogue.  Run: python3 step1_members.py <ucc checkout>  (writes members-searched.csv in ~/.cache/duet-clusters)"""
import sys;import os;H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters');os.makedirs(K,exist_ok=True)
import pandas as pd,glob,os,numpy as np
U=sys.argv[1]+'/assets'
C=pd.read_csv(glob.glob(U+'/clusters_*.gz')[0]);C['key']=C.fnames.str.split(';').str[0]
c=C[(C.UTI>.85)&(C.dist_plx_pc<520)&(C.P_dup<.5)&(C.bad_oc=='n')];print(len(c))
M=pd.concat([pd.read_csv(f,dtype={'Source':str}) for f in glob.glob(U+'/members/*.gz')])
m=M[M.name.isin(c.key)&(M.Gmag<13.7)&(M.probs>=.5)].merge(c[['key','Name','age','dist_plx_pc','UTI']],left_on='name',right_on='key')
m=m.sort_values('UTI').drop_duplicates('Source',keep='last');print(len(m));print(m.groupby('Name').agg(n=('Source','size'),age=('age','first'),d=('dist_plx_pc','first')).sort_values('n',ascending=False).to_string())
m.to_csv(K+'/sel.csv',index=False)
