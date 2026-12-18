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
  section.page:not([data-illust]) svg.fig use[href^="#s-"]:is(.hero, .ext, .good, .bad):not([href^="#s-gate"]) { stroke: var(--ink-line); }

  /* ---- 線：形の主線は 2、細部（.ln）は 1.3 で、主線と細部に階層をつける ---- */
  .ln { stroke-width: 1.3; }
  svg.fig .arrow { stroke-width: 2.8; stroke-linecap: round; stroke-linejoin: round; }

  /* ---- 強調：色を塗り替えず、半透明にもしない ----
     主役（.em）は線を少し太くし、背中に淡い光の円（スクリプトが置く .tk-spot）を敷く。
     脇役（.dim）は不透明のまま色を抜いて淡くする（半透明は汚れに見える） */
  /* 灰色にしきると「無効になった UI」に見える（講評2回目）。色を少し残して淡くする */
  /* 彩度を抜くと泥っぽい灰色になる（講評4回目）。色相は残したまま紙に溶かす */
  /* 半透明だけだと灰色に濁る（講評8回目）。彩度を少し落とし明るくして、紙の色へ「引く」 */
  svg.fig .dim { opacity: 1; filter: sepia(.2) saturate(.55) brightness(1.05); }
  section.page:not([data-illust]) svg.fig .dim use[href^="#s-"]:not([href^="#s-gate"]) { stroke: #a39582; }
  section.page:not([data-illust]) svg.fig .dim .name { fill: #8a7d6e; }
  svg.fig .em > :is(rect, circle, ellipse, polygon, path, use) { stroke-width: 2.8; }
  /* 光の円はぼかさず平塗りにする（ぼかしは線画の画風と合わない） */
  /* 光の円はぼかさず、輪郭のある淡い色面にする（ぼかしは線画の画風と合わない：講評5回目） */
  svg.fig .tk-spot circle { fill: var(--spot); opacity: .7; filter: none; }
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
  .caption { letter-spacing: .015em; font-feature-settings: "palt"; }
  @media (min-width: 900px) { section.page:not([data-role="表紙"]) > .caption { font-size: 19px; line-height: 1.9; } }
  section.page > .kicker { letter-spacing: .08em; }
  section.page.is-current[data-runhead]::before { font-size: 12px; letter-spacing: .06em; }
  .src { font-size: 12px; font-family: var(--font-book); }
  .note { font-size: 14px; }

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
  section.page[data-role="表紙"] svg.fig text.name, section.page[data-role="表紙"] svg.fig text.label { font-size: 16px; }
  /* ---- 画風を1つにする（講評6回目の第1の原因）：記号の図も、絵本モードのコマと同じ
     「クリームの紙・焦げ茶のインク・揺れる手描きの線・手描きの枠」で描く。形と意味（部品・色の役）は変えない。
     紙はダークテーマでも明るいまま（印刷した絵本の1ページとして出す。絵本モードと同じ） */
  section.page:not([data-illust]) svg.fig {
    --bg: #fbf5e8; --fg: #2b2520; --muted: #675d53; --line: #a39684; --paper: #fbf5e8;
    --hero: #44699c; --ext: #5a4c40; --bad: #ab4a3e; --good: #4a7a58; --supp: #8a6628;
    --hero-bg: #e3ecf6; --ext-bg: #f1e9dc; --bad-bg: #f7e3df; --good-bg: #e2efe3; --supp-bg: #f6eedc;
    --spot: #f6dc98; --label: #4f453c; --ink-line: #3b3127; --plate: #fbf5e8;
    color: var(--fg); overflow: visible;
  }
  /* 紙の余白を手描きの枠の幅に合わせて細くする（枠の外に紙が太く残ると二重の枠に見える：講評9回目）。
     紙は図の背景に敷いたまま（文字のコントラストは紙の上で測る） */
  section.page:not([data-illust]):not([data-role="表紙"]) > svg.fig { background: var(--paper); border-radius: 3px; padding: 7px !important; }
  @media (max-width: 899px) { section.page:not([data-illust]):not([data-role="表紙"]) > svg.fig { padding: 10px 7px; } }
  /* 線：形の主線はインクの焦げ茶で、コマ絵と同じ揺れ（il-rough）。太さは実寸で約3px */
  /* 角は丸く結ぶ（揺れで角に白い欠けが出るのを防ぐ：講評8回目） */
  section.page:not([data-illust]) svg.fig use[href^="#s-"]:not([href^="#s-gate"]) { stroke: var(--ink-line); stroke-width: 1.75; stroke-linejoin: round; stroke-linecap: round; filter: url(#hand-rough-thin); }
  section.page:not([data-illust]) svg.fig use[href^="#s-gate"] { stroke: var(--ink-line); stroke-width: 2.4; stroke-linejoin: round; filter: url(#hand-rough-thin); }
  section.page:not([data-illust]) svg.fig .em > use[href^="#s-"] { stroke-width: 2.2; }
  /* 矢印：コマの流れ（.flow）と同じ揺れる線。役の色は残す */
  section.page:not([data-illust]) svg.fig .arrow { stroke-width: 3.4; filter: url(#hand-rough-thin); }
  /* 道：矢印の下に土の色の太い帯を敷き、端を形の足元まで延ばす（矢印が宙に浮かない：講評11回目） */
  svg.fig .route { fill: none; stroke: none; }
  /* 主役の光：平たい円板ではなく、縁がぼけた光にする（講評14回目） */
  section.page:not([data-illust]) svg.fig .tk-spot > circle { fill: url(#spot-glow) !important; opacity: 1 !important; filter: none !important; }
  section.page:not([data-illust]) svg.fig .road { fill: none; stroke: #e6d6b4; stroke-width: 14; stroke-linecap: round; stroke-linejoin: round; filter: url(#hand-rough); pointer-events: none; }
  section.page:not([data-illust]) svg.fig .road-edge { fill: none; stroke: #c9b48e; stroke-width: 16.6; stroke-linecap: round; stroke-linejoin: round; filter: url(#hand-rough-thin); pointer-events: none; }
  /* 主役の矢印は人の服の青より一段濃い藍にして、服と矢印を見分ける */
  section.page:not([data-illust]) svg.fig .arrow.hero { stroke: #36507a; }
  marker#ah-hero { --hero: #36507a; }
  /* 動作の印（バッジ）：画面のアイコンに見えないよう、インクの手描きの線で、役の色の淡い塗りの丸に描く */
  section.page:not([data-illust]) svg.fig use.badge { stroke: var(--ink-line); fill: #fffaf0; stroke-width: 2; filter: url(#hand-rough-thin); }
  /* 印の丸は線で囲まず、役の色の淡い色面にする（線の丸は画面のボタンに見える） */
  symbol[id^="b-"] > circle:first-child { stroke: none; fill: none; }
  section.page:not([data-illust]) svg.fig use.badge { filter: url(#hand-rough-thin) drop-shadow(0 0 1.2px #fffaf0) drop-shadow(0 0 1.2px #fffaf0); }
  section.page:not([data-illust]) svg.fig use.badge.hero { fill: var(--hero-bg); }
  section.page:not([data-illust]) svg.fig use.badge.good { fill: var(--good-bg); }
  section.page:not([data-illust]) svg.fig use.badge.bad { fill: var(--bad-bg); }
  section.page:not([data-illust]) svg.fig use.badge.ext { fill: #fffaf0; }
  /* 運ぶ物の札（矢印の上の小さな丸）も同じインクで */
  /* 運ぶ物の札：丸は役の色の淡い色面、中の物（紙・箱・本）は紙の色で塗ってインクで縁取る（線だけのアイコンに見せない） */
  section.page:not([data-illust]) svg.fig .chip > circle { stroke: none; opacity: 0; }
  section.page:not([data-illust]) svg.fig .chip > .icon { stroke-width: 1.6 !important; }
  section.page:not([data-illust]) svg.fig .chip > circle.hero { fill: var(--hero-bg); } section.page:not([data-illust]) svg.fig .chip > circle.good { fill: var(--good-bg); }
  section.page:not([data-illust]) svg.fig .chip > circle.bad { fill: var(--bad-bg); } section.page:not([data-illust]) svg.fig .chip > circle.supp { fill: var(--supp-bg); }
  section.page:not([data-illust]) svg.fig .chip > .icon { fill: #fffaf0; stroke: var(--ink-line); stroke-width: 1.4; stroke-linejoin: round; filter: url(#hand-rough-thin); }
  /* 縮尺：人は建物より小さく描く（席の大きさは変えず、足元をそろえて 8 割に） */
  /* 矢じり（defs の marker）は図の外にあるので、紙の上の色を marker 自身に持たせる（ダークテーマでも紙は明るい） */
  marker[id^="ah-"] { --hero: #44699c; --good: #4a7a58; --bad: #ab4a3e; --ext: #5a4c40; --supp: #8a6628; --line: #a39684; }
  /* 紙のざらつきと手描きの枠（スクリプトが置く .hand-grain・.hand-frame） */
  svg.fig .hand-grain { filter: url(#il-grain); mix-blend-mode: multiply; pointer-events: none; }
  svg.fig .hand-frame { fill: none; stroke: #3b3127; stroke-width: 2.2; stroke-linejoin: round; filter: url(#hand-rough-thin); pointer-events: none; }
  /* 抽象のページの四角も、同じ手描きの線と同じ紙の色で描く（ここだけ別の画風にしない：講評7回目）。主役は線を太くして示す */
  section.page[data-abstract]:not([data-illust]) svg.fig .node > rect { fill: #f6efe2; stroke: var(--ink-line); stroke-width: 1.8; filter: url(#hand-rough-thin); }
  section.page[data-abstract]:not([data-illust]) svg.fig .node > rect.hero { fill: #f6efe2; stroke-width: 3; }
  svg.fig use.ghost { opacity: 1; }

  /* ===== 認知負荷を下げる（講評のあとの改善） ===== */
  /* 具体のページの名前に、役の名前を小さく添える（田中さん（お客さん））。読み手に名前の置き換えをさせない */
  section.page svg.fig text.name.role { font-size: 12px; fill: #6f6357; }
  /* 前のページにもあった矢印・札・印は控えめにし、このページで新しく出たものに目を向けさせる */
  section.page:not([data-illust]) svg.fig .arrow.seen { filter: url(#hand-rough-thin) saturate(.3) brightness(1.15); }
  section.page:not([data-illust]) svg.fig :is(.chip, use.badge, use[href^="#s-gate"]).seen { filter: saturate(.3) brightness(1.08); }
  section.page:not([data-illust]) svg.fig text.label.seen { fill: #6f6357; }
  /* 柱（本の題名）は毎ページには出さない（題名は表紙にある。毎ページの小さな灰色の字は雑音になる） */
  section.page.is-current[data-runhead]::before { content: none !important; }
  /* 原文の場所は「原文」の一語にたたみ、押すと開く */
  details.src { font-size: 12px; color: var(--muted); margin: 10px 0 0; }
  details.src > summary { cursor: pointer; list-style: none; display: inline-block; padding: 2px 8px; border: 1px solid var(--line); border-radius: 999px; font-size: 11.5px; }
  details.src > summary::-webkit-details-marker { display: none; }
  details.src[open] > summary { margin-right: 6px; }
  /* 表紙は題と絵と一言だけにする。想定読者などの制作の情報は本の外の上（ヘッダー）に出す */
  section.page[data-role="表紙"] .cover-foot { display: none; }
  /* 表紙の絵は紙面の高さの約7割まで使う（絵が小さく紺の地に浮かない：講評13回目） */
  section.page[data-role="表紙"] > svg.fig { max-height: calc(var(--page-h) * .7); }
  body:has(section.page[data-role="表紙"]) header.book-head .reader { visibility: visible; }
"""

JS = r"""
  // ---- 画風を1つにする：記号の図（絵本モードでないページ）に、コマと同じ紙のざらつきと手描きの枠を置く（表紙は除く） ----
  document.querySelectorAll('section.page:not([data-illust]):not([data-role="表紙"]) > svg.fig').forEach(fig => {
    if (fig.querySelector(':scope > .hand-frame')) return;
    const NS = 'http://www.w3.org/2000/svg', vb = fig.viewBox.baseVal;
    const mk = (cls, pad, rx) => { const r = document.createElementNS(NS, 'rect');
      r.setAttribute('class', cls); r.setAttribute('aria-hidden', 'true');
      r.setAttribute('x', vb.x - pad); r.setAttribute('y', vb.y - pad); r.setAttribute('width', vb.width + pad * 2); r.setAttribute('height', vb.height + pad * 2);
      if (rx) r.setAttribute('rx', rx); return r; };
    fig.insertBefore(mk('hand-grain', 3), fig.firstChild);
    // 紙のざらつきは枠の内側だけ（枠の外にはみ出すと台紙がずれて見える）
    fig.appendChild(mk('hand-frame', 5, 4));
  });
  // 道：矢印ごとに、同じ道筋の土の帯を下に敷く。帯は矢印の両端から 16 延ばして形の足元に届かせる
  document.querySelectorAll('section.page:not([data-illust]):not([data-abstract]) > svg.fig').forEach(fig => {
    if (fig.querySelector('.road')) return;
    const NS = 'http://www.w3.org/2000/svg', after = fig.querySelector(':scope > .hand-grain');
    const g = document.createElementNS(NS, 'g'); g.setAttribute('aria-hidden', 'true'); g.setAttribute('class', 'roads');
    const edges = [], roads = [];
    // 矢印のないページ（登場人物など）も、形の足元どうしを道でつなぎ、1枚の町の絵にする
    // .route は矢印のない道（そのページで動きがなくても、町の道は毎ページ同じに描く）。同じ道筋は1本にまとめる
    const seen = new Set(), paths = [...fig.querySelectorAll('.arrow, .route')].filter(a => { const d = a.getAttribute('d'); if (seen.has(d)) return false; seen.add(d); return true; });
    if (!paths.length) {
      const feet = [...fig.querySelectorAll(':scope > .node > use[href^="#s-"], :scope > .node > use[href^="#il-"]')].map(u => {
        const g = k => +u.getAttribute(k) || 0; return { x: g('x') + g('width') / 2, y: g('y') + g('height') * .78 }; });
      for (let i = 0; i + 1 < feet.length && feet.length <= 4; i++) {
        const a = feet[i], b = feet[i + 1], dx = b.x - a.x, dy = b.y - a.y, n = Math.hypot(dx, dy) || 1, k = Math.min(56, n * .3);
        const q = document.createElementNS(NS, 'path');
        q.setAttribute('d', `M${(a.x + dx / n * k).toFixed(1)},${(a.y + dy / n * k).toFixed(1)} L${(b.x - dx / n * k).toFixed(1)},${(b.y - dy / n * k).toFixed(1)}`);
        paths.push(q);
      }
    }
    paths.forEach(a => {
      if (!a.getAttribute('class') || a.classList.contains('route')) { if (a.classList.contains('route')) a.setAttribute('class', 'road-tmp'); a.setAttribute('class', 'road-tmp'); fig.appendChild(a); }
      const L = a.getTotalLength(); if (!L) { a.classList.contains('road-tmp') && a.remove(); return; }
      const p0 = a.getPointAtLength(0), p1 = a.getPointAtLength(Math.min(2, L)), q1 = a.getPointAtLength(L), q0 = a.getPointAtLength(Math.max(0, L - 2));
      const ext = (p, q, k) => { const dx = p.x - q.x, dy = p.y - q.y, n = Math.hypot(dx, dy) || 1; return `${(p.x + dx / n * k).toFixed(1)},${(p.y + dy / n * k).toFixed(1)}`; };
      const d = `M${ext(p0, p1, 16)} L` + a.getAttribute('d').replace(/^M\s*/, '') + ` L${ext(q1, q0, 16)}`;
      for (const [cls, list] of [['road-edge', edges], ['road', roads]]) { const r = document.createElementNS(NS, 'path'); r.setAttribute('class', cls); r.setAttribute('d', d); list.push(r); }
      if (a.classList.contains('road-tmp')) a.remove();
    });
    if (!roads.length) return;
    [...edges, ...roads].forEach(r => g.appendChild(r));
    fig.insertBefore(g, after ? after.nextSibling : fig.firstChild);
  });

  // ---- 新しく出たものを目立たせる：前のページにもあった矢印・札・印・ラベルに .seen を付ける ----
  {
    const pgs = [...document.querySelectorAll('section.page')];
    const sig = el => el.matches('.arrow') ? 'a' + el.getAttribute('d')
      : el.matches('.chip') ? 'c' + el.innerHTML
      : el.matches('use') ? 'u' + el.getAttribute('href') + el.getAttribute('x') + el.getAttribute('y')
      : 't' + el.textContent + el.getAttribute('x') + el.getAttribute('y');
    const items = fig => fig ? [...fig.querySelectorAll('.arrow, .chip, use.badge, use[href^="#s-gate"], text.label')] : [];
    for (let k = 1; k < pgs.length; k++) {
      const pg = pgs[k]; if (pg.hasAttribute('data-illust')) continue;
      const fig = pg.querySelector(':scope > svg.fig'), prev = new Set(items(pgs[k - 1].querySelector(':scope > svg.fig')).map(sig));
      const now = items(fig); if (!now.length) continue;
      const seen = now.filter(el => prev.has(sig(el)));
      if (seen.length && seen.length < now.length) seen.forEach(el => el.classList.add('seen'));
    }
  }
  // ---- 原文の場所は「原文」の一語にたたむ ----
  document.querySelectorAll('section.page > p.src').forEach(p => {
    const d = document.createElement('details'); d.className = 'src';
    const sm = document.createElement('summary'); sm.textContent = '原文';
    d.append(sm, document.createTextNode(p.textContent.replace(/^原文:\s*/, ''))); p.replaceWith(d);
  });
  // 縮尺：人は建物より小さく描く。席の大きさ（x・y・幅・高さ）は変えず、足元を基準に 2/3 に縮める（建物は人の約1.5倍）
  document.querySelectorAll('svg.fig .node > use:is([href="#s-person"], [href="#s-phone"], [href^="#il-"]):not(.ghost)').forEach(u => {
    if (u.hasAttribute('transform')) return;
    const x = +u.getAttribute('x') || 0, y = +u.getAttribute('y') || 0, w = +u.getAttribute('width') || 0, h = +u.getAttribute('height') || 0;
    const cx = x + w / 2, by = y + h * .94;
    u.setAttribute('transform', `translate(${cx} ${by}) scale(.76) translate(${-cx} ${-by})`);
  });
  // ズームのページ（主役 .em と脇役 .dim があるページ）：主役を一回り大きく、脇役を一回り小さく描く。
  // 席（位置と大きさの属性）は変えず、見た目の大きさだけを変える（同じ席のまま寄って見せる）
  document.querySelectorAll('svg.fig:has(.node.em):has(.node.dim)').forEach(fig => {
    fig.querySelectorAll('.node.em > use:is([href^="#s-"], [href^="#il-"]), .node.dim > use:is([href^="#s-"], [href^="#il-"])').forEach(u => {
      if (u.dataset.zoomed) return; u.dataset.zoomed = '1';
      const x = +u.getAttribute('x') || 0, y = +u.getAttribute('y') || 0, w = +u.getAttribute('width') || 0, h = +u.getAttribute('height') || 0;
      const k = u.closest('.node').classList.contains('em') ? 1.08 : .8, cx = x + w / 2, by = y + h * .94;
      u.setAttribute('transform', `translate(${cx} ${by}) scale(${k}) translate(${-cx} ${-by}) ` + (u.getAttribute('transform') || ''));
    });
  });
"""

# 手描きの揺れ（絵本モードの il-rough と同じ値）。図の大きさによらず切れないよう、効く範囲を広く取る
DEFS = """    <radialGradient id="spot-glow"><stop offset="0" style="stop-color:#f7dc9a;stop-opacity:.95"/><stop offset=".62" style="stop-color:#f7dc9a;stop-opacity:.7"/><stop offset="1" style="stop-color:#f7dc9a;stop-opacity:0"/></radialGradient>
    <filter id="hand-rough" filterUnits="userSpaceOnUse" x="-80" y="-80" width="640" height="640"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2.4" xChannelSelector="R" yChannelSelector="G"/></filter>
    <filter id="hand-rough-thin" filterUnits="userSpaceOnUse" x="-80" y="-80" width="640" height="640"><feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="1" seed="7" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="1.2" xChannelSelector="R" yChannelSelector="G"/></filter>
"""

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
    s = put(s, '<!-- art:defs:begin -->', '<!-- art:defs:end -->', DEFS, '<!-- illust:defs:begin -->')
    s = put(s, '/* art:js:begin */', '/* art:js:end */', JS, '/* book:js:begin */')
    open(path, 'w').write(s)
    print('ok', path)
