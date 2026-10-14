"""Produce an audit summary of the completed Zooming replacement."""
import json
from pathlib import Path
import numpy as np
from _persist import atomic_write_json
from rerun_zooming_cover import OUT
import probe_calibration_production as prod


def main():
    assert json.loads((OUT/'history_validation.json').read_text())['runs']==2880
    summary=json.loads((prod.OUT/'prod_summary.json').read_text())
    atomic_write_json(prod.OUT/'prod_summary_e1.json',{k:summary[k] for k in ['E1','E1_tally']})
    backup=Path(json.loads((OUT/'backup.json').read_text())['path'])
    old=json.loads((backup/'results/revision_4_1_sigma_corrected/prod_e1.json').read_text())
    new=json.loads((prod.OUT/'prod_e1.json').read_text())
    claims=json.loads((OUT/'updated_claims.json').read_text())
    lines=['# Zooming の再実装・再実験結果','',
    '## 完了範囲','',
    '主実験1,400試行、校正前1,400試行、1次元比較の参照値80試行の計2,880試行を完了した。',
    '全履歴から累積リグレットを再計算し、保存値と照合した。Bernoulliの校正前後280組では、選択点と観測値が完全に一致した。',
    '他手法の試行値は保持した。凍結済み日本語版と旧版PDFは更新対象外であり、旧結果の記録として残る。','',
    '## 採用した実装と保証の範囲','',
    '新実装は原論文Algorithm 2.3の被覆に基づく活性化、選択指数、フェーズ初期化を実装する。',
    '5観測モデルへの信頼半径の拡張と証明上の対応を theory_audit.md に記載した。',
    'Gaussian観測に対して、原論文の有界観測の定理をそのまま適用したとは主張しない。',
    '保証の種類は期待累積リグレットであり、LiP-UCBの高確率保証と区別する。',
    '被覆オラクルは連続領域を対象とし、固定グリッドを使わない。ただし幾何計算は浮動小数点で実行する。','',
    '## Gaussian条件の累積リグレット','',
    '各条件40試行、T=10,000。平均 ± 標本標準偏差。','',
    '| 問題 | 旧Zooming | 新Zooming |','|---|---:|---:|']
    for b in prod.SUITE:
        values=[]
        for rows in [old,new]:
            a=np.array([r[5] for r in rows if r[1]=='Zooming' and r[2]==b and r[3]=='gaussian'])
            values.append(f'{a.mean():.1f} ± {a.std(ddof=1):.1f}')
        lines.append(f'| {b} | {values[0]} | {values[1]} |')
    z=claims['zooming_tally']
    lines += ['',f"35条件でのLiP-UCB対Zoomingは、{z['win']}勝・{z['loss']}敗・未決{z['unresolved']}条件だった。",
      '勝敗は中央値の比に対する対応付きブートストラップ95%区間に基づく。',
      'LiP-UCBの中央値順位分布：'+str(claims['lip_median_rank_distribution'])+'。','',
      '## 解釈上の区別','',
      'Sineの旧実装にあった探索領域の喪失は解消した。全80 Gaussian試行が、旧実装で到達しなかった正弦波の正の領域に入った。',
      '今回の差には、境界の不具合修正だけでなく、活性化方式、フェーズ初期化、信頼半径の変更も含まれる。',
      'したがって、旧版との差全体を境界バグの因果効果とは解釈しない。境界だけを変えた前回の診断は別の実験である。','',
      '## 校正前後の比較','',
      '両側に同じ修正済み実装を使用し、信頼半径だけを変えた。Bernoulliの7条件では半径が等しく、結果も同一だった。']
    t=summary['E2_tally']['Zooming']
    lines += [f"事前に予想した方向（同値を含む）と一致したのは{t['agree']}/{t['total']}条件だった。",'',
      '## 保存先','',f'旧原稿・集計のバックアップ：`{backup}`。',
      '新しいキー付き試行と履歴：`runs/e1/`、`runs/e2_before/`、`runs/s1/`。',
      '検証：`history_validation.json`、`integration.json`、`tests.log`。',
      '原論文：https://slivkins.com/work/stoc08.pdf',
      '確認したPyXAB：https://github.com/WilliamLwj/PyXAB/blob/main/PyXAB/algos/Zooming.py','']
    (OUT/'report_ja.md').write_text('\n'.join(lines))
    print('\n'.join(lines))

if __name__=='__main__':main()
