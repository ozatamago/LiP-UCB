from pathlib import Path
from PIL import Image,ImageDraw
from pypdf import PdfReader
import pdfplumber,json,re,hashlib
ROOT=Path('/Users/yusuke/Desktop/Program/LiP-UCB');p=ROOT/'paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28';v=ROOT/'tmp/pdfs/japanese_audit/final'
result={}
for name in ['compressed_ja','full_ja','camera_ja']:
 f=p/(name+'.pdf');r=PdfReader(f);dests=r.named_destinations;bad=[];links=0
 for n,pg in enumerate(r.pages,1):
  for ar in pg.get('/Annots',[]):
   an=ar.get_object();dest=an.get('/Dest')
   if dest is None:dest=an.get('/A',{}).get('/D')
   if dest is not None:
    links+=1
    if isinstance(dest,str) and dest not in dests:bad.append([n,dest])
 fonts=[]
 with pdfplumber.open(f) as pdf:
  for j,page in enumerate(pdf.pages,1):
   # Font sizes are measured on Japanese prose and table labels, not math subscripts.
   cs=[c['size'] for c in page.chars if '\u3040'<=c['text']<='\u9fff']
   fonts.append([j,round(min(cs),2) if cs else None])
 log=(p/(name+'.log')).read_text()
 warnings=[x for x in log.splitlines() if any(y in x for y in ['Overfull','Missing character','LaTeX Warning:','Package hyperref Warning:','Float too large'])]
 result[name]={'pages':len(r.pages),'internal_links':links,'broken_links':bad,'warnings':warnings,'min_japanese_font_by_page':fonts,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
 files=[v/(name+'-'+str(i).zfill(len(str(len(r.pages))))+'.png') for i in range(1,len(r.pages)+1)]
 for start in range(0,len(files),4):
  c=Image.new('RGB',(1400,2020),'#ddd');d=ImageDraw.Draw(c)
  for j,png in enumerate(files[start:start+4]):
   im=Image.open(png);im.thumbnail((690,980));x=j%2*700;y=j//2*1010;c.paste(im,(x,y+25));d.text((x+8,y+5),png.stem,fill='black')
  c.save(v/(name+f'-sheet-{start//4}.jpg'))
(p/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
for k,x in result.items():print(k,x['pages'],'pages',x['internal_links'],'links','warnings',x['warnings'],'broken',x['broken_links'],'min fonts',x['min_japanese_font_by_page'])
