#!/usr/bin/env python3
"""絵本モードの部品（人物・背景・小物の symbol と、手描き風のフィルター）を作り、template.html に書き込む。

使い方: python3 scripts/illust_parts.py template.html
  template.html の <!-- illust:begin --> 〜 <!-- illust:end --> の間を作り直す（CSS・defs・スクリプトの3か所）。
部品の形を直すときはこのファイルを直して再実行する。template.html の該当部分を手で直さない。
"""
import re, sys

# ---------------- 描画の小道具 ----------------
def P(cls, d, extra=''):
    return f'<path class="{cls}" d="{d}"{extra}/>'
def wash(fill, d):   # 水彩の塗り
    return P(f'iw {fill}', d)
def ink(d, thin=False):  # 手描きの線
    return P('ik' + (' thin' if thin else ''), d)
def both(fill, d, thin=False):
    return wash(fill, d) + ink(d, thin)
def R(x, y, w, h): return f'M{x},{y} H{x+w} V{y+h} H{x} Z'
def C(cx, cy, r): return f'M{cx-r},{cy} A{r},{r} 0 1 0 {cx+r},{cy} A{r},{r} 0 1 0 {cx-r},{cy} Z'
def limb(pts, var, w=5.4):
    d = 'M' + ' L'.join(f'{x},{y}' for x, y in pts)
    return (f'<path class="ir" d="{d}" style="fill:none;stroke:var(--ink);stroke-width:{w+2.2};stroke-linecap:round;stroke-linejoin:round"/>'
            f'<path class="ir" d="{d}" style="fill:none;stroke:{var};stroke-width:{w};stroke-linecap:round;stroke-linejoin:round"/>')
def arm(pts):
    x, y = pts[-1]
    return limb(pts, 'var(--shirt)') + both('k-skin', C(x, y, 2.8), True)

def head(cx, cy, look=0):
    # 頭を大きめにして、ゆるくかわいい頭身にする（あごを支点に拡大）
    return f'<g transform="translate({cx} {cy+9}) scale(1.45) translate({-cx} {-(cy+9)})">' + _head(cx, cy, look) + '</g>'

def _head(cx, cy, look=0):
    s = both('k-skin', C(cx, cy, 9))
    # 髪型は use の class（.il-bob / .il-cap）で切り替える。既定は短髪
    short = f'M{cx-9.5},{cy+1} C{cx-11},{cy-12} {cx+11},{cy-14} {cx+9.5},{cy+1} C{cx+6},{cy-5} {cx-2},{cy-7} {cx-9.5},{cy+1} Z'
    bob = f'M{cx-10},{cy+7} C{cx-13},{cy-14} {cx+13},{cy-14} {cx+10},{cy+7} L{cx+7},{cy+7} C{cx+8},{cy-3} {cx+2},{cy-5} {cx-1},{cy-6} C{cx-4},{cy-3} {cx-7},{cy-2} {cx-7},{cy+7} Z'
    cap = f'M{cx-10},{cy-1} C{cx-10},{cy-13} {cx+10},{cy-13} {cx+10},{cy-1} L{cx+13.5},{cy} L{cx+10},{cy+1} Z'
    s += f'<g style="display:var(--h-short,inline)">{wash("k-hair", short)}{ink(short, True)}</g>'
    s += f'<g style="display:var(--h-bob,none)">{wash("k-hair", bob)}{ink(bob, True)}</g>'
    s += f'<g style="display:var(--h-cap,none)">{both("k-cap", cap, True)}</g>'
    s += f'<circle class="k-ink" cx="{cx-3.8+look}" cy="{cy+2}" r="0.95"/><circle class="k-ink" cx="{cx+3.8+look}" cy="{cy+2}" r="0.95"/>'
    s += f'<ellipse class="k-cheek" cx="{cx-5.6+look}" cy="{cy+4.6}" rx="1.9" ry="1.1"/><ellipse class="k-cheek" cx="{cx+5.6+look}" cy="{cy+4.6}" rx="1.9" ry="1.1"/>'
    s += ink(f'M{cx-1+look},{cy+4} Q{cx+look},{cy+5.1} {cx+1+look},{cy+4}', True)
    return s

def torso(cx, top, w=24, h=32):
    d = f'M{cx-w/2},{top+h} C{cx-w/2},{top+6} {cx-w/2+3},{top} {cx},{top} C{cx+w/2-3},{top} {cx+w/2},{top+6} {cx+w/2},{top+h} Z'
    return P('iw', d, ' style="fill:var(--shirt)"') + ink(d)

def legs(cx, top, h=24):
    s = ''
    for dx in (-5, 5):
        s += limb([(cx+dx, top), (cx+dx, top+h)], 'var(--pants)', 5.6)
        s += both('k-shoe', f'M{cx+dx-4},{top+h+3} C{cx+dx-4},{top+h-2} {cx+dx+6},{top+h-2} {cx+dx+6},{top+h+3} Z', True)
    return s

def doc(x, y, rot=0):
    d = f'M{x-9},{y-11} H{x+5} L{x+9},{y-7} V{y+11} H{x-9} Z'
    s = wash('k-slip', d) + P('ir', d, ' style="fill:none;stroke:var(--item);stroke-width:1.6"')
    s += f'<path d="M{x-5},{y-4} H{x+5} M{x-5},{y} H{x+5} M{x-5},{y+4} H{x+2}" style="fill:none;stroke:var(--item);stroke-width:1"/>'
    return f'<g transform="rotate({rot} {x} {y})">{s}</g>' if rot else s

def book(x, y, cls='k-b1'):
    return both(cls, R(x-7, y-9, 14, 18)) + ink(f'M{x-4},{y-9} V{y+9}', True)

def cbox(x, y, w=26, h=18):
    s = both('k-card', R(x, y, w, h)) + both('k-card2', f'M{x},{y} L{x+4},{y-5} H{x+w+4} L{x+w},{y} Z', True)
    s += both('k-card2', f'M{x+w},{y} L{x+w+4},{y-5} V{y+h-5} L{x+w},{y+h} Z', True)
    s += f'<path d="M{x+w/2-3},{y} V{y+h}" style="stroke:var(--wood2);stroke-width:3;opacity:.5"/>'
    return s

def books_row(x, y, w, seed=0):
    cols = ['k-b1', 'k-b2', 'k-b3', 'k-b4', 'k-b5']
    s, cx, i = '', x, seed
    while cx < x + w - 4:
        bw = 3 + (i * 7) % 4; bh = 13 + (i * 5) % 6
        s += wash(cols[i % 5], R(cx, y-bh, bw, bh)); cx += bw + 0.8; i += 1
    return s + ink(f'M{x},{y} H{x+w}')

# ---------------- 部品（symbol） ----------------
def sym(id_, vb, body, par=''):
    return f'<symbol id="{id_}" viewBox="{vb}"{par} overflow="visible">{body}</symbol>'

PEOPLE = {
    # 立つ（腕を下ろす）。手の位置: なし
    'il-stand': legs(20, 70, 16) + '<g transform="translate(0 16)">' + torso(20, 30, 24, 24) + head(20, 21) + arm([(11, 38), (8, 50), (9, 60)]) + arm([(29, 38), (32, 50), (31, 60)]) + '</g>',
    # 差し出す（右手が (44,62) にある。そこに小物を置く）
    'il-give': legs(20, 70, 16) + '<g transform="translate(0 16)">' + torso(20, 30, 24, 24) + head(20, 21, 2) + arm([(11, 38), (8, 50), (9, 60)]) + arm([(29, 38), (36, 46), (44, 46)]) + '</g>',
    # 両手で胸の前に持つ（手の位置 (20,66)。小物を重ねる）
    'il-hold': legs(20, 70, 16) + '<g transform="translate(0 16)">' + torso(20, 30, 24, 24) + head(20, 21) + arm([(11, 38), (12, 50), (18, 52)]) + arm([(29, 38), (28, 50), (22, 52)]) + '</g>',
    # 見る・読む（両手で胸の前に紙を持つ。紙は --item の色）
    'il-read': legs(20, 70, 16) + '<g transform="translate(0 16)">' + torso(20, 30, 24, 24) + head(20, 21, 1) + arm([(11, 38), (14, 50), (24, 50)]) + arm([(29, 38), (32, 46), (30, 46)]) + doc(30, 46, -8) + '</g>',
    # 手を上に伸ばす（右手が (36,22)。棚から取る）
    'il-reach': legs(20, 70, 16) + '<g transform="translate(0 16)">' + torso(20, 30, 24, 24) + head(20, 21, 2) + arm([(11, 38), (8, 50), (9, 60)]) + arm([(29, 38), (34, 22), (36, 6)]) + '</g>',
    # 箱を抱える
    'il-carry': legs(20, 70, 16) + '<g transform="translate(0 16)">' + torso(20, 30, 24, 24) + head(20, 21) + arm([(11, 38), (8, 50), (12, 56)]) + arm([(29, 38), (32, 50), (28, 56)]) + cbox(6, 44, 28, 18) + '</g>',
    # 座ってスマホを見る（椅子・ソファの上に置く。腰は (22,68)）
    'il-sit-phone': (limb([(14, 68), (34, 68), (36, 88)], 'var(--pants)', 6.4) + limb([(22, 68), (40, 68), (42, 88)], 'var(--pants)', 6.4)
                     + both('k-shoe', 'M33,91 C33,86 42,86 42,91 Z M39,91 C39,86 48,86 48,91 Z', True)
                     + torso(18, 42, 26, 28) + head(18, 32, 2)
                     + both('k-ink', R(32, 44, 12, 19)) + '<rect class="k-screen" x="33.5" y="46" width="9" height="15"/>'
                     + '<rect class="k-b1" x="35" y="48" width="5" height="6"/><rect x="34.5" y="56" width="7" height="3" style="fill:var(--item)"/>'
                     + arm([(9, 46), (14, 60), (32, 58)]) + arm([(27, 46), (32, 54), (36, 54)])),
    # 座って書く・入力する（机の向こうに置く。上半身だけ見える前提）
    'il-sit-desk': torso(20, 40, 26, 28) + head(20, 30, 0) + arm([(10, 42), (12, 58), (24, 66)]) + arm([(30, 42), (34, 58), (30, 66)]),
}

BG = {
    # 背景は幅 350・高さ 150。コマに x="0" y="0" width=コマの幅 height=コマの高さ で置く。
    # 半分の幅のコマでは中央の 168 だけが見える（xMidYMax slice）ので、場所がわかる物は中央に置く
    # 部屋（壁・床・夕方の窓・観葉植物）
    'il-bg-room': (wash('k-wall', R(0, 0, 350, 150)) + wash('k-floor', R(0, 116, 350, 34)) + ink('M0,116 H350')
                   + both('k-sky', R(150, 20, 70, 50)) + ink('M185,20 V70 M150,45 H220', True)
                   + both('k-cloth', 'M142,14 C148,34 146,60 150,76 H157 C153,56 155,30 151,14 Z', True)
                   + both('k-cloth', 'M228,14 C222,34 224,60 220,76 H213 C217,56 215,30 219,14 Z', True)
                   + both('k-wood2', 'M300,128 H322 L318,148 H304 Z', True)
                   + both('k-green', 'M311,128 C298,112 294,96 304,90 C308,104 310,112 311,128 Z M311,128 C316,108 326,96 332,100 C326,112 318,120 311,128 Z M311,128 C308,104 312,86 318,82 C320,100 316,114 311,128 Z', True)),
    # 棚に本や品物が並ぶ（店・図書館）
    'il-bg-shelves': (wash('k-wall', R(0, 0, 350, 150)) + wash('k-floor', R(0, 124, 350, 26)) + ink('M0,124 H350')
                      + books_row(8, 46, 334, 0) + books_row(8, 74, 334, 3) + books_row(8, 102, 334, 6)
                      + ''.join(both('k-wood2', R(x, 24, 3, 100), True) for x in (5, 174, 342))),
    # 倉庫（金属の棚と段ボール）
    'il-bg-warehouse': (wash('k-wall2', R(0, 0, 350, 150)) + wash('k-metal', R(0, 124, 350, 26)) + ink('M0,124 H350', True)
                        + ''.join(ink(f'M{rx},28 V124 M{rx+68},28 V124') + ''.join(ink(f'M{rx},{sy} H{rx+68}', True) + cbox(rx+6, sy-18, 22, 18) + cbox(rx+36+(k % 2)*4, sy-16, 20, 16) for k, sy in enumerate((56, 88, 120))) for rx in (8, 96, 184, 272))),
    # 事務所（壁・窓・机とパソコン）
    'il-bg-office': (wash('k-wall2', R(0, 0, 350, 150)) + wash('k-floor', R(0, 122, 350, 28)) + ink('M0,122 H350')
                     + both('k-sky2', R(100, 18, 64, 42)) + ink('M132,18 V60', True)
                     + both('k-wood', R(186, 84, 70, 8)) + ink('M190,92 V122 M252,92 V122')
                     + both('k-ink', R(204, 56, 34, 24)) + '<rect class="k-screen" x="206.5" y="58.5" width="29" height="19"/>' + ink('M221,80 V84', True)
                     + both('k-wood', R(20, 84, 60, 8)) + ink('M24,92 V122 M76,92 V122') + both('k-wood2', R(290, 30, 40, 92))),
    # 屋外（空・建物・道）
    'il-bg-outdoor': (wash('k-sky2', R(0, 0, 350, 150))
                      + ''.join(wash('k-wall', R(bx, 150-bh-26, 54, bh)) + ink(R(bx, 150-bh-26, 54, bh)) + ''.join(ink(R(bx+8+c*16, 150-bh-16+r*20, 9, 11), True) for c in range(3) for r in range(bh//24)) for bx, bh in ((14, 88), (104, 64), (196, 96), (284, 72)))
                      + wash('k-road', R(0, 124, 350, 26)) + ink('M0,124 H350') + ink('M20,138 H40 M90,138 H110 M160,138 H180 M230,138 H250 M300,138 H320', True)
                      + both('k-green', C(176, 112, 12), True) + ink('M176,124 V112', True)),
}

PROPS = {
    # 画面（パソコン・スマホの中で起きること）。内側 (8,8)〜(152,92) に記号の部品や紙を置く
    'il-screen': ('0 0 160 110', both('k-ink', R(0, 0, 160, 100)) + '<rect class="k-screen" x="6" y="6" width="148" height="88"/>' + ink('M70,100 V110 M56,110 H104')),
    # チャットの吹き出し（返事）。内側に行を描いてある。左下の尾が話し手を指す
    'il-bubble': ('0 0 70 56', P('iw k-slip', 'M10,2 H66 V44 H22 L12,54 L14,44 H10 Z') + P('ir', 'M10,2 H66 V44 H22 L12,54 L14,44 H10 Z', ' style="fill:none;stroke:var(--item);stroke-width:1.8;stroke-linejoin:round"')
                   + ''.join(f'<path d="M18,{10+k*6} H{58 - (k % 3) * 8}" style="fill:none;stroke:var(--item);stroke-width:1.2"/>' for k in range(6))),
    # 掲示板（チェックリスト）。行は text.board で上から 14 おきに書く。伸ばしてよい
    'il-board': ('0 0 200 100', both('k-cloth', R(0, 0, 200, 100)) + P('ir', R(0, 0, 200, 100), ' style="fill:none;stroke:var(--wood2);stroke-width:4"')),
    'il-counter': ('0 0 120 40', both('k-wood', R(0, 4, 120, 36)) + both('k-wood2', R(0, 0, 120, 6), True)),
    'il-desk': ('0 0 120 40', both('k-wood', R(0, 0, 120, 8)) + ink('M6,8 V40 M114,8 V40')),
    'il-sofa': ('0 0 160 70', both('k-wood', 'M10,16 C10,6 16,2 26,2 H134 C144,2 150,6 150,16 V36 H10 Z')
                + both('k-wood2', 'M0,24 C0,16 14,16 14,24 V60 H0 Z M146,24 C146,16 160,16 160,24 V60 H146 Z')
                + both('k-wood', R(10, 34, 140, 24)) + ink('M10,64 V70 M150,64 V70')),
    'il-door': ('0 0 44 80', both('k-wood2', R(0, 0, 44, 80)) + ink('M36,42 h-4', True)),
    'il-doc': ('0 0 20 24', doc(10, 12)),
    'il-book': ('0 0 16 20', book(8, 10)),
    'il-box': ('0 0 34 24', cbox(1, 6, 28, 18)),
    'il-phone': ('0 0 14 22', both('k-ink', R(0, 0, 14, 22)) + '<rect class="k-screen" x="1.5" y="2" width="11" height="17"/><rect x="3" y="13" width="8" height="3" style="fill:var(--item)"/>'),
}

CSS = r"""
  /* ===== 絵本モード（data-illust）：具体の場面のページを、コマ割り・背景つきの手描き風の絵で描く =====
     図全体を紙の色で塗るので、ダークテーマでも「印刷した絵本の1ページ」として明るいまま出る。
     紙の上では色の意味（主人公・解決・問題）をライトテーマの値で描く。 */
  section.page[data-illust] svg.fig {
    --paper: #fbf5e8; --ink: #3b3127; --skin: #f3cba8; --cheek: #f19c8c; --hair: #3d2b20;
    --wall: #f4e6cc; --wall2: #e8ecef; --floor: #d9b98c; --wood: #c48f55; --wood2: #a5733f; --road: #b9b4aa;
    --sky: #ffd9a0; --sky2: #cfe3f2; --green: #8fb886; --cloth: #e7d3b0; --metal: #aeb7bd; --card: #d8b083; --card2: #c19563;
    --b1: #d77a6a; --b2: #e9b85c; --b3: #7fa7c9; --b4: #9cc29a; --b5: #b79bc9; --pants: #5b5f6b; --shoe: #4a3a2e; --screen: #ffffff; --slip: #f4f8fd;
    --hero: #0969da; --good: #1a7f37; --bad: #cf222e; --ext: #6e7781;
    --shirt: #c9b89a; --item: var(--hero);
    max-height: none;
  }
  section.page[data-illust] svg.fig .paper { fill: var(--paper); }
  section.page[data-illust] svg.fig .koma-frame { fill: none; stroke: var(--ink); stroke-width: 2.2; filter: url(#il-rough); }
  section.page[data-illust] svg.fig .grain { filter: url(#il-grain); mix-blend-mode: multiply; pointer-events: none; }
  /* 人物の服の色（use の class）。主人公は il-hero。同じ人は全ページで同じ色 */
  svg.fig use.il-hero { --shirt: var(--hero); } svg.fig use.il-green { --shirt: #7aa57a; } svg.fig use.il-orange { --shirt: #e0a04a; }
  svg.fig use.il-beige { --shirt: #e7d3b0; } svg.fig use.il-red { --shirt: #d77a6a; } svg.fig use.il-purple { --shirt: #a28bc0; }
  svg.fig use.il-bob { --h-short: none; --h-bob: inline; } svg.fig use.il-cap { --h-short: none; --h-cap: inline; }
  svg.fig use.il-brown { --hair: #7a4b2a; } svg.fig use.il-gray { --hair: #9a9590; }
  svg.fig use.item-good { --item: var(--good); } svg.fig use.item-bad { --item: var(--bad); }
  /* 部品（symbol）の中の要素は use の影の木の中にあるので、祖先を付けたセレクタは当たらない。クラスだけで書く。
     色の値（--skin など）は use から受け継ぐ。use 自身の塗りは記号図の既定（背景色）を受け継がせない */
  /* 人物の絵は記号の図のページに置いても、記号の塗り（use.hero など）を受けない */
  section.page svg.fig use[href^="#il-"] { fill: none; stroke: none; }
  /* 記号の図のページに置いた人物も、絵本のページと同じ肌・髪・線の色で描く（同じ人が別の絵柄にならない） */
  section.page:not([data-illust]) svg.fig use[href^="#il-"] { --ink: #3b3127; --skin: #f3cba8; --cheek: #f19c8c; --hair: #3d2b20; --pants: #5b5f6b; --shoe: #4a3a2e; --paper: #fbf5e8; }
  /* 記号の部品（s-agent・s-doc など）もコマの中に置ける。紙の上で白く塗り、色クラスの線で描く（AI やプログラムは人の絵にしない） */
  section.page[data-illust] svg.fig use[href^="#s-"] { fill: var(--screen); stroke: var(--ext); stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
  section.page[data-illust] svg.fig use[href^="#s-"].hero { stroke: var(--hero); } section.page[data-illust] svg.fig use[href^="#s-"].good { stroke: var(--good); }
  /* 掲示板・チェックリストに書く行（text.board）。札の地は付けない */
  section.page[data-illust] svg.fig text.board { font-size: 10.5px; }
  .iw { filter: url(#il-wash); } .ir { filter: url(#il-rough); }
  .ik { fill: none; stroke: var(--ink); stroke-width: 1.3; stroke-linecap: round; stroke-linejoin: round; filter: url(#il-rough); }
  .ik.thin { stroke-width: .8; }
  .k-skin{fill:var(--skin)} .k-cheek{fill:var(--cheek);opacity:.55} .k-hair{fill:var(--hair)} .k-cap{fill:var(--shirt)}
  .k-ink{fill:var(--ink)} .k-screen{fill:var(--screen)} .k-slip{fill:var(--slip)} .k-shoe{fill:var(--shoe)}
  .k-wall{fill:var(--wall)} .k-wall2{fill:var(--wall2)} .k-floor{fill:var(--floor)} .k-road{fill:var(--road)}
  .k-wood{fill:var(--wood)} .k-wood2{fill:var(--wood2)} .k-sky{fill:url(#il-sunset)} .k-sky2{fill:var(--sky2)}
  .k-green{fill:var(--green)} .k-cloth{fill:var(--cloth)} .k-metal{fill:var(--metal)} .k-card{fill:var(--card)} .k-card2{fill:var(--card2)}
  .k-b1{fill:var(--b1)} .k-b2{fill:var(--b2)} .k-b3{fill:var(--b3)} .k-b4{fill:var(--b4)} .k-b5{fill:var(--b5)}
  /* 語りの札（text.narr）・看板（text.sign）・流れのラベル（text.flowlabel）。札と番号はスクリプトが付ける */
  section.page[data-illust] svg.fig text { fill: var(--ink); }
  section.page[data-illust] svg.fig .plate { fill: var(--paper); stroke: none; }
  /* 看板（text.sign）は絵の中の木の札として描く：濃い木の板に紙の色の字、上に吊るす紐（枠付きの白いタグは画面の部品に見える：講評11回目） */
  section.page[data-illust] svg.fig .plate.sign-plate { fill: #8a5a34; stroke: #3b2a1c; stroke-width: 1.2; filter: url(#il-rough); }
  section.page[data-illust] svg.fig .sign-string { fill: none; stroke: #3b2a1c; stroke-width: 1; }
  section.page[data-illust] svg.fig text.sign { fill: #fffaf0; font-weight: 700; }
  /* 図全体の下地は敷かない（コマの外に紙の色がはみ出して見える）。紙はコマごとに敷く */
  section.page[data-illust] svg.fig > rect.paper { fill: none; }
  section.page[data-illust] svg.fig .num-dot { fill: var(--hero); }
  section.page[data-illust] svg.fig text.num { fill: var(--paper); font-size: 11px; font-weight: 700; }
  section.page[data-illust] svg.fig text.narr, section.page[data-illust] svg.fig text.sign { font-size: 12px; }
  section.page[data-illust] svg.fig .flow { fill: none; stroke: var(--hero); stroke-width: 2.4; stroke-linecap: round; filter: url(#il-rough); }
  /* 流れの線の下に敷く紙の色の縁取り。コマの枠の上を短く渡るとき、枠と線が混ざらない */
  section.page[data-illust] svg.fig .flow-halo { fill: none; stroke: var(--paper); stroke-width: 7; stroke-linecap: round; }
  section.page[data-illust] svg.fig .flow.good { stroke: var(--good); } section.page[data-illust] svg.fig .flow.bad { stroke: var(--bad); }
  section.page[data-illust] svg.fig text.flowlabel { fill: var(--hero); font-size: 12.5px; font-weight: 700; paint-order: stroke; stroke: var(--paper); stroke-width: 4px; stroke-linejoin: round; }
  section.page[data-illust] svg.fig text.flowlabel.good { fill: var(--good); } section.page[data-illust] svg.fig text.flowlabel.bad { fill: var(--bad); }
"""

DEFS_HEAD = r"""
    <!-- 絵本モード（data-illust）の部品。scripts/illust_parts.py が作る。ここを手で直さない -->
    <filter id="il-rough" filterUnits="userSpaceOnUse" x="-40" y="-40" width="480" height="440"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2.4" xChannelSelector="R" yChannelSelector="G"/></filter>
    <filter id="il-wash" filterUnits="userSpaceOnUse" x="-40" y="-40" width="480" height="440"><feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="2" seed="3" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="4" xChannelSelector="R" yChannelSelector="G"/></filter>
    <filter id="il-grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="3" seed="5"/><feColorMatrix type="matrix" values="0 0 0 0 0.45  0 0 0 0 0.38  0 0 0 0 0.28  0 0 0 0.16 0"/></filter>
    <linearGradient id="il-sunset" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:#f6b38a"/><stop offset="1" style="stop-color:#ffd9a0"/></linearGradient>
    <marker id="ah-flow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" style="fill:var(--hero)"/></marker>
    <marker id="ah-flow-good" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" style="fill:var(--good)"/></marker>
    <marker id="ah-flow-bad" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" style="fill:var(--bad)"/></marker>
"""

JS = r"""
  // 絵本モード（data-illust）：コマ（svg.koma）に紙・ざらつき・枠を、語り（text.narr）と看板（text.sign）に札を付ける。
  // 表示中でないと文字の大きさを測れないので、ページを開いたときに1回だけ行う
  const SVGNS = 'http://www.w3.org/2000/svg';
  const mk = (tag, attrs) => { const el = document.createElementNS(SVGNS, tag); for (const k in attrs) el.setAttribute(k, attrs[k]); return el; };
  function decorate(page) {
    if (!page.hasAttribute('data-illust') || page.dataset.decorated) return;
    page.dataset.decorated = '1';
    const fig = page.querySelector('svg.fig');
    const vb = fig.viewBox.baseVal;
    fig.insertBefore(mk('rect', { class: 'paper', x: vb.x, y: vb.y, width: vb.width, height: vb.height }), fig.firstChild);
    fig.querySelectorAll('svg.koma').forEach(k => {
      const w = k.getAttribute('width'), h = k.getAttribute('height');
      const kv = k.viewBox.baseVal && k.viewBox.baseVal.width ? k.viewBox.baseVal : { x: 0, y: 0, width: +w, height: +h };
      k.insertBefore(mk('rect', { class: 'paper', x: kv.x, y: kv.y, width: kv.width, height: kv.height }), k.firstChild);
      k.appendChild(mk('rect', { class: 'grain', x: kv.x, y: kv.y, width: kv.width, height: kv.height }));
      k.after(mk('rect', { class: 'koma-frame', x: k.getAttribute('x'), y: k.getAttribute('y'), width: w, height: h, rx: 4 }));
    });
    fig.querySelectorAll('text.narr, text.sign').forEach(t => {
      const b = t.getBBox();
      const narr = t.classList.contains('narr') && t.dataset.n;
      const padL = narr ? 21 : 5;
      if (narr) t.setAttribute('x', +t.getAttribute('x') + padL - 4);
      const bb = t.getBBox();
      const plate = mk('rect', { class: 'plate', x: bb.x - padL + (narr ? 0 : 0), y: bb.y - 3, width: bb.width + padL + 5, height: bb.height + 6, rx: 3 });
      if (!narr) { plate.classList.add('sign-plate');
        const sy = bb.y - 3, x1 = bb.x + 4, x2 = bb.x + bb.width - 4;
        t.before(mk('path', { class: 'sign-string', d: `M${x1},${sy} L${(x1 + x2) / 2},${sy - 7} L${x2},${sy}` })); }
      t.before(plate);
      if (narr) {
        const cx = bb.x - padL + 10, cy = bb.y + bb.height / 2;
        t.before(mk('circle', { class: 'num-dot', cx, cy, r: 7 }));
        const n = mk('text', { class: 'num', x: cx, y: cy + 3.8, 'text-anchor': 'middle' }); n.textContent = t.dataset.n; t.before(n);
      }
    });
  }
"""

def build_defs():
    out = [DEFS_HEAD]
    for k, v in PEOPLE.items():
        out.append('    ' + sym(k, '0 0 50 96', v) + '\n')
    for k, v in BG.items():
        out.append('    ' + sym(k, '0 0 350 150', v, ' preserveAspectRatio="xMidYMax slice"') + '\n')
    for k, (vb, v) in PROPS.items():
        out.append('    ' + sym(k, vb, v, ' preserveAspectRatio="none"' if k in ('il-counter', 'il-desk', 'il-board') else '') + '\n')
    return ''.join(out)

def put(s, tag, content, anchor_before):
    # CSS とスクリプトの中では HTML のコメントが使えないので、/* */ で印を付ける
    if tag == 'defs':
        b, e = f'<!-- illust:{tag}:begin -->', f'<!-- illust:{tag}:end -->'
    else:
        b, e = f'/* illust:{tag}:begin */', f'/* illust:{tag}:end */'
    block = f'{b}\n{content}\n{e}'
    if b in s:
        return re.sub(re.escape(b) + '.*?' + re.escape(e), lambda m: block, s, flags=re.S)
    i = s.index(anchor_before)
    return s[:i] + block + '\n' + s[i:]

if __name__ == '__main__':
    path = sys.argv[1]
    s = open(path).read()
    s = put(s, 'css', CSS.rstrip(), '</style>')
    s = put(s, 'defs', build_defs().rstrip(), '  </defs>\n</svg>\n\n<header')
    s = put(s, 'js', JS.rstrip(), '  function show(n) {')
    if 'decorate(pages[i]);' not in s:
        s = s.replace('    drawMinimap(pages[i]);\n', '    drawMinimap(pages[i]);\n    decorate(pages[i]);\n', 1)
    open(path, 'w').write(s)
    print('ok', path)
