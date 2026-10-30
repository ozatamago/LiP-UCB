"""Check preserved source files, numeric rows, plotted data, and PDF structure."""
from pathlib import Path
import hashlib,json,re,subprocess
from pypdf import PdfReader
import pdfplumber
OUT=Path(__file__).resolve().parents[1];SRC=OUT.parent/'japanese_edited_2026_09_28'
report={}
manifest=json.loads((OUT/'source_manifest.json').read_text())
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in manifest.items())
report['unchanged_japanese_files']=len(manifest)
for p in OUT.glob('table*_en.tex'):
 if not (SRC/p.name.replace('_en.tex','_ja.tex')).exists():continue
 def rows(text):
  out=[]
  for line in text.splitlines():
   if '&' not in line or any(x in line for x in ['caption','shortstack','95\\%','\\toprule']):continue
   if not re.search(r'&\s*\$?(?:\\(?:mathbf|boldsymbol|textbf)\{)?\d',line):continue
   out.append(re.findall(r'[-+]?\d+(?:\.\d+)?',line))
  return out
 a=rows((SRC/p.name.replace('_en.tex','_ja.tex')).read_text());b=rows(p.read_text())
 if p.name == 'table_prod_suite_en.tex':
  # Only Zooming values and the per-problem winner formatting may change.
  old_lines=[x for x in (SRC/p.name.replace('_en.tex','_ja.tex')).read_text().splitlines() if '&' in x]
  new_lines=[x for x in p.read_text().splitlines() if '&' in x]
  for old,new in zip(old_lines,new_lines):
   if old.startswith('Zooming &'):
    continue
   if old.startswith(r'\texttt{'):
    old_cells=old.split('&'); new_cells=new.split('&')
    for j,(aa,bb) in enumerate(zip(old_cells,new_cells)):
     if j!=5:
      assert re.findall(r'[-+]?\d+(?:\.\d+)?',aa)==re.findall(r'[-+]?\d+(?:\.\d+)?',bb),(p.name,j)
  report[p.name]={'unchanged_non_zooming_values':True,'zooming_verified_from_rerun':True}
  continue
 assert a==b,p.name
 report[p.name]={'numeric_rows':len(a),'equal':True}
for filename,keys in [('appendix_a_plot_validation.json',['plotted']),('section_b_plot_validation.json',['figures']),('appendix_c_figure_data.json',['q','zeta','regret','reach'])]:
 a=json.loads((SRC/filename).read_text());b=json.loads((OUT/filename).read_text())
 assert all(a[k]==b[k] for k in keys),filename
 report[filename]='identical plotted statistics'
for p in OUT.glob('*.tex'):assert not re.search('[\u3040-\u30ff\u3400-\u9fff]',p.read_text()),p.name
for lang,root in [('ja',SRC),('en',OUT)]:
 s=(root/f'benchmark_definitions_{lang}.tex').read_text();formulas=s[s.index('\\begin{align*}'):s.index('\\end{align*}')]
 if lang=='ja':expected=formulas
 else:assert formulas==expected
old_tables=re.findall(r'\\begin\{tabular\}.*?\\end\{tabular\}',(OUT/'table_prod_suite_en.tex').read_text(),re.S)
for i,name in enumerate(['table_prod_summary_en.tex','table_prod_gaussian_absolute_en.tex']):
 new_tables=re.findall(r'\\begin\{tabular\}.*?\\end\{tabular\}',(OUT/name).read_text(),re.S)
 assert new_tables==[old_tables[i]],name
 report[name]='merged and split table blocks agree'
# Validate all updated Gaussian table cells and summary rows against current data.
import numpy as np
ROOT=OUT.parents[3]
summary=json.loads((ROOT/'results/revision_4_1_sigma_corrected/prod_summary.json').read_text())
rows=json.loads((ROOT/'results/revision_4_1_sigma_corrected/prod_e1.json').read_text())
methods=['LiP-UCB','GridUCB coarse','GridUCB matched','HOO','Zooming','HCT','POO','PCT','StoSOO']
for line in (OUT/'table_prod_gaussian_absolute_en.tex').read_text().splitlines():
 if not line.startswith(r'\texttt{'):continue
 parts=line.split('&');bench=parts[0].strip()[8:-1].replace(r'\_', '_')
 means=[]
 for method,cell in zip(methods,parts[1:]):
  values=np.array([r[5] for r in rows if r[1]==method and r[2]==bench and r[3]=='gaussian'])
  assert len(values)==40
  assert re.findall(r'\d+\.\d+',cell)==[f'{values.mean():.1f}',f'{values.std(ddof=1):.1f}']
  means.append(values.mean())
 assert sum('boldsymbol' in c for c in parts)==1
 assert 'boldsymbol' in parts[1+int(np.argmin(means))]
for line in (OUT/'table_prod_summary_en.tex').read_text().splitlines():
 method=line.split(' & ')[0]
 if method not in methods[1:]:continue
 parts=line.split(' & ');t=summary['E1_tally'][method]
 assert list(map(int,parts[1:4]))==[t['win'],t['loss'],t['unresolved']]
report['updated_zooming_tables']='all values, tallies and bold minima verified against current data'
plot_report=json.loads((OUT/'main_figures_four/validation.json').read_text())
assert plot_report['run_count']==1440
assert plot_report['panel_count']==8
assert plot_report['all_endpoints_match_saved_records_and_E1_index']
assert plot_report['benchmarks']==['triangle_peak08','sine_peak08','single_peak_2d_mid','ridge_2d']
report['main_comparison']={k:plot_report[k] for k in ['run_count','panel_count','benchmarks','all_endpoints_match_saved_records_and_E1_index']}
remaining=json.loads((OUT/'appendix_figures_remaining/validation.json').read_text())
assert remaining['run_count']==1080 and remaining['panel_count']==6
assert remaining['benchmarks']==['triangle_1d','sine_1d','multi_peak_2d']
assert remaining['all_endpoints_match_saved_records_and_E1_index']
assert set(remaining['benchmarks']).isdisjoint(plot_report['benchmarks'])
assert len(set(remaining['benchmarks']+plot_report['benchmarks']))==7
report['appendix_comparison']={k:remaining[k] for k in ['benchmarks','run_count','panel_count','all_endpoints_match_saved_records_and_E1_index']}
tuned=json.loads((OUT/'tuned_trajectory_figures/validation.json').read_text())
assert tuned['run_count']==3600 and tuned['panel_count']==3
assert all(tuned[k] for k in ['all_endpoints_match_saved_records_and_indexes','table_medians_and_p95_match','selection_verified_on_tuning_runs'])
report['tuned_trajectories']={k:tuned[k] for k in ['run_count','panel_count','table_medians_and_p95_match','selection_verified_on_tuning_runs']}
source=(OUT/'camera_en.tex').read_text()
assert source.count('\\section{')==5
assert len(source.split('\\appendix')[1].split('\\section{'))-1==4
log=(OUT/'camera_en.log').read_text()
assert not re.search(r'Overfull|Underfull|undefined|Missing character|LaTeX Warning',log)
r=PdfReader(OUT/'camera_en.pdf');text='\n'.join(p.extract_text() for p in r.pages)
assert len(r.pages)>=10
assert not re.search('[\u3040-\u30ff\u3400-\u9fff\ufffd]',text)
assert len(re.findall(r'\\newlabel\{tab:',(OUT/'camera_en.aux').read_text()))==7
assert len(re.findall(r'\\newlabel\{fig:',(OUT/'camera_en.aux').read_text()))==10
bad=[]
with pdfplumber.open(OUT/'camera_en.pdf') as pdf:
 for i,p in enumerate(pdf.pages):
  for c in p.chars:
   if c['x0']<0 or c['x1']>p.width+.5 or c['top']<0 or c['bottom']>p.height+.5:bad.append((i+1,c['text']))
assert not bad,bad
fonts=subprocess.check_output(['pdffonts',str(OUT/'camera_en.pdf')],text=True)
assert all(line.split()[-5]=='yes' for line in fonts.splitlines()[2:]),fonts
(OUT/'fonts.txt').write_text(fonts)
report.update(pages=len(r.pages),tables=7,figures=6,main_subfigures=2,appendix_subfigures=2,links=sum(len(p['/Annots'].get_object()) if '/Annots' in p else 0 for p in r.pages),out_of_page_glyphs=bad,build_warnings=0,pdf_sha256=hashlib.sha256((OUT/'camera_en.pdf').read_bytes()).hexdigest())
(OUT/'final_validation.json').write_text(json.dumps(report,indent=2))
(OUT/'camera_en_extracted.txt').write_text(text)
print(json.dumps(report,indent=2))
