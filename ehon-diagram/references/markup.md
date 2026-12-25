# マークアップの約束（template.html と scripts/check.mjs が前提にする）

[SKILL.md](../SKILL.md) から分けたファイル。HTML の絵本を書き始める前（Step 6）に読む。スクリプトのパスは `ehon-diagram/` から書く。

HTMLで作るときは次に従う。検査スクリプトはこの約束を手がかりに崩れを探すので、外すと検査が素通りする。

| 書くもの | 約束 |
|---|---|
| ページ | `<section class="page">` を順に並べる。中は `h2`（1メッセージ）→ `svg.fig`（1枚だけ）→ `.caption`（`p` か、列挙なら `ul`）→ 必要なら `.note` |
| 原文の場所 | 表紙以外の `section` に `data-source="第2章 認証"` のように原文の章・節を書く（ページ末尾に「原文: …」と出る） |
| 全体の地図 | L1 のページに `data-overview`。ズームインのページは `data-map="<ブロック名>"` で、ミニマップのどこを光らせるかを指す |
| 表現を切り替えるページ | `data-switch` を付ける（viewBox と席の固定の検査から外れる） |
| 絵本モードのページ | `section` に `data-concrete data-illust`。`svg.fig` は `viewBox="0 0 360 332"`（2段のコマ）。コマは `<svg class="koma" x y width height viewBox="0 0 幅 高さ">` で、中の座標はコマの左上が 0,0。紙・ざらつき・枠と、札の地はスクリプトが付ける。語りは `text.narr data-n="1"`、看板は `text.sign`、コマをまたぐ流れは `<path class="flow" marker-end="url(#ah-flow)">`（`flow good` と `ah-flow-good`、`flow bad` と `ah-flow-bad`）、そのラベルは `text.flowlabel`。viewBox の一致と記号の検査から外れる |
| 登場人物・ブロック | `<g class="node" data-block="<名前>">` の中に形を1つと `text`。形は意味の部品 `<use href="#s-shop" x y width height>`（抽象語・抽象ページだけ `rect`）。同じ名前のブロックは全ページで同じ外枠（x・y・width・height）にする。形の下に置く名前は `text.name`、四角の中に書く文字は `text` |
| 具体・抽象のページ | 具体物の形にするページ（B1・B4）は `data-concrete`、形を外すページ（B3）は `data-abstract` |
| 工程・区分の箱 | 動作をする主体がなく、工程そのものを箱にするときは `<g class="node step">` に角丸の `rect`（形＝意味の検査から外れる） |
| 矢印・ラベル | 線は `.arrow` に色クラス、先端は同じ色の `marker-end="url(#ah-hero)"`（`ah`・`ah-hero`・`ah-ext`・`ah-bad`・`ah-good`・`ah-supp`）。矢印のラベルは `text.label` |
| 運ぶ物 | `<g class="chip"><circle class="hero" …/><path class="icon hero" …/></g>`。丸とアイコンの両方に矢印と同じ色クラスを付ける |
| 文字の色 | `<text class="good">` のように text に色クラスを付けると文字の色になる。強調は1ページ1箇所 |
| 用語の固定 | `<meta name="ehon-terms" content="注文書:注文票,発注書; 倉庫:物流センター">`（正式な言葉:使わない言い換え） |
| テンプレートの版 | `<meta name="ehon-template" content="6">` を消さない。古い版から作った絵本は検査が警告する |
| 色 | 色クラス `hero`（主人公）`ext`（外部）`bad`（問題）`good`（解決）`supp`（補足・原文外）か、`var(--hero)` などのCSS変数で指定する。`#hex` を直接書かない。塗るときは `.fill` を足す |
| 薄める・強調 | `.dim`（薄める。不透明のまま色を抜く）、`.em`（強調。1ページ1箇所。背中に淡い光の円が付く）。**強調のためにブロックの色クラスを替えない**（お店を `ext` から `hero fill` に塗り替えない）。色は契約のビジュアル文法の色のまま全ページで固定する（`check_contract.py --html` がエラーにする） |
| 補足（原文外）の注 | `<p class="note supp">`（「補足（原文外）」の見出しが自動で付く） |
| 省いたこと | 最後のページに `<ul class="omitted"><li>…</li></ul>`（「この絵本で省いたこと」の見出しが自動で付く）。省いたものがなければ `<li>なし</li>` |
| 詳しくは | 最後のページに `<p class="more">`（ファイル名・コマンドの一覧。注の数に数えない） |
