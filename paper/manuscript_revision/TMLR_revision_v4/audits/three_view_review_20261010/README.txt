v4 日本語参考稿の三視点独立査読（2026-10-10）

対象
PDF: compiled_pdfs/LiP-UCB_japanese_reference.pdf（27頁）
TeX: japanese_reference/main.tex（2044行）
理論本文・付録・引用を対象とし、実験結果の評価や追加要求を含めない。
正式なTMLR査読ではなく、三つの専門分野のペルソナによる事前査読である。
原稿は変更していない。

対象版の最終 SHA-256
PDF: 6bb423a86a14df3912fd1e7a8ab18a1ed66222495f460fc32810e0fcf9285ce3
TeX: 0a5a22277b2ea4f60ad9d0e882fa86e2de965cd117022f65360602b10e370224
bib.bib: 8f101c8daaf3cb68ab24563f71f087955659401b0e956b93d40974bb74cdaef5
開始時から対象ファイルに変更があった。新旧PDF全文抽出の差分は、3頁の貢献箇条書きの説明文一箇所だけであり、数式の変更はなかった。旧PDF/TeXそのものの完全コピーは保存していない。

独立査読
reviewer1_bandit.txt: bandit theory
reviewer2_global_optimization.txt: global optimization / Lipschitz optimization
reviewer3_learning_theory.txt: learning theory / sequential decision making
各担当は他担当の結論を受け取る前に査読を固定した。その後、親が版の整合と指摘の根拠・台帳の記述を確認した。
判定はいずれも、必要な比較・引用・保証範囲の修正を条件とする Leaning accept。

数式の監査
全42個の番号付き式、137個の表示数式環境、証明中のinline式変形を読んで、等号・不等号、定数、量化順序、適応性、境界場合を確認した。
確認済みの、主定理の結論を崩す誤りは見つからなかった。
v_dを定義済みの単位球体積V_dと解釈したこと、補題18の証明のf(z)評価には中心が領域内という条件の明示が必要であることを別途記録した。主定理の仮定7はその条件を満たす。
PASSは形式検証や無誤謬の保証ではない。外部原典の全証明を逐行再証明したわけではない。歴史的原典の全文未取得、未知L推定の引用、網羅的優先性などの未確認範囲を各台帳に明示した。

最優先の修正
1. 9頁§6のGaussian期待値ミニマックスの対数因子の位置づけ。
2. 12頁A.1のGökcesu–Gökcesu2022を非適応的とする分類。
3. 既存の単純リグレット下界から得られる累積下界と、今回の下界の付加価値の区別。
4. 同一点を再訪しないという文章を、固定回数の反復観測を要求しないという保証へ改めること。
5. v_d/V_dの統一と、補題18の中心に関する条件の明示。

Gaussianミニマックス比較の根拠（査読者自身の帰着）
対象は固定したd,L,sigma>0、関数級F_L、既知ホライズン、独立N(0,sigma^2)ノイズ、期待累積リグレット。
各軸m等分のセル中心格子を取る。K=m^d、被覆半径sqrt(d)/(2m)。
観測をsigmaで割りMOSSを実行し、元の単位に戻す。Bandit Algorithms Theorem9.1から
 sup_f E R_T <= L sqrt(d) T/(2m) + 39 sigma sqrt(m^d T) + m^d.
最後の項は、値域[0,1]から有限腕のギャップ和がK以下であることによる。
m=ceil((L^2 T/sigma^2)^(1/(d+2)))なら固定パラメータ・十分大きいTでK<=T。最初の2項は
A_T=(L^d sigma^2)^(1/(d+2)) T^((d+1)/(d+2))
のO_d、第三項はo(A_T)。命題13と併せてV_T^G=Theta_d(A_T)となり、対数因子を要しない。
これは原典が連続腕の式を直接述べたという意味ではない。またLiP-UCB自身から対数因子を除去した証明ではない。履歴依存の条件付きノイズ全体や高確率ミニマックスへの拡張も、このGaussian帰着だけでは主張しない。

一次文献・基準
Lattimore and Szepesvári, Bandit Algorithms, Theorem9.1（書籍124頁、PDF133頁）
https://tor-lattimore.com/downloads/book/book.pdf
Gökcesu and Gökcesu2022, SectionIII, Steps3–6, Lemma1（観測値依存の候補スコア）
https://arxiv.org/pdf/2206.02383
Malherbe and Vayatis2017, Proposition6
https://proceedings.mlr.press/v70/malherbe17a/malherbe17a.pdf
TMLR reviewer guide / acceptance criteria
https://www.jmlr.org/tmlr/reviewer-guide.html
https://www.jmlr.org/tmlr/acceptance-criteria.html
NeurIPS2026 Reviewer Guidelines, Theory
https://neurips.cc/Conferences/2026/ReviewerGuidelines
