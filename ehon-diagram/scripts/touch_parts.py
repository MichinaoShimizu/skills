#!/usr/bin/env python3
"""記号の図に「絵本のタッチ」を足す（顔・髪・服の色、屋根や段ボールの色、手描きの揺れ、足元の色だまり）。

使い方: python3 scripts/touch_parts.py template.html
  - 形の部品（symbol s-*）の外形はそのままに、中に色の細部（<g class="tk">）を足す。外形が意味を表すので、輪郭は変えない
  - /* touch:css:begin */ 〜 /* touch:css:end */ と /* touch:js:begin */ 〜 /* touch:js:end */ を作り直す
細部を直すときはこのファイルを直して再実行する。template.html の該当部分を手で直さない。
理由：記号だけの図は味気ない。ただし仕組みのページに背景や飾りを足すと注意を奪う（Harp & Mayer 1998）ので、
足すのは「その形そのものの色と表情」だけにし、背景・小物・模様は足さない。
"""
import re, sys

def c(cls, cx, cy, r): return f'<circle class="{cls}" cx="{cx}" cy="{cy}" r="{r}"/>'
def p(cls, d): return f'<path class="{cls}" d="{d}"/>'
def r(cls, x, y, w, h, rx=0): return f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}"' + (f' rx="{rx}"' if rx else '') + '/>'

def face(cx, cy, rr, hair=True):
    """ゆるくかわいい顔：大きな丸い頭に、低めに離れた点の目・小さな口・横長のほっぺ。前髪は小さくやわらかく"""
    s = c('tk-skin', cx, cy, rr)
    if hair:
        s += p('tk-hair', f'M{cx-rr*.92},{cy-rr*.25} C{cx-rr*.95},{cy-rr*1.2} {cx+rr*.95},{cy-rr*1.2} {cx+rr*.92},{cy-rr*.25} '
                          f'C{cx+rr*.55},{cy-rr*.62} {cx+rr*.15},{cy-rr*.5} {cx},{cy-rr*.68} C{cx-rr*.2},{cy-rr*.48} {cx-rr*.6},{cy-rr*.6} {cx-rr*.92},{cy-rr*.25} Z')
    e, ey, er = rr * .42, cy + rr * .22, max(.9, rr * .095)
    s += c('tk-ink', cx - e, ey, er) + c('tk-ink', cx + e, ey, er)
    s += f'<ellipse class="tk-blush" cx="{cx-rr*.62:.1f}" cy="{cy+rr*.5:.1f}" rx="{rr*.2:.1f}" ry="{rr*.12:.1f}"/><ellipse class="tk-blush" cx="{cx+rr*.62:.1f}" cy="{cy+rr*.5:.1f}" rx="{rr*.2:.1f}" ry="{rr*.12:.1f}"/>'
    s += p('tk-line', f'M{cx-rr*.12:.1f},{cy+rr*.42:.1f} Q{cx},{cy+rr*.55:.1f} {cx+rr*.12:.1f},{cy+rr*.42:.1f}')
    return s

def stripes():
    # 店の日よけ：役の色と紙の色の縞
    s = ''
    for k in range(6):
        t0, t1 = 15 + 5.67 * k, 15 + 5.67 * (k + 1)
        b0, b1 = 9.5 + 7.5 * k, 9.5 + 7.5 * (k + 1)
        s += p('tk-c n-awning' if k % 2 == 0 else 'tk-paper', f'M{t0:.1f},9.4 H{t1:.1f} L{b1:.1f},24.8 H{b0:.1f} Z')
    s += p('tk-c n-awning', 'M8.5,26 q3.9,5 7.8,0 q3.9,5 7.8,0 q3.9,5 7.8,0 q3.9,5 7.8,0 q3.9,5 7.8,0 q3.9,5 7.8,0 Z')
    return s

def staff(cx, base, shirt, cap=False):
    """建物の前に立つ小さな人（店員・作業員）。足元を建物の床の線より下に置き、壁に貼り付けず手前に立たせる（講評12回目）。建物は人の約2.5倍の高さ。お店と倉庫も「人がいる場所」に見せる（講評10回目）"""
    hy = base - 15.6
    # 紙の色の縁取り：建物の線と人の線を離し、人が壁に貼り付いて見えないようにする（講評11回目）
    s = (p('tk-halo', f'M{cx-5.4},{base-5} C{cx-5.8},{base-11} {cx-3.4},{base-13.2} {cx},{base-13.2} C{cx+3.4},{base-13.2} {cx+5.8},{base-11} {cx+5.4},{base-5} Z')
         + c('tk-halo', cx, hy, 5)
         + f'<rect class="tk-pants" x="{cx-3}" y="{base-5.4}" width="6" height="5.4" rx="1"/>'
         + p(f'tk-staff {shirt}', f'M{cx-4.4},{base-4.6} C{cx-4.6},{base-10.6} {cx-2.6},{base-12.2} {cx},{base-12.2} C{cx+2.6},{base-12.2} {cx+4.6},{base-10.6} {cx+4.4},{base-4.6} Z')
         + c('tk-skin', cx, hy, 3.7))
    s += (p('tk-cap', f'M{cx-3.9},{hy-.6} C{cx-3.9},{hy-4.8} {cx+3.9},{hy-4.8} {cx+3.9},{hy-.6} Z M{cx+1.8},{hy-1.6} C{cx+4.4},{hy-1.8} {cx+6.6},{hy-1.2} {cx+6.8},{hy-.2} H{cx+1.8} Z') if cap
          else p('tk-hair', f'M{cx-3.8},{hy-.4} C{cx-4},{hy-4.9} {cx+4},{hy-4.9} {cx+3.8},{hy-.4} C{cx+2},{hy-2} {cx-1.4},{hy-2.4} {cx-3.8},{hy-.4} Z'))
    s += c('tk-ink', cx - 1.3, hy + .6, .55) + c('tk-ink', cx + 1.3, hy + .6, .55)
    s += p('tk-line', f'M{cx-4.4},{base-4.6} C{cx-4.6},{base-10.6} {cx-2.6},{base-12.2} {cx},{base-12.2} C{cx+2.6},{base-12.2} {cx+4.6},{base-10.6} {cx+4.4},{base-4.6}')
    s += f'<circle class="tk-line" cx="{cx}" cy="{hy}" r="3.7"/>'
    # 1.4 倍にして人物との大きさの差を詰める。g で包むと CSS の「.tk > 」が効かないので、部品ごとに変形を付ける
    t = f'translate({cx} {base}) scale(1.4) translate({-cx} {-base})'
    return re.sub(r'<(path|rect|circle|ellipse) ', lambda m: f'<{m.group(1)} transform="{t}" ', s)

# 人の外形は2頭身（大きな頭に小さな体）。人の形であることは変わらない
OUTLINE = {
    # 人は2.3頭身。胴・腕・脚があり、立っている人に見える（講評：頭と半円の胴だけではアバターの記号に見える）
    # 人は約2.6頭身。腕は肩・肘・手首で曲がり、手はミトン、脚は先が細く靴を履く（棒の手足はアイコンに見える：講評13回目）
    'person': '<path d="M25.8,44 L25.4,57.4 H30.4 L31,44 Z M33,44 L33.6,57.4 H38.6 L38.2,44 Z"/><path d="M22.4,61 C22.4,58.2 24,57.2 26.2,57.2 H30.8 V61 Z M41.6,61 C41.6,58.2 40,57.2 37.8,57.2 H33.2 V61 Z"/><path d="M23.2,29.8 C19.4,31.8 16.8,35.4 16.4,39.6 C16.2,42 17.6,43.8 19.8,44.8 L21.8,41.6 C20.8,41 20.4,40.2 20.6,39.2 C21,36.8 22.6,34.8 24.6,33.6 Z M40.8,29.8 C44.6,31.8 47.2,35.4 47.6,39.6 C47.8,42 46.4,43.8 44.2,44.8 L42.2,41.6 C43.2,41 43.6,40.2 43.4,39.2 C43,36.8 41.4,34.8 39.4,33.6 Z"/><circle cx="20.8" cy="44.6" r="3"/><circle cx="43.2" cy="44.6" r="3"/><path d="M22.2,45.2 C21.6,34.6 24.8,28.2 32,28.2 C39.2,28.2 42.4,34.6 41.8,45.2 Z"/><circle cx="32" cy="15.6" r="11.8"/><path d="M20.2,15.2 C19.6,6.2 24.8,2.4 32.4,2.4 C39.6,2.4 44.6,6.6 43.8,15 C42.4,12.4 40.6,10.4 37.6,9.6 C34.6,11.2 29.2,11.6 24.6,10 C22.6,11.2 21.2,13 20.2,15.2 Z"/>',
    'people': '<path d="M36,61 C36,45 58,45 58,61 Z"/><circle cx="45" cy="30" r="10.2"/><path d="M7,61 C7,41 35,41 35,61 Z"/><circle cx="21" cy="26" r="12.4"/>',
}

TK = {
    'person': p('tk-pants', 'M25.8,44 L25.4,57.4 H30.4 L31,44 Z M33,44 L33.6,57.4 H38.6 L38.2,44 Z') + p('tk-shoe', 'M22.4,61 C22.4,58.2 24,57.2 26.2,57.2 H30.8 V61 Z M41.6,61 C41.6,58.2 40,57.2 37.8,57.2 H33.2 V61 Z')
              + p('tk-c n-shirt', 'M23.2,29.8 C19.4,31.8 16.8,35.4 16.4,39.6 C16.2,42 17.6,43.8 19.8,44.8 L21.8,41.6 C20.8,41 20.4,40.2 20.6,39.2 C21,36.8 22.6,34.8 24.6,33.6 Z M40.8,29.8 C44.6,31.8 47.2,35.4 47.6,39.6 C47.8,42 46.4,43.8 44.2,44.8 L42.2,41.6 C43.2,41 43.6,40.2 43.4,39.2 C43,36.8 41.4,34.8 39.4,33.6 Z')
              + p('tk-c n-shirt', 'M22.2,45.2 C21.6,34.6 24.8,28.2 32,28.2 C39.2,28.2 42.4,34.6 41.8,45.2 Z')
              + p('tk-line', 'M32,30 V44.4 M27.6,44.6 H36.4')
              + c('tk-skin', 20.8, 44.6, 2.2) + c('tk-skin', 43.2, 44.6, 2.2) + face(32, 15.6, 11, hair=False)
              + p('tk-hair', 'M20.2,15.2 C19.6,6.2 24.8,2.4 32.4,2.4 C39.6,2.4 44.6,6.6 43.8,15 C42.4,12.4 40.6,10.4 37.6,9.6 C34.6,11.2 29.2,11.6 24.6,10 C22.6,11.2 21.2,13 20.2,15.2 Z'),
    'people': p('tk-c-mid n-shirt2', 'M37.5,59.6 C38,47.5 56,47.5 56.5,59.6 Z') + face(45, 30, 8.8)
              + p('tk-c n-shirt', 'M8.5,59.6 C9,44 33,44 33.5,59.6 Z') + face(21, 26, 11),
    'shop': r('tk-wall', 13.4, 27.4, 37.2, 29.2) + r('tk-glass', 16, 31, 8, 8, 1) + r('tk-glass', 40, 31, 8, 8, 1)
            + r('tk-wood', 28.2, 41.2, 7.6, 15.8) + stripes() + staff(50, 60.4, 'tk-shirt-green'),
    'warehouse': p('tk-wall2', 'M8,27.4 L32,10.6 L56,27.4 V56.6 H8 Z') + p('tk-c n-roof', 'M7.4,25 L32,8.6 L56.6,25 V29.4 L32,13.2 L7.4,29.4 Z')
                 + r('tk-metal', 19.2, 37.2, 25.6, 19.6) + c('tk-glass', 32, 22.5, 3.2) + staff(55, 60.4, 'tk-shirt-orange', cap=True),
    'office': r('tk-wall3', 15.4, 9.4, 33.2, 47.2) + ''.join(r('tk-glass', x, y, 7, 6, 1) for x in (21.5, 35.5) for y in (13, 23, 33))
              + r('tk-c n-door', 28.6, 48.6, 6.8, 8.4),
    'doc': p('tk-paper', 'M15.4,7.4 H39.4 L50.6,18.6 V56.6 H15.4 Z') + p('tk-fold', 'M40,6.6 V18 H51.4 Z') + c('tk-c-soft', 42, 49, 4.5),
    'db': p('tk-sky', 'M11.4,15 V50 C11.4,58.4 52.6,58.4 52.6,50 V15 Z') + p('tk-c-soft', 'M11.4,14 C11.4,22.6 52.6,22.6 52.6,14 C52.6,5.6 11.4,5.6 11.4,14 Z'),
    'money': c('tk-gold', 32, 32, 23.6) + c('tk-rim', 32, 32, 18.5),
    'key': c('tk-gold', 20, 32, 10.6),
    'clock': c('tk-paper', 32, 32, 24.6) + ''.join(c('tk-ink', x, y, 1.4) for x, y in ((32, 10.5), (53.5, 32), (32, 53.5), (10.5, 32))),
    'calendar': r('tk-paper', 9.4, 25.6, 45.2, 31) + r('tk-c n-awning', 9.4, 13.4, 45.2, 11.2, 2.5),
    'phone': r('tk-screen', 21, 9, 22, 38, 2) + p('tk-glare', 'M24,13 L31,13 L24,22 Z'),
    'computer': r('tk-screen', 9.4, 13.4, 45.2, 27.2, 1.5) + p('tk-glare', 'M13,17 L24,17 L13,28 Z') + p('tk-metal', 'M27.4,56 L29.4,44.6 H34.6 L36.6,56 Z'),
    'server': r('tk-metal', 11.4, 9.4, 41.2, 19.2, 2) + r('tk-metal', 11.4, 35.4, 41.2, 19.2, 2) + c('tk-led', 20, 19, 2) + c('tk-led', 20, 45, 2),
    'cloud': '<path class="tk-sky" transform="translate(32 35) scale(.9) translate(-32 -35)" d="M18,50 H48 C59,50 61,34 50,31 C50,19 35,15 31,24 C26,17 14,20 16,31 C5,33 6,50 18,50 Z"/>'
             + p('tk-glare', 'M20,36 C20,30 25,27 29,29'),
    'shield': '<path class="tk-c-soft" transform="translate(32 32) scale(.88) translate(-32 -32)" d="M32,5 L54,13 V30 C54,46 44,54 32,59 C20,54 10,46 10,30 V13 Z"/>',
    'lock': r('tk-gold', 13.6, 29.6, 36.8, 26.8, 3),
    'box': p('tk-card', 'M9.6,21.6 L31,32.4 V57.6 L9.6,47 Z') + p('tk-card-dark', 'M33,32.4 L54.4,21.6 V47 L33,57.6 Z')
           + p('tk-card-light', 'M10.6,19.8 L32,9.4 L53.4,19.8 L32,30.4 Z') + p('tk-tape', 'M21,14.4 L42.6,25.2'),
    'mail': r('tk-paper', 7.4, 15.4, 49.2, 33.2, 2) + p('tk-fold', 'M8.6,16.4 L32,34.6 L55.4,16.4 Z') + r('tk-c n-awning', 45, 20, 8, 9, 1),
    'chat': p('tk-c-soft', 'M9.6,11.6 H54.4 V40.4 H27.4 L17.6,50.2 V40.4 H9.6 Z'),
    'door': r('tk-wood', 17.6, 7.6, 28.8, 48.8, 1.5) + r('tk-wood-dark', 21, 12, 22, 16, 1) + r('tk-wood-dark', 21, 33, 22, 18, 1) + c('tk-gold', 40, 32, 2.2),
    'warning': p('tk-yellow', 'M32,9.4 L57.2,54.6 H6.8 Z'),
    'gear': c('tk-metal', 32, 33, 20),
    'agent': r('tk-sky', 13.6, 19.6, 36.8, 30.8, 7) + c('tk-blush', 19.5, 41, 2.6) + c('tk-blush', 44.5, 41, 2.6) + c('tk-c n-awning', 32, 7, 3.2),
    'decision': p('tk-c-soft', 'M32,7.4 L56.6,32 L32,56.6 L7.4,32 Z'),
}

CSS = r"""
  /* ===== 記号の図の絵本タッチ（scripts/touch_parts.py が作る） =====
     形の部品の中に色の細部（.tk）を足し、線を少し揺らし、足元に役の色の色だまりを置く。
     細部の色は形ごとに決まっている（肌・髪・木・段ボール）。役の色（--c）は use の色クラスから来る */
  /* 色クラスのない形・.ext の形は、その物の自然な色（日よけは赤、屋根は赤茶、服は緑）で塗る。役の色は主役・良い・悪い・補足だけ */
  svg.fig use.hero { --c: var(--hero); --c-bg: var(--hero-bg); } svg.fig use.good { --c: var(--good); --c-bg: var(--good-bg); }
  svg.fig use.bad { --c: var(--bad); --c-bg: var(--bad-bg); } svg.fig use.supp { --c: var(--supp); --c-bg: var(--supp-bg); }
  /* symbol の中は use の影の木に写されるので、素のクラス名で書く（祖先の選択子は効かない） */
  .tk > * { stroke: none; stroke-dasharray: none; }
  .tk-skin { fill: #fde4cf; } .tk-hair { fill: #6b4a36; } .tk-shoe { fill: #5a4636; } .tk-ink { fill: #3a2e26; } .tk-blush { fill: #f5a0a0; opacity: .75; }
  .tk > .tk-line { fill: none; stroke: #3a2e26; stroke-width: 1.2; stroke-linecap: round; }
  .tk > .tk-line-paper { fill: none; stroke: #fffaf0; stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; opacity: .85; }
  .tk-c, .tk-c-mid, .tk-c-soft { fill: var(--c, var(--n, #9aa7b4)); } .tk-c-mid { opacity: .6; } .tk-c-soft { opacity: .22; }
  .n-shirt { --n: #8cc79a; } .n-shirt2 { --n: #f2b872; } .n-awning { --n: #ee9a90; } .n-roof { --n: #cf8672; } .n-door { --n: #c48d5c; }
  /* 色はパステル寄りに：役の色も白を混ぜてやわらかくする（線の色は役の色のまま） */
  .tk-c.n-shirt, .tk-c-mid.n-shirt2, .tk-c.n-awning, .tk-c.n-roof { fill: color-mix(in srgb, var(--c, var(--n)) 72%, #fff); }
  .tk-halo { fill: #fffaf0; }
  .tk-shirt-green { fill: #9cc8a2; } .tk-shirt-orange { fill: #f0b46a; } .tk-cap { fill: #e39b3a; }
  .tk > .tk-line { fill: none; }
  .tk-paper { fill: #fffaf0; } .tk-pants { fill: #6a6470; } .tk-fold { fill: #efe3cc; } .tk-wall { fill: #f6e7cf; } .tk-wall2 { fill: #ecdfc8; } .tk-wall3 { fill: #e6ebf0; }
  .tk-glass { fill: #cfe3f0; } .tk-sky { fill: #e4eef8; } .tk-screen { fill: #cfe6f5; } .tk-glare { fill: #ffffff; opacity: .7; }
  .tk-wood { fill: #cfab84; } .tk-wood-dark { fill: #b89068; } .tk-metal { fill: #d3d9df; } .tk-led { fill: #5fb35f; }
  .tk-gold { fill: #f1cf6a; } .tk > .tk-rim { fill: none; stroke: #d7a93a; stroke-width: 1.6; } .tk-yellow { fill: #f6cf55; }
  .tk-card { fill: #dcae74; } .tk-card-dark { fill: #c8945c; } .tk-card-light { fill: #eac690; } .tk > .tk-tape { fill: none; stroke: #f3e3c2; stroke-width: 3.2; }
  /* 手描きの揺れ（記号の図だけ。絵本モードのページは自前の線を使う） */
  /* 矢印には掛けない（細い線は揺らすと途切れる） */
  section.page:not([data-illust]) svg.fig use[href^="#s-"] { filter: url(#tk-rough); }
  /* 足元の色だまり（スクリプトが .node の形の下に置く） */
  svg.fig .tk-ground ellipse { fill: var(--c-bg); opacity: .9; filter: url(#tk-soft); }
  .minimap .tk-ground { display: none; }
  @media print { svg.fig use[href^="#s-"] { filter: none !important; } }
"""

DEFS = """    <filter id="tk-rough" filterUnits="userSpaceOnUse" x="-100" y="-100" width="1200" height="1200"><feTurbulence type="fractalNoise" baseFrequency="0.03" numOctaves="2" seed="11" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="1.3" xChannelSelector="R" yChannelSelector="G"/></filter>
    <filter id="tk-soft" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="1.6"/></filter>
"""

JS = r"""
  // ---- 記号の図の絵本タッチ：形の足元（人物の絵 il- も含む）に、役の色の色だまりを置く（絵本モードのページと、表紙の絵には置かない） ----
  document.querySelectorAll('section.page:not([data-illust]) svg.fig').forEach(svg => {
    if (svg.querySelector(':scope > .tk-ground, :scope > .tk-spot')) return;
    const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    g.setAttribute('class', 'tk-ground'); g.setAttribute('aria-hidden', 'true');
    const spot = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    spot.setAttribute('class', 'tk-spot'); spot.setAttribute('aria-hidden', 'true');
    svg.querySelectorAll('.node > use[href^="#s-"], .node > use[href^="#il-"]').forEach(u => {
      const x = +u.getAttribute('x') || 0, y = +u.getAttribute('y') || 0, w = +u.getAttribute('width') || 0, h = +u.getAttribute('height') || 0;
      if (!w || !h) return;
      const e = document.createElementNS('http://www.w3.org/2000/svg', 'ellipse');
      e.setAttribute('cx', x + w / 2); e.setAttribute('cy', y + h * .93); e.setAttribute('rx', w * (/#(s-person|il-)/.test(u.getAttribute('href')) ? .3 : .46)); e.setAttribute('ry', h * .09);  // 人の影は体の幅に合わせて小さく
      const role = ['hero', 'good', 'bad', 'supp'].find(k => u.classList.contains(k));
      e.style.setProperty('--c-bg', 'rgba(190, 160, 110, .30)');  // 影は役によらず同じ色（講評：地面の色が部品ごとに違う）
      if (u.closest('.node')?.classList.contains('dim')) e.style.opacity = '.35';
      g.appendChild(e);
      // 主役（.em）の背中に淡い光の円を敷く（色を塗り替えずに強調する）
      if (u.closest('.node')?.classList.contains('em')) {
        const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        c.setAttribute('cx', x + w / 2); c.setAttribute('cy', y + h / 2); c.setAttribute('r', Math.max(w, h) * .62);
        spot.appendChild(c);
      }
    });
    if (spot.childNodes.length) svg.insertBefore(spot, svg.querySelector(':scope > :not(title, desc, defs)'));
    if (g.childNodes.length) svg.insertBefore(g, svg.querySelector(':scope > :not(title, desc, defs)'));
  });
"""

def put(s, b, e, content, anchor):
    block = f'{b}\n{content.rstrip()}\n{e}'
    if b in s:
        return re.sub(re.escape(b) + '.*?' + re.escape(e), lambda m: block, s, flags=re.S)
    i = s.index(anchor)
    return s[:i] + block + '\n' + s[i:]

def symbols(s):
    def one(m):
        name, inner = m.group(1), m.group(3)
        inner = inner.split('<g class="tk">')[0]   # 作り直すときは前の細部を捨てる
        if name not in TK:
            return m.group(0)
        inner = OUTLINE.get(name, inner)
        lns = ''.join(re.findall(r'<[^>]*class="ln"[^>]*/>', inner))
        return f'<symbol id="s-{name}"{m.group(2)}>{inner}<g class="tk">{TK[name]}</g>{lns}</symbol>'
    return re.sub(r'<symbol id="s-([a-z]+)"([^>]*)>(.*?)</symbol>', one, s, flags=re.S)

if __name__ == '__main__':
    path = sys.argv[1]
    s = open(path).read()
    s = symbols(s)
    s = s.replace("- 64×64 の枠に、線だけで描く。外形は use の塗り（既定は背景色）で塗られ、.ln の細部は塗らない\n      - 色は use 側の色クラスで決まる。symbol の中に色を書かない",
                  "- 64×64 の枠に描く。外形は use の塗り（既定は背景色）で塗られ、.ln の細部は塗らない\n      - 外形の線の色は use 側の色クラスで決まる。中の色の細部（<g class=\"tk\">）は scripts/touch_parts.py が足す（手で書かない）")
    s = put(s, '/* touch:css:begin */', '/* touch:css:end */', CSS, '/* book:css:begin */')
    s = put(s, '<!-- touch:defs:begin -->', '<!-- touch:defs:end -->', DEFS, '<!-- illust:defs:begin -->')
    s = put(s, '/* touch:js:begin */', '/* touch:js:end */', JS, '/* book:js:begin */')
    open(path, 'w').write(s)
    print('ok', path)
