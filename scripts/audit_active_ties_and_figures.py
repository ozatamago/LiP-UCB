from pathlib import Path
import json,hashlib,sys
sys.path.insert(0,'scripts')
from _persist import atomic_write_json
root=Path('.');out=Path('paper/manuscript_revision/TMLR_revision_v3/audits/exp02_06_20260930')
ties={}
for base in ['results/revision_4_1_sigma_corrected','results/revision_2026_09_26']:
 for directory in sorted((root/base/'runs').iterdir()):
  if not directory.is_dir():continue
  stats={};mismatch=[];margin=[]
  for p in directory.glob('*.json'):
   r=json.loads(p.read_text());cfg=r.get('config',{});name=cfg.get('algorithm','')
   if not name.startswith('lip_ucb'):continue
   resolved=r.get('algorithm',{}).get('resolved',{})
   expected=cfg.get('tie_break',r['key'].get('tie_break'));actual=resolved.get('tie_break')
   stats[str(actual)]=stats.get(str(actual),0)+1
   if actual!=expected or actual!='random':mismatch.append(str(p))
   if directory.name=='e1':
    slack=2**(-resolved['M'])/4-resolved['lipschitz_constant']*resolved['covering_radius']-1e-12
    margin.append(slack);assert slack>0
  if stats:ties[directory.name]={'resolved_tie_counts':stats,'mismatches':mismatch,'minimum_grid_error_slack':min(margin) if margin else None}
assert not any(v['mismatches'] for v in ties.values())
atomic_write_json(out/'lip_tie_provenance.json',ties)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
figs=root/'paper/manuscript_revision/TMLR_revision_v3/japanese_reference/figures/experiments_v16'
allpdf=list((root/'paper/manuscript_revision/report_experiments/english_camera_2026_09_28').rglob('*.pdf'))
checks={}
for p in figs.glob('gaussian*core.pdf'):
 matches=[str(q) for q in allpdf if sha(q)==sha(p)]
 assert matches,(p,'no matching producer asset')
 checks[p.name]={'sha256':sha(p),'matching_assets':matches}
atomic_write_json(out/'core_figure_provenance.json',checks)
print(json.dumps({'ties':ties,'core_figures':checks},indent=2))
