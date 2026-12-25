#!/usr/bin/env python3
"""原文と派生物（要約・図解・書き直しなど）を照らす前に、見落としやすい所を機械で書き出す。

使い方: python3 extract.py <原文> <派生物>
  - 読めるのはテキスト・Markdown・HTML（HTML はタグ・スクリプト・スタイルを除いて読む）。
  - 出すのは確かめる候補で、誤りの判定ではない。漢数字（三割）、2 つに分かれた数（3万5千）、言い換えた数（3%→100件に3件）の対応は見ない。
  - 全角・半角はそろえて出す。引用するときは、行番号の場所から元の字のまま写す。
  - 終了コード: 候補の有無によらず 0。読めなければ 2。
"""
import argparse
import decimal
import html.parser
import pathlib
import re
import sys
import unicodedata

UNITS = (r"%|パーセント|ポイント|年度|年|[かヶカケ]月|月|週間|週|営業日|日間|日|時間|時|分|秒|件|人|名|社|回|倍|割|円|個|本|冊|台|枚|"
         r"ページ|字|行|歳|ms|KB|MB|GB|TB|kg|km|cm|mm")
NUMBER = re.compile(rf"(?<![A-Za-z0-9_])((?:\d{{1,3}}(?:,\d{{3}})+(?!\d)|\d+)(?:\.\d+)*)\s*([千万億](?!\d))?\s*({UNITS})?")
SCALE = {"千": 10**3, "万": 10**4, "億": 10**8}
SCOPE = re.compile(
    r"だけ|のみ|に限|限り|限定|場合|とき|際は|必ず|しなければ|てはならない|ない|ません|せず|禁止|不可|以外|除[くきい]|かつ|または|もしくは|"
    r"いずれか|すべて|全て|以上|以下|未満|超え|超える|以内|まで|ただし|対象外|必要なら|必要に応じ|原則|例外|可能性|おそれ|とは限ら|推定|"
    r"\b(?:only|unless|must|not|never|except|if|when|at least|at most|up to|may|might|should|all|any)\b", re.I)


class Text(html.parser.HTMLParser):
    """画面に出る文字だけを、ブロックごとに改行して集める。"""
    INLINE = {"a", "b", "strong", "em", "i", "span", "code", "tspan", "small", "sub", "sup", "ruby", "mark", "u"}

    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag not in self.INLINE:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag not in self.INLINE:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(re.sub(r"\s+", " ", data))


def sentences(path):
    """(行番号, 文) を返す。HTML の行番号は、取り出した文字の中での順番。"""
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".html", ".htm"):
        parser = Text()
        parser.feed(text)
        text = "\n".join(l for l in "".join(parser.parts).splitlines() if l.strip())
    out = []
    for no, line in enumerate(text.splitlines(), 1):
        for s in re.split(r"(?<=[。！？])|(?<=[^\d][.!?])\s+", line):
            if s.strip():
                out.append((no, unicodedata.normalize("NFKC", s.strip())))
    return out


def numbers(sents):
    """数値（単位つき）→ 最初に出る (行番号, 文)"""
    found = {}
    for no, s in sents:
        body = re.sub(r"^(?:#+\s*)?(?:[-*]\s+)?\d+[.)]\s+", "", s)  # 箇条書きの番号は数値に数えない
        for m in NUMBER.finditer(body):
            value = m.group(1).replace(",", "")
            if m.group(2) and value.count(".") < 2:  # 5千円 と 5,000円 を同じ数にそろえる
                value = format((decimal.Decimal(value) * SCALE[m.group(2)]).normalize(), "f")
            found.setdefault(value + (m.group(3) or ""), (no, s))
    return found


def show(title, rows):
    print(f"## {title}（{len(rows)}件）\n")
    print("\n".join(rows) or "なし")
    print()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=pathlib.Path, help="原文")
    ap.add_argument("derived", type=pathlib.Path, help="派生物")
    a = ap.parse_args()
    try:
        src, der = sentences(a.source), sentences(a.derived)
    except (OSError, UnicodeDecodeError) as ex:
        print(f"読めません: {ex}", file=sys.stderr)
        sys.exit(2)
    ns, nd = numbers(src), numbers(der)
    row = lambda k, v: f"- `{k}` L{v[0]}：{v[1]}"
    show("派生物にあって原文にない数値", [row(k, v) for k, v in nd.items() if k not in ns])
    show("原文にあって派生物にない数値", [row(k, v) for k, v in ns.items() if k not in nd])
    show("原文の、条件・範囲・強さを決める文", [f"- L{no}：{s}" for no, s in src if SCOPE.search(s)])


if __name__ == "__main__":
    try:
        main()
        sys.stdout.flush()
    except BrokenPipeError:  # 読む側が途中でやめた（head など）。黙って終える
        sys.stderr.close()
        sys.exit(0)
