"""Every row with an eclipse template: those of timing/light-travel and timing/orbits-turning, and more-rows.csv.  Imported by the other scripts here."""
import os,sys;_H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[_H+'../masses/lopsided',_H+'../timing/light-travel']
import pandas as pd,tilt
def table():
    a=tilt.table();b=pd.read_csv(_H+'more-rows.csv');c=pd.concat([a,b[~b.row_id.isin(a.row_id)]],ignore_index=True);c["tic"]=c.tic.astype(int);return c
