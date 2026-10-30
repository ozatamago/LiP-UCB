"""v4 step 10: seven factual and notational corrections, both languages.

1. GG2022 is adaptive (fixed geometric candidate rule, observation-dependent scores).
2. Relation to existing cumulative lower bounds stated precisely; d' explained in the caption.
3. "without repeated observations" -> "without requiring a fixed number of repetitions at
   the same point, sharing nearby observations".
4. v_d -> V_d in the packing lemma.
5. Z_m subset of X stated in the general definition.
6. Noise-model citations: conditional sub-Gaussian (Abbasi-Yadkori) vs IID (Singh).
7. Unknown L: cite methods that estimate L or do without it.
Every replacement must match exactly once.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

JA = [
    # 1
    ("上界は、PS型の包絡線を構成せず所定の規則でクエリ点を生成する非適応的な手法に対するものである。",
     "上界は、固定の幾何的規則で候補点を生成し、観測値に依存するスコアで次の評価点を選ぶ適応的な手法に対するものであり、PS包絡線の厳密最大化は行わない。"),
    # 2
    ("固定したクエリ規則に対する平均リグレットのミニマックスオーダーは知られているが\\citep{gokcesu2022minimax}、適応的な乱択方策の累積リグレットに対する下界は与えられていない。",
     "固定の幾何的規則で候補を生成する手法については、次元因子 $\\sqrt d$ を含む平均リグレットのミニマックスオーダーが知られている\\citep{gokcesu2022minimax}。"
     "適応的な乱択方策の累積リグレットの下界も既存の単純リグレット下界\\citep{malherbe2017}から導けるが、その次元依存は $1/\\sqrt d$ であり、上界と次元依存が一致し、値域による飽和と定数を明示した非漸近的な下界は与えられていない。"),
    ("$d'$ は引用した距離空間上の結果で用いられる内在次元パラメータ、",
     "$d'$ は引用した距離空間上の結果の内在次元（上界では近最適次元またはzooming次元、下界では充填次元または被覆次元）、"),
    # 3
    ("LiP-UCBは同一点を反復観測することなく高確率の累積リグレット上界を満たし、",
     "LiP-UCBは固定回数の同一点反復を要求せずに近傍の観測を共有して高確率の累積リグレット上界を満たし、"),
    ("後者が成り立てば、同一点を反復評価せずに観測を空間的に共有するノイズあり方策にも同じ幾何による評価が及ぶ。",
     "後者が成り立てば、固定回数の同一点反復を要求せずに近傍の観測を共有するノイズあり方策にも同じ幾何による評価が及ぶ。"),
    ("LiP-UCBが、同一点の反復観測を要求せずに高確率上界を満たし、",
     "LiP-UCBが、固定回数の同一点反復を要求せずに近傍の観測を共有して高確率上界を満たし、"),
    # 4
    (" C_d^{\\mathrm{pack}}=\\frac{2^d(1+\\sqrt d)^d}{v_d}", " C_d^{\\mathrm{pack}}=\\frac{2^d(1+\\sqrt d)^d}{V_d}"),
    (" |S|v_d(r/2)^d\\le(1+r)^d.", " |S|V_d(r/2)^d\\le(1+r)^d."),
    # 5
    ("有限な中心集合\\(\\{\\mathcal Z_m\\}_{m=0}^M\\)を固定する。",
     "有限な中心集合\\(\\mathcal Z_m\\subseteq\\mathcal X\\)（\\(m=0,\\dots,M\\)）を固定する。"),
    # 6
    ("この仮定は、確率的線形バンディットの高確率解析\\citep{abbasi2011improved}と、ノイズ観測下の連続腕バンディットの解析\\citep{pmlr-v130-singh21a}で標準的である。",
     "条件付きsub-Gaussianノイズは、確率的線形バンディットの高確率解析\\citep{abbasi2011improved}で標準的な仮定である。"
     "連続腕バンディットの下界\\citep{pmlr-v130-singh21a}はIIDのsub-Gaussianノイズを仮定しており、これは条件付きsub-Gaussianノイズの特殊な場合である。"),
    # 7
    ("$L$ が未知の場合の推定は別の研究課題であり\\citep{wang2020practical_lipschitz}、本稿では扱わない。",
     "$L$ を推定しながら最適化する手法\\citep{malherbe2017}や、Lipschitz定数を用いない手法\\citep{jones1993direct}もあるが、$L$ が未知の場合は本稿では扱わない。"),
]

EN = [
    ("The upper bound concerns a non-adaptive method that generates query points by a prescribed rule and does not build a PS-type envelope.",
     "The upper bound concerns an adaptive method that generates candidate points by a fixed geometric rule and selects the next evaluation point by scores that depend on the observed values; it does not maximize a PS envelope exactly."),
    ("The minimax order of the average regret of fixed query rules is known~\\citep{gokcesu2022minimax}, but no lower bound has been given for the cumulative regret of adaptive randomized policies.",
     "For methods that generate candidates by a fixed geometric rule, the minimax order of the average regret, including the dimension factor $\\sqrt d$, is known~\\citep{gokcesu2022minimax}. "
     "A lower bound on the cumulative regret of adaptive randomized policies also follows from an existing simple-regret lower bound~\\citep{malherbe2017}, but its dimension dependence is $1/\\sqrt d$; no non-asymptotic lower bound has been given whose dimension dependence matches the upper bound and that makes the saturation due to the range and the constants explicit."),
    ("$d'$ the intrinsic-dimension parameter used in the cited metric-space results,",
     "$d'$ the intrinsic dimension used in the cited metric-space results (the near-optimality or zooming dimension in the upper bounds and the packing or covering dimension in the lower bounds),"),
    ("LiP-UCB satisfies a high-probability upper bound on the cumulative regret without repeated observations at the same point,",
     "Sharing nearby observations without requiring a fixed number of repetitions at the same point, LiP-UCB satisfies a high-probability upper bound on the cumulative regret,"),
    ("shares observations spatially without evaluating the same point repeatedly",
     "shares nearby observations without requiring a fixed number of repetitions at the same point"),
    ("satisfies a high-probability upper bound without requiring repeated observations at the same point",
     "satisfies a high-probability upper bound while sharing nearby observations, without requiring a fixed number of repetitions at the same point"),
    (" C_d^{\\mathrm{pack}}=\\frac{2^d(1+\\sqrt d)^d}{v_d}", " C_d^{\\mathrm{pack}}=\\frac{2^d(1+\\sqrt d)^d}{V_d}"),
    (" |S|v_d(r/2)^d\\le(1+r)^d.", " |S|V_d(r/2)^d\\le(1+r)^d."),
    ("and finite center sets \\(\\{\\mathcal Z_m\\}_{m=0}^M\\).",
     "and finite center sets \\(\\mathcal Z_m\\subseteq\\mathcal X\\) (\\(m=0,\\dots,M\\))."),
    ("This assumption is standard in high-probability analyses of stochastic linear bandits \\citep{abbasi2011improved} and in analyses of continuum-armed bandits under noisy observations \\citep{pmlr-v130-singh21a}.",
     "Conditionally sub-Gaussian noise is a standard assumption in high-probability analyses of stochastic linear bandits \\citep{abbasi2011improved}. "
     "The lower bound for continuum-armed bandits of \\citet{pmlr-v130-singh21a} assumes IID sub-Gaussian noise, a special case of conditionally sub-Gaussian noise."),
    ("Estimating an unknown $L$ is a separate research problem~\\citep{wang2020practical_lipschitz}, and we do not address it.",
     "Methods that estimate $L$ during the optimization~\\citep{malherbe2017} and methods that do not use the Lipschitz constant~\\citep{jones1993direct} exist, but we do not treat an unknown $L$."),
]

for d, edits in (("japanese_reference", JA), ("tmlr_anonymous", EN)):
    p = ROOT / d / "main.tex"
    t = p.read_text(encoding="utf-8")
    for old, new in edits:
        assert t.count(old) == 1, (d, old[:60], t.count(old))
        t = t.replace(old, new)
    p.write_text(t, encoding="utf-8")
print("ok")
