from pathlib import Path
import re,json,hashlib
p=Path('/Users/yusuke/Desktop/Program/LiP-UCB/paper/manuscript_revision/report_experiments/english_camera_2026_09_28')
def nums(x):return re.findall(r'[-+]?\d+(?:\.\d+)?',x)
def data_rows(s):
 return [l.split('&') for l in s.splitlines() if '&' in l and re.search(r'&\s*\d',l)]
a=re.findall(r'\\begin\{tabular\}.*?\\end\{tabular\}',(p/'table_recursion_absolute_camera_en.tex').read_text(),re.S)
b=re.findall(r'\\begin\{tabular\}.*?\\end\{tabular\}',(p/'table_recursion_slim_en.tex').read_text(),re.S)
for i,(old,new) in enumerate(zip(a,b)):
 aa=data_rows(old);bb=data_rows(new);assert len(aa)==len(bb)==8
 for u,v in zip(aa,bb):assert nums('&'.join(u[:6] if i==0 else [u[j] for j in [0,1,4,6]]))==nums('&'.join(v))
s=(p/'table_tuned_combined_en.tex').read_text();stats=json.loads((p/'tuned_trajectory_figures/validation.json').read_text())['final_statistics'];bench=None;count=0
for line in s.splitlines():
 for k in stats:
  if k.replace('_',r'\_') in line:bench=k
 if line.startswith(r'\quad ') and '&' in line and r'\emph' not in line:
  cells=line.split('&');method=cells[0].replace(r'\quad','').strip();r=stats[bench][method]
  assert float(nums(cells[1])[0])==r['C_star']
  for col,key in [(2,'mean'),(3,'median'),(4,'p95')]:assert nums(cells[col])[0]==f'{r[key]:.1f}'
  count+=1
assert count==9
old1=(p/'table_s1_tuned_en.tex').read_text()
old_ratios=[nums(l) for l in old1.splitlines() if r'\emph{LiP-UCB /' in l]
new_ratios=[nums(l) for l in s.splitlines() if r'\emph{LiP-UCB /' in l]
assert old_ratios==new_ratios[:4]
old2=(p/'table_prod_2d_en.tex').read_text();last=re.findall(r'\\begin\{tabular\}.*?\\end\{tabular\}',old2,re.S)[1]
assert [nums(l) for l in last.splitlines() if l.startswith(('GridUCB matched &','HOO &'))]==new_ratios[4:]
source=(p/'camera_en.tex').read_text();assert 'figure_tuned_trajectories' not in source and 'tab:prod-2d' not in source
report={'merged_method_rows':9,'original_ratios_and_intervals_preserved':True,'retained_recursion_values_preserved':True,'old_table6_sha256':hashlib.sha256((p/'table_multiscale_absolute_camera_en.tex').read_bytes()).hexdigest()}
(p/'float_slimming_validation.json').write_text(json.dumps(report,indent=2))
print(report)
