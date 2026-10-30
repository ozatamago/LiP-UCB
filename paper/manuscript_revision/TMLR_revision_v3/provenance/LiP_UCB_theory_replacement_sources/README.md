# LiP-UCB 理論差し替え用資料

## 目的と基準版

`LiP-UCB_japanese_reference.pdf`（49頁）を対象に、理論解析を統合するための命題・証明集です。
原稿全体を再編集したPDFではありません。実験章と実験付録はここには転載せず、元原稿を維持してください。
基準PDFのSHA-256は `manifest.json` を参照してください。

## ファイル

`main.tex` は分割ソースの入口です。`sections/` に、原稿の節と付録に対応する本文・証明があります。
`theory_replacement_ja.tex` は同じ内容を一つに結合したソースで、Codexへの一括入力に利用できます。
`references.bib` は論文へ統合するための書誌情報です。単独資料の組版では `sections/references.tex` を使っています。
`statement_index.json` は命題の識別子、表示番号、ソース位置の一覧です。
`INTEGRATION.md` とPDFの付録Iに統合時の注意があります。
`verify_algebra.py` と `algebra_check.json` は尺度選択などの代数的な検算です。形式検証や理論の証明ではありません。

## 組版

XeLaTeX、xeCJK、fontspec、amsmath、amsthm、mathtools、hyperrefなどの通常のTeXパッケージを使います。
本文フォントは Noto Serif CJK JP、見出しは Noto Sans CJK JP、等幅は Noto Sans Mono CJK JP です。
欧文は Linux Libertine O、Liberation Sans、DejaVu Sans Mono を使います。
フォントファイルは同梱していません。環境に応じて `main.tex` のフォント指定を変更してください。

```bash
bash build.sh
python3 verify_algebra.py
```

`build/main.pdf` が作成されます。単一ファイル版は、同様にXeLaTeXで3回処理してください。

## 保持する主な番号

原稿の定理3・12、系13・14、補題15～24、命題25、注意26を引き継ぎます。
補題5は二点間のギャップ不等式を含むように拡張し、補題6はギャップの乗和に差し替えます。
旧補題6は補足命題B.1として残します。英字付き番号は追加用仮番号です。
内部リンクには英語の識別子を付けています。元論文への統合時にはその論文のラベル方式へ変換できます。

## 主な境界条件

アルゴリズム、信頼半径、既定の尺度深さを変えません。観測後誤差は `omega_t` です。
原稿付録Gの最大化誤差 `e_t` を再利用しないでください。
近最適次元の次数には局所被覆と十分な尺度深さが必要です。既定の深さでの無条件の結論ではありません。
付録Hの無雑音ヘルダー拡張は任意追加で、リプシッツ論文の主結果へ自動的に組み込まないでください。
