#!/usr/bin/env node
// ehon-diagram の描画検査。
// 使い方: node check.mjs <book.html> [--out <dir>] [--json]
//   - template.html のマークアップの約束（SKILL.md「マークアップの約束」）を前提にする
//   - 全ページを スマホ幅(360px)・デスクトップ幅(1280px) × ライト・ダーク で表示し、
//     スクリーンショットを --out（既定: <book>.check/）に保存して、機械的に見つかる崩れを報告する
//   - 終了コード: エラーがあれば 1、警告だけなら 0、実行できなければ 2
import { createRequire } from 'node:module';
import { mkdirSync, existsSync } from 'node:fs';
import { resolve, dirname, basename, join } from 'node:path';
import { pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
let chromium;
try {
  ({ chromium } = require('playwright'));
} catch {
  try { ({ chromium } = require(require.resolve('playwright', { paths: [process.cwd()] }))); }
  catch { console.error('playwright が見つかりません（npm i -D playwright か、導入済みの環境で実行）'); process.exit(2); }
}

const args = process.argv.slice(2);
const file = args.find(a => !a.startsWith('--') && args[args.indexOf(a) - 1] !== '--out');
if (!file || !existsSync(file)) { console.error('使い方: node check.mjs <book.html> [--out <dir>] [--json]'); process.exit(2); }
const outIdx = args.indexOf('--out');
const outDir = resolve(outIdx >= 0 ? args[outIdx + 1] : join(dirname(file), basename(file).replace(/\.html?$/, '') + '.check'));
const asJson = args.includes('--json');
mkdirSync(outDir, { recursive: true });

const VIEWPORTS = [
  { name: 'mobile', width: 360, height: 740 },
  { name: 'desktop', width: 1280, height: 900 },
];
const THEMES = ['light', 'dark'];

// ---------- ブラウザ内で動く検査（1ページ分） ----------
function inspectPage({ pageIndex, viewport }) {
  const issues = [];
  const add = (level, rule, msg) => issues.push({ level, rule, msg });
  const page = document.querySelectorAll('section.page:not(.leaf, .leaf-hold)')[pageIndex];
  const figs = page.querySelectorAll('svg.fig');
  const label = el => {
    const t = (el.textContent || '').trim().replace(/\s+/g, ' ');
    if (t) return `「${t.slice(0, 16)}」`;
    const b = el.closest('[data-block]');
    return `<${el.tagName.toLowerCase()}${el.getAttribute('class') ? '.' + el.getAttribute('class').split(/\s+/).join('.') : ''}${b ? ` in ${b.dataset.block}` : ''}>`;
  };
  const shrink = (r, d) => ({ left: r.left + d, right: r.right - d, top: r.top + d, bottom: r.bottom - d });
  const hit = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const inside = (p, r) => p.x > r.left && p.x < r.right && p.y > r.top && p.y < r.bottom;
  const contains = (outer, inner, tol = 1) => inner.left >= outer.left - tol && inner.right <= outer.right + tol && inner.top >= outer.top - tol && inner.bottom <= outer.bottom + tol;
  const visible = el => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden'; };
  const isDim = el => !!el.closest('.dim');

  // 色
  const toRGB = s => {
    const m = /rgba?\(([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:[ ,/]+([\d.]+))?/.exec(s || '');
    return m ? { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] } : null;
  };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  // 図の下地の色：図から祖先へたどって最初に塗られている色（紙・表紙の札・机）
  const bgOf = el => { for (let e = el; e; e = e.parentElement) { const c = toRGB(getComputedStyle(e).backgroundColor); if (c && c.a > 0.5) return c; } return { r: 255, g: 255, b: 255, a: 1 }; };
  const pageBg = bgOf(page.querySelector('svg.fig') || page);

  if (figs.length !== 1) add('error', '1ページ1図', `svg.fig が ${figs.length} 個（1個にする）`);
  if (!page.querySelector('h2')) add('warn', '見出し', 'h2 の見出しがない');
  const caps = page.querySelectorAll('.caption');
  if (!caps.length) add('error', 'キャプション', '.caption がない（図のすぐ下に置く）');
  // 文の数は .caption を複数置いても合計で数える（分けて置けば上限を超えられる抜け道をふさぐ）
  let capSentences = 0;
  caps.forEach(c => {
    if (c.tagName === 'UL' || c.tagName === 'OL') {
      const n = c.querySelectorAll('li').length;
      if (n > 5) add('warn', 'キャプション', `箇条書きが ${n} 項目（5項目程度まで）`);
    } else {
      capSentences += (c.textContent.trim().match(/[^。！？!?]+[。！？!?]?/g) || []).filter(s => s.trim()).length;
    }
  });
  if (capSentences > 2) add('warn', 'キャプション', `キャプションが合わせて ${capSentences} 文（2文以内。.caption を分けても合計で数える）`);
  // 図の下の大きな空白（viewBox の切り落とし忘れ）。中身の外接矩形と viewBox を比べる
  figs.forEach(fig => {
    const vbA = fig.viewBox && fig.viewBox.baseVal;
    if (!vbA || !vbA.height) return;
    let top = Infinity, bottom = -Infinity;
    fig.querySelectorAll(':scope > *:not(defs):not(title):not(desc):not(style)').forEach(el => {
      if (!visible(el) || typeof el.getBBox !== 'function') return;
      const b = el.getBBox(); if (!b.width && !b.height) return;
      top = Math.min(top, b.y); bottom = Math.max(bottom, b.y + b.height);
    });
    if (top === Infinity) return;
    // 地図の上下の余白はふつう3割ほどある。中身の帯を切り落とし忘れたときの4割を超える空白だけを指摘する
    const g = vbA.y + vbA.height - bottom;
    if (g > vbA.height * 0.4 && g > 80) add('warn', '余白', `図の下に ${Math.round(g)} の空白（viewBox の高さの約${Math.round(g / vbA.height * 10)}割）。ほかのページの帯の場所なら、viewBox の下側を切り落とす`);
  });
  const ems = page.querySelectorAll('svg.fig .em');
  if (ems.length > 1) add('warn', '強調は1箇所', `.em が ${ems.length} 箇所`);

  const fig = figs[0];
  if (!fig) return issues;
  const svgRect = fig.getBoundingClientRect();
  const scale = fig.getScreenCTM()?.a || 1;

  // ラスター・外部画像
  fig.querySelectorAll('image, foreignObject').forEach(el => add('error', 'SVGで描く', `${el.tagName} を使っている（線だけのSVGパスで描く）`));

  // 色の直接指定（ダークテーマで崩れる）
  fig.querySelectorAll('*').forEach(el => {
    for (const attr of ['fill', 'stroke', 'color', 'stop-color']) {
      const v = el.getAttribute(attr);
      if (v && !/^(none|transparent|currentColor|inherit|url\(|var\()/i.test(v.trim())) add('warn', '色はCSS変数', `${label(el)} の ${attr}="${v}" を直接指定（色クラスか var(--…) にする）`);
    }
    const st = el.getAttribute('style') || '';
    if (/(fill|stroke)\s*:\s*(#|rgb|hsl|[a-z]+\s*[;"]?$)/i.test(st) && !/var\(/.test(st)) add('warn', '色はCSS変数', `${label(el)} の style="${st}" で色を直接指定`);
  });

  const texts = [...fig.querySelectorAll('text')].filter(visible).filter(t => t.textContent.trim());
  const tRect = new Map(texts.map(t => [t, t.getBoundingClientRect()]));
  // SVG の text の外接矩形は行の高さ全体なので、上下を少し詰めて重なりを判定する
  const tight = t => { const r = tRect.get(t); const v = Math.min(3, r.height * 0.18); return { left: r.left + 0.5, right: r.right - 0.5, top: r.top + v, bottom: r.bottom - v }; };

  const nodes = [...fig.querySelectorAll('.node')].filter(visible);
  const shapeOf = n => n.querySelector(':scope > use, :scope > rect, :scope > circle, :scope > ellipse, :scope > polygon, :scope > path');
  const nodeShape = new Map(nodes.map(n => [n, shapeOf(n)]).filter(([, s]) => s));
  const chips = [...fig.querySelectorAll('.chip')].filter(visible);
  const arrows = [...fig.querySelectorAll('.arrow')].filter(visible).filter(a => typeof a.getTotalLength === 'function');

  // 文字の大きさ（スマホ幅で小さすぎないか）
  if (viewport === 'mobile') {
    const small = texts.filter(t => parseFloat(getComputedStyle(t).fontSize) * scale < 9.5);
    if (small.length) add('warn', '文字の大きさ', `スマホ幅で 9.5px 未満の文字が ${small.length} 個（例: ${label(small[0])}）`);
  }

  // 文字どうしの重なり
  for (let a = 0; a < texts.length; a++) for (let b = a + 1; b < texts.length; b++) {
    if (hit(tight(texts[a]), tight(texts[b]))) add('error', '重なり', `文字 ${label(texts[a])} と ${label(texts[b])} が重なる`);
  }
  // 文字が図の外にはみ出す
  texts.forEach(t => { if (!contains(svgRect, tRect.get(t), 2)) add('error', 'はみ出し', `文字 ${label(t)} が図（viewBox）の外にはみ出す`); });

  // ノードの中の文字は形の内側に収める（.name は丸の下に置く名前ラベルなので除く）
  // 枠との余白は viewBox の 2 単位以上を求める（線の太さ分を除いて、文字が枠に触れて見えないように）
  const gap = 2 * scale;
  for (const [n, s] of nodeShape) {
    const sr = s.getBoundingClientRect();
    const round = s.tagName === 'circle' || s.tagName === 'ellipse';
    n.querySelectorAll(':scope > text:not(.name), :scope > g > text:not(.name)').forEach(t => {
      if (!tRect.has(t)) return;
      const r = tight(t);
      if (round) {
        // 丸の中の文字は、文字の四隅が丸の内側にあるか
        const cx = (sr.left + sr.right) / 2, cy = (sr.top + sr.bottom) / 2, rx = sr.width / 2, ry = sr.height / 2;
        const far = Math.max(...[[r.left, r.top], [r.right, r.top], [r.left, r.bottom], [r.right, r.bottom]].map(([x, y]) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2));
        if (far > 1.02) add('error', 'はみ出し', `文字 ${label(t)} が丸 ${n.dataset.block || ''} の縁からはみ出す`);
        else if (far > 0.85) add('warn', '余白', `文字 ${label(t)} が丸 ${n.dataset.block || ''} の縁に近すぎる（丸を大きくするか言葉を短く）`);
      } else if (!contains(sr, r, 1)) add('error', 'はみ出し', `文字 ${label(t)} がノード ${n.dataset.block || ''} の枠からはみ出す`);
      else if (!contains(shrink(sr, gap + 1), r, 0)) add('warn', '余白', `文字 ${label(t)} がノード ${n.dataset.block || ''} の枠に近すぎる（枠を広げるか言葉を短く）`);
    });
  }
  // ノードに属さない文字（矢印ラベルなど）が別のノードの枠にかかる
  texts.forEach(t => {
    if (t.closest('.node')) return;
    for (const [n, s] of nodeShape) {
      if (isDim(n) && isDim(t)) continue;
      if (hit(tight(t), shrink(s.getBoundingClientRect(), 1))) add('error', '重なり', `ラベル ${label(t)} がノード ${n.dataset.block || label(n)} にかかる`);
    }
  });
  // ノード名の文字が別ノードの枠にかかる
  for (const [n] of nodeShape) n.querySelectorAll('text').forEach(t => {
    if (!tRect.has(t)) return;
    for (const [m, s] of nodeShape) if (m !== n && hit(tight(t), shrink(s.getBoundingClientRect(), 1))) add('error', '重なり', `文字 ${label(t)} が別のノード ${m.dataset.block || ''} にかかる`);
  });

  // アイコンチップと文字・チップどうし
  chips.forEach((c, k) => {
    const cr = shrink(c.getBoundingClientRect(), 0.5);
    texts.forEach(t => { if (!c.contains(t) && hit(cr, tight(t))) add('error', '重なり', `ラベル ${label(t)} とアイコンチップが重なる`); });
    chips.slice(k + 1).forEach(d => { if (hit(cr, shrink(d.getBoundingClientRect(), 0.5))) add('error', '重なり', 'アイコンチップどうしが重なる'); });
  });

  // 絵で言う部品（動作のバッジ・関所）と文字。バッジは丸の内側だけを見る
  [...fig.querySelectorAll('use.badge, use[href^="#s-gate"]')].filter(visible).forEach(b => {
    const br = shrink(b.getBoundingClientRect(), b.classList.contains('badge') ? 1.5 : 0.5);
    const what = b.classList.contains('badge') ? '動作のバッジ' : '関所';
    texts.forEach(t => { if (hit(br, tight(t))) add('error', '重なり', `文字 ${label(t)} と${what}（${b.getAttribute('href').slice(1)}）が重なる`); });
  });

  // 矢印を折れ線に標本化して、文字・ノードとの交差を調べる
  const sample = a => {
    const len = a.getTotalLength(); const m = a.getScreenCTM(); const pts = [];
    if (!m || !len) return pts;
    const step = Math.max(1.5, len / 400);
    for (let d = 0; d <= len; d += step) {
      const p = a.getPointAtLength(d);
      pts.push({ x: m.a * p.x + m.c * p.y + m.e, y: m.b * p.x + m.d * p.y + m.f, d, len });
    }
    return pts;
  };
  const crossed = new Set();
  const samples = new Map(arrows.map(a => [a, sample(a)]));
  const chipCircles = chips.map(c => { const r = c.getBoundingClientRect(); return { x: (r.left + r.right) / 2, y: (r.top + r.bottom) / 2, r: r.width / 2 + 1 }; });
  arrows.forEach(a => {
    const pts = samples.get(a);
    // 線が見える長さ：チップに隠れる部分と、先端の三角（約 12 単位）を除く
    if (pts.length > 1) {
      const step = pts.length > 1 ? Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y) : 0;
      const hasHead = a.getAttribute('marker-end') || a.getAttribute('marker-start');
      const shown = pts.filter(p => (!hasHead || p.d < p.len - 12) && !chipCircles.some(c => Math.hypot(p.x - c.x, p.y - c.y) < c.r)).length * step / scale;
      if (shown < 16) add('warn', '矢印の長さ', `矢印の線が ${shown.toFixed(0)} 単位しか見えない（チップと先端で隠れる。ノードを離すか、チップを外してキャプションで言う）`);
    }
    texts.forEach(t => {
      const r = tight(t);
      if (pts.some(p => inside(p, r))) add('error', '重なり', `矢印の線が文字 ${label(t)} を横切る`);
    });
    // 端の 8px（始点・終点のノードの縁）を除いて、ノードの内側を通るか
    for (const [n, s] of nodeShape) {
      if (isDim(a) && isDim(n)) continue;
      const r = shrink(s.getBoundingClientRect(), 3);
      const inner = pts.filter(p => p.d > 8 * scale && p.d < p.len - 8 * scale && inside(p, r));
      if (inner.length > 2) {
        const key = `${n.dataset.block}`;
        if (!crossed.has(key)) { crossed.add(key); add('warn', '矢印の経路', `矢印がノード ${n.dataset.block || label(n)} を横切る（経路を変えるか弧にする）`); }
      }
    }
  });

  // 矢印どうしの交差（端どうしが同じノードに着くところは除く）
  const segs = a => { const p = samples.get(a); const out = []; for (let i = 1; i < p.length; i++) if (p[i].d > 6 * scale && p[i].d < p[i].len - 6 * scale) out.push([p[i - 1], p[i]]); return out; };
  const cross = ([p, q], [r, s2]) => {
    const d = (a, b, c) => (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
    return d(p, q, r) * d(p, q, s2) < 0 && d(r, s2, p) * d(r, s2, q) < 0;
  };
  const visibleArrows = arrows.filter(a => !isDim(a));
  for (let i = 0; i < visibleArrows.length; i++) for (let j = i + 1; j < visibleArrows.length; j++) {
    const A = segs(visibleArrows[i]), B = segs(visibleArrows[j]);
    if (A.some(x => B.some(y => cross(x, y)))) add('warn', '矢印の交差', '矢印どうしが交差する（席の並びを変えるか、交差しない経路にする）');
  }

  // 薄めたノードに要点を書いていないか（名前以外の文字は読めない）
  fig.querySelectorAll('.node.dim').forEach(n => {
    const extra = [...n.querySelectorAll('text')].slice(1).filter(t => t.textContent.trim());
    if (extra.length) add('warn', '薄める', `薄めたノード ${n.dataset.block || ''} の中に ${label(extra[0])} がある（要点なら薄めない場所に移す）`);
  });
  // 矢印の端が四角・丸の内側から出ていないか（use の形は外枠と輪郭がずれるので除く）
  arrows.forEach(a => {
    const p = samples.get(a); if (!p || p.length < 2) return;
    [p[0], p[p.length - 1]].forEach(e => {
      for (const [n, s] of nodeShape) {
        if (s.tagName === 'use' || s.tagName === 'path') continue;
        if (inside(e, shrink(s.getBoundingClientRect(), 3))) add('warn', '矢印の経路', `矢印の端がノード ${n.dataset.block || label(n)} の内側にある（枠の外から出す）`);
      }
    });
  });
  // 矢印のラベルが、矢印よりノードの近くにないか（別の物の名前に読める）
  const distRect = (x, y, r) => Math.hypot(Math.max(r.left - x, 0, x - r.right), Math.max(r.top - y, 0, y - r.bottom));
  texts.filter(t => t.classList.contains('label')).forEach(t => {
    const r = tight(t), cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2;
    const dA = Math.min(Infinity, ...[...samples.values()].flat().map(p => Math.hypot(p.x - cx, p.y - cy) - (r.bottom - r.top) / 2));
    const dN = Math.min(Infinity, ...[...nodeShape.values()].map(s => distRect(cx, cy, s.getBoundingClientRect())));
    if (arrows.length && dN + 2 * scale < dA) add('warn', 'ラベルの位置', `ラベル ${label(t)} が矢印より形の近くにある（形の名前に読める。矢印のそばに寄せる）`);
  });

  // コントラスト（薄めた要素は対象外）
  // 絵本モード（data-illust）の図は紙の色の上に描く。札の文字は紙と、コマ番号は番号の丸と比べる
  const illust = page.hasAttribute('data-illust');
  const paperEl = illust && (fig.querySelector('svg.koma > .paper') || fig.querySelector('.paper'));
  const paperBg = paperEl ? toRGB(getComputedStyle(paperEl).fill) : null;
  texts.filter(t => !isDim(t)).forEach(t => {
    const fg = toRGB(getComputedStyle(t).fill);
    let bg = paperBg || pageBg;
    // 札（.plate）の上の字は札の色と比べる（看板は濃い木の板に紙の色の字）
    if (illust && t.previousElementSibling?.classList.contains('plate')) { const f = toRGB(getComputedStyle(t.previousElementSibling).fill); if (f && f.a > 0.5) bg = f; }
    if (illust && t.classList.contains('num')) { const dot = t.previousElementSibling; const f = dot && toRGB(getComputedStyle(dot).fill); if (f) bg = f; }
    const n = t.closest('.node'); const s = n && nodeShape.get(n);
    if (s && !t.classList.contains('name')) { const f = toRGB(getComputedStyle(s).fill); if (f && f.a > 0.5) bg = f; }
    if (!fg || !bg) return;
    // 図は幅で拡大縮小するので、大きい文字の緩和（3:1）は使わず常に 4.5:1 を求める
    const need = 4.5;
    const r = ratio(fg, bg);
    if (r < need) add('error', 'コントラスト', `文字 ${label(t)} のコントラスト ${r.toFixed(2)}:1（${need}:1 以上）`);
  });
  [...nodeShape.values(), ...arrows].filter(el => !isDim(el)).forEach(el => {
    const st = toRGB(getComputedStyle(el).stroke);
    if (!st || st.a === 0 || getComputedStyle(el).stroke === 'none') return;
    const r = ratio(st, pageBg);
    if (r < 3) add('warn', 'コントラスト', `${label(el)} の線のコントラスト ${r.toFixed(2)}:1（3:1 以上）`);
  });

  // 絵本モード：札がコマの外にはみ出さないか、コマをまたぐ流れの矢印が札や看板を横切らないか
  if (illust) {
    const plates = [...fig.querySelectorAll('.plate')];
    plates.forEach(pl => {
      const km = pl.closest('svg.koma'); if (!km) return;
      const a = pl.getBoundingClientRect(), b = km.getBoundingClientRect();
      if (a.right > b.right + 1 || a.left < b.left - 1) add('warn', '絵本モード', `札 ${label(pl.nextElementSibling?.tagName === 'text' ? pl.nextElementSibling : pl)} がコマの幅からはみ出す（半分の幅のコマは12字まで）`);
    });
    fig.querySelectorAll('.flow').forEach(f => {
      if (typeof f.getTotalLength !== 'function') return;
      const L = f.getTotalLength(), m = f.getScreenCTM(); if (!m) return;
      const hitPlate = plates.find(pl => {
        const r = shrink(pl.getBoundingClientRect(), 1);
        for (let d = 0; d <= L; d += 3) { const q = f.getPointAtLength(d); const x = m.a * q.x + m.c * q.y + m.e, y = m.b * q.x + m.d * q.y + m.f; if (inside({ x, y }, r)) return true; }
        return false;
      });
      if (hitPlate) { const t = [...fig.querySelectorAll('text.narr, text.sign')].find(t => hit(t.getBoundingClientRect(), hitPlate.getBoundingClientRect())); add('warn', '絵本モード', `流れの矢印が札 ${t ? label(t) : ''} を横切る（コマの境目の溝を通す）`); }
    });
  }

  // 薄めた要素と強調した要素の差
  const dims = [...fig.querySelectorAll('.dim')];
  // 薄めるのは、半透明（不透明度 0.5 以下）か、色を抜く（filter の grayscale）のどちらか
  dims.forEach(d => { const cs = getComputedStyle(d); if (parseFloat(cs.opacity) > 0.5 && !/grayscale|saturate/.test(cs.filter)) add('warn', '薄める', `.dim の不透明度が ${cs.opacity}（0.5 以下にするか、色を抜いて差をつける）`); });

  // 色の数（主人公・外部・問題・解決の4色＋補足）
  const palette = new Set();
  fig.querySelectorAll('.node > rect, .node > circle, .node > ellipse, .node > polygon, .arrow, .chip > circle').forEach(el => {
    if (isDim(el)) return;
    const s = getComputedStyle(el).stroke; if (s && s !== 'none') palette.add(s);
  });
  if (palette.size > 5) add('warn', '色は4色まで', `線の色が ${palette.size} 種類（意味のある色は4色＋補足まで）`);

  // ミニマップの参照先
  if (page.dataset.map) {
    const ov = document.querySelector('section.page[data-overview] svg.fig');
    if (!ov) add('error', 'ミニマップ', 'data-map があるが data-overview のページがない');
    else if (!ov.querySelector(`[data-block="${CSS.escape(page.dataset.map)}"]`)) add('error', 'ミニマップ', `data-map="${page.dataset.map}" が全体の地図にない`);
  }
  return issues;
}

function inspectBook() {
  const issues = [];
  const add = (level, rule, msg, page = null) => issues.push({ level, rule, msg, page });
  const pages = [...document.querySelectorAll('section.page:not(.leaf, .leaf-hold)')];
  if (!pages.length) { add('error', '構造', 'section.page がない'); return issues; }
  if (pages.length < 5 || pages.length > 9) add('warn', 'ページ数', `${pages.length} ページ（5〜9 ページが目安。超えるなら分冊）`);
  if (!window.ehon) add('error', '構造', 'window.ehon がない（template.html のスクリプトを残す）');
  if (!document.querySelector('section.page[data-overview]')) add('warn', 'ミニマップ', 'data-overview（全体の地図）のページがない');

  // viewBox を全ページでそろえる（表現を切り替えるページ data-switch は除く）
  // 空席を切り落とすため、上下だけを詰めた viewBox は許す（x と幅が同じで、基準の範囲に収まる）。縮尺が変わる左右の切り落としは許さない
  const vb = pages.map(p => p.querySelector('svg.fig')?.getAttribute('viewBox') || null);
  // 基準は、表現を切り替えないページのうち最も高い viewBox（ズームインの中身の帯を含む）。他はその上下の切り落とし
  const num = v => v.trim().split(/[\s,]+/).map(Number);
  const free = k => pages[k].hasAttribute('data-switch') || pages[k].hasAttribute('data-illust');
  const cand = vb.filter((v, k) => v && !free(k));
  const base = cand.reduce((a, v) => (!a || num(v)[3] > num(a)[3] ? v : a), null);
  vb.forEach((v, k) => {
    if (!v) { add('error', 'viewBox', 'svg.fig に viewBox がない', k + 1); return; }
    if (free(k) || v === base) return;
    const [x, y, w, h] = num(v), [bx, by, bw, bh] = num(base);
    const cropped = x === bx && w === bw && y >= by && y + h <= by + bh;
    if (!cropped) add('error', 'viewBox', `viewBox "${v}" が基準 "${base}" と違う（座標をそろえる。空席の切り落としは上下だけ。別の見方なら data-switch）`, k + 1);
  });
  // 絵本モード（data-illust）：具体の場面のページだけを、コマ割りの絵で描く（SKILL.md「絵本モード」）
  const ill = pages.filter(p => p.hasAttribute('data-illust'));
  const illBody = ill.filter(p => p.dataset.role !== '表紙');
  if (illBody.length > 3) add('warn', '絵本モード', `data-illust のページが ${illBody.length} 枚（具体の場面のページだけにする。目安は2枚）`);
  ill.forEach(p => {
    const k = pages.indexOf(p) + 1;
    // 表紙は1枚の絵でよい（コマ・札・流れの規則は当てはめない）
    if (p.dataset.role === '表紙') return;
    if (!p.hasAttribute('data-concrete')) add('warn', '絵本モード', 'data-illust が具体の場面のページ（data-concrete）でない（地図・ズームイン・つまりのページは記号の図で描く）', k);
    const komas = [...p.querySelectorAll('svg.fig svg.koma')];
    if (komas.length < 2 || komas.length > 4) add('warn', '絵本モード', `コマが ${komas.length} 個（2〜4コマにする）`, k);
    komas.forEach((km, j) => {
      const n = km.querySelector('text.narr[data-n]');
      if (!n) add('warn', '絵本モード', `${j + 1} コマ目に語りの札（text.narr data-n）がない`, k);
      else {
        if (n.dataset.n !== String(j + 1)) add('warn', '絵本モード', `${j + 1} コマ目の番号が data-n="${n.dataset.n}"（読む順に 1 から振る。コマは左上から右下へ並べる）`, k);
        const len = n.textContent.trim().length;
        const max = Number(km.getAttribute('width')) >= 250 ? 18 : 12;
        if (len > max) add('warn', '絵本モード', `語りの札が ${len} 字「${n.textContent.trim().slice(0, 10)}…」（${max}字までの1文。主語＋動詞。幅いっぱいのコマは18字、半分の幅は12字）`, k);
      }
    });
    if (!p.querySelector('svg.fig .flow')) add('warn', '絵本モード', 'コマをまたぐ流れ（.flow）がない（渡る物の動きを、色の意味どおりの矢印で描く）', k);
  });
  const sw = pages.filter(p => p.hasAttribute('data-switch')).length;
  if (sw > 2) add('warn', '表現の切り替え', `data-switch のページが ${sw} 枚（1冊に1〜2ページまで）`);

  // ズームインの図が、全体の地図に強調を付けただけになっていないか（中身を図にする）
  const ovIdx = pages.findIndex(p => p.hasAttribute('data-overview'));
  const figWords = p => new Set([...p.querySelectorAll('svg.fig text')].map(t => t.textContent.replace(/\s+/g, '')).filter(Boolean));
  const figShapes = p => p.querySelectorAll('svg.fig .node, svg.fig .chip, svg.fig .arrow').length;
  if (ovIdx >= 0) {
    const ovW = figWords(pages[ovIdx]), ovN = figShapes(pages[ovIdx]);
    pages.forEach((p, k) => {
      if (!p.dataset.map) return;
      const w = [...figWords(p)].filter(x => !ovW.has(x));
      if (w.length === 0 && figShapes(p) <= ovN) add('warn', 'ズームインの中身', '図が全体の地図に強調を付けただけ（そのブロックの中身・条件・内訳を図に足す。文字はキャプションと注にしかない）', k + 1);
      const ems = [...p.querySelectorAll('svg.fig .node.em[data-block]')].map(n => n.dataset.block);
      if (ems.length && !ems.includes(p.dataset.map)) add('warn', 'ミニマップ', `data-map="${p.dataset.map}" と図の強調（${ems.join(',')}）が違う`, k + 1);
    });
  }

  // 前のページと同じ絵になっていないか（文字を消した形・矢印・強調が同じなら、絵だけでは変化が見えない）
  // 絵だけの試読で「同じページが2枚続く理由が分からない」と読まれた（SKILL.md 7-3）
  const figSig = p => {
    const svg = p.querySelector('svg.fig');
    if (!svg) return '';
    return [...svg.querySelectorAll('use, path, rect, circle, ellipse, polygon, line, g.node')]
      .filter(el => !el.closest('.tk-ground'))
      .map(el => `${el.tagName}|${el.getAttribute('class') || ''}|${el.getAttribute('href') || ''}|${['x', 'y', 'd', 'cx', 'cy', 'width'].map(a => el.getAttribute(a) || '').join(',')}`)
      .join(';');
  };
  pages.forEach((p, k) => {
    if (k === 0) return;
    const a = figSig(pages[k - 1]), b = figSig(p);
    if (a && a === b) add('warn', '前と同じ絵', `p${k} と同じ絵（文字を消すと見分けがつかない）。このページで増える物・寄る所・変わる色を絵に足す`, k + 1);
  });

  // テンプレートの版
  const ver = Number(document.querySelector('meta[name="ehon-template"]')?.content || 0);
  if (ver < 6) add('warn', 'テンプレート', `テンプレートが古い（ehon-template ${ver || 'なし'}、最新は 6）。template.html から写し直す`);
  // 省いたこと（最後のページ）
  const last = pages[pages.length - 1];
  if (pages.length >= 3 && !last.querySelector('.omitted')) add('warn', '省いたこと', '最後のページに「この絵本で省いたこと」（ul.omitted）がない。省いたものがなければ「なし」と書く', pages.length);

  // 文の規則（SKILL.md「文の規則」）。見出し・キャプション・注を読む
  // かぎかっこの中の「？」「。」では文を切らない（引用した問いなど）
  const splitSentences = raw => {
    const t = raw.replace(/\s+/g, '');
    const out = []; let cur = '', depth = 0;
    for (const ch of t) {
      cur += ch;
      if ('「『（('.includes(ch)) depth++;
      else if ('」』）)'.includes(ch)) depth = Math.max(0, depth - 1);
      else if (depth === 0 && '。！？!?'.includes(ch)) { out.push(cur); cur = ''; }
    }
    if (cur.trim()) out.push(cur);
    return out;
  };
  const sentences = el => {
    const items = el.matches('ul, ol') ? [...el.querySelectorAll('li')] : [el];
    return items.flatMap(i => splitSentences(i.textContent));
  };
  const terms = (document.querySelector('meta[name="ehon-terms"]')?.content || '').split(';').map(x => x.trim()).filter(Boolean).map(x => {
    const [main, alts = ''] = x.split(':'); return { main: main.trim(), alts: alts.split(',').map(a => a.trim()).filter(Boolean) };
  });
  const NEG2 = [/なければ[^。]*(ない|ません)/, /ないわけでは(ない|ありません)/, /ないとは限ら(ない|ません)/, /ないことは(ない|ありません)/, /なくは(ない|ありません)/, /ないでは(いられ|すま)/];
  const PASSIVE = /(が|は)(行われ|行なわれ|なされ|実施され|実行され|確認され|処理され)/;
  const DEICTIC = /^(これ|それ|あれ|この|その|あの|ここ|そこ|こう|そう|こちら|そちら)/;
  pages.forEach((p, k) => {
    const pg = k + 1;
    const h2 = p.querySelector(':scope > h2');
    if (h2) {
      const t = h2.textContent.replace(/\s+/g, '');
      if (t.length > 24) add('warn', '文の規則', `見出しが ${t.length} 字（1メッセージを24字程度まで）`, pg);
      if (DEICTIC.test(t)) add('warn', '文の規則', `見出しが指示語で始まる「${t.slice(0, 12)}」（ページをめくると何を指すかわからない）`, pg);
    }
    const notes = p.querySelectorAll(':scope > .note');
    notes.forEach(n => { const c = splitSentences(n.textContent).length; if (c > 3) add('warn', '注の数', `注が ${c} 文（1つ3文まで。行動に使う条件ならキャプションか図へ）`, pg); });
    if (notes.length > 2) add('warn', '注の数', `注が ${notes.length} つ（1ページ2つまで。行動に使う条件はキャプションか図へ）`, pg);
    p.querySelectorAll(':scope > .caption, :scope > .note').forEach((el, idx) => {
      const ss = sentences(el);
      ss.forEach((x, j) => {
        const body = x.replace(/[「」『』（）()]/g, '');
        if (body.length > 40) add('warn', '文の規則', `一文が ${body.length} 字「${x.slice(0, 14)}…」（40字程度までに分ける）`, pg);
        if (NEG2.some(r => r.test(x))) add('warn', '文の規則', `二重否定「${x.slice(0, 20)}」（「〜のときだけ〜できる」のように肯定で書く）`, pg);
        if (PASSIVE.test(x)) add('warn', '文の規則', `主語が見えない受け身「${x.match(PASSIVE)[0]}」（誰がするかを主語にする）`, pg);
        if (/\d+(\.\d+)?\s*[%％]/.test(x)) add('warn', '文の規則', `割合「${x.match(/\d+(\.\d+)?\s*[%％]/)[0]}」（「100件に3件」のように数で書く。原文の表記を残すなら併記）`, pg);
        if (idx === 0 && j === 0 && el.classList.contains('caption') && DEICTIC.test(x)) add('warn', '文の規則', `キャプションが指示語で始まる「${x.slice(0, 12)}」（そのページだけで読める文にする）`, pg);
      });
    });
    // 図の文字は、カタカナの語を2つの text に分けて改行したとき（「ベンチ」「マーク」）は区切らずにつなぐ
    const prose = [...p.querySelectorAll(':scope > h2, :scope > .caption, :scope > .note')].map(e => e.textContent).join(' ');
    const KATA_END = /[\p{Script=Katakana}ー]$/u, KATA_START = /^[\p{Script=Katakana}ー]/u;
    const svgText = [...p.querySelectorAll('svg.fig text')].map(e => e.textContent.trim()).reduce((acc, t) => acc + (KATA_END.test(acc) && KATA_START.test(t) ? '' : ' ') + t, '');
    const text = prose + ' ' + svgText;
    // 具体ページ（data-concrete）は固有の呼び名を使うので除く。漢字・カタカナの続く語（「反対意見」の「意見」）の一部は数えない
    if (!p.hasAttribute('data-concrete')) terms.forEach(({ main, alts }) => alts.forEach(a => {
      const esc = a.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const re = new RegExp(`(?<![\\p{Script=Han}\\p{Script=Katakana}ー])${esc}(?![\\p{Script=Han}\\p{Script=Katakana}ー])`, 'u');
      if (re.test(text)) add('warn', '用語の固定', `「${a}」がある（「${main}」に統一する）`, pg);
    }));
  });

  // 原文との対応（表紙以外）。忠実性を後から確かめられるようにする
  pages.forEach((p, k) => {
    if (k > 0 && !p.dataset.source) add('warn', '原文との対応', 'data-source（原文の章・節）がない', k + 1);
  });

  // 同じ data-block の位置が全ページで同じか（主人公・登場人物の席を固定する）
  const pos = new Map();
  pages.forEach((p, k) => {
    if (p.hasAttribute('data-switch')) return;
    p.querySelectorAll('svg.fig [data-block]').forEach(n => {
      const s = n.querySelector(':scope > use, :scope > rect, :scope > circle, :scope > ellipse, :scope > polygon');
      if (!s) return;
      // 外枠（位置と大きさ）だけを比べる。形（use の href）は段階的抽象化で変わってよい
      const key = ['x', 'y', 'cx', 'cy', 'r', 'width', 'height', 'points'].map(a => s.getAttribute(a) ?? '').join(',') + '|' + (n.getAttribute('transform') || '');
      const prev = pos.get(n.dataset.block);
      if (!prev) pos.set(n.dataset.block, { key, page: k + 1 });
      else if (prev.key !== key) add('error', '席の固定', `${n.dataset.block} の位置・大きさが ${prev.page} ページ目と違う（配置を組み替えない）`, k + 1);
    });
  });

  // 形が意味を表しているか：四角・丸だけのページ（抽象ページ data-abstract と data-switch を除く）
  pages.forEach((p, k) => {
    if (p.hasAttribute('data-abstract') || p.hasAttribute('data-switch')) return;
    // 工程・区分の箱（.step）は四角が正しいので数えない
    const ns = [...p.querySelectorAll('svg.fig .node:not(.step)')];
    if (ns.length >= 2 && !ns.some(n => n.querySelector(':scope > use, :scope > path'))) add('warn', '形＝意味', 'ノードが四角・丸だけ（言葉の意味を表す形を使う。工程・区分の箱なら .step、描ける形がない抽象語だけなら理由を報告に書く。抽象ページなら data-abstract）', k + 1);
  });
  // 存在しない形の参照
  document.querySelectorAll('svg.fig use').forEach(u => {
    const ref = (u.getAttribute('href') || u.getAttribute('xlink:href') || '').replace(/^#/, '');
    if (!ref || !document.getElementById(ref)) {
      const p = u.closest('section.page');
      add('error', '形＝意味', `use の参照先 "#${ref}" がない`, p ? pages.indexOf(p) + 1 : null);
    }
  });
  // 同じブロックが抽象ページ以外で別の形になっていないか（同じ言葉は同じ形）
  const shapeName = new Map();
  pages.forEach((p, k) => {
    if (p.hasAttribute('data-abstract') || p.hasAttribute('data-switch') || p.hasAttribute('data-concrete')) return;
    p.querySelectorAll('svg.fig .node[data-block]').forEach(n => {
      const u = n.querySelector(':scope > use');
      // 人物の絵（il- のポーズ）は、仕草が違っても同じ人の形として扱う（同じ人物に場面ごとの仕草を付けてよい）
      const nm0 = u ? u.getAttribute('href') : (n.querySelector(':scope > *:not(text)')?.tagName || '');
      const nm = /^#il-(stand|give|carry|hold|reach|read|sit-desk|sit-phone)$/.test(nm0) ? '#il-（人物）' : nm0;
      const prev = shapeName.get(n.dataset.block);
      if (!prev) shapeName.set(n.dataset.block, { nm, page: k + 1 });
      else if (prev.nm !== nm) add('warn', '形＝意味', `${n.dataset.block} の形が ${prev.page} ページ目（${prev.nm}）と違う（${nm}）。同じ言葉は同じ形にする。具体ページなら data-concrete、抽象ページなら data-abstract`, k + 1);
    });
  });

  // 絵文字・ラスター画像
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const emoji = /\p{Extended_Pictographic}/u;
  for (let n; (n = walker.nextNode());) {
    if (n.parentElement.closest('script, style')) continue;
    if (emoji.test(n.textContent)) {
      const p = n.parentElement.closest('section.page');
      add('error', '絵文字', `絵文字がある「${n.textContent.trim().slice(0, 20)}」`, p ? pages.indexOf(p) + 1 : null);
    }
  }
  document.querySelectorAll('img, canvas, picture').forEach(el => {
    const p = el.closest('section.page');
    add('error', 'SVGで描く', `<${el.tagName.toLowerCase()}> を使っている（図はSVGで描く）`, p ? pages.indexOf(p) + 1 : null);
  });
  return issues;
}

// ---------- 実行 ----------
const browser = await chromium.launch();
const all = [];
const shots = [];
const record = (iss, where) => iss.forEach(x => all.push({ ...x, where }));
try {
  const url = pathToFileURL(resolve(file)).href;
  for (const vp of VIEWPORTS) for (const theme of THEMES) {
    const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, colorScheme: theme, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await page.goto(url, { waitUntil: 'load' });
    await page.evaluate(t => { document.documentElement.dataset.theme = t; }, theme);
    await page.evaluate(() => document.fonts && document.fonts.ready);
    const where = `${vp.name}/${theme}`;

    if (vp.name === 'mobile' && theme === 'light') {
      record(await page.evaluate(inspectBook), 'book');
      // キーボード操作
      const ok = await page.evaluate(() => !!window.ehon);
      if (ok) {
        await page.evaluate(() => window.ehon.show(0));
        await page.keyboard.press('ArrowRight');
        const idx = await page.evaluate(() => window.ehon.index);
        if (idx !== 1 && (await page.evaluate(() => window.ehon.length)) > 1) all.push({ level: 'error', rule: '操作', msg: '→キーで次のページに進まない', where: 'book' });
        await page.keyboard.press('ArrowLeft');
        // めくりの途中の紙の写し（.leaf）を片づけてから各ページを見る
        await page.evaluate(() => window.ehon.show(0));
      }
    }
    const n = await page.evaluate(() => document.querySelectorAll('section.page:not(.leaf, .leaf-hold)').length);
    for (let k = 0; k < n; k++) {
      await page.evaluate(k => window.ehon ? window.ehon.show(k) : document.querySelectorAll('section.page:not(.leaf, .leaf-hold)').forEach((p, j) => { p.style.display = j === k ? 'block' : 'none'; }), k);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 1) all.push({ level: 'error', rule: 'はみ出し', msg: `横スクロールが出る（${overflow}px はみ出す）`, page: k + 1, where });
      const iss = await page.evaluate(inspectPage, { pageIndex: k, viewport: vp.name });
      iss.forEach(x => all.push({ ...x, page: k + 1, where }));
      // 想定読者などの見出し行が行数の上限で「…」と切れていないか（切れると読者の定義が読めない）
      const clipped = await page.evaluate(() => [...document.querySelectorAll('header.book-head .reader, header.book-head h1')].filter(e => e.scrollHeight > e.clientHeight + 2).map(e => e.textContent.trim().slice(0, 16)));
      if (k === 0) clipped.forEach(t => all.push({ level: 'warn', rule: 'はみ出し', msg: `「${t}…」が行数の上限で切れる（短くする）`, where }));
      const shot = join(outDir, `p${String(k + 1).padStart(2, '0')}-${vp.name}-${theme}.png`);
      // 固定のページ送りが本文の末尾を隠さないよう、撮るときだけ流れの中に置く
      await page.addStyleTag({ content: 'nav.pager{position:static!important}' });
      await page.screenshot({ path: shot, fullPage: true });
      shots.push(shot);
    }
    errors.forEach(e => all.push({ level: 'error', rule: 'スクリプト', msg: e, where }));
    await ctx.close();
  }
} finally {
  await browser.close();
}

// 同じ指摘をまとめる（幅・テーマ違いで同じものは1行に）
const merged = new Map();
for (const x of all) {
  const key = `${x.page ?? 0}|${x.level}|${x.rule}|${x.msg}`;
  if (!merged.has(key)) merged.set(key, { ...x, where: new Set() });
  merged.get(key).where.add(x.where);
}
const list = [...merged.values()].map(x => ({ ...x, where: [...x.where] }))
  .sort((a, b) => (a.page ?? 0) - (b.page ?? 0) || (a.level === b.level ? 0 : a.level === 'error' ? -1 : 1));
const nErr = list.filter(x => x.level === 'error').length;
const nWarn = list.length - nErr;

if (asJson) {
  console.log(JSON.stringify({ file, outDir, errors: nErr, warnings: nWarn, issues: list, screenshots: shots }, null, 2));
} else {
  const allWhere = VIEWPORTS.length * THEMES.length;
  for (const x of list) {
    const pg = x.page ? `p${x.page}` : '全体';
    const wh = x.where.includes('book') || x.where.length === allWhere ? '' : `  [${x.where.join(', ')}]`;
    console.log(`${x.level === 'error' ? 'ERROR' : 'WARN '} ${pg.padEnd(4)} ${x.rule}: ${x.msg}${wh}`);
  }
  console.log(`\nエラー ${nErr} 件・警告 ${nWarn} 件。スクリーンショット ${shots.length} 枚: ${outDir}`);
  console.log('機械検査は必要条件。スクリーンショットを目で見る確認（SKILL.md Step 7）は省略しない。');
}
process.exit(nErr ? 1 : 0);
