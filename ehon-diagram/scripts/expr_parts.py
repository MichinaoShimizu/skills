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
from touch_parts import staff  # 窓口の後ろに立つ人（店員・作業員と同じ描き方）

# ---- 動作の印（24×24）。ノードの右上に小さく重ね、その物が「何をするか」を言う ----
# 画面のアイコン（細い線の記号）ではなく、絵本の小道具として描く：虫めがね・段ボール・鉛筆など（講評9回目）。
# 下の丸（.pr-disc）は use の塗り（役の色の淡い色）で描かれる。小道具はそれぞれ自分の色とインクの線を持つ
K = 'class="pr-ink"'
BADGE = {
    # 虫めがね：木の柄、真鍮の枠、水色のレンズに光
    'look':   '<path class="pr-wood pr-ink" d="M14.2,14.6 L19.6,20 A1.5,1.5 0 0 1 17.5,22.1 L12.1,16.7 Z"/>'
              '<circle class="pr-brass pr-ink" cx="10" cy="10" r="6.4"/><circle class="pr-lens" cx="10" cy="10" r="4.4"/>'
              '<path class="pr-shine" d="M7.4,9.4 A3,3 0 0 1 9.6,7.1"/>',
    # 段ボール：上のふたが開いた箱にテープ
    'pack':   '<path class="pr-card-dark pr-ink" d="M12,11 L20,7.6 V16.4 L12,20.2 Z"/><path class="pr-card pr-ink" d="M4,7.6 L12,11 V20.2 L4,16.4 Z"/>'
              '<path class="pr-card-light pr-ink" d="M4,7.6 L12,4.4 L20,7.6 L12,11 Z"/><path class="pr-tape" d="M8,6 L16,9.3"/>',
    # くり返し：緑の2本の矢印が輪になる
    'repeat': '<path class="pr-loop" d="M17.4,9 A6.2,6.2 0 0 0 6.2,10.4 M6.6,15 A6.2,6.2 0 0 0 17.8,13.6"/>'
              '<path class="pr-loop-head pr-ink" d="M18.6,5.8 L18.2,10.4 L13.8,9.4 Z M5.4,18.2 L5.8,13.6 L10.2,14.6 Z"/>',
    # 壊れる：ひびの入った赤い皿
    'break':  '<circle class="pr-red pr-ink" cx="12" cy="12" r="7.6"/><path class="pr-crack" d="M12.6,4.6 L10.4,9.4 L13.8,11.8 L10,15.2 L11.6,19.4"/>',
    # 良い：緑の丸札にチェック
    'ok':     '<rect class="pr-tag pr-ink" x="5" y="5" width="14" height="14" rx="3"/><path class="pr-check" d="M8,12.2 L11,15.2 L16.4,8.8"/>',
    # だめ：赤い丸札にばつ
    'no':     '<rect class="pr-tag pr-ink" x="5" y="5" width="14" height="14" rx="3"/><path class="pr-cross" d="M8.6,8.6 L15.4,15.4 M15.4,8.6 L8.6,15.4"/>',
    # 止まる：棒に付いた赤い止まれの札
    'stop':   '<path class="pr-wood pr-ink" d="M11,12 H13 V21.4 H11 Z"/><path class="pr-red pr-ink" d="M9.2,3 H14.8 L18.6,6.8 V12.4 L14.8,16.2 H9.2 L5.4,12.4 V6.8 Z"/>'
              '<path class="pr-white" d="M8.4,9.6 H15.6"/>',
    # 上がる・下がる：札に太い矢印
    'up':     '<rect class="pr-tag pr-ink" x="5" y="5" width="14" height="14" rx="3"/><path class="pr-arrow-good" d="M12,16.4 V8.4 M8.8,11.4 L12,8.2 L15.2,11.4"/>',
    'down':   '<rect class="pr-tag pr-ink" x="5" y="5" width="14" height="14" rx="3"/><path class="pr-arrow-bad" d="M12,7.6 V15.6 M8.8,12.6 L12,15.8 L15.2,12.6"/>',
    # スマホ：手に持つ黒い板に水色の画面（人を描き、その手に持たせる：講評13回目）
    'phone':  '<rect class="pr-phone pr-ink" x="7" y="3" width="10.4" height="18" rx="2.2"/><rect class="pr-lens" x="8.8" y="5.4" width="6.8" height="11.6" rx=".8"/>'
              '<path class="pr-shine" d="M10,7.4 L12.4,5.8"/>',
    # 書く：黄色い鉛筆と紙
    'write':  '<path class="pr-paper pr-ink" d="M4,6.6 H14.6 V20 H4 Z"/><path class="pr-rule" d="M6.4,10.4 H12 M6.4,13.4 H11 M6.4,16.4 H9.6"/>'
              '<path class="pr-pencil pr-ink" d="M10.6,17.2 L18.6,4.8 L21.4,6.6 L13.4,19 Z"/><path class="pr-eraser pr-ink" d="M18.6,4.8 L19.6,3.2 L22.4,5 L21.4,6.6 Z"/>'
              '<path class="pr-woodtip pr-ink" d="M10.6,17.2 L13.4,19 L10.2,20.6 Z"/>',
}

def badge(name, inner):
    return (f'<symbol id="b-{name}" viewBox="0 0 24 24"><circle class="pr-disc" cx="12" cy="12" r="11.2"/>{inner}</symbol>')

# ---- 条件の関所（64×64）。矢印の途中に置き、「ここを通れるのは条件を満たすときだけ」を言う ----
# 開いた関所（s-gate）は条件を満たす道、閉じた関所（s-gate-shut）は満たさない道に置く
# 関所は丸い札の地（.gate-plate）の上に描く。矢印の上に置いても、線の破片に見えない（講評3回目）
# 関所は踏切の遮断機として描く：1本の柱、紅白の腕木、柱の上の信号の灯（講評：2本の柱と斜めの棒は「何の絵か読めない」と5回続けて言われた）
# 開いた関所（s-gate）は腕木が上がり灯が緑、閉じた関所（s-gate-shut）は腕木が下りて灯が赤
GATE_POSTS = ('<circle class="gate-plate" cx="32" cy="32" r="31"/>'
              '<rect x="10" y="51" width="18" height="6" rx="2"/><rect x="16" y="22" width="6" height="31" rx="2"/>')
SYMBOLS = {
    'gate': GATE_POSTS + '<path d="M18.6,25.2 L50,5.8 L53.2,11 L21.8,30.4 Z"/><circle class="lamp-go" cx="19" cy="15.4" r="5.2"/>'
            '<g class="tk"><path class="tk-stripe" d="M28.1,22.8 L31.5,20.8 M37.4,17.1 L40.8,15.1 M46.7,11.4 L50.1,9.4"/></g>',
    'gate-shut': GATE_POSTS + '<rect x="18" y="26" width="42" height="6.4" rx="2"/><circle class="lamp-stop" cx="19" cy="15.4" r="5.2"/>'
                 '<g class="tk"><path class="tk-stripe" d="M27,29.2 H31.6 M37,29.2 H41.6 M47,29.2 H51.6"/></g>',
    # 窓口：カウンターの台と、上に吊るした札、台の上の呼び鈴
    'counter': '<rect x="6" y="34" width="52" height="24" rx="2"/><rect x="2" y="30" width="60" height="6" rx="2"/>'
               '<rect x="18" y="6" width="28" height="13" rx="2"/><path class="ln" d="M24,6 V1 M40,6 V1 M22,30 A6,6 0 0 1 34,30 M28,22.6 V24"/>'
               # 窓口には司書を立たせる（人のいない台は何の形か読めない：講評11・14回目）。台の後ろに描き、台で足元を隠す
               '<g class="tk">' + staff(53, 44, 'tk-shirt-green') + '<rect class="tk-wood" x="7.6" y="37.4" width="48.8" height="19" rx="1"/><rect class="tk-wood-dark" x="3.4" y="31.2" width="57.2" height="3.6" rx="1"/>'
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
  /* 関所は踏切のような木の柱と紅白の棒で描く（細い線の記号に見せない） */
  symbol[id^="s-gate"] > rect:not(.gate-plate) { fill: #c99a66; } symbol#s-gate > path { fill: #fffaf0; } symbol#s-gate-shut > rect[y="26"] { fill: #fffaf0; }
  .lamp-go { fill: #6fb27e; } .lamp-stop { fill: #d9705f; }
  .tk > .tk-stripe { stroke: #d9705f; }

  /* 小道具の色（symbol の中は素のクラスで書く）。線はインクの焦げ茶、塗りは物の色 */
  .pr-disc { stroke: none; }
  .pr-ink { stroke: #3b3127; stroke-width: 1.1; stroke-linejoin: round; stroke-linecap: round; }
  .pr-wood { fill: #b98455; } .pr-brass { fill: #e2b95a; } .pr-lens { fill: #d6ecf7; stroke: none; } .pr-shine { fill: none; stroke: #fff; stroke-width: 1.2; stroke-linecap: round; }
  .pr-card { fill: #dcae74; } .pr-card-dark { fill: #c8945c; } .pr-card-light { fill: #eac690; } .pr-tape { fill: none; stroke: #f6e6c4; stroke-width: 2.2; stroke-linecap: round; }
  .pr-loop { fill: none; stroke: #4a7a58; stroke-width: 2.2; stroke-linecap: round; } .pr-loop-head { fill: #4a7a58; }
  .pr-red { fill: #d9705f; } .pr-crack { fill: none; stroke: #fff7ec; stroke-width: 1.4; stroke-linejoin: round; } .pr-white { fill: none; stroke: #fff7ec; stroke-width: 2; stroke-linecap: round; }
  .pr-tag { fill: #fffaf0; } .pr-check { fill: none; stroke: #4a7a58; stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }
  .pr-cross { fill: none; stroke: #ab4a3e; stroke-width: 2.4; stroke-linecap: round; }
  .pr-arrow-good { fill: none; stroke: #4a7a58; stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; } .pr-arrow-bad { fill: none; stroke: #ab4a3e; stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }
  .pr-paper { fill: #fffaf0; } .pr-rule { fill: none; stroke: #b7a994; stroke-width: 1; stroke-linecap: round; }
  .pr-phone { fill: #4a4440; } .pr-pencil { fill: #f2c94c; } .pr-eraser { fill: #ef9a9a; } .pr-woodtip { fill: #f0d6ad; }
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
