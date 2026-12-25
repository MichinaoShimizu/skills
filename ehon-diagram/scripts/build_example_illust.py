#!/usr/bin/env python3
"""examples/order-relay-illust.html を作る。order-relay.html の具体ページ（p3・p8）を絵本モードで描き直した版。
使い方: python3 scripts/build_example_illust.py  （ehon-diagram/ で実行）
"""
import os, re

from embed_fonts import keep_fonts

tpl = open('template.html').read()
src = open('examples/order-relay.html').read()

main = src[src.index('<main id="book">'):src.index('</main>') + len('</main>')]

P3 = '''<section class="page" data-role="はじまりの場面" data-concrete data-illust data-source="第1章 利用例">
    <p class="kicker">はじまりの場面</p>
    <h2>田中さんが本を1冊頼む</h2>
    <svg class="fig" viewBox="0 0 360 332" role="img" aria-label="3コマの絵。1 田中さんが部屋のソファでスマホから本を1冊注文する。2 あおば書店の店員が注文の紙を受け取る。3 川口倉庫の作業員が本を手に箱を用意する。注文の紙がコマをまたいで書店から倉庫へ渡る">
      <svg class="koma" x="6" y="6" width="348" height="150" viewBox="0 0 348 150">
        <use href="#il-bg-room" x="0" y="0" width="348" height="150"/>
        <use href="#il-sofa" x="30" y="76" width="160" height="70"/>
        <use class="il-hero" href="#il-sit-phone" x="92" y="46" width="50" height="96"/>
        <text class="narr" data-n="1" x="10" y="21">お客さんの田中さんが本を1冊頼む</text>
      </svg>
      <svg class="koma" x="6" y="168" width="168" height="158" viewBox="0 0 168 158">
        <use href="#il-bg-shelves" x="0" y="0" width="168" height="158"/>
        <use class="il-green il-bob il-brown" href="#il-read" x="58" y="58" width="50" height="96"/>
        <use href="#il-counter" x="0" y="130" width="168" height="28"/>
        <text class="sign" x="84" y="44" text-anchor="middle">あおば書店（お店）</text>
        <text class="narr" data-n="2" x="8" y="20">書店が注文を受ける</text>
      </svg>
      <svg class="koma" x="186" y="168" width="168" height="158" viewBox="0 0 168 158">
        <use href="#il-bg-warehouse" x="0" y="0" width="168" height="158"/>
        <use href="#il-desk" x="70" y="104" width="94" height="30"/>
        <use href="#il-box" x="112" y="82" width="34" height="24"/>
        <use class="il-orange il-cap" href="#il-give" x="34" y="58" width="50" height="96"/>
        <use href="#il-book" x="74" y="111" width="16" height="20"/>
        <text class="sign" x="84" y="44" text-anchor="middle">川口倉庫（倉庫）</text>
        <text class="narr" data-n="3" x="8" y="20">川口倉庫に注文が渡る</text>
      </svg>
      <path class="flow-halo" d="M150,140 L150,170"/><path class="flow" d="M150,140 L150,168" marker-end="url(#ah-flow)"/>
      <text class="flowlabel" x="158" y="150">本1冊の注文</text>
      <path class="flow-halo" d="M164,272 L196,272"/><path class="flow" d="M164,272 L194,272" marker-end="url(#ah-flow)"/>
    </svg>
    <p class="caption">田中さんがスマホで本を1冊頼むと、注文はあおば書店から川口倉庫へ渡ります。</p>
  </section>'''

P8_FIG = '''<svg class="fig" viewBox="0 0 360 332" role="img" aria-label="4コマの絵。1 利用者が図書館のカウンターで取り寄せ票を出す。2 カウンターの司書が票を書庫へ回す。3 書庫の職員が棚から本を取る。4 利用者が本を受け取る">
      <svg class="koma" x="6" y="6" width="168" height="150" viewBox="0 0 168 150">
        <use href="#il-bg-shelves" x="0" y="0" width="168" height="150"/>
        <use class="il-green il-bob il-brown" href="#il-stand" x="108" y="56" width="50" height="96"/>
        <use href="#il-counter" x="92" y="118" width="76" height="32"/>
        <use class="il-hero il-bob" href="#il-give" x="22" y="54" width="50" height="96"/>
        <use href="#il-doc" x="60" y="105" width="20" height="24"/>
        <text class="sign" x="84" y="44" text-anchor="middle">カウンター（受け付ける人）</text>
        <text class="narr" data-n="1" x="8" y="20">取り寄せ票を出す</text>
      </svg>
      <svg class="koma" x="186" y="6" width="168" height="150" viewBox="0 0 168 150">
        <use href="#il-bg-room" x="0" y="0" width="168" height="150"/>
        <use href="#il-door" x="114" y="54" width="44" height="72"/>
        <text class="sign" x="100" y="48" text-anchor="middle">書庫（用意する人）</text>
        <use class="il-green il-bob il-brown" href="#il-give" x="44" y="54" width="50" height="96"/>
        <use href="#il-doc" x="82" y="105" width="20" height="24"/>
        <text class="narr" data-n="2" x="8" y="20">カウンターが書庫へ回す</text>
      </svg>
      <svg class="koma" x="6" y="168" width="168" height="158" viewBox="0 0 168 158">
        <use href="#il-bg-shelves" x="0" y="0" width="168" height="158"/>
        <use class="il-beige" href="#il-reach" x="70" y="58" width="50" height="96"/>
        <use href="#il-book" x="98" y="71" width="16" height="20"/>
        <use href="#il-doc" x="34" y="112" width="20" height="24"/>
        <text class="narr" data-n="3" x="8" y="20">書庫が本を探して出す</text>
      </svg>
      <svg class="koma" x="186" y="168" width="168" height="158" viewBox="0 0 168 158">
        <use href="#il-bg-room" x="0" y="0" width="168" height="158"/>
        <use class="il-hero il-bob" href="#il-hold" x="60" y="58" width="50" height="96"/>
        <use href="#il-book" x="77" y="115" width="16" height="20"/>
        <text class="narr" data-n="4" x="8" y="20">本が利用者に届く</text>
      </svg>
      <path class="flow-halo" d="M164,96 L196,96"/><path class="flow" d="M164,96 L194,96" marker-end="url(#ah-flow)"/>
      <text class="flowlabel" x="112" y="146" text-anchor="middle">取り寄せ票</text>
      <path class="flow-halo" d="M196,148 L166,176"/><path class="flow" d="M196,148 L168,174" marker-end="url(#ah-flow)"/>
      <path class="flow-halo good" d="M164,262 L196,262"/><path class="flow good" d="M164,262 L194,262" marker-end="url(#ah-flow-good)"/>
      <text class="flowlabel good" x="180" y="250" text-anchor="middle">本</text>
    </svg>'''

COVER_FIG = '''<svg class="fig" viewBox="0 0 360 320" role="img" aria-label="表紙の絵。町の通りで、倉庫の作業員がお客さんに本の箱を手渡す。後ろでお店の店員が注文書を持って見ている">
      <!-- 表紙は一枚の大きな絵にする。宙に吊った名札は置かない（3人が誰かは題と一言で言う：講評13回目） -->
      <svg class="koma" x="6" y="6" width="348" height="308" viewBox="0 0 348 308">
        <use href="#il-bg-outdoor" x="0" y="0" width="348" height="308"/>
        <use class="il-green il-bob il-brown" href="#il-read" x="14" y="150" width="72" height="139"/>
        <use class="il-orange il-cap" href="#il-give" x="96" y="118" width="88" height="170"/>
        <use class="il-hero" href="#il-hold" x="186" y="118" width="88" height="170"/>
        <use href="#il-box" x="164" y="196" width="58" height="41"/>
      </svg>
    </svg>'''

main = re.sub(r'<section class="page" data-role="はじまりの場面".*?</section>', lambda m: P3, main, flags=re.S)
i = main.index('<h2>図書館の取り寄せも同じリレー</h2>')
sec = main.rfind('<section class="page"', 0, i)
main = main[:sec] + main[sec:].replace('data-role="おしまい" data-concrete', 'data-role="おしまい" data-concrete data-illust', 1)
a = main.index('<svg class="fig"', i); b = main.index('</svg>\n    <p class="caption">', a) + len('</svg>')
main = main[:a] + P8_FIG + main[b:]

i = main.index('data-role="表紙"'); main = main[:i] + 'data-illust ' + main[i:]
a = main.index('<svg class="fig"', i); b = main.index('</svg>', a) + 6
main = main[:a] + COVER_FIG + main[b:]
out = tpl[:tpl.index('<main id="book">')] + main + tpl[tpl.index('</main>') + len('</main>'):]
out = out.replace('<title>絵本式図解</title>', '<title>注文は3人のリレーで届く（絵本モード）</title>', 1)
out = re.sub(r'<meta name="ehon-terms" content="[^"]*">', re.search(r'<meta name="ehon-terms" content="[^"]*">', src).group(0), out, count=1)
out = re.sub(r'<span class="reader">.*?</span>', re.search(r'<span class="reader">.*?</span>', src).group(0), out, count=1)
# 記号の図のページでも、主人公はコマ絵と同じ人物（il-stand）で描く。同じ人が2つの絵柄で出ると別人に見える（講評4回目）
# ページの順に：登場人物（立つ）・全体の地図（手を組んで待つ）・お店のズーム（立つ）・倉庫のズーム（手を上げて荷物を待つ）
POSES = iter(['il-stand', 'il-hold', 'il-stand', 'il-reach'])
def _hero(m):
    cls, x, y, w = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
    pose = 'il-stand' if 'ghost' in cls else next(POSES, 'il-stand')
    return f'<use class="{cls} il-hero" href="#{pose}" x="{x}" y="{y}" width="{w}" height="{w}"/>'  # 縦長の絵は席の正方形の中央に収まる（席の大きさは変えない）
out = re.sub(r'<use class="(hero|ext|good|bad|ghost hero)" href="#s-person" x="(\d+)" y="(\d+)" width="(\d+)" height="\4"/>', _hero, out)
dst = 'examples/order-relay-illust.html'
if os.path.exists(dst):
    out = keep_fonts(open(dst).read(), out)
open(dst, 'w').write(out)
print('ok')
