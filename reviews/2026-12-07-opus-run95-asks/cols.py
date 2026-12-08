"""Column names and descriptions for one archive table.

    python cols.py gaiadr4.dr3_neighbourhood
"""
import sys
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
from tapschema import login, query

op = login()
t = sys.argv[1]
for r in query(op, "SELECT column_name, datatype, description FROM tap_schema.columns "
                   "WHERE table_name = '%s' ORDER BY column_name" % t):
    print("%-28s %-10s %s" % (r["column_name"], r["datatype"], (r["description"] or "")[:90]))
