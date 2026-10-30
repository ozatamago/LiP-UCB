from pathlib import Path
import subprocess,os
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/Users/yusuke/Desktop/Program/LiP-UCB');d=ROOT/'paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28';out=ROOT/'tmp/pdfs/japanese_audit/final';out.mkdir(exist_ok=True)
env=dict(os.environ,LC_ALL='C',TEXMFVAR='/private/tmp/lipucb-tex-cache',TEXMFCACHE='/private/tmp/lipucb-tex-cache')
def job(name):
 for i in range(3):
  with (d/('build_'+name+'.txt')).open('w') as f:subprocess.run(['/Library/TeX/texbin/lualatex','-interaction=nonstopmode','-halt-on-error',name+'.tex'],cwd=d,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 subprocess.run(['pdftoppm','-scale-to','1100','-png',str(d/(name+'.pdf')),str(out/name)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 return name
with ThreadPoolExecutor(3) as pool:print(list(pool.map(job,['compressed_ja','camera_ja','full_ja'])))
