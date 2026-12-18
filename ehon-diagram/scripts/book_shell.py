#!/usr/bin/env python3
"""絵本の体裁（表紙・見開き・ページめくり・裏表紙・ノンブル・柱・印刷）を template.html に書き込む。

使い方: python3 scripts/book_shell.py template.html
  /* book:css:begin */ 〜 /* book:css:end */ と /* book:js:begin */ 〜 /* book:js:end */ を作り直す。
体裁を直すときはこのファイルを直して再実行する。template.html の該当部分を手で直さない。
"""
import re, sys

CSS = r"""
  /* ===== 絵本の体裁 =====
     机（--desk）の上に本（紙は --bg）を置く。表紙は布張りの表紙（--cover）に題名の札を貼る。
     スマホ幅は1ページずつ、幅 900px 以上は見開き（左に絵、右に文）。めくると紙がめくれる。 */
  :root { --desk: #ebe5d9; --cover: #2f4a6e; --cover-ink: #f7f1e3; --edge: #e7e1d4; --shade: rgba(60, 45, 20, .16);
          --bg: #fffdf8; --panel: #f7f3ea; }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --desk: #1c2129; --cover: #243a57; --cover-ink: #efe8d8; --edge: #2a303a; --shade: rgba(0, 0, 0, .45); } }
  :root[data-theme="dark"] { --desk: #1c2129; --cover: #243a57; --cover-ink: #efe8d8; --edge: #2a303a; --shade: rgba(0, 0, 0, .45); }
  html, body { background: var(--desk); }

  /* ---- 文字組み ----
     書体は2つだけ。本文・見出し・図の文字は丸ゴシック（Ehon Maru）、絵の中の札・ノンブル・「おしまい」は手書き風（Ehon Hand）。
     scripts/embed_fonts.py で Zen Maru Gothic と Klee One（どちらも SIL OFL）を、その絵本で使う文字だけ埋め込む。
     埋め込まないときは、端末にある同じ書体か、近い書体（ヒラギノ丸ゴ・UD デジタル教科書体）で出る */
  @font-face { font-family: "Ehon Maru"; font-weight: 500; src: local("Zen Maru Gothic Medium"), local("ZenMaruGothic-Medium"); }
  @font-face { font-family: "Ehon Maru"; font-weight: 700; src: local("Zen Maru Gothic Bold"), local("ZenMaruGothic-Bold"); }
  @font-face { font-family: "Ehon Maru"; font-weight: 900; src: local("Zen Maru Gothic Black"), local("ZenMaruGothic-Black"); }
  @font-face { font-family: "Ehon Hand"; font-weight: 600; src: local("Klee One SemiBold"), local("KleeOne-SemiBold"); }
  :root {
    --font-book: "Ehon Maru", "Zen Maru Gothic", "Hiragino Maru Gothic ProN", "Hiragino Maru Gothic Pro", "BIZ UDPGothic", "UD デジタル 教科書体 NK-R", system-ui, -apple-system, "Noto Sans JP", sans-serif;
    --font-hand: "Ehon Hand", "Klee One", "UD デジタル 教科書体 NK-R", "UD Digi Kyokasho NK-R", "Hiragino Maru Gothic ProN", var(--font-book);
  }
  body { font-family: var(--font-book); font-weight: 500; font-kerning: normal; -webkit-font-smoothing: antialiased; }
  /* 日本語の改行：文節で折り返し（対応するブラウザで）、行頭の句読点・小書きの仮名を禁じる。見出しは行の長さをそろえる */
  section.page, section.back-cover { line-break: strict; word-break: auto-phrase; overflow-wrap: anywhere; hanging-punctuation: allow-end; }
  section.page > h2, section.back-cover .owari { text-wrap: balance; font-feature-settings: "palt"; }
  section.page > .caption, section.page > .note, section.back-cover .blurb { text-wrap: pretty; }
  svg.fig text { font-family: var(--font-book); font-weight: 500; }
  section.page[data-illust] svg.fig text.narr, section.page[data-illust] svg.fig text.sign, section.page[data-illust] svg.fig text.flowlabel,
  section.page[data-illust] svg.fig text.board, section.page[data-illust] svg.fig text.num { font-family: var(--font-hand); font-weight: 600; }
  section.page > .kicker { letter-spacing: .14em; font-weight: 700; color: var(--muted); }
  section.page > .note, ul.omitted, .more { line-height: 1.8; }
  header.book-head { max-width: 1120px; }

  /* ---- 本の大きさ：黄金比 ----
     見開き（幅 900px 以上）は、開いた本が 横1.618 : 縦1 の横長の黄金比。1ページはその半分（表紙・裏表紙も同じ大きさ）。
     スマホ幅は1ページずつなので、1ページを 横1 : 縦1.618 の縦長の黄金比にする（横長だと文字が小さくなりすぎる）。
     スマホ幅では幅いっぱい（図が 360 の幅をほぼ保ち、文字が小さくならない）。どのページも同じ大きさで、めくっても跳ばない */
  :root { --phi: 1.618; --page-w: min(calc(100vw - 20px), 560px); --page-h: calc(var(--page-w) * var(--phi)); }
  /* 黄金比の高さに収まらないページがあるときは、スクリプトが全部の紙を一番高いページにそろえる（--sheet-h）。紙の大きさは本の中で変えない */
  main#book { width: calc(var(--page-w) + 8px); max-width: none; margin: 0 auto; position: relative; perspective: 2400px; padding: 6px 8px 96px 0; box-sizing: content-box; }

  /* 1枚の紙。重なった紙の厚みを右下の影で見せる */
  section.page.is-current, section.back-cover.is-current {
    box-sizing: border-box; width: var(--page-w); min-height: var(--sheet-h, var(--page-h)); margin: 0;
    position: relative; background: var(--bg); border-radius: 3px 10px 10px 3px;
    padding: 18px 10px 14px;
    box-shadow: 1px 1px 0 var(--edge), 3px 3px 0 -1px var(--bg), 4px 4px 0 -1px var(--edge), 6px 6px 0 -2px var(--bg), 7px 7px 0 -2px var(--edge), 0 10px 28px var(--shade);
  }
  /* 綴じ目（左端）の影 */
  section.page.is-current::after { content: ""; position: absolute; inset: 0 auto 0 0; width: 18px; border-radius: 3px 0 0 3px; background: linear-gradient(to right, var(--shade), transparent); pointer-events: none; }
  /* 柱（本の題名）とノンブル（ページ番号）。スクリプトが data-runhead・data-folio を付ける */
  section.page.is-current[data-runhead]::before { content: attr(data-runhead); display: block; font-size: 11px; color: var(--muted); letter-spacing: .16em; margin: -6px 0 8px; }
  .folio { display: block; text-align: center; font-family: var(--font-hand); font-weight: 600; font-size: 14px; color: var(--muted); margin: 14px 0 0; letter-spacing: .25em; font-variant-numeric: tabular-nums; }
  section.page > h2 { font-size: 23px; font-weight: 700; line-height: 1.45; letter-spacing: .03em; margin: 6px 0 10px; }
  .caption { font-size: 17.5px; line-height: 1.95; letter-spacing: .04em; }

  /* 表紙：布張りの表紙に、題名の札・絵・ひとこと */
  section.page[data-role="表紙"].is-current {
    background: var(--cover); color: var(--cover-ink); border-radius: 4px 12px 12px 4px; padding: 20px 10px 18px;
    background-image: repeating-linear-gradient(45deg, rgba(255,255,255,.035) 0 2px, transparent 2px 5px), repeating-linear-gradient(-45deg, rgba(0,0,0,.05) 0 2px, transparent 2px 5px);
    display: flex; flex-direction: column; gap: 14px;
  }
  section.page[data-role="表紙"] > .kicker { display: none; }
  section.page[data-role="表紙"] > h2 {
    order: -1; margin: 0; padding: 18px 16px; text-align: center; font-size: 30px; font-weight: 900; line-height: 1.35; letter-spacing: .06em;
    background: var(--bg); color: var(--fg); border-radius: 6px; box-shadow: inset 0 0 0 2px var(--cover), inset 0 0 0 4px var(--bg), inset 0 0 0 5px var(--line);
  }
  /* 絵は元の縦横比のまま置き、余った高さは絵の上と奥付の上に分ける（絵の枠を伸ばして白い帯を作らない） */
  section.page[data-role="表紙"] > svg.fig { flex: 0 0 auto; width: 100%; height: auto; max-height: calc(var(--page-h) / var(--phi)); background: var(--bg); border-radius: 8px; padding: 4px; margin: auto 0 0; box-shadow: 0 2px 10px rgba(0,0,0,.25); }
  section.page[data-role="表紙"] > .caption { text-align: center; font-size: 16px; line-height: 1.9; letter-spacing: .06em; color: var(--cover-ink); margin: 0; }
  section.page[data-role="表紙"]::after { width: 22px; background: linear-gradient(to right, rgba(0,0,0,.35), rgba(255,255,255,.08) 60%, transparent); }
  section.page[data-role="表紙"] .folio, section.page[data-role="表紙"] .ribbon { display: none; }
  .cover-foot { margin-top: auto; text-align: center; font-size: 12px; opacity: .85; letter-spacing: .08em; }

  /* 裏表紙（スクリプトが最後に足す。検査の対象のページではない） */
  section.back-cover { display: none; }
  section.back-cover.is-current {
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 16px; text-align: center;
    background: var(--cover); color: var(--cover-ink); border-radius: 12px 4px 4px 12px;
    background-image: repeating-linear-gradient(45deg, rgba(255,255,255,.035) 0 2px, transparent 2px 5px), repeating-linear-gradient(-45deg, rgba(0,0,0,.05) 0 2px, transparent 2px 5px);
  }
  section.back-cover .owari { font-family: var(--font-hand); font-weight: 600; font-size: 36px; letter-spacing: .35em; }
  section.back-cover .blurb { max-width: 30em; font-size: 15px; line-height: 1.9; background: var(--bg); color: var(--fg); padding: 14px 18px; border-radius: 6px; }
  section.back-cover .colophon { font-size: 12px; opacity: .85; }
  section.back-cover button { font: inherit; font-size: 14px; padding: 6px 16px; border-radius: 999px; border: 1px solid var(--cover-ink); background: transparent; color: var(--cover-ink); cursor: pointer; }

  /* 見開き（幅 900px 以上）：左に絵、右に文。表紙と裏表紙は閉じた本として1枚で出す */
  @media (min-width: 900px) {
    /* 開いた本（見開き）を 横1.618 : 縦1 にする。高さは画面に合わせ、1ページの幅は 高さ×1.618÷2 */
    :root { --page-h: max(400px, min(calc(100vh - 150px), calc((100vw - 64px) / var(--phi)), 720px)); --page-w: calc(var(--page-h) * var(--phi) / 2); }
    main#book { width: calc(var(--page-w) * 2); padding: 16px 0 96px; }
    /* 閉じた本：表紙は綴じ目の右に、裏表紙は綴じ目の左に置き、本ごと寄せて真ん中に出す。開くと綴じ目が真ん中に来る */
    main#book[data-closed="front"] { transform: translateX(calc(var(--page-w) / -2)); }
    main#book[data-closed="back"] { transform: translateX(calc(var(--page-w) / 2)); }
    section.page[data-role="表紙"].is-current { margin-left: var(--page-w); }
    section.page.is-current:not([data-role="表紙"]) {
      width: calc(var(--page-w) * 2);
      /* 1行目は柱、2〜14行目は右の文、15行目は余り、16行目はノンブル。絵は左で2〜15行目にまたがる */
      display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: auto repeat(13, min-content) 1fr auto; column-gap: 64px; padding: 36px 44px 28px;
      background-image: linear-gradient(to right, transparent calc(50% - 26px), var(--shade) 50%, transparent calc(50% + 26px));
      border-radius: 6px;
    }
    section.page.is-current:not([data-role="表紙"]) > * { grid-column: 2; }
    section.page.is-current:not([data-role="表紙"]) > svg.fig { grid-column: 1; grid-row: 2 / 16; align-self: center; max-height: calc(var(--page-h) - 110px); margin: 0; }
    section.page.is-current:not([data-role="表紙"])[data-runhead]::before { grid-column: 1 / -1; grid-row: 1; }
    section.page.is-current:not([data-role="表紙"]) > .folio { grid-column: 1 / -1; grid-row: 16; }
    /* 文は、紙の上から高さの 1/1.618³（約24%）の所から始める（柱と上の余白の分を引く） */
    section.page.is-current:not([data-role="表紙"]) > .kicker { margin-top: calc(var(--page-h) * .236 - 56px); }
    section.page.is-current:not([data-role="表紙"]) > h2 { font-size: 27px; }
    section.page.is-current:not([data-role="表紙"]) > .caption { font-size: 19px; line-height: 2; }
    section.page.is-current:not([data-role="表紙"])::after { display: none; }
  }

  /* めくり：スクリプトが紙の写し（.leaf）を作って回す */
  .leaf { position: absolute !important; margin: 0 !important; z-index: 5; pointer-events: none; backface-visibility: hidden; will-change: transform; }
  .leaf-shade { position: absolute; inset: 0; background: linear-gradient(to right, rgba(0,0,0,.28), rgba(0,0,0,.08)); opacity: 0; pointer-events: none; border-radius: inherit; will-change: opacity; }
  .leaf-hold { position: absolute !important; margin: 0 !important; z-index: 4; pointer-events: none; }
  /* めくっている最中はページ番号を隠す（見開きの番号は綴じ目をまたぐので、途中で前後の番号が半分ずつ見える） */
  #book.turning .folio { visibility: hidden; }
  /* めくれないとき（最初・最後のページ）は、本が小さく揺れて知らせる */
  @keyframes ehon-bump { 0%, 100% { translate: 0; } 30% { translate: var(--bump, 8px); } 65% { translate: calc(var(--bump, 8px) * -.4); } }
  #book.bump { animation: ehon-bump .32s ease-out; }
  nav.pager .count.flash { animation: ehon-flash .5s ease-out; }
  @keyframes ehon-flash { 0% { color: var(--bad); } 100% { color: inherit; } }

  /* ページ送り：本の下に小さく。左右の端を叩いてもめくれる */
  nav.pager { background: transparent; border-top: 0; bottom: 8px; }
  nav.pager .inner { max-width: 420px; background: var(--panel); border: 1px solid var(--edge); border-radius: 999px; padding: 4px 6px; box-shadow: 0 4px 14px var(--shade); }
  nav.pager button { border-radius: 999px; min-width: 84px; padding: 6px 12px; }
  .ribbon { position: absolute; top: 0; right: 28px; width: 14px; height: 54px; background: var(--bad); clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 80%, 0 100%); opacity: .85; z-index: 3; pointer-events: none; }
  @media (prefers-reduced-motion: reduce) { .leaf, .leaf-hold { display: none; } }

  /* 印刷：1ページを1枚の紙に。表紙と裏表紙もつける */
  @media print {
    html, body { background: #fff; }
    header.book-head, nav.pager, .ribbon { display: none !important; }
    main#book { width: auto; max-width: none; padding: 0; transform: none !important; }
    section.page, section.back-cover { display: block !important; break-after: page; box-shadow: none !important; width: auto !important; min-height: auto !important; margin: 0 !important; }
    section.page::after { display: none !important; }
    svg.fig { max-height: none; }
  }
"""

JS = r"""
  // ---- 絵本の体裁：柱・ノンブル・表紙の奥付・裏表紙・ページめくり ----
  const book = document.getElementById('book');
  const cover = pages.find(p => p.dataset.role === '表紙');
  const title = (cover?.querySelector('h2')?.textContent || document.title).trim();
  const readerLine = (document.querySelector('header.book-head .reader')?.textContent || '').trim();
  pages.forEach((p, k) => {
    if (p === cover) return;
    p.dataset.runhead = title;
    if (!p.querySelector(':scope > .folio')) { const f = document.createElement('p'); f.className = 'folio'; f.textContent = `— ${k + 1} —`; p.appendChild(f); }
  });
  if (cover && !cover.querySelector('.cover-foot')) {
    const f = document.createElement('p'); f.className = 'cover-foot'; f.textContent = readerLine ? `${readerLine}　全${pages.length}ページ` : `全${pages.length}ページ`; cover.appendChild(f);
  }
  // 裏表紙：表紙のひとことと、奥付。最後のページの次に開く
  const back = document.createElement('section');
  back.className = 'back-cover'; back.setAttribute('aria-label', '裏表紙');
  const blurb = cover?.querySelector('.caption')?.textContent.trim() || '';
  back.innerHTML = `<div class="owari">おしまい</div>${blurb ? `<p class="blurb"></p>` : ''}<p class="colophon"></p><button type="button">はじめから読む</button>`;
  if (blurb) back.querySelector('.blurb').textContent = blurb;
  back.querySelector('.colophon').textContent = `『${title}』　全${pages.length}ページ`;
  back.querySelector('button').addEventListener('click', () => go(0));
  book.appendChild(back);
  const sheets = [...pages, back];
  const ribbon = document.createElement('div'); ribbon.className = 'ribbon'; ribbon.setAttribute('aria-hidden', 'true');

  // 動きを減らす設定のときは、めくらずに切り替える。自動操作（navigator.webdriver）でもめくる
  // （自動操作で動きを確かめられるように。検査は show(k) で開くので、めくりを待たない）。止めたいときは URL に ?still を付ける
  const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches || new URLSearchParams(location.search).has('still');
  const wide = () => matchMedia('(min-width: 900px)').matches;
  let busy = false;
  // 1回の押下が2つの入力（叩くとクリックなど）になって2枚進まないように、めくり始めから 0.3 秒の入力は重なりとして捨てる。
  // めくる動きを省くとき（動きを減らす設定）は busy が立たないので、これだけが連打を止める
  let quietUntil = 0;
  const QUIET = 300;
  const quiet = () => performance.now() < quietUntil;

  function place(from, cls, clip) {
    const c = from.cloneNode(true);
    c.classList.add(cls, 'is-current'); c.removeAttribute('id'); c.setAttribute('aria-hidden', 'true');
    const r = from.getBoundingClientRect(), b = book.getBoundingClientRect();
    Object.assign(c.style, { left: `${r.left - b.left}px`, top: `${r.top - b.top}px`, width: `${r.width}px`, height: `${r.height}px` });
    if (clip) c.style.clipPath = clip;
    if (cls === 'leaf') { const sh = document.createElement('div'); sh.className = 'leaf-shade'; c.appendChild(sh); }
    book.appendChild(c);
    return c;
  }
  // 綴じ目を軸に回す。影は重ねた板の不透明度で付ける（filter を動かすと絵を毎コマ描き直して重くなる）
  const EASE = 'cubic-bezier(.45,.05,.35,1)';
  function spin(el, a, z, dur) {
    const spine = book.clientWidth / 2 - parseFloat(el.style.left);
    el.style.transformOrigin = wide() ? `${spine}px 50%` : 'left center';
    const sh = el.querySelector(':scope > .leaf-shade');
    const flat = Math.abs(a) < Math.abs(z);
    sh?.animate([{ opacity: flat ? 0 : 1 }, { opacity: flat ? 1 : 0 }], { duration: dur, easing: EASE, fill: 'forwards' });
    return el.animate([{ transform: `rotateY(${a}deg)` }, { transform: `rotateY(${z}deg)` }], { duration: dur, easing: EASE, fill: 'forwards' }).finished;
  }
  // 見開きでの、紙の左半分・右半分。表紙は右だけ、裏表紙は左だけ持つ
  const L = 'inset(0 50% 0 0)', R = 'inset(0 0 0 50%)';
  const half = (el, side, cls) => el === cover ? (side === 'R' ? place(el, cls) : null)
    : el === back ? (side === 'L' ? place(el, cls) : null)
    : place(el, cls, side === 'L' ? L : R);

  // id は go が付けるめくりの番号。show で飛ぶと turnId が進み、古いめくりは続きを描かずに終わる
  async function turn(from, to, forward, id) {
    const gone = () => id !== turnId;
    if (!wide()) {
      // スマホ幅：1枚の紙を綴じ目（左端）を軸にめくる。紙の大きさはどのページも同じ
      if (forward) {
        const leaf = place(from, 'leaf');
        setCurrent(to);
        await spin(leaf, 0, -95, from === cover ? 820 : 520); leaf.remove();
        if (gone()) return;
      } else {
        const hold = place(from, 'leaf-hold');
        setCurrent(to);
        const leaf = place(to, 'leaf');
        await spin(leaf, -95, 0, to === cover ? 820 : 520); leaf.remove(); hold.remove();
      }
      return;
    }
    // 見開き：右の紙が綴じ目を軸に持ち上がって左へ倒れる（戻るときは逆）。
    // 表紙を開く・裏表紙を閉じるときは、本ごと滑らせて綴じ目を真ん中へ（閉じた本は真ん中へ）寄せる
    const up = forward ? 'R' : 'L', down = forward ? 'L' : 'R';
    const lift = half(from, up, 'leaf'), keep = half(from, down, 'leaf-hold');
    const before = getComputedStyle(book).transform;
    setCurrent(to);
    const after = getComputedStyle(book).transform;
    const ends = from === cover || to === cover || from === back || to === back;
    // 表紙を開く・閉じるときは、重い表紙がゆっくり開くように長く（片側 0.62 秒）
    const dur = ends ? 620 : 320;
    if (before !== after) book.animate([{ transform: before }, { transform: after }], { duration: dur * 2, easing: EASE });
    // 持ち上がる紙の下で、まだ見えてはいけない側（閉じた本には紙が無い）を隠す
    const hide = !keep && (to !== cover && to !== back) ? (down === 'L' ? R : L) : null;
    if (hide) to.style.clipPath = hide;
    if (lift) { await spin(lift, 0, forward ? -90 : 90, dur); lift.remove(); }
    if (gone()) return;
    const land = half(to, down, 'leaf');
    if (hide) to.style.clipPath = '';
    if (land) { await spin(land, forward ? 90 : -90, 0, dur); land.remove(); }
    keep?.remove();
  }

  function setCurrent(el) {
    sheets.forEach(s => s.classList.toggle('is-current', s === el));
    book.dataset.closed = el === cover ? 'front' : el === back ? 'back' : '';
    // 絵本モードの札は、表示されてから測って付ける（隠れたページでは大きさが 0 になる）
    if (el !== back) { el.appendChild(ribbon); decorate(el); }
  }

  function render() {
    const atBack = i === pages.length;
    prev.disabled = i === 0;
    next.disabled = atBack;
    count.textContent = atBack ? 'おしまい' : i === 0 ? '表紙' : `${i + 1} / ${pages.length}`;
    if (!atBack) drawMinimap(pages[i]); else minimap.hidden = true;
    const h = atBack ? '#end' : `#p${i + 1}`;
    if (location.hash !== h) history.replaceState(null, '', h);
  }

  // n は 0 から。pages.length は裏表紙
  // めくれない（最初・最後のページで、さらに戻る・進む）ことを、本の小さな揺れとページ数の色で知らせる
  function bump(d) {
    book.classList.remove('bump'); void book.offsetWidth;
    book.style.setProperty('--bump', `${d < 0 ? 8 : -8}px`); book.classList.add('bump');
    count.classList.remove('flash'); void count.offsetWidth; count.classList.add('flash');
  }
  book.addEventListener('animationend', e => { if (e.animationName === 'ehon-bump') book.classList.remove('bump'); });
  // めくりの途中で止まった紙の写しを片づける（show で飛んだとき・アニメーションが失敗したとき）
  let turnId = 0;
  function clearLeaves() {
    book.querySelectorAll(':scope > .leaf, :scope > .leaf-hold').forEach(el => { el.getAnimations().forEach(a => a.cancel()); el.remove(); });
    sheets.forEach(s => { s.style.clipPath = ''; });
    book.classList.remove('turning');
  }
  // めくっている最中に来た次の操作は捨てずに1つだけ取っておき、めくり終わったらめくる
  let pending = null;
  // n は 0 から。pages.length は裏表紙。めくり終わると解決する
  async function go(n, opts = {}) {
    const to = Math.max(0, Math.min(pages.length, n));
    if (to === i && sheets[i].classList.contains('is-current')) { if (n !== to || opts.user) bump(n - i); return; }
    if (busy) { pending = n; return; }
    const from = sheets[i], forward = to > i;
    i = to;
    prev.disabled = i === 0; next.disabled = i === pages.length;
    quietUntil = performance.now() + QUIET;
    if (opts.instant || still() || !from.classList.contains('is-current')) { setCurrent(sheets[i]); render(); return; }
    busy = true; const id = ++turnId;
    book.classList.add('turning');
    try { await turn(from, sheets[i], forward, id); }
    catch (e) {
      // めくりが途中で失敗しても、行き先のページは必ず開く
      if (id === turnId) { console.warn('ehon: めくりを省いて切り替えた', e); clearLeaves(); setCurrent(sheets[i]); }
    }
    finally {
      // めくり終わった直後の入力は捨てない（終わった直後に押した1回が黙って消えると、めくりに失敗したように見える）
      busy = false;
      if (id === turnId) { book.classList.remove('turning'); render(); }
    }
    if (pending !== null) { const p = pending; pending = null; await go(p); }
  }
  // 利用者の操作（ボタン・キー・叩く・はらう）からめくるとき。1回の押下が2つの入力になった重なり（0.3 秒以内）だけ捨てる
  const step = n => { if (busy && !quiet()) { pending = n; return; } if (!quiet()) go(n, { user: true }); };
  // 検査（check.mjs）は show(k) で各ページを開く。0〜pages.length-1 の範囲で、めくらずに切り替える
  function show(n) { const to = Math.max(0, Math.min(pages.length - 1, n)); turnId++; pending = null; busy = false; clearLeaves(); i = to; setCurrent(pages[to]); render(); }

  prev.addEventListener('click', () => step(i - 1));
  next.addEventListener('click', () => step(i + 1));
  const KEYS = { ArrowLeft: -1, PageUp: -1, ArrowRight: 1, PageDown: 1, ' ': 1, Home: 0, End: 0 };
  document.addEventListener('keydown', e => {
    if (e.target.closest('input, textarea, [contenteditable]')) return;
    if (!(e.key in KEYS)) return;
    // ボタンにフォーカスがあるときのスペース・Enter は、ボタンの押下（click）として1回だけ扱う
    if (e.key === ' ' && e.target.closest('button')) return;
    e.preventDefault();
    // 押しっぱなしの自動連打ではめくらない（1回押すと1枚）
    if (e.repeat) return;
    if (e.key === 'Home') return step(0);
    if (e.key === 'End') return step(pages.length);
    const d = e.key === ' ' && e.shiftKey ? -1 : KEYS[e.key];
    step(i + d);
  });
  // 紙の左右の端を叩く・横にはらう
  let sx = null, sy = null;
  book.addEventListener('pointerdown', e => {
    if (!e.isPrimary || e.button > 0 || e.target.closest('a, button, input, summary')) { sx = null; return; }
    sx = e.clientX; sy = e.clientY;
  });
  // スクロールなどでブラウザが指を引き取ったら、はらう操作として数えない
  book.addEventListener('pointercancel', () => { sx = null; });
  book.addEventListener('pointerup', e => {
    if (sx === null || !e.isPrimary) return;
    const dx = e.clientX - sx, dy = e.clientY - sy; sx = null;
    if (e.target.closest('a, button, input, summary')) return;
    // はらうのは指とペンだけ（マウスの横のドラッグは、文字を選ぶ操作なのでめくらない）
    if (e.pointerType !== 'mouse' && Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.5) { step(i + (dx < 0 ? 1 : -1)); return; }
    if (Math.abs(dx) < 6 && Math.abs(dy) < 6 && !String(getSelection())) {
      const r = sheets[i].getBoundingClientRect(), x = (e.clientX - r.left) / r.width;
      if (x > .82) step(i + 1); else if (x < .18) step(i - 1);
    }
  });
  window.ehon = { show, go, get index() { return i; }, get length() { return pages.length; } };

  // 紙の高さをそろえる：黄金比の高さに収まらないページがあれば、全部の紙をそのページの高さにする
  function fit() {
    book.style.removeProperty('--sheet-h');
    const cur = sheets.find(s => s.classList.contains('is-current'));
    let tall = 0;
    sheets.forEach(s => { s.classList.add('is-current'); tall = Math.max(tall, s.getBoundingClientRect().height); if (s !== cur) s.classList.remove('is-current'); });
    const golden = parseFloat(getComputedStyle(cur || pages[0]).minHeight) || 0;
    if (tall > golden + 1) book.style.setProperty('--sheet-h', `${Math.ceil(tall)}px`);
  }
  let fitTimer = 0;
  addEventListener('resize', () => { clearTimeout(fitTimer); fitTimer = setTimeout(fit, 150); });
  document.fonts?.ready.then(fit);

  // 印刷では全ページが並ぶので、絵本モードの札を最初に全ページへ付けておく（1ページずつ見える状態にして測る）
  pages.forEach(p => { if (!p.hasAttribute('data-illust')) return; const was = p.classList.contains('is-current'); p.classList.add('is-current'); decorate(p); if (!was) p.classList.remove('is-current'); });
  const m = /^#p(\d+)$/.exec(location.hash);
  i = location.hash === '#end' ? pages.length : m ? Math.max(0, Math.min(pages.length - 1, Number(m[1]) - 1)) : 0;
  setCurrent(sheets[i]); render(); fit();
"""

def put(s, tag, content, start_anchor, end_anchor=None):
    b, e = f'/* book:{tag}:begin */', f'/* book:{tag}:end */'
    block = f'{b}\n{content.rstrip()}\n{e}'
    if b in s:
        return re.sub(re.escape(b) + '.*?' + re.escape(e), lambda m: block, s, flags=re.S)
    i = s.index(start_anchor)
    if end_anchor is None:
        return s[:i] + block + '\n' + s[i:]
    j = s.index(end_anchor, i) + len(end_anchor)
    return s[:i] + block + '\n' + s[j:]

if __name__ == '__main__':
    path = sys.argv[1]
    s = open(path).read()
    s = put(s, 'css', CSS, '/* illust:css:begin */')
    # 元のページ送り（show〜最初の表示）を置き換える
    s = put(s, 'js', JS, '  function show(n) {', "  show(m ? Number(m[1]) - 1 : 0);\n")
    s = s.replace('<meta name="ehon-template" content="5">', '<meta name="ehon-template" content="6">')
    open(path, 'w').write(s)
    print('ok', path)
