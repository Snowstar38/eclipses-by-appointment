import sys,csv,math; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from lib import *
R='/home/user/eclipses-by-appointment'
rows=list(csv.reader(open(R+'/catalogue/systems-table.csv',encoding='utf-8-sig')))
hdr=rows[0]; print(hdr[:14])
Q=queue()
mine_=[q for q in Q.values() if q['batch'] in ('09','10')]
for q in mine_:
    ra=float(q['ra_deg']); dec=float(q['dec_deg'])
    for r in rows[1:]:
        try: ra2=float(r[5]); dec2=float(r[6])
        except: continue
        d=math.hypot((ra-ra2)*math.cos(math.radians(dec)),dec-dec2)*3600
        if d<400:
            print(q['tic'],q['batch'],'house',r[0],r[1],'TIC',r[2],f'sep {d:.1f}"','Tmag/G',r[7],r[8],'P',r[9],'depth',r[10])
