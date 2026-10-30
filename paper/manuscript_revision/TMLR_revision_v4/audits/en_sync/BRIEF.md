# Brief: translating the Japanese manuscript (Step 88) into English

Base directory: `/Users/yusuke/Desktop/Program/LiP-UCB/paper/manuscript_revision/TMLR_revision_v4`

- Source (do not edit): `audits/en_sync/japanese_source_step88.tex` (identical to `japanese_reference/main.tex`).
- Old English version (vocabulary reference only; its structure is OUTDATED): `audits/english_main_before_step89.tex`.
- Writing policies agreed for the Japanese version: `WRITING_TIPS.md` (Japanese). Read the parts relevant to your chunk so that you understand why the Japanese text is shaped the way it is. Do not undo any of those choices.

## Goal

Produce an English LaTeX chunk that is a **near-literal translation** of a given range of lines of the Japanese source. The Japanese structure was refined section by section with the authors; the English version must reproduce it exactly. You translate; you do not edit, improve, restructure, shorten or expand.

## Hard rules

1. **Line-for-line.** Output exactly as many lines as the Japanese range. Line *i* of your output is the translation of Japanese line *i*. Blank lines stay blank. Never merge, split, add or drop lines.
2. **Sentence-for-sentence.** Each Japanese sentence becomes one English sentence on the same line, in the same order. Do not add sentences, clauses, hedges, transitions or explanations, and do not drop any. Word order inside a sentence may change as English grammar requires.
3. **Math is copied byte-for-byte.** Every `$...$`, `\(...\)`, and every line inside `equation`, `align`, `equation*`, `align*`, etc. is copied exactly (including spacing, `\,`, `~`). Exception: Japanese words inside math (e.g. `\text{...}` or `\mathrm{...}` with Japanese) are translated; keep everything else in that formula unchanged.
4. **Lines with no Japanese characters are copied unchanged** (LaTeX commands, labels, `\begin{...}`, `\end{...}`, `\item` without text, comments, table rules, etc.).
5. **Labels, `\ref`, `\eqref`, `\cite...` keys are unchanged.** Japanese optional arguments of citations are translated: `\citet[定理~9]{x}` → `\citet[Theorem~9]{x}`, `[補題~8]` → `[Lemma~8]`, `[命題~5]` → `[Proposition~5]`, `[式~(2.69)]` → `[Eq.~(2.69)]`, `[補題~15.1]` → `[Lemma~15.1]`.
6. **Cross-references:** `定理~\ref{}` → `Theorem~\ref{}`, `命題` → `Proposition`, `補題` → `Lemma`, `系` → `Corollary`, `仮定` → `Assumption`, `注意` → `Remark`, `定義` → `Definition`, `節~\ref{}` → `Section~\ref{}`, `付録~\ref{}` → `Appendix~\ref{}`, `表~\ref{}` → `Table~\ref{}`, `アルゴリズム~\ref{}` → `Algorithm~\ref{}`, `式~\eqref{x}` or `式\eqref{x}` → `\eqref{x}` (use `Equation~\eqref{x}` only at the start of a sentence). Keep the `~` tie.
7. **Proof headers:** `\begin{proof}[定理~\ref{x}の証明]` → `\begin{proof}[Proof of Theorem~\ref{x}]` (same for 系/命題/補題). `\noindent\textbf{証明の概略.}` → `\noindent\textbf{Proof sketch.}` Section/subsection titles are translated literally; `\texorpdfstring{定理~\ref{x}の証明}{定理4.3の証明}` → `\texorpdfstring{Proof of Theorem~\ref{x}}{Proof of Theorem 4.3}`.
8. **Punctuation:** Japanese full-width brackets `（…）` → ` (…)`; `、` `。` → English punctuation; `「…」` → quotation marks ``…'' only if they are quotations, otherwise drop them as English requires.
9. **No content from the old English version.** Use it only to pick established English wording for the same idea. If the old English says more or less than the Japanese, follow the Japanese.
10. **Do not "fix" the mathematics or the argument.** If you believe a Japanese line has a mathematical or factual error, translate it faithfully anyway and report it in your final message.

## Glossary (use consistently)

| Japanese | English |
|---|---|
| Piyavskii--Shubert（PS）アルゴリズム / PSアルゴリズム | the Piyavskii--Shubert (PS) algorithm / the PS algorithm (never "PS method/policy") |
| Piyavskii--Shubert法（題名のみ） | the Piyavskii--Shubert Method (title only) |
| Lipschitz伝播上側信頼限界（LiP-UCB） | Lipschitz Propagation Upper Confidence Bound (LiP-UCB) |
| 上側信頼限界 | upper confidence bound |
| 上側包絡線 / 包絡線 | upper envelope / envelope |
| 包絡線の最大点 | maximizer of the envelope |
| 包絡線最大化 | envelope maximization |
| Lipschitz錐 | Lipschitz cone |
| 伝播する | propagate |
| 累積リグレット / 期待累積リグレット / 単純リグレット / 平均リグレット | cumulative regret / expected cumulative regret / simple regret / average regret |
| 高確率（の）上界 / 期待値上界 / 期待値版 | high-probability upper bound / expected-regret upper bound / expectation version |
| ホライズン | horizon |
| 入力空間 / 入力次元 | input space / input dimension |
| 方策 / 適応的乱択方策 | policy / adaptive randomized policies |
| クエリ点 / 評価点 / 問い合わせ | query point / evaluation point / query |
| 同点処理 | tie-breaking rule |
| 充填 / 被覆 | packing / covering |
| セル / スケール / 複数スケールのセル族 / 活性セル | cell / scale / multiscale cell family / active cell |
| 良事象 | good event |
| 観測後誤差 | post-observation error |
| 信頼半径 | confidence radius |
| 幾何項 / 統計項 | geometric term / statistical term |
| 分散代理 | variance proxy |
| sub-Gaussianノイズ / Gaussianノイズ | sub-Gaussian noise / Gaussian noise |
| 履歴（の分布） | (distribution of the) history |
| 訪問回数 | visit count(s) |
| KLダイバージェンス / 連鎖律 / Pinskerの不等式 / 全変動距離 | KL divergence / chain rule / Pinsker's inequality / total variation distance |
| 相互情報量 | mutual information |
| 識別誤り | identification error |
| 仮説 / 基準分布 / 擬距離 / 分離距離 | hypothesis / reference distribution / pseudometric / separation |
| 値域 $[0,1]$ のLipschitzクラス | the Lipschitz class with range $[0,1]$ |
| ミニマックス値 | minimax value |
| 候補関数 / 山 / 零関数 | candidate function / bump / zero function |
| 反復平均PSアルゴリズム | repeated-averaging PS algorithm |
| 一次元経路 | one-dimensional path |
| 連続腕バンディット / 距離バンディット | continuum-armed bandits / metric bandits |
| 有限格子 | finite grid |
| 定数倍を除いて / 対数因子を除いて / 因子 $(\log T)^{1/(d+2)}$ を除いて | up to a constant factor / up to a logarithmic factor / up to the factor $(\log T)^{1/(d+2)}$ |
| オーダー / 次数 | order / rate (use "order" for 「オーダー」, "rate" or "order" for 「次数」 following the old English where it exists) |
| 本稿 / 本論文 / 本研究 | this paper (or "we") |
| 〜を示す | we show |
| 和集合上界 | union bound |
| 証明の概略 | proof sketch |

For terms not listed, prefer the wording of the old English version; otherwise use standard terminology of the bandit/learning-theory literature.

## Procedure

1. Read your Japanese line range in full, the relevant parts of `WRITING_TIPS.md`, and the corresponding old English section(s).
2. Write your output with the Write tool to the path given in your task.
3. Run the structural checker and fix every reported problem (order notes are acceptable only when English word order requires them):
   `python3 audits/en_sync/check_chunk.py audits/en_sync/japanese_source_step88.tex START END audits/en_sync/YOUR_FILE.tex`
4. Do not edit any other file. Do not build the PDF. Do not commit.
5. Final message (short): the checker's final line; every place where you had to deviate from a literal rendering and why; any suspected error in the Japanese source; any glossary term you had to add.
