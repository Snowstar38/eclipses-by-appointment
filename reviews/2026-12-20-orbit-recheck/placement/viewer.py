"""Write the complete offline image viewer from the final scene and difference fits."""
from fit import imgs, pos, read_rows, np
from collections import defaultdict
from pathlib import Path
import json

fields=defaultdict(list)
for x in read_rows("field-members.csv"):
    fields[x["tic"]].append(x)
fits={(x['tic'],int(x['sector'])):x for x in read_rows('sectors.csv')}
records={}
for h in read_rows("hosts.csv"):
    t=h["tic"]
    target=fields[t][0]
    test=[target]+[x for x in fields[t][1:] if x['test']=='True']
    if t=="320524760":
        test+=[x for x in read_rows("wide320524760.csv") if x["source_id"]=="1418010944861247232"]
    dots=[[x['source_id'],x['phot_g_mean_mag']] for x in test]
    panels=[]
    for z in sorted(imgs[t]['sectors'],key=lambda z:z['sector']):
        s=z['sector']
        p=fits.get((t,s))
        item=dict(s=s,n=z['n_events_imaged'])
        panels.append(item)
        if not z.get("diff"):continue
        coords=pos(z,test)
        if p:
            coords+=[float(p['target_x'])-coords[0,0],float(p['target_y'])-coords[0,1]]
        item.update(a=np.ravel(z['direct']).tolist(),b=np.ravel(z['diff']).tolist(),
            xy=np.round(coords,4).tolist(),fit=z['diff_fit'][:2] if p else None,
            ref=p['reference'] if p else 'wcs',offset=p['target_reg_offset'] if p else '',
            d=round(z["ap_depth_ppt"],2) if z.get("ap_depth_ppt") is not None else None,
            snr=round(z['diff_peak_snr'],1),matched=str(s) in h['good_sectors'].split('|'))
    records[t]=dict(g=dots,panels=panels,tier=h['host_tier'],note=h['host_note'])
raw=json.dumps(records,ensure_ascii=True,separators=(',',':'),allow_nan=False)
assert '<' not in raw
doc=r'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Where did the light go? · S34EBs</title>
<style>
:root{color-scheme:dark;--sky:#0c1e30;--fg:#f6f5ec;--dim:#b2c6d5;--mint:#69e2d5;--sun:#ffc36b;--line:#31485e}
*{box-sizing:border-box}
body{background:var(--sky);color:var(--fg);font:16px/1.45 'Segoe UI',sans-serif;margin:0}
main{max-width:1120px;margin:auto;padding:28px 32px 48px}
body,button,input,select{font-variant-numeric:tabular-nums}
h1{font:normal clamp(33px,5vw,59px)/1.12 Georgia,serif;letter-spacing:-.03em;margin:6px 0 10px}
h2{font:normal clamp(26px,4vw,36px) Georgia,serif;margin:0}
h3{margin:10px 0 5px;font-size:20px;line-height:1.1}
strong{font-weight:600}
.bar,.nav,.keys,.links,.summary,.facts{display:flex;flex-wrap:wrap;align-items:center;gap:8px 17px}
.bar,.summary,.facts{justify-content:space-between}
.nav{gap:6px;margin-top:20px}
.tag,.stamp{text-transform:uppercase;font-size:12px;font-weight:700;letter-spacing:.12em;color:var(--mint)}
.stamp{color:var(--dim)}
p{max-width:86ch;margin:6px 0;color:var(--dim)}
button,input,select{min-height:40px;background:#132c42;border:1px solid #476277;color:var(--fg);border-radius:5px;font:inherit;padding:5px 11px}
input[type=checkbox]{min-height:0;accent-color:var(--mint)}
input[type=search]{width:158px}
button{cursor:pointer}
button:hover,button:focus-visible,input:focus-visible{border-color:var(--mint)}
button.primary{background:var(--mint);border-color:var(--mint);color:#092736;font-weight:650}
.links{font-size:14px;margin:7px 0 22px}
a{color:var(--mint);text-underline-offset:.2em}
.keys{font-size:14px;border-bottom:1px solid var(--line);padding:10px 0}
.keys span{display:flex;align-items:center;gap:5px}
.keys i{font-style:normal;font-weight:bold;font-size:20px}
#host{font-size:16px;font-weight:500}
#note{font-size:15px}
#row{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(308px,100%),1fr));gap:16px 25px;margin:6px 0 12px}
article{min-width:0;border-bottom:1px solid var(--line);padding-bottom:12px}
.duo{display:grid;grid-template-columns:1fr 1fr;gap:5px;}
canvas{width:100%;display:block;aspect-ratio:1;cursor:crosshair}
small{font-size:13px;color:var(--dim)}
small.ok,.mint{color:var(--mint)}
.gold{color:var(--sun)}
.facts{font-size:14px;margin:7px 0}
#probe{min-height:25px;color:var(--sun);font-size:15px}
details{margin-top:18px;color:var(--dim);font-size:14px}
summary{cursor:pointer;color:var(--fg);font-size:16px}
@media(max-width:650px){main{padding:18px 14px 34px}.stamp{font-size:10px}.nav{gap:5px}.keys{gap:4px 10px}}
</style></head>
<body><main>
<header class="bar"><span class="tag">S34EBs &nbsp; / &nbsp; TESS pixels</span><span class="stamp">20 December 2026</span></header>
<h1>Where did the light go?</h1>
<p>Each pair shows the same patch of sky. On the left, the stars outside eclipse. On the right, the light missing during eclipse. Look for the cross inside the ring.</p>
<form id="search" class="nav">
<label for="query">TIC</label><input type="search" id="query" list="choices" inputmode="numeric" placeholder="Star number" required>
<datalist id="choices"></datalist><button class="primary">Find</button>
<button id="back" type="button" aria-label="Previous target">←</button><button id="next" type="button" aria-label="Next target">→</button><small id="count"></small>
</form>
<div class="links"><a href="#198181362">A deepening eclipse</a><a href="#429808508">The neighbour eclipses</a><a href="#320524760">Beyond one arcminute</a><a href="#141809360">Six arcseconds apart</a></div>
<div class="summary"><h2 id="star"></h2><span id="host"></span></div>
<p id="note"></p>
<div class="keys">
<span><i class="mint">◯</i> Target</span><span><i>＋</i> Missing light</span><span><i class="gold">◇</i> Potential rival</span>
<label><input id="show" type="checkbox" checked> Markers</label>
<label><input id="lock" type="checkbox"> Match intensity scales across sectors</label>
</div>
<div id="row"></div>
<div id="probe" role="status"></div>
<details><summary>Reading these images</summary>
<p>Each panel spans 11 × 11 pixels at about 21 arcseconds per pixel. The detector rotates between visits. The orange diamonds mark Gaia DR3 neighbours that pass the expanded flux screen within 60″, plus the more distant rival in the TIC 320524760 example. The ring marks a position, not a confidence interval.</p>
<p>Direct images use a square-root stretch. For the difference, gold shows positive light loss and blue shows a brightening. Brightness is scaled to each panel unless the shared scale is selected. The two panels have different units of display contrast even with shared scaling.</p>
<p>The offset compares the missing-light centroid with the target after scene registration or fallback to the cube astrometry. Depth is measured independently through a 3 × 3 aperture and can be diluted. The placement limit only considers the source of the signal. A catalogue decision also requires timing and prior evidence checks.</p>
</details>
<script>
const data=__DATA__;
const $=id=>document.getElementById(id);
const ids=Object.keys(data), fmt=x=>String(x).replace(/\B(?=(\d{3})+(?!\d))/g,',');
$('choices').innerHTML=ids.map(t=>'<option value="'+t+'"></option>').join('');
let tic;
function plot(canvas,p,arr,isDef,lim,dots){
 const c=canvas.getContext('2d');canvas.width=canvas.height=660;
 const side=60,scale=Math.max(lim,1e-8);
 for(let y=0;y<11;y++)for(let x=0;x<11;x++){
   const z=arr[y*11+x];
   const v=Math.sqrt(Math.min(1,(isDef?Math.abs(z):Math.max(z,0))/scale));
   let color=isDef?(z>0?[255,193,94]:[82,137,229]):[231,241,245];
   c.fillStyle='rgb('+color.map((q,i)=>Math.round([6,15,26][i]*(1-v)+v*q)).join(',')+')';
   c.fillRect(x*side,(10-y)*side,side,side);
 }
 function mark(xy,shape,r,color){
   let [x,y]=xy;x=(x+.5)*side;y=(10.5-y)*side;
   c.beginPath();
   if(shape==='ring')c.arc(x,y,r,0,Math.PI*2);
   if(shape==='plus'){c.moveTo(x-r,y);c.lineTo(x+r,y);c.moveTo(x,y-r);c.lineTo(x,y+r)}
   if(shape==='diamond'){c.moveTo(x-r,y);c.lineTo(x,y-r);c.lineTo(x+r,y);c.lineTo(x,y+r);c.closePath()}
   c.lineWidth=9;c.strokeStyle='#06101ecc';c.stroke();c.lineWidth=5;c.strokeStyle=color;c.stroke();
 }
 if($('show').checked){
   p.xy.slice(1).forEach(x=>mark(x,'diamond',10,'#ffc36b'));
   mark(p.xy[0],'ring',30,'#69e2d5');
   if(p.fit)mark(p.fit,'plus',18,'#fff');
 }
 function read(e){
  const box=canvas.getBoundingClientRect(), x=(e.clientX-box.left)*11/box.width-.5,y=10.5-(e.clientY-box.top)*11/box.height;
  const dist=p.xy.map(([a,b])=>Math.hypot(a-x,b-y)),u=Math.min(...dist),j=dist.indexOf(u);
  const ij=Math.round(x)+11*Math.round(y);
  const near=u<.48?' · '+(j?'Rival':'Target')+' Gaia DR3 '+dots[j][0]+' · G '+(dots[j][1]?(+dots[j][1]).toFixed(2):'unknown'):'';
  if(ij>=0&&ij<121)$('probe').textContent='Sector '+p.s+' · Pixel ('+Math.round(x)+', '+Math.round(y)+') · '+(isDef?'Loss ':'Flux ')+arr[ij].toFixed(3)+' e⁻/s'+near;
 }
 canvas.onpointermove=read;canvas.onclick=read;
}
function render(){
 tic=location.hash.slice(1);
 if(!ids.includes(tic))tic='198181362';
 const z=data[tic],panels=z.panels.filter(p=>p.a);
 $('query').value=tic;$('count').textContent=fmt(ids.indexOf(tic)+1)+' of '+fmt(ids.length);
 $('star').textContent='TIC '+tic;$('host').textContent='Placement limit · '+z.tier;
 $('host').className=z.tier==='confirmed'?'mint':'gold';$('note').textContent=z.note;
 const row=$('row');row.replaceChildren();
 const max=key=>Math.max(0,...panels.flatMap(p=>p[key].map(Math.abs)));
 const ma=max('a'),mb=max('b');
 for(const p of z.panels){
  const a=document.createElement('article');row.appendChild(a);
  a.innerHTML='<div class="bar"><h3>Sector '+p.s+'</h3><small class="'+(p.matched?'ok':'')+'">'+(p.matched?'Matched':'No secure match')+'</small></div>';
  if(!p.a){a.innerHTML+='<p>No usable bracketing frames.</p>';continue}
  a.innerHTML+='<div class="duo"><div><small>Out of eclipse</small><canvas aria-label="Direct image"></canvas></div><div><small>Missing light</small><canvas aria-label="Difference image"></canvas></div></div><div class="facts"><strong>'+(p.offset?p.offset+'″ offset':'No accepted fit')+'</strong><span>'+(p.d===null?'':p.d.toFixed(2)+' ppt')+'</span></div><small>'+p.n+' event'+(p.n===1?'':'s')+' · Peak S/N '+p.snr+' · '+(p.ref==='scene'?'Scene fit':'Cube WCS')+'</small>';
  a.querySelectorAll('canvas').forEach((c,i)=>plot(c,p,i?p.b:p.a,i,$('lock').checked?(i?mb:ma):Math.max(...(i?p.b:p.a).map(Math.abs)),z.g));
 }
 $('probe').textContent=panels.length?'Point to a pixel or tap a marker to read its value.':'No images available for this target.';
}
$('search').onsubmit=e=>{e.preventDefault();const t=$('query').value.trim().replace(/^TIC\s*/i,'');if(!ids.includes(t)){$('probe').textContent='No such TIC in this review.';return}location.hash=t;render()};
$('next').onclick=()=>location.hash=ids[(ids.indexOf(tic)+1)%ids.length];
$('back').onclick=()=>location.hash=ids[(ids.indexOf(tic)+ids.length-1)%ids.length];
$('show').onchange=$('lock').onchange=window.onhashchange=render;render();
</script></main></body></html>'''
Path('inspect.html').write_text(doc.replace('__DATA__',raw),encoding='utf8',newline='')
