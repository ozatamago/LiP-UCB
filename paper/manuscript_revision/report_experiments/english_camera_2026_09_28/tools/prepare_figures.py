"""Create English plotting scripts without altering plotted data or Japanese sources."""
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]
SRC=OUT.parent/'japanese_edited_2026_09_28'
mapping={
'japanese_edited_2026_09_28':'english_camera_2026_09_28',
"['Arial',source.JA_FONT]":"['Arial']","['Arial',m.JA_FONT]":"['Arial']","['Arial',japanese_family()]":"['Arial']",
'（近最適次元 ':r' ($d_{\\mathrm{near}}\\approx ',"'0.48'}）":"'0.48'}$)",
'累積リグレットの中央値（T = 10000）':'Median cumulative regret',
'探索係数 C（β(t) = C log(t + 1)）':r'Exploration coefficient $C$  ($\\beta_t=C\\log(t+1)$)',
'各線：評価用40試行の中央値　帯：四分位範囲（25–75%）':'Lines: medians of 40 evaluation runs; bands: IQRs',
'◆：調整用16試行の累積リグレット中央値で選択した C*':r'Diamonds: $C^\\star$ selected by median regret on 16 tuning runs',
'同一観測履歴での上界の差':'Bounds under a common history',
'累積リグレット中央値の比':'Ratio of median regrets',
'格子点・時刻で平均した上界の差':'Mean upper-bound gap',
'T = 10000　上段の比：LiP-UCB／伝播なし　破線：比1':'T = 10000; top: LiP-UCB / no propagation; dashed line: ratio 1',
'Gaussian 雑音の標準偏差 σ':r'Gaussian noise standard deviation $\\sigma$',
'上段：各150試行の中央値の比　帯：比の95%信頼区間':'Top: ratio of medians (150 runs); bands: 95% confidence intervals',
'下段：20試行の診断量の中央値　帯：四分位範囲（25–75%）':'Bottom: median diagnostic (20 runs); bands: IQRs',
'LiP-UCB（全尺度）':'LiP-UCB',"'固定 '+name":"'Fixed '+name",
'累積リグレットの中央値':'Median cumulative regret',
'T = 10000、σ = 0.1　各線：評価用40試行の中央値':'T = 10000, sigma = 0.1; lines: medians of 40 evaluation runs',
'帯：各変種の四分位範囲　◆：各評価曲線上の最小値':'Bands: IQRs; diamonds: minima of the evaluation curves',
'◆ は調整用試行で選択した係数を表すものではない':'Diamonds do not mark coefficients selected on tuning runs',
'等間隔格子':'Regular grid','シフト格子':'Shifted grid','許容誤差オラクル':'Tolerance oracle','厳密最大化':'Exact maximization',
'最適点を含む計測ラウンドの割合':'Fraction of audited rounds',
'許容誤差 ζ（ζ = Lρ）':r'Tolerance $\\zeta$ ($\\zeta=L\\rho$)',
'(a) 最大化方法と累積リグレット':'(a) Cumulative regret',
'(b) オラクルの許容集合と最適点':r'(b) Oracle: $x^\\star$ is admissible',
 'triangle_peak08　T = 10000　Gaussian 雑音：σ = 0.1　各120試行':'triangle_peak08; T = 10000; Gaussian noise: sigma = 0.1; 120 runs',
'線：120試行の中央値　帯：四分位範囲（25–75%）':'Lines: medians across 120 runs; bands: IQRs (25th-75th percentiles)',
'_ja.pdf':'_en.pdf','_ja.png':'_en.png',"_ja')":"_en')","_ja.{ext}":"_en.{ext}",
"shutil.copy2(Path(__file__),P/'tools'/Path(__file__).name)":"# Script already resides in the independent English output directory."
}
for name in ['render_appendix_a.py','render_section_b.py','render_oracle_camera.py']:
 s=(SRC/'tools'/name).read_text()
 for a,b in mapping.items():s=s.replace(a,b)
 if name=='render_appendix_a.py':
  s='\n'.join(' title=f"({chr(97+j)}) {b}"' if l.startswith(' title=') else l for l in s.splitlines())+'\n'
 if name=='render_section_b.py':
  s=s.replace("'ps.fonttype':42}","'ps.fonttype':42,'mathtext.fontset':'custom','mathtext.rm':'Arial','mathtext.it':'Arial:italic','mathtext.bf':'Arial:bold'}")
 (OUT/'tools'/name).write_text(s)
