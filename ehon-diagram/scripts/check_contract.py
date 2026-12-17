#!/usr/bin/env python3
"""ehon-diagram の契約（storyboard.md）を検査する。

使い方:
  python3 check_contract.py storyboard.md               契約だけを検査する
  python3 check_contract.py storyboard.md --html book.html
                                                         組み上がった絵本が契約どおりかも検査する

書式は CONTRACT.md が正本。終了コード: エラーありが 1、警告だけが 0、実行できないときが 2。
標準ライブラリだけで動く。
"""
from __future__ import annotations

import argparse
import html as htmllib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

PAGE_FIELDS = ["役割", "属性", "原文", "1メッセージ", "図の型", "描くもの", "言うこと", "新概念", "条件"]
ROLES = {"表紙", "登場人物", "はじまりの場面", "全体の地図", "ズームイン", "つまり", "おしまい", "表現を切り替える"}
MANY_NEW_OK = {"表紙", "登場人物"}  # 主要概念をまとめて紹介してよいページ
NONE = {"なし", "-", "—", ""}
SEP = re.compile(r"[、,]\s*")
ARROW = re.compile(r"^(?P<a>[^→「\[]+)→(?P<b>[^「\[]+)(?:「(?P<verb>[^」]*)」)?(?:\[(?P<chip>[^\]]*)\])?$")


@dataclass
class Page:
    key: str
    title: str
    fields: dict = field(default_factory=dict)
    drawn: list = field(default_factory=list)      # 図に名前の文字が出るもの
    chips: list = field(default_factory=list)      # 運ぶ物（アイコンだけで文字が出ないことがある）
    verbs: list = field(default_factory=list)      # 矢印の動詞
    said: list = field(default_factory=list)
    said_prev: list = field(default_factory=list)  # 前:〜


class Report:
    def __init__(self):
        self.errors, self.warns = [], []

    def e(self, where, msg):
        self.errors.append(f"[エラー] {where}: {msg}")

    def w(self, where, msg):
        self.warns.append(f"[警告] {where}: {msg}")


def length(s: str) -> int:
    return len(re.sub(r"\s", "", s))


def items(v: str) -> list[str]:
    v = v.strip()
    if v in NONE:
        return []
    return [x.strip() for x in SEP.split(v) if x.strip()]


def contains(names: list[str], x: str) -> bool:
    """x が names のどれかと一致するか、どれかの一部か。"""
    return any(x == n or x in n for n in names)


def section(text: str, name: str) -> str:
    m = re.search(rf"^## {re.escape(name)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def bullets(body: str) -> dict:
    out = {}
    for m in re.finditer(r"^- ([^:：\n]+)[:：]\s*(.*)$", body, re.M):
        out[m.group(1).strip()] = m.group(2).strip()
    return out


def table(body: str) -> list[list[str]]:
    rows = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("|") or re.match(r"^\|[\s\-|:]+\|$", line):
            continue
        rows.append([c.strip() for c in line.strip("|").split("|")])
    return rows[1:]  # 見出し行を除く


def parse(text: str, r: Report):
    pre = bullets(section(text, "前提"))
    terms = {}
    for row in table(section(text, "用語表")):
        if row and row[0]:
            terms[row[0]] = items(row[1]) if len(row) > 1 else []
    grammar = section(text, "ビジュアル文法")
    blocks = table(grammar)
    pages = []
    body = section(text, "ページ")
    for m in re.finditer(r"^### (p\d+)\s*(.*?)$(.*?)(?=^### |\Z)", body, re.M | re.S):
        p = Page(m.group(1), m.group(2).strip(), bullets(m.group(3)))
        for x in items(p.fields.get("描くもの", "")):
            am = ARROW.match(x)
            if am:
                p.drawn += [am["a"].strip(), am["b"].strip()]
                if am["verb"]:
                    p.verbs.append(am["verb"].strip())
                if am["chip"]:
                    p.chips.append(am["chip"].strip())
            elif "→" in x:
                r.e(p.key, f"矢印の書き方が読めない「{x}」（A→B「動詞」[運ぶ物] の形にする）")
            else:
                p.drawn.append(x)
        for x in items(p.fields.get("言うこと", "")):
            if x.startswith("前:") or x.startswith("前："):
                p.said_prev.append(x[2:].strip())
            else:
                p.said.append(x)
        pages.append(p)
    conds = table(section(text, "原文の条件"))
    omitted = [l for l in section(text, "省くもの").splitlines() if l.strip().startswith("- ")]
    return pre, terms, grammar, blocks, pages, conds, omitted


def check_contract(text: str, r: Report):
    pre, terms, grammar, blocks, pages, conds, omitted = parse(text, r)

    # 前提
    for k in ["想定読者", "読後の行動", "一言", "主人公", "絵本モード"]:
        if not pre.get(k):
            r.e("前提", f"「{k}」がない")
    if pre.get("一言") and length(pre["一言"]) > 20:
        r.e("前提", f"一言が20字を超える（{length(pre['一言'])}字）。主張が複数あるなら章を分ける")

    # ビジュアル文法
    if not re.search(r"^- viewBox[:：]\s*0 0 \d+ \d+", grammar, re.M):
        r.e("ビジュアル文法", "viewBox がない（- viewBox: 0 0 360 300 の形）")
    seen_id, seen_box = {}, {}
    page_keys = {p.key for p in pages}
    for row in blocks:
        if len(row) < 6:
            r.e("ビジュアル文法", f"ブロックの行の列が足りない: {' | '.join(row)}")
            continue
        bid, name, shape, box, color, first = row[:6]
        if bid in seen_id:
            r.e("ビジュアル文法", f"ブロック {bid} が2回ある")
        seen_id[bid] = name
        if not re.match(r"^\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+$", box):
            r.e("ビジュアル文法", f"{bid} の外枠が x,y,w,h の形でない「{box}」")
        elif box.replace(" ", "") in seen_box:
            r.w("ビジュアル文法", f"{bid} と {seen_box[box.replace(' ', '')]} が同じ席にいる（同じページに出さないなら、理由を報告に書く）")
        else:
            seen_box[box.replace(" ", "")] = bid
        if color not in {"hero", "ext", "bad", "good", "supp"}:
            r.e("ビジュアル文法", f"{bid} の色「{color}」が色クラスでない（hero・ext・bad・good・supp）")
        if first not in page_keys:
            r.e("ビジュアル文法", f"{bid} の初登場「{first}」というページがない")
    heroes = [row for row in blocks if len(row) >= 5 and row[4] == "hero"]
    if pre.get("主人公") and heroes and not any(pre["主人公"] in row[1] or row[1] in pre["主人公"] for row in heroes):
        r.w("ビジュアル文法", f"主人公「{pre['主人公']}」が hero の色のブロックにない")

    # ページ
    if not pages:
        r.e("ページ", "ページがない（### p1 … の形）")
        return pages, terms, []
    if not 5 <= len(pages) <= 9:
        r.w("ページ", f"ページ数が {len(pages)}（目安は5〜9。超えるなら分冊にする）")
    for i, p in enumerate(pages, 1):
        if p.key != f"p{i}":
            r.e(p.key, f"ページ番号が順でない（{i}番目なのに {p.key}）")
    forbidden = {alt: formal for formal, alts in terms.items() for alt in alts}
    drawn_so_far: list[str] = []
    new_so_far: list[str] = []
    for p in pages:
        f = p.fields
        for k in PAGE_FIELDS:
            if k not in f:
                r.e(p.key, f"「{k}」がない（空なら「なし」と書く）")
        role = f.get("役割", "")
        if role and role not in ROLES:
            r.w(p.key, f"役割「{role}」が標準構成にない")
        msg = f.get("1メッセージ", "")
        if msg in NONE:
            r.e(p.key, "1メッセージがない")
        elif length(msg) > 24:
            r.e(p.key, f"1メッセージが24字を超える（{length(msg)}字）。2ページに分ける")
        if role != "表紙" and f.get("原文", "") in NONE:
            r.w(p.key, "原文の章・節がない（data-source になる）")
        if not p.drawn:
            r.e(p.key, "描くものがない")
        # P2: 文にしかない情報
        names = p.drawn + p.chips + p.verbs
        for s in p.said:
            if not contains(names, s):
                r.e(p.key, f"言うこと「{s}」が描くものにない（文にしかない情報。P2）")
        for s in p.said:
            if re.search(r"[をにがでら].*[るすくつむう]$", s):
                r.w(p.key, f"言うこと「{s}」は動作の言葉に見える。キャプションの言い回しを縛るので、名前か、活用で変わらない部分だけにする")
        for s in p.said_prev:
            if not contains(drawn_so_far, s):
                r.e(p.key, f"前:{s} が前のページの描くものにない")
        # 新概念
        new = items(f.get("新概念", ""))
        if len(new) > 1 and role not in MANY_NEW_OK:
            r.e(p.key, f"新概念が{len(new)}つある（{'、'.join(new)}）。1ページ1つまで。ページを分ける")
        for n in new:
            if not contains(names, n):
                r.e(p.key, f"新概念「{n}」が描くものにない")
            if n in new_so_far:
                r.w(p.key, f"新概念「{n}」は前のページでもう出ている")
        new_so_far += new
        # 用語の固定
        for k in ["1メッセージ", "描くもの", "言うこと", "条件", "コマ"]:
            for alt, formal in forbidden.items():
                if alt and alt in f.get(k, ""):
                    r.e(p.key, f"{k}に使わない言い換え「{alt}」がある（「{formal}」に揃える）")
        # 絵で言う部品（動作のバッジ b-*・関所 s-gate など）
        parts = items(f.get("部品", ""))
        for x in parts:
            if not re.match(r"^(b|s|il)-[a-z][a-z-]*$", x):
                r.e(p.key, f"部品「{x}」が部品の id でない（b-look・s-gate のように書く）")
        cond = f.get("条件", "")
        gated = re.search(r"(とき|場合)(だけ|に限)|に限り|に限って|ときのみ|場合のみ", cond)
        if gated and "→" in f.get("描くもの", "") and not any(x.startswith("s-gate") for x in parts) and "関所" not in f.get("備考", ""):
            r.w(p.key, f"条件「{gated.group(0)}」を絵で言っていない（矢印に関所 s-gate を置き、部品に書く。矢印のラベルだけだと、知らせと読まれる。流れの条件でないなら、備考に「関所を使わない」理由を書く）")
        # 絵本モード
        if "data-illust" in f.get("属性", "") and f.get("コマ", "") in NONE:
            r.e(p.key, "絵本モードのページにコマの出来事がない")
        drawn_so_far += names

    # 原文の条件
    for row in conds:
        if len(row) < 3:
            continue
        sentence, word, where = row[:3]
        if where == "省く":
            if not any(sentence[:8] in o for o in omitted):
                r.w("原文の条件", f"「{sentence}」を省くなら、省くものに書く")
            continue
        page = next((p for p in pages if p.key == where), None)
        if not page:
            r.e("原文の条件", f"「{sentence}」の載せるページ「{where}」がない")
        elif page.fields.get("条件", "") in NONE:
            r.e(page.key, f"原文の条件「{sentence}」を載せるはずなのに、条件が「なし」")
    if not omitted:
        r.w("省くもの", "省くものがない（なければ「- なし」と書く）")
    return pages, terms, blocks


# ---- 組み上がった絵本との突き合わせ ----

def strip(s: str) -> str:
    return htmllib.unescape(re.sub(r"<[^>]+>", "", s))


def check_html(pages: list[Page], terms: dict, book: str, r: Report, blocks: list | None = None):
    book = re.sub(r"<!--.*?-->", "", book, flags=re.S)
    sections = re.findall(r"<section\b[^>]*class=\"page\"[^>]*>.*?</section>", book, re.S)
    if len(sections) != len(pages):
        r.e("絵本", f"ページ数が契約と違う（契約 {len(pages)}・絵本 {len(sections)}）")
    meta = re.search(r"<meta name=\"ehon-terms\" content=\"([^\"]*)\"", book)
    if terms and not meta:
        r.e("絵本", "用語表があるのに <meta name=\"ehon-terms\"> がない")
    elif meta:
        for formal in terms:
            if formal not in meta.group(1):
                r.e("絵本", f"ehon-terms に用語表の「{formal}」がない")
    # ブロックの色は全ページで変えない（強調は色の塗り替えでなく、.em の光の円で。講評：主役の色が毎ページ入れ替わる）
    colors = {row[0]: row[4] for row in (blocks or []) if len(row) >= 6}
    for k, sec in enumerate(sections, 1):
        for bid, cls in re.findall(r'<g\b[^>]*data-block="([^"]+)"[^>]*>\s*<use class="([^"]*)" href="#s-', sec):
            want = colors.get(bid)
            role = next((c for c in cls.split() if c in {"hero", "ext", "bad", "good", "supp"}), "ext")
            if want and role != want and not re.search(r'data-(abstract|switch)', sec[:300]):
                r.e(f"p{k}（絵本）", f"ブロック {bid} の色が {role}（契約は {want}）。強調は .em で行い、色を塗り替えない")
    vocab = sorted({n for p in pages for n in p.drawn + p.chips} | set(terms), key=len, reverse=True)
    for p, sec in zip(pages, sections):
        where = f"{p.key}（絵本）"
        svg = re.search(r"<svg\b[^>]*class=\"fig[^\"]*\"[^>]*>(.*)</svg>", sec, re.S)
        fig_text = " ".join(strip(t) for t in re.findall(r"<text\b[^>]*>(.*?)</text>", svg.group(1) if svg else "", re.S))
        h2 = strip(m.group(1)) if (m := re.search(r"<h2[^>]*>(.*?)</h2>", sec, re.S)) else ""
        cap = " ".join(strip(c) for c in re.findall(r"<(?:p|ul)\b[^>]*class=\"caption[^\"]*\"[^>]*>(.*?)</(?:p|ul)>", sec, re.S))
        notes = " ".join(strip(n) for n in re.findall(r"<p\b[^>]*class=\"note[^\"]*\"[^>]*>(.*?)</p>", sec, re.S))
        words = h2 + " " + cap
        for n in dict.fromkeys(p.drawn):
            if n not in fig_text:
                r.e(where, f"描くもの「{n}」が図の文字にない（契約どおりに描くか、契約を直す）")
        for x in items(p.fields.get("部品", "")):
            if f'href="#{x}"' not in (svg.group(1) if svg else ""):
                r.e(where, f"部品「{x}」が図にない（契約どおりに描くか、契約を直す）")
        for s in p.said:
            if s not in words + " " + notes:
                r.w(where, f"言うこと「{s}」が見出し・キャプション・注にない")
        # 文にしかない情報：語彙のうち、見出し・キャプションに出るのに、このページに描かれていないもの
        allowed = p.drawn + p.chips + p.verbs + p.said_prev
        rest = words
        for v in vocab:
            if length(v) < 2:  # 1字の語（本・箱）は別の語の一部に出やすいので見ない
                continue
            if v in rest:
                rest = rest.replace(v, "")
                if not contains(allowed, v) and v not in fig_text:
                    r.w(where, f"キャプションの「{v}」がこのページの図にない（文にしかない情報。P2）")
        for alt in {a for alts in terms.values() for a in alts}:
            if alt and (alt in words or alt in fig_text):
                r.e(where, f"使わない言い換え「{alt}」がある")


def main():
    ap = argparse.ArgumentParser(description="ehon-diagram の契約（storyboard.md）を検査する")
    ap.add_argument("contract")
    ap.add_argument("--html", help="組み上がった絵本の HTML。契約どおりかを突き合わせる")
    a = ap.parse_args()
    try:
        text = Path(a.contract).read_text(encoding="utf-8")
        book = Path(a.html).read_text(encoding="utf-8") if a.html else None
    except OSError as ex:
        print(f"読めません: {ex}", file=sys.stderr)
        sys.exit(2)
    r = Report()
    pages, terms, blocks = check_contract(text, r)
    if book is not None:
        check_html(pages, terms, book, r, blocks)
    for line in r.errors + r.warns:
        print(line)
    print(f"エラー {len(r.errors)} 件・警告 {len(r.warns)} 件（{len(pages)}ページ）")
    sys.exit(1 if r.errors else 0)


if __name__ == "__main__":
    main()
