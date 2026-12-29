"""Rebuilds the list of findings in README.md from the topic folders' own README.md files: every entry's bold headline and its status ('part solid' where an entry holds both solid and tentative or open points).  The text above the marker line in README.md is kept as written.
Run from the repository root after changing an entry:  python3 reviews/duet-findings/index.py"""
import os,re
H=os.path.dirname(os.path.abspath(__file__));TOPICS='triples circumbinary masses gaia-geometry yield edge-on faint-giants timing heartbeats flares spots xrays ultraviolet infrared spherex k2 spectra white-dwarfs clusters wide-companions old-stars circularisation orientations gaia-errors host-table ffi-pixels novelty paper-text'.split();MARK='<!-- list of findings: written by index.py -->'
def entries(p):
    s=open(p,encoding='utf-8').read();t=s.split('\n',1)[0].lstrip('# ');O=[]
    for b in re.split(r'(?m)^(?=- \*\*)',s)[1:]:
        m=re.match(r'- \*\*(.+?)\*\*',b,re.S);h=m.group(1).strip();st=[x.lower() for x in re.findall(r'(?<![A-Za-z`])(Solid|Tentative|Open)\b',b)]
        if len(h)<60: r=re.sub(r'\s+',' ',b[m.end():]).strip();q=re.match(r'(.{20,260}?[.;:])(?= |$)',r);h=h.rstrip('.')+': '+q.group(1) if q and not h.endswith('.') else h
        O.append((h,(st[-1] if len(set(st))==1 else 'part solid' if 'solid' in st else 'tentative') if st else ''))
    return t,O
if __name__=='__main__':
    T=[(d,*entries(os.path.join(H,d,'README.md'))) for d in TOPICS if os.path.exists(os.path.join(H,d,'README.md'))];f=os.path.join(H,'README.md');s=open(f,encoding='utf-8').read().split(MARK)[0];o=[MARK,'']
    for d,t,E in T:
        o+=[f'## {t}','',f'In full: [`{d}/README.md`]({d}/README.md).','']+[f'- {h}'+(f' *({x})*' if x else '') for h,x in E]+['']
    open(f,'w',encoding='utf-8').write(s+'\n'.join(o).rstrip('\n')+'\n');print(sum(len(E) for _,_,E in T),'entries,',len(s)+len('\n'.join(o)),'characters')
