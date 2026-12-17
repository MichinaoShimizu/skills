#!/usr/bin/env python3
"""絵本の美術の仕上げ（配色・線・強調・紙面の構図・文字組み）を template.html に入れる。

使い方: python3 scripts/art_style.py template.html
  - /* art:css:begin */ 〜 /* art:css:end */ を作り直す（ほかの CSS より後に置き、上書きする）
  - 矢印の先（marker ah-*）を、細身の小さな矢じりに描き直す
直すときはこのファイルを直して再実行する。template.html の該当部分を手で直さない。
理由：美術の講評（SKILL.md 7-4）で、3冊とも全観点が「2（社内資料どまり）」だった。主な原因は
  絵が紙面に対して小さい・UI の原色・部品ごとに違う線・色の塗り替えと半透明での強調・広すぎる字間・箱に入った表紙の題字。
"""
import re, sys

CSS = r"""
  /* ===== 美術の仕上げ（scripts/art_style.py が作る。ほかの CSS より後に置いて上書きする） ===== */

  /* ---- 配色：紙のクリームに合う、彩度を落とした暖色寄りの色。主役は藍、問題は朱、解決は深緑 ----
     UI の原色（#0969da など）は紙の上で浮く。補足（原文外）は紫をやめて黄土にする */
  :root {
    --fg: #2b2520; --muted: #675d53; --line: #a39684;
    --hero: #44699c; --ext: #6f6357; --bad: #ab4a3e; --good: #4a7a58; --supp: #8a6628;
    --hero-bg: #e3ecf6; --ext-bg: #f3eee6; --bad-bg: #f7e3df; --good-bg: #e2efe3; --supp-bg: #f6eedc;
    --plate: #f7f1e5; --spot: #fbe9bf; --label: #5d544b;
  }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
    --fg: #ece4d6; --muted: #b3a898; --line: #8a7f72;
    --hero: #8db3e2; --ext: #b9ad9f; --bad: #e59486; --good: #8fc59d; --supp: #d9b56a;
    --hero-bg: #1f3350; --ext-bg: #2d2925; --bad-bg: #4a2723; --good-bg: #1f3a29; --supp-bg: #3d3220;
    --plate: #26231f; --spot: #4a3f26; --label: #c4b8a8; } }
  :root[data-theme="dark"] {
    --fg: #ece4d6; --muted: #b3a898; --line: #8a7f72;
    --hero: #8db3e2; --ext: #b9ad9f; --bad: #e59486; --good: #8fc59d; --supp: #d9b56a;
    --hero-bg: #1f3350; --ext-bg: #2d2925; --bad-bg: #4a2723; --good-bg: #1f3a29; --supp-bg: #3d3220;
    --plate: #26231f; --spot: #4a3f26; --label: #c4b8a8; }
  /* 絵本モードの紙の上は、いつも明るい紙の色で描く */
  section.page[data-illust] svg.fig { --hero: #44699c; --good: #4a7a58; --bad: #ab4a3e; --ext: #6f6357; }

  /* ---- 主線は1色：記号の形の輪郭は、役によらず焦げ茶のインク（--ink-line）で描く。役の色は服・日よけなどの塗りに出る
     （講評：人物だけ青い主線で、建物は茶。主線の色の決まりが部品ごとに違う） */
  :root { --ink-line: #6b5e53; }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --ink-line: #c9bba8; } }
  :root[data-theme="dark"] { --ink-line: #c9bba8; }
  section.page:not([data-illust]) svg.fig use[href^="#s-"]:is(.hero, .ext, .good, .bad):not([href^="#s-gate"]) { stroke: var(--ink-line); }
  body:has(section.page[data-illust]) section.page:not([data-illust]) svg.fig { --ink-line: #4a3c30; }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) body:has(section.page[data-illust]) section.page:not([data-illust]) svg.fig { --ink-line: #c9bba8; } }
  :root[data-theme="dark"] body:has(section.page[data-illust]) section.page:not([data-illust]) svg.fig { --ink-line: #c9bba8; }

  /* ---- 線：形の主線は 2、細部（.ln）は 1.3 で、主線と細部に階層をつける ---- */
  .ln { stroke-width: 1.3; }
  svg.fig .arrow { stroke-width: 2.8; stroke-linecap: round; stroke-linejoin: round; }

  /* ---- 強調：色を塗り替えず、半透明にもしない ----
     主役（.em）は線を少し太くし、背中に淡い光の円（スクリプトが置く .tk-spot）を敷く。
     脇役（.dim）は不透明のまま色を抜いて淡くする（半透明は汚れに見える） */
  /* 灰色にしきると「無効になった UI」に見える（講評2回目）。色を少し残して淡くする */
  /* 彩度を抜くと泥っぽい灰色になる（講評4回目）。色相は残したまま紙に溶かす */
  svg.fig .dim { opacity: .36; filter: none; }
  svg.fig .em > :is(rect, circle, ellipse, polygon, path, use) { stroke-width: 2.8; }
  /* 光の円はぼかさず平塗りにする（ぼかしは線画の画風と合わない） */
  svg.fig .tk-spot circle { fill: var(--spot); opacity: .6; filter: url(#tk-soft); }
  .minimap .tk-spot { display: none; }
  /* 「いまの場所」の小さな図は本の外に浮いてしおりとぶつかる（講評4回目）。柱とノンブルで足りるので出さない */
  header.book-head .minimap { display: none; }
  /* 記号（バッジ）の線を主線に近い太さにして、UI のアイコンに見えないようにする */
  use.badge { stroke-width: 2.4; }

  /* 抽象のページ（data-abstract）の角丸四角は、空の枠にせず淡い色面にする（空の四角は描き忘れに見える） */
  section.page[data-abstract] svg.fig .node > rect:not(.fill) { fill: var(--ext-bg); }
  section.page[data-abstract] svg.fig .node > rect.hero:not(.fill) { fill: var(--hero-bg); }
  /* 抽象の四角の中の薄い形（use.ghost）：前のページの絵の名残り。塗らず、線だけを淡く */
  /* 名残りは同じ絵・同じ色のまま少しだけ淡く（細線や別の色にすると別人に見える：講評5回目）。枠は細く、絵より弱く */
  svg.fig use.ghost { opacity: .8; }
  section.page[data-abstract] svg.fig .node > rect { stroke-width: 1.6; }

  /* 絵本モードのページがある本では、記号の図の線も絵と同じ焦げ茶のインクにし、揺れを少し強める（画風を1つにそろえる） */
  body:has(section.page[data-illust]) section.page:not([data-illust]) svg.fig { --ext: #4a3c30; }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) body:has(section.page[data-illust]) section.page:not([data-illust]) svg.fig { --ext: #c9bba8; } }
  :root[data-theme="dark"] body:has(section.page[data-illust]) section.page:not([data-illust]) svg.fig { --ext: #c9bba8; }
  /* 本棚の背表紙は、背景に寄せた落ち着いた色にする（虹色は主役より目立つ） */
  section.page[data-illust] svg.fig { --b1: #c9967f; --b2: #d6b77c; --b3: #93a9b8; --b4: #a3b79a; --b5: #b3a3b8; }

  /* ---- 図の中の文字：小さく薄いラベルは品がない。名前とラベルを一段大きく、濃くする ---- */
  svg.fig text.small, svg.fig text.label, svg.fig text.name { font-size: 12px; }
  svg.fig text.label { fill: var(--label); }
  /* スマホでは図が縮むので、図の文字を一段大きくして実寸 12px 前後を保つ */
  @media (max-width: 899px) { svg.fig text.small, svg.fig text.label, svg.fig text.name { font-size: 13.5px; } }

  /* ---- 本文の文字組み：字間を詰め、補助の文字を読める大きさと濃さにする ---- */
  section.page > h2 { letter-spacing: .01em; }
  /* 文節で改行する（「この／絵本」のような割れを防ぐ） */
  section.page > :is(h2, .caption, .note, ul, ol) { word-break: auto-phrase; }
  @media (max-width: 899px) { section.page > .caption { line-height: 1.75; } }
  .caption { letter-spacing: .015em; }
  section.page > .kicker { letter-spacing: .08em; }
  section.page.is-current[data-runhead]::before { font-size: 12px; letter-spacing: .06em; }
  .src { font-size: 12px; font-family: var(--font-book); }
  .note { font-size: 14px; }
  /* 想定読者は表紙の奥付に出す。本の外の上にも同じ行を出さない */
  body:has(section.page[data-role="表紙"]) header.book-head .reader { visibility: hidden; }

  /* ---- 紙面の構図：絵を紙面いっぱいの「絵の版」に載せる ----
     記号の図の周りに淡い色の版（--plate）を敷き、左ページ（スマホは紙の幅）いっぱいに広げる。
     絵が紙面の真ん中に小さく浮いて、上下が空くのを防ぐ */
  section.page:not([data-illust]):not([data-role="表紙"]) > svg.fig {
    background: var(--plate); border-radius: 14px; padding: 10px 2px; box-sizing: border-box; max-width: none;
  }
  /* スマホでは、紙の高さより中身が短いページの文と絵を、紙の上下の中ほどに置く（下だけが空くのを防ぐ） */
  @media (max-width: 899px) {
    section.page.is-current:not([data-role="表紙"]) { display: flex; flex-direction: column; }
    section.page.is-current:not([data-role="表紙"]) > .kicker { margin-top: auto; }
    section.page.is-current:not([data-role="表紙"]) > .folio { margin-top: auto; }
  }
  /* しおりと柱が重ならないよう、柱の右に余白を取る */
  section.page.is-current[data-runhead]::before { padding-right: 44px; }
  /* スマホの紙は A 判（横1：縦1.414）。黄金比（1.618）だと下の4割が空く */
  :root { --page-h: calc(var(--page-w) * 1.414); }
  @media (min-width: 900px) {
    :root { --page-h: max(400px, min(calc(100vh - 150px), calc((100vw - 64px) / var(--phi)), 720px)); }
    section.page.is-current:not([data-role="表紙"]) { column-gap: 52px; padding: 34px 40px 26px; }
    section.page.is-current:not([data-role="表紙"]) > svg.fig { width: 100%; max-height: calc(var(--page-h) - 110px); }
    section.page.is-current:not([data-illust]):not([data-role="表紙"]) > svg.fig { padding: 2.5% 2%; }
    /* 「いまの場所」の小さな図は、見開きでは本の外に浮いて見えるので出さない（柱とノンブルで足りる） */
    header.book-head .minimap { display: none; }
    /* 文は版の高さの中ほどから始める（上から約30%） */
    section.page.is-current:not([data-role="表紙"]) > .kicker { margin-top: calc(var(--page-h) * .3 - 40px); }
    section.page.is-current:not([data-role="表紙"]) > h2 { font-size: 28px; }
    section.page.is-current:not([data-role="表紙"]) > .caption { font-size: 19.5px; line-height: 1.9; }
  }

  /* ---- 表紙：題字は箱に入れず、紺の地に白抜きで大きく。絵は題字のすぐ下に大きく置く ---- */
  section.page[data-role="表紙"].is-current {
    background-image: repeating-linear-gradient(45deg, rgba(255,255,255,.018) 0 2px, transparent 2px 6px);
    padding: 28px 14px 18px; gap: 18px;
  }
  section.page[data-role="表紙"] > h2 {
    background: none; box-shadow: none; color: var(--cover-ink); font-size: 34px; letter-spacing: .04em; padding: 10px 6px 4px;
  }
  section.page[data-role="表紙"] > h2::after { content: ""; display: block; width: 48px; height: 3px; margin: 14px auto 0; border-radius: 2px; background: #e3c98a; }
  section.page[data-role="表紙"] > svg.fig { margin: auto 0; padding: 0; border-radius: 22px; max-height: calc(var(--page-h) * .62); box-shadow: 0 8px 22px rgba(0,0,0,.28); }
  section.page[data-role="表紙"] > .caption { font-size: 17px; letter-spacing: .02em; }
  /* 奥付の行は紺地で読めるよう、明るく・字間を詰める */
  section.page[data-role="表紙"] .cover-foot { opacity: 1; color: #e8e2d4; letter-spacing: .03em; font-size: 12.5px; }
  /* 表紙の絵は横幅いっぱいに縮むので、名前を少し大きくして小さな画面でも読めるようにする */
  section.page[data-role="表紙"] svg.fig text.name, section.page[data-role="表紙"] svg.fig text.label { font-size: 14px; }
"""

JS = ""

MARKER = re.compile(r'(<marker id="ah-[a-z]+" viewBox="0 0 10 10" refX=")[0-9.]+(" refY="5" markerWidth=")[0-9.]+(" markerHeight=")[0-9.]+(" orient="auto-start-reverse"><path d=")[^"]*(")')

def put(s, b, e, content, anchor):
    block = f'{b}\n{content.rstrip()}\n{e}'
    if b in s:
        return re.sub(re.escape(b) + '.*?' + re.escape(e), lambda m: block, s, flags=re.S)
    i = s.index(anchor)
    return s[:i] + block + '\n' + s[i:]

if __name__ == '__main__':
    path = sys.argv[1]
    s = open(path).read()
    # 細身の矢じり（くぼみのある小さな三角）。線の太さ 2.2 に対して約 11px
    s = MARKER.sub(lambda m: f'{m.group(1)}8.6{m.group(2)}5{m.group(3)}5{m.group(4)}M0,1 L10,5 L0,9 L2.8,5 Z{m.group(5)}', s)
    s = put(s, '/* art:css:begin */', '/* art:css:end */', CSS, '</style>')
    s = re.sub(r'/\* art:js:begin \*/.*?/\* art:js:end \*/\n?', '', s, flags=re.S)
    open(path, 'w').write(s)
    print('ok', path)
