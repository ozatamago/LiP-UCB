from pathlib import Path
import json, shutil
p=Path('/Users/yusuke/Desktop/Program/LiP-UCB/paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28')
bak=p/'before_transpose';bak.mkdir(exist_ok=True)
for n in ['camera_ja','compressed_ja','full_ja']:
 for ext in ['tex','pdf']:
  f=p/f'{n}.{ext}'
  if not (bak/f.name).exists():shutil.copy2(f,bak/f.name)
 f=p/f'{n}.tex';s=f.read_text()
 for old in ['主実験の差から解析定数の違いを取り除くため、','E1 の差には各解析の定数の違いが含まれる。これを\n取り除くため、','E1 の差には、各解析の定数の違いが含まれる。これを取り除くため、']:
  s=s.replace(old,'主実験の差から解析定数の違いを取り除き、実用上の性能を見るため、')
 f.write_text(s)
f=p/'table_prod_suite_ja.tex'
if not (bak/f.name).exists():shutil.copy2(f,bak/f.name)
s=f.read_text();s=s[:s.index(r'\vspace{7pt}')]
stats=json.loads((p/'absolute_regret_statistics.json').read_text())['statistics']
benches=list(stats);methods=list(stats[benches[0]])
headers=[['triangle','1d'],['sine','1d'],['triangle','peak08'],['sine','peak08'],['single','peak','2d mid'],['multi','peak','2d'],['ridge','2d']]
s=s.replace('下段の太字は、','下段は行に手法、列に問題例をとり、各セルの上行に平均、下行に $\\pm$ 標本標準偏差を示す。下段の太字は、')
parts=[s,r'\vspace{12pt}',r'{\setlength{\tabcolsep}{4pt}',r'\begin{tabular}{lrrrrrrr}',r'\toprule','手法 & '+' & '.join(r'\shortstack{'+r'\\'.join(h)+'}' for h in headers)+r' \\',r'\midrule']
for m in methods:
 cells=[]
 for b in benches:
  a=stats[b][m];best=min(x['mean'] for x in stats[b].values())
  mean=f"{a['mean']:.1f}";sd=r'\pm '+f"{a['sample_sd']:.1f}"
  if a['mean']==best:mean=r'\boldsymbol{'+mean+'}';sd=r'\boldsymbol{'+sd+'}'
  cells.append(r'\shortstack[r]{$'+mean+r'$\\$'+sd+'$}')
 parts.append(m+' & '+' & '.join(cells)+r' \\[5pt]')
parts += [r'\bottomrule',r'\end{tabular}}',r'\end{table}']
output='\n'.join(parts)+'\n'
output=output.replace(r'\begin{table}[p]', '\\clearpage\n\\begin{table}[p]').replace(r'\vspace{12pt}', '\\vspace{12pt}\n\\normalsize').replace(r'\end{table}', '\\end{table}\n\\clearpage')
f.write_text(output)
shutil.copy2(Path(__file__),p/'tools'/Path(__file__).name)
print('Transposed 63 mean/SD cells without changing values.')
