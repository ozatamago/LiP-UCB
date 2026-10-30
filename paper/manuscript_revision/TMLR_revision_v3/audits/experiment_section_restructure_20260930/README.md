# 実験節の再編（2026-09-30）

方針: 主比較を「観測モデルの σ を全手法に与えた対称設定」の 5 手法（LiP-UCB、GridUCB coarse、GridUCB matched、Zooming、StoSOO）に限定。
解析が σ を持たない HOO・HCT・POO・GPO(HCT) は、全手法が同じ情報を持つ二つの設定（Bernoulli 観測 σ=1/2、付録E の係数調整比較）でのみ比較。
反復平均 PS（GG plug-in, K=465）は保存済み run（results/raw/paper/e5_gg, 2026-08-03, Remark 4 の読み, seed 0–19）で比較。
新規の数値実験は行っていない。

## 生成物
- render_main_sigma_known.py / render_appendix_sigma_known.py: audits/exp02_06_20260930/render_*.py の手法群だけを変えた派生。出力 main/, appendix/（validation.json に run の照合結果）。
  → japanese_reference/figures/experiments_v16/gaussian_main_sigma_known.pdf, gaussian_remaining_sigma_known.pdf
- make_tables.py: results/exp03_06_20260930/prod_e1.json と e5_gg の CSV から bernoulli_table.tex, gg_table.tex, numbers.json を生成。
- main_before_restructure.tex, LiP-UCB_japanese_reference_before_restructure.pdf: 再編前のバックアップ。
- build.log: latexmk のログ。

## 数値（保存 run から再計算）
- σ 既知 4 比較手法の勝–負–未決（35 条件）: coarse 9–26–0, matched 20–15–0, Zooming 35–0–0, StoSOO 35–0–0。5 手法中の LiP-UCB 順位: 1 位 9、2 位 11、3 位 15。
- Bernoulli 9 手法（7 問題）: LiP-UCB 対 HOO 3–4–0、coarse 2–5–0、matched 4–3–0、HCT/POO/GPO 6–1–0、Zooming/StoSOO 7–0–0。
- GG plug-in（10 条件）: Bernoulli triangle_1d のみ GG が小さい（比 2.25）、他 9 条件は LiP-UCB が小さい（比 0.20–0.87）。

## 原稿の変更箇所
§6 設定・主な結果・図3、結論の一文、付録A の一文、付録D.2 較正段落・GPO 段落・D.3 の HOO 文・D.4（表 D.5 を 4 手法に、表 D.6 Bernoulli 新設、表 D.7 GG 新設、表 D.8 注記、図 D.1）、付録E の一文。
EXP-03 の非 Bernoulli の HOO/HCT/POO/GPO 結果は表 D.8 の参考値としてのみ掲載し、勝敗集計から除いた。
