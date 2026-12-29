"""Where on the pixels the light of the lone dips goes missing (pixels from the star), beside the pairs' own eclipses.   python3 lone_dips_places.py > lone-dips-places-output.txt   (1 min)"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import second_clocks_fainter as X,numpy as np
SC=X.SC
J=[('R9284',s,x,20) for s,x in((2,1372.97),(9,1554.84),(29,2095.28),(35,2277.16),(62,2999.44),(89,3721.69),(95,3902.2))]+[('R9284',62,3002.1886,6),('R8508',9,1561.65,16),('R8508',9,1563.12,8),('R8508',89,3719.5,16),('R8508',36,2295.17,3),('R8295',39,2371.97,16),('R8295',39,2369.25,3),('R8230',40,2415.8,14),('R8230',40,2408.35,3),('R9353',34,2230.75,5),('R9353',34,2233.35,4),('R9353',34,2238.1,4)]
def f(j):
    r,s,x,h=j;q=X.q[X.q.review_id==r].iloc[0];SC._get((q.tic,s,q.ra,q.dec));return r,s,x,round(float(SC.spot(q.tic,s,x,h)),2)
with X.ProcessPoolExecutor(6) as p: [print(*z) for z in p.map(f,J)]
