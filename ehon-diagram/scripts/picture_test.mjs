#!/usr/bin/env node
// ehon-diagram の絵だけテスト・形だけテスト用の画像を作る（SKILL.md 7-3「絵の試読」）。
// 使い方: node picture_test.mjs <book.html> [--out <dir>]
//   各ページの図（svg.fig）だけを、スマホ幅で次の2通りに撮る。見出し・キャプション・注・題名は写らない
//     pNN-figure.png : 図の中の文字（名前・ラベル・札）は残す  → 絵だけテスト
//     pNN-shapes.png : 図の中の文字も消す                      → 形だけテスト
//   読者（画像を読めるサブエージェント）には、この画像だけを渡す。index.md に渡し方を書き出す
//   終了コード: 撮れたら 0、実行できなければ 2
import { createRequire } from 'node:module';
import { mkdirSync, existsSync, writeFileSync } from 'node:fs';
import { resolve, dirname, basename, join } from 'node:path';
import { pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); }
catch {
  try { ({ chromium } = require(require.resolve('playwright', { paths: [process.cwd()] }))); }
  catch { console.error('playwright が見つかりません'); process.exit(2); }
}

const args = process.argv.slice(2);
const file = args.find((a, k) => !a.startsWith('--') && args[k - 1] !== '--out');
if (!file || !existsSync(file)) { console.error('使い方: node picture_test.mjs <book.html> [--out <dir>]'); process.exit(2); }
const oi = args.indexOf('--out');
const out = resolve(oi >= 0 ? args[oi + 1] : join(dirname(file), basename(file).replace(/\.html?$/, '') + '.picture'));
mkdirSync(out, { recursive: true });

// 図のまわりの言葉を隠す。図の中の文字を消すときは text（札の地・番号も）を隠す
const HIDE_AROUND = `
  header.book-head, nav.pager, .kicker, h2, .caption, .note, .omitted, .more, .folio, .cover-foot, .ribbon { display: none !important; }
  section.page::before { content: none !important; }`;
const HIDE_TEXT = `svg.fig text, svg.fig .narr-bg, svg.fig .num-dot, svg.fig .num { visibility: hidden !important; }`;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
await page.goto(pathToFileURL(resolve(file)).href);
await page.waitForFunction(() => !!window.ehon);
await page.evaluate(() => document.fonts?.ready);
const n = await page.evaluate(() => window.ehon.length);
const rows = [];
for (const mode of ['figure', 'shapes']) {
  const style = await page.addStyleTag({ content: HIDE_AROUND + (mode === 'shapes' ? HIDE_TEXT : '') });
  for (let k = 0; k < n; k++) {
    await page.evaluate(i => window.ehon.show(i), k);
    await page.waitForTimeout(60);
    const fig = page.locator('section.page.is-current svg.fig').first();
    const name = `p${String(k + 1).padStart(2, '0')}-${mode}.png`;
    if (await fig.count()) { await fig.screenshot({ path: join(out, name) }); if (mode === 'figure') rows.push(k + 1); }
  }
  await style.evaluate(el => el.remove());
}
await browser.close();

writeFileSync(join(out, 'index.md'), `# 絵の試読の画像（${basename(file)}）

各ページの図だけを撮った画像。見出し・キャプション・注は写っていない。

- 絵だけテスト：pNN-figure.png（図の中の名前・ラベルは残る）
- 形だけテスト：pNN-shapes.png（図の中の文字も消してある）

図のあるページ：${rows.map(k => 'p' + k).join('、')}

読者に渡すときは、ページごとに次を答えさせる（SKILL.md 7-3「絵の試読」）。
1. このページの絵は、何を言っていると思うか（1文）
2. 何が描いてあるか（形ごとに、何に見えるか）
3. 分からなかった所
`);
console.log(`${rows.length} ページ × 2 通りを撮った: ${out}`);
