#!/usr/bin/env python3
"""絵で言うための部品（動作のバッジ・条件の関所・窓口と棚の形）を template.html に入れる。

使い方: python3 scripts/expr_parts.py template.html
  - <!-- expr:defs:begin --> 〜 <!-- expr:defs:end --> と /* expr:css:begin */ 〜 /* expr:css:end */ を作り直す
部品を直すときはこのファイルを直して再実行する。template.html の該当部分を手で直さない。
理由：絵だけの試読（scripts/picture_test.mjs）で、文字を隠すと伝わらなかったのは
  動作（確かめる・詰める・くり返す・壊れる）、条件（〜のときだけ）、場所（窓口・書庫）だった。
  どれも名前の文字か矢印のラベルにしか書かれていなかった。これらを形で言えるようにする。
"""
import re, sys

# ---- 動作のバッジ（24×24）。ノードの右上に小さく重ね、その物が「何をするか」を言う ----
# 外の丸は use の塗り（背景色）と線（色クラス）で描かれる。中の線は .ln（塗らない）
BADGE = {
    'look':   '<circle class="ln" cx="10.5" cy="10.5" r="4.6"/><path class="ln" d="M13.9,13.9 L17.8,17.8"/>',
    'pack':   '<path class="ln" d="M6.5,12 H17.5 V18.5 H6.5 Z M12,4.5 V10.5 M9.3,7.8 L12,10.5 L14.7,7.8"/>',
    'repeat': '<path class="ln" d="M17.2,9.2 A6,6 0 1 0 18,13.6 M17.6,4.8 V9.6 H12.8"/>',
    'break':  '<path class="ln" d="M12.6,4.5 L10,9.5 L14.2,12 L9.6,15.4 L11.8,19.5 M6.5,9 L8.6,10.4 M17.5,15 L15.4,14"/>',
    'ok':     '<path class="ln" d="M7,12.4 L10.6,16 L17.2,8.2"/>',
    'no':     '<path class="ln" d="M8,8 L16,16 M16,8 L8,16"/>',
    'stop':   '<path class="ln" d="M15.5,5.5 V18.5 M5,12 H12.4 M9.6,9.2 L12.4,12 L9.6,14.8"/>',
    'up':     '<path class="ln" d="M12,18 V6.5 M7.8,10.7 L12,6.5 L16.2,10.7"/>',
    'down':   '<path class="ln" d="M12,6 V17.5 M7.8,13.3 L12,17.5 L16.2,13.3"/>',
    'write':  '<path class="ln" d="M7,17 L7.6,14 L15.4,6.2 L17.8,8.6 L10,16.4 Z M6.5,19 H17.5"/>',
}

def badge(name, inner):
    return (f'<symbol id="b-{name}" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10.6"/>{inner}</symbol>')

# ---- 条件の関所（64×64）。矢印の途中に置き、「ここを通れるのは条件を満たすときだけ」を言う ----
# 開いた関所（s-gate）は条件を満たす道、閉じた関所（s-gate-shut）は満たさない道に置く
# 関所は丸い札の地（.gate-plate）の上に描く。矢印の上に置いても、線の破片に見えない（講評3回目）
GATE_POSTS = ('<circle class="gate-plate" cx="32" cy="32" r="31"/>'
              '<rect x="13" y="24" width="7" height="30" rx="2"/><rect x="44" y="24" width="7" height="30" rx="2"/>')
SYMBOLS = {
    'gate': GATE_POSTS + '<path d="M16.5,26 L44,11.5 L46.4,16 L19,30.5 Z"/>'
            '<g class="tk"><path class="tk-stripe" d="M25,22.5 L29,20.4 M34,17.8 L38,15.7"/></g>',
    'gate-shut': GATE_POSTS + '<rect x="16" y="31" width="32" height="6" rx="2"/>'
                 '<g class="tk"><path class="tk-stripe" d="M22,34 H26 M30,34 H34 M38,34 H42"/></g>',
    # 窓口：カウンターの台と、上に吊るした札、台の上の呼び鈴
    'counter': '<rect x="6" y="34" width="52" height="24" rx="2"/><rect x="2" y="30" width="60" height="6" rx="2"/>'
               '<rect x="18" y="6" width="28" height="13" rx="2"/><path class="ln" d="M24,6 V1 M40,6 V1 M22,30 A6,6 0 0 1 34,30 M28,22.6 V24"/>'
               '<g class="tk"><rect class="tk-wood" x="7.6" y="37.4" width="48.8" height="19" rx="1"/><rect class="tk-wood-dark" x="3.4" y="31.2" width="57.2" height="3.6" rx="1"/>'
               '<rect class="tk-c n-awning" x="19.6" y="7.6" width="24.8" height="9.8" rx="1.4"/><path class="tk-gold" d="M22.6,29.4 A5.4,5.4 0 0 1 33.4,29.4 Z"/></g>'
               '<path class="ln" d="M22,30 A6,6 0 0 1 34,30 M28,22.6 V24"/>',
    # 棚：本や品物がしまってある所（書庫・在庫・保管）
    'shelf': '<rect x="8" y="5" width="48" height="54" rx="2"/><path class="ln" d="M8,23 H56 M8,41 H56"/>'
             '<g class="tk"><rect class="tk-wood" x="9.6" y="6.6" width="44.8" height="50.8" rx="1"/>'
             + ''.join(f'<rect class="{c}" x="{x}" y="{y}" width="{w}" height="{h}" rx=".8"/>'
                       for c, x, y, w, h in (('tk-book1', 12, 10, 5, 12), ('tk-book2', 18, 12, 4, 10), ('tk-book3', 23, 9, 5, 13), ('tk-book1', 29, 11, 4, 11),
                                             ('tk-book3', 12, 28, 4, 12), ('tk-book2', 17, 27, 6, 13), ('tk-book1', 24, 29, 4, 11), ('tk-book2', 36, 28, 5, 12), ('tk-book3', 42, 27, 4, 13),
                                             ('tk-book2', 12, 45, 6, 13), ('tk-book1', 19, 46, 4, 12), ('tk-book3', 30, 45, 5, 13), ('tk-book1', 46, 47, 5, 11)))
             + '</g><path class="ln" d="M8,23 H56 M8,41 H56"/>',
}

DEFS = '\n'.join('    ' + badge(k, v) for k, v in BADGE.items()) + '\n' + \
       '\n'.join(f'    <symbol id="s-{k}" viewBox="0 0 64 64">{v}</symbol>' for k, v in SYMBOLS.items()) + '\n'

CSS = r"""
  /* ===== 絵で言う部品（scripts/expr_parts.py が作る） =====
     動作のバッジ b-*：ノードの右上に重ねる小さな丸。線の色は色クラスで決まる（既定は線の色）
     条件の関所 s-gate / s-gate-shut：矢印の途中に置く。開いた関所は「このときだけ通る」、閉じた関所は「通らない」 */
  svg.fig use.badge { fill: var(--bg); stroke: var(--line); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
  svg.fig use.badge:is(.hero, .good, .bad, .ext) { stroke-dasharray: none; }
  svg.fig use.badge.hero { stroke: var(--hero); } svg.fig use.badge.good { stroke: var(--good); }
  svg.fig use.badge.bad { stroke: var(--bad); } svg.fig use.badge.ext { stroke: var(--ext); }
  svg.fig .em > use.badge { stroke-width: 2; }
  .tk > .tk-stripe { fill: none; stroke: #ee9a90; stroke-width: 3.4; stroke-linecap: butt; }
  .tk-book1 { fill: #e7a08f; } .tk-book2 { fill: #9fc3dc; } .tk-book3 { fill: #a8d0a0; }
  .minimap use.badge { display: none; }
  .gate-plate { fill: var(--bg); stroke-width: 1.4; }
"""

def put(s, b, e, content, anchor):
    block = f'{b}\n{content.rstrip()}\n{e}'
    if b in s:
        return re.sub(re.escape(b) + '.*?' + re.escape(e), lambda m: block, s, flags=re.S)
    i = s.index(anchor)
    return s[:i] + block + '\n' + s[i:]

if __name__ == '__main__':
    path = sys.argv[1]
    s = open(path).read()
    s = put(s, '<!-- expr:defs:begin -->', '<!-- expr:defs:end -->', DEFS, '<!-- touch:defs:begin -->')
    s = put(s, '/* expr:css:begin */', '/* expr:css:end */', CSS, '/* touch:css:begin */')
    open(path, 'w').write(s)
    print('ok', path)
