#!/usr/bin/env python3
"""examples/ の絵本を、今の template.html の体裁・部品・スクリプトに写し直す（中身の <main> と題名・用語・想定読者は残す）。
使い方: python3 scripts/sync_examples.py  （ehon-diagram/ で実行）
"""
import re, subprocess

def splice(path):
    tpl = open('template.html').read(); src = open(path).read()
    main = src[src.index('<main id="book">'):src.index('</main>') + 7]
    out = tpl[:tpl.index('<main id="book">')] + main + tpl[tpl.index('</main>') + 7:]
    out = re.sub(r'<title>.*?</title>', lambda m: re.search(r'<title>.*?</title>', src).group(0), out, count=1)
    out = re.sub(r'<meta name="ehon-terms" content="[^"]*">', lambda m: re.search(r'<meta name="ehon-terms" content="[^"]*">', src).group(0), out, count=1)
    out = re.sub(r'<span class="reader">.*?</span>', lambda m: re.search(r'<span class="reader">.*?</span>', src).group(0), out, count=1)
    open(path, 'w').write(out)
    print('ok', path)

splice('examples/order-relay.html')
splice('examples/order-relay-split/book.html')
subprocess.run(['python3', 'scripts/build_example_illust.py'], check=True)
# 書体を埋め込む（ネットワークか fonttools がなければ埋め込まずに進む）
for f in ('examples/order-relay.html', 'examples/order-relay-illust.html', 'examples/order-relay-split/book.html'):
    subprocess.run(['python3', 'scripts/embed_fonts.py', f], check=True)
