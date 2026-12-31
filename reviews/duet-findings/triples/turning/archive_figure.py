"""archive.svg: each old dip's depth, foretold and seen, from archive.csv.   python3 archive_figure.py"""
import os,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';d=pd.read_csv(H+'archive.csv');d=d[d.model_peak>3];C={'ASAS-3 V':'#eb6834','ASAS-SN V':'#1baf7a','ASAS-SN g':'#2a78d6'};N={'ASAS-3 V':'ASAS-3, 2000-2009','ASAS-SN V':'ASAS-SN V, 2012-2018','ASAS-SN g':'ASAS-SN g, 2018-2026'}
o=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 440" font-family="Helvetica,Arial,sans-serif" font-size="13" fill="#333"><rect width="860" height="440" fill="#fff"/>']
for q,(s,ti) in enumerate((('r5731','R5731: fitted to TESS 2021-2025'),('r5792','R5792: fitted to TESS 2018-2026'))):
    x0,y0,w=60+q*410,370,310;X=lambda v:x0+v*w/55;Y=lambda v:y0-v*w/55;o.append(f'<text x="{x0}" y="34" font-size="15" font-weight="bold">{ti}</text>')
    for v in range(0,51,10): o.append(f'<line x1="{X(0)}" x2="{X(55)}" y1="{Y(v)}" y2="{Y(v)}" stroke="#e6e6e6"/><text x="{x0-8}" y="{Y(v)+4}" text-anchor="end">{v}</text><text x="{X(v)}" y="{y0+18}" text-anchor="middle">{v}</text>')
    o.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(55)}" y2="{Y(55)}" stroke="#999" stroke-dasharray="4 4"/><text x="{X(27)}" y="{y0+38}" text-anchor="middle">light lost, foretold for that moment, %</text>')
    for r in d[d.star==s].sort_values('survey').itertuples(): c=C[r.survey];o.append(f'<line x1="{X(r.model):.1f}" x2="{X(r.model):.1f}" y1="{Y(r.depth-r.error):.1f}" y2="{Y(r.depth+r.error):.1f}" stroke="{c}" stroke-opacity=".6"/><circle cx="{X(r.model):.1f}" cy="{Y(r.depth):.1f}" r="4" fill="{c}" stroke="#fff"/>')
o.append('<text transform="translate(18,215) rotate(-90)" text-anchor="middle">light lost, seen, %</text>')
for i,(k,n) in enumerate(N.items()): o.append(f'<circle cx="{80+i*190}" cy="428" r="4.5" fill="{C[k]}"/><text x="{90+i*190}" y="432">{n}</text>')
open(H+'archive.svg','w').write('\n'.join(o)+'\n</svg>\n')
