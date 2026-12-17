#!/usr/bin/env python3
"""ehon-diagram 分業モード：コピーライターの copy.md を、イラストレーターの figures.html に差し込む。

使い方:
  python3 merge_copy.py figures.html copy.md book.html

差し込む先（copy.md の書式は roles/copywriter.md が正本）:
  想定読者 → .reader / 見出し → h2 / キャプション → .caption / 注 → .note /
  補足（原文外） → .note.supp / 札 → text.narr / 省いたこと → .omitted / 詳しくは → .more
「図の中の言葉の直し」は当てない（枠に収まるかを編集者が確かめて、手で当てる）。
ページは順に対応させる（copy.md の ## p1 … と section.page の順）。
終了コード: 差し込めたら 0、copy.md と figures.html が食い違えば 1、読めなければ 2。
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

NONE = {"なし", "-", "—", ""}


def fields(body: str) -> dict:
    return {k.strip(): v.strip() for k, v in re.findall(r"^- ([^:：\n]+)[:：]\s*(.*)$", body, re.M)}


def block(text: str, head: str) -> str:
    m = re.search(rf"^## {re.escape(head)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def main():
    if len(sys.argv) != 4:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        sys.exit(2)
    try:
        book = Path(sys.argv[1]).read_text(encoding="utf-8")
        copy = Path(sys.argv[2]).read_text(encoding="utf-8")
    except OSError as ex:
        print(f"読めません: {ex}", file=sys.stderr)
        sys.exit(2)
    e = html.escape
    problems = []

    pages = {m.group(1): fields(m.group(2))
             for m in re.finditer(r"^## (p\d+)\s*$(.*?)(?=^## |\Z)", copy, re.M | re.S)}
    last = fields(block(copy, "最後のページ"))
    head = fields(copy.split("\n## ", 1)[0])

    if head.get("想定読者"):
        book, n = re.subn(r'(<span class="reader">)[^<]*', lambda m: m.group(1) + "想定読者: " + e(head["想定読者"]), book, count=1)
        if not n:
            problems.append("figures.html に .reader がない")

    # 注釈の中の <section class="page"> を数えないよう、コメントの外だけを置き換える
    parts = re.split(r"(<!--.*?-->)", book, flags=re.S)
    secs_total = sum(len(re.findall(r'<section class="page"', p)) for i, p in enumerate(parts) if i % 2 == 0)
    if secs_total != len(pages):
        problems.append(f"ページ数が違う（copy.md {len(pages)}・figures.html {secs_total}）")

    idx = 0

    def fill(m):
        nonlocal idx
        idx += 1
        s, key = m.group(0), f"p{idx}"
        p = pages.get(key)
        if p is None:
            return s
        if p.get("見出し", "") not in NONE:
            s = re.sub(r"<h2>.*?</h2>", lambda _: f"<h2>{e(p['見出し'])}</h2>", s, count=1, flags=re.S)
        s = re.sub(r'\s*<p class="note[^"]*">.*?</p>', "", s, flags=re.S)  # 仮の注を消してから入れ直す
        cap = f'<p class="caption">{e(p.get("キャプション", ""))}</p>'
        if p.get("注", "なし") not in NONE:
            cap += f'\n    <p class="note">{e(p["注"])}</p>'
        if p.get("補足（原文外）", "なし") not in NONE:
            cap += f'\n    <p class="note supp">{e(p["補足（原文外）"])}</p>'
        if re.search(r'<(p|ul) class="caption">', s):
            s = re.sub(r'<(p|ul) class="caption">.*?</\1>', lambda _: cap, s, count=1, flags=re.S)
        else:
            s = re.sub(r'(</svg>)(\s*)(?=</section>|<ul|<p)', lambda mm: mm.group(1) + "\n    " + cap + mm.group(2), s, count=1)
        if p.get("札", "なし") not in NONE:
            for n, t in re.findall(r"(\d+)\.\s*([^/]+?)\s*(?=/|$)", p["札"]):
                s, k = re.subn(rf'(<text class="narr" data-n="{n}"[^>]*>)[^<]*', lambda mm: mm.group(1) + e(t), s)
                if not k:
                    problems.append(f"{key}: 札 {n} を置く text.narr がない")
        if idx == len(pages):
            if last.get("省いたこと"):
                om = "".join(f"<li>{e(x.strip())}</li>" for x in last["省いたこと"].split(" / "))
                s, k = re.subn(r'<ul class="omitted">.*?</ul>', lambda _: f'<ul class="omitted">{om}</ul>', s, flags=re.S)
                if not k:
                    s = s.replace("</section>", f'  <ul class="omitted">{om}</ul>\n  </section>')
            if last.get("詳しくは", "なし") not in NONE:
                s = re.sub(r'\s*<p class="more">.*?</p>', "", s, flags=re.S)
                s = s.replace("</section>", f'  <p class="more">{e(last["詳しくは"])}</p>\n  </section>')
        return s

    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r'<section class="page".*?</section>', fill, parts[i], flags=re.S)
    book = "".join(parts)
    if "（仮）" in re.sub(r"<!--.*?-->", "", book, flags=re.S):
        problems.append("仮の文（（仮））が残っている")

    Path(sys.argv[3]).write_text(book, encoding="utf-8")
    for line in problems:
        print(f"[エラー] {line}")
    print(f"{sys.argv[3]} に書き出した（{len(pages)}ページ）")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
