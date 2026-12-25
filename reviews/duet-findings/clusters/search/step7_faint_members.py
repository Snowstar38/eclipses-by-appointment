"""Step 7. The fainter members: G 13.2-17.2 in clusters within 460 pc, and their TIC numbers.  Run: python3 step7_faint_members.py <ucc checkout>; then set TAG=2 and run step2_tic.py  (writes sel2.csv)"""
import sys;import os;H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters');os.makedirs(K,exist_ok=True)
import pandas as pd,glob,os,numpy as np
U=sys.argv[1]+'/assets'
C=pd.read_csv(glob.glob(U+'/clusters_*.gz')[0]);C['key']=C.fnames.str.split(';').str[0]
c=C[(C.UTI>.55)&(C.dist_plx_pc<460)&(C.P_dup<.5)&(C.bad_oc=='n')];print(len(c))
M=pd.concat([pd.read_csv(f,dtype={'Source':str}) for f in glob.glob(U+'/members/*.gz')])
m=M[M.name.isin(c.key)&(M.Gmag>=13.2)&(M.Gmag<17.2)&(M.probs>=.5)].merge(c[['key','Name','age','dist_plx_pc','UTI']],left_on='name',right_on='key')
m=m.sort_values('UTI').drop_duplicates('Source',keep='last');print(len(m));print(m.groupby('Name').agg(n=('Source','size'),age=('age','first'),d=('dist_plx_pc','first')).sort_values('n',ascending=False).to_string())
m.to_csv(K+'/sel2.csv',index=False)
