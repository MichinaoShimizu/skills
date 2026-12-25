#!/usr/bin/env python3
"""絵本のフォントを、その絵本で使う文字だけに絞って HTML に埋め込む（1ファイルのまま、どの端末でも同じ字形で出る）。

使い方: python3 scripts/embed_fonts.py book.html
  - フォントは SIL Open Font License 1.1 の Zen Maru Gothic（丸ゴシック。本文・見出し）と Klee One（硬筆の手書き風。絵の中の札・ノンブル）。
  - 初回は Google Fonts のリポジトリ（raw.githubusercontent.com）から ~/.cache/ehon-fonts に取ってくる。
  - fonttools と brotli が要る（pip install fonttools brotli）。どちらかが使えないときは何も変えずに終わる。
    埋め込まなくても、テンプレートは端末にある丸ゴシック・教科書体で表示する。
  - 何度実行してもよい。前に埋め込んだフォントは置き換える。
"""
import base64, io, os, re, sys, urllib.request

FONTS = [
    # (CSS の名前, 太さ, Google Fonts のパス)
    ('Ehon Maru', 500, 'ofl/zenmarugothic/ZenMaruGothic-Medium.ttf'),
    ('Ehon Maru', 700, 'ofl/zenmarugothic/ZenMaruGothic-Bold.ttf'),
    ('Ehon Maru', 900, 'ofl/zenmarugothic/ZenMaruGothic-Black.ttf'),
    ('Ehon Hand', 600, 'ofl/kleeone/KleeOne-SemiBold.ttf'),
]
BASE = 'https://raw.githubusercontent.com/google/fonts/main/'
CACHE = os.path.expanduser(os.environ.get('EHON_FONT_CACHE', '~/.cache/ehon-fonts'))
BEGIN, END = '<style id="ehon-fonts">', '</style><!-- /ehon-fonts -->'

def keep_fonts(old, new):
    """作り直した HTML（new）に、前の HTML（old）に埋め込んであった書体を写す。埋め込めない環境で書体を消さないため。"""
    m = re.search(re.escape(BEGIN) + '.*?' + re.escape(END), old, flags=re.S)
    if not m or BEGIN in new:
        return new
    return new.replace('</head>', m.group(0) + '\n</head>', 1)

def fetch(path):
    os.makedirs(CACHE, exist_ok=True)
    dst = os.path.join(CACHE, os.path.basename(path))
    if not os.path.exists(dst) or os.path.getsize(dst) < 100000:
        with urllib.request.urlopen(BASE + path, timeout=60) as r, open(dst, 'wb') as f:
            f.write(r.read())
    return dst

def chars_of(html):
    # 本文・図の文字に加えて、スクリプトが作る文字（おしまい、ノンブルなど）も HTML の中にあるので、ファイル全体の文字を使う
    text = re.sub(re.escape(BEGIN) + '.*?' + re.escape(END), '', html, flags=re.S)
    cs = set(text) | set(chr(c) for c in range(0x20, 0x7f)) | set('　、。・「」『』（）—…ー〜？！：；0123456789')
    return ''.join(sorted(c for c in cs if c >= ' '))

def hand_chars_of(html):
    # 手書き風の書体は、絵の中の札・看板・流れのラベル・掲示板の行・ノンブル・「おしまい」にしか使わないので、その文字だけにする
    parts = re.findall(r'<text class="(?:narr|sign|flowlabel|board)[^"]*"[^>]*>([^<]*)</text>', html)
    return ''.join(sorted(set(''.join(parts)) | set('0123456789— おしまい')))

def main(path):
    try:
        from fontTools import subset
        import brotli  # noqa: F401  woff2 に要る
    except ImportError:
        print('fonttools / brotli がないので埋め込まない（pip install fonttools brotli）。前に埋め込んだ書体があればそのまま残る')
        return 0
    html = open(path, encoding='utf-8').read()
    text = chars_of(html)
    faces, total = [], 0
    hand = hand_chars_of(html)
    for name, weight, src in FONTS:
        try:
            ttf = fetch(src)
        except Exception as e:  # ネットワークがないときは埋め込まない
            print(f'{os.path.basename(src)} を取得できない（{e}）。新しく埋め込まずに終わる（前に埋め込んだ書体があればそのまま残る）')
            return 0
        opts = subset.Options(); opts.flavor = 'woff2'; opts.layout_features = ['palt', 'kern', 'vert', 'liga']; opts.name_IDs = ['*']
        opts.notdef_outline = True; opts.hinting = False
        font = subset.load_font(ttf, opts)
        sub = subset.Subsetter(opts); sub.populate(text=hand if name == 'Ehon Hand' else text); sub.subset(font)
        buf = io.BytesIO(); subset.save_font(font, buf, opts)
        data = buf.getvalue(); total += len(data)
        faces.append(f'@font-face {{ font-family: "{name}"; font-weight: {weight}; font-display: block; '
                     f'src: url(data:font/woff2;base64,{base64.b64encode(data).decode()}) format("woff2"); }}')
    lic = ('/* Zen Maru Gothic: Copyright 2021 The Zen Maru Gothic Project Authors. Klee One: Copyright 2020 The Klee Project Authors. '
           'Both licensed under the SIL Open Font License 1.1 (https://openfontlicense.org). Subset for this book. */')
    block = BEGIN + lic + '\n' + '\n'.join(faces) + END
    if BEGIN in html:
        html = re.sub(re.escape(BEGIN) + '.*?' + re.escape(END), lambda m: block, html, flags=re.S)
    else:
        html = html.replace('</head>', block + '\n</head>', 1)
    open(path, 'w', encoding='utf-8').write(html)
    print(f'埋め込んだ: {len(text)} 字・{len(FONTS)} 書体・{total // 1024} KB → {path}')
    return 0

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    sys.exit(main(sys.argv[1]))
