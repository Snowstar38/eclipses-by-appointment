"""Review sheets for visual checks of the chosen timings and alternatives. Optional Pillow dependency."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from eclib import CACHE
from summarize import HERE
import json,csv

def draw_profile(panel, x,y, series, width,height, color,reference=None, scale=None):
    v=(np.array(series,float)-1)*1e3
    if scale is None:
        lo,hi=np.nanpercentile(v,[0,99])
        scale=(lo,hi)
    lo,hi=scale
    if not np.isfinite(lo+hi) or hi<=lo:return
    if reference is not None:
        base=float(np.clip((reference-lo)/(hi-lo),0,1))
        panel.line((x,y+height*(1-base),x+width,y+height*(1-base)),fill='#d9dce0',width=1)
    xx=x+(np.arange(len(v))+.5)*width/len(v)
    yy=y+height*(1-np.clip((v-lo)/(hi-lo),0,1))
    pts=[(a,b) for a,b in zip(xx,yy) if np.isfinite(b)]
    if len(pts)>1:panel.line(pts,fill=color,width=1)
    for a,b in pts:
        panel.point((a,b),fill=color)

def main():
    rows=list(csv.DictReader((HERE/'phot.csv').open()))
    def key(row):
        if row['tier']=='hold':return (2,0)
        d=float(row['depth_ppt']); h=float(row['duration_h'])
        return (int(row['tier']=='confirmed'),-max(float(row['wave_ppt'])/d,abs(float(row['brightening_ratio']))*4,float(row['timing_rms_min'])/h*.15,20/float(row['fold_snr'])))
    rows.sort(key=key)
    path=CACHE/'sheets';path.mkdir(exist_ok=True)
    for first in range(0,len(rows),48):
        im=Image.new('RGB',(1440,1104),'#fafafa')
        dr=ImageDraw.Draw(im)
        for i,row in enumerate(rows[first:first+48]):
            t=row['tic']
            r=json.loads((HERE/'stars'/f'{t}.json').read_text())
            x=i%4*360; y=i//4*92
            dr.rectangle((x,y,x+359,y+91),fill='white',outline='#d0d0d0')
            c={'hold':'#b40012','probable':'#a95300','confirmed':'#0c4664'}[row['tier']]
            dr.text((x+5,y+3),f"{t}   {row['period_days'][:6]} d   {row['depth_ppt'][:5]} ppt   {row['primary_events']} x   {row['timing_rms_min'][:4]} m",fill=c,font=ImageFont.load_default(size=13))
            if not 'fold_raw' in r:continue
            draw_profile(dr,x+4,y+24,r['fold_raw'],118,60,'#877987')
            if 'fold_full' in r:draw_profile(dr,x+126,y+24,r['fold_full'],119,60,c,0)
            if 'fold_prim' in r:draw_profile(dr,x+249,y+24,r['fold_prim'],105,60,'#08786d',0)
        im.save(path/f'{first//48:02}.png')

if __name__=='__main__':main()
