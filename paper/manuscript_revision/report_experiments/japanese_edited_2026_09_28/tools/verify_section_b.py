from pathlib import Path
import re,json,hashlib
P=Path('paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28');F=P/'frozen_through_appendix_a'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r={'frozen_text':{},'frozen_assets':{},'table_data':{}}
for n in ['camera','full','compressed']:
 name=n+'_ja.tex';a=(P/name).read_text();b=(F/name).read_text()
 start=r'\section{構成要素の寄与}' if n=='camera' else r'\section'+('*' if n=='compressed' else '')+'{補助実験 2：構成要素の寄与}'
 end=r'\section{有限格子の影響}' if n=='camera' else r'\section'+('*' if n=='compressed' else '')+'{補助実験 3：有限格子の影響}'
 r['frozen_text'][name]={'through_A_equal':a[:a.index(start)]==b[:b.index(start)],'C_and_later_equal':a[a.index(end):]==b[b.index(end):]}
 assert all(r['frozen_text'][name].values()), name
for f in F.rglob('*'):
 if not f.is_file():continue
 rel=f.relative_to(F)
 if f.suffix not in ['.tex','.png','.pdf']:continue
 if f.name.startswith(('camera_ja','full_ja','compressed_ja','table_ablation42','ablation42')) or f.name=='floats_ja.tex':continue
 current=P/rel;r['frozen_assets'][str(rel)]=digest(f)==digest(current)
 assert r['frozen_assets'][str(rel)],str(rel)
a=(P/'floats_ja.tex').read_text().split(r'\newcommand{\FigOracle}')[1];b=(F/'floats_ja.tex').read_text().split(r'\newcommand{\FigOracle}')[1]
r['frozen_assets']['FigOracle']=a==b;assert a==b
for f in sorted(P.glob('table_ablation42*.tex')):
 def rows(text):
  out=[]
  for line in text.splitlines():
   if '&' not in line or not line.rstrip().endswith(r'\\'):continue
   if not re.match(r'^\s*(?:\\texttt|&|(?:\\textbf\{)?\d)',line):continue
   out.append(re.sub(r'\s+',' ',line.strip()))
  return out
 old=rows((F/f.name).read_text());new=rows(f.read_text());r['table_data'][f.name]={'rows':len(new),'unchanged':old==new};assert old==new,f.name
r['rendered_frozen_pages']={}
for i in range(1,6):
 name=f'camera_ja-{i:02d}.png';new=Path('tmp/pdfs/japanese_audit/final')/name
 r['rendered_frozen_pages'][name]=digest(F/name)==digest(new)
 assert r['rendered_frozen_pages'][name],name
(P/'sections_1_a_frozen_validation.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps(r,ensure_ascii=False,indent=2))
