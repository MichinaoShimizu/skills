"""source-check の検査：数値の食い違いと、条件を決める文を候補に出すか。"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "source-check" / "scripts" / "extract.py"
SOURCE = """# 返品規程
返品は購入から14日以内に限り受け付ける。
手数料は１，２００円とする。
在庫は倉庫で管理する。
2. 不良品は送料を当店が負担する。
"""


class ExtractTests(unittest.TestCase):
    def extract(self, derived, name="derived.md"):
        with tempfile.TemporaryDirectory() as tmp:
            src, der = pathlib.Path(tmp) / "source.md", pathlib.Path(tmp) / name
            src.write_text(SOURCE, encoding="utf-8")
            der.write_text(derived, encoding="utf-8")
            r = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(src), str(der)],
                               capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split("## ")[1:]

    def test_changed_number_and_unit_are_listed_on_both_sides(self):
        added, missing, _ = self.extract("返品は14か月以内。手数料は1300円。")
        for n in ("`14か月`", "`1300円`"):
            self.assertIn(n, added)
        for n in ("`14日`", "`1200円`"):
            self.assertIn(n, missing)

    def test_same_numbers_in_other_notation_are_not_listed(self):
        added, missing, _ = self.extract("14日以内なら返品できる。手数料は1,200円。")
        self.assertIn("（0件）", added)
        self.assertIn("（0件）", missing)  # 「2.」は箇条書きの番号

    def test_scaled_numbers_match_plain_ones(self):
        added = self.extract("手数料は1.2千円。会費は5万円、別の会費は50,000円。")[0]
        self.assertNotIn("1200円", added)
        self.assertEqual(added.count("`50000円`"), 1)

    def test_only_scope_sentences_are_listed(self):
        scope = self.extract("返品できる。")[2]
        self.assertIn("L2：返品は購入から14日以内に限り受け付ける。", scope)
        self.assertNotIn("在庫は倉庫で管理する", scope)

    def test_html_reads_visible_text_only(self):
        added = self.extract("<style>p{width:999px}</style><p>手数料は<b>1,200</b>円</p><script>var a=888</script><p>77件</p>", "d.html")[0]
        self.assertIn("（1件）", added)
        self.assertIn("`77件`", added)

    def test_comma_separated_list_is_not_one_number(self):
        added = self.extract("座標は 1226,128,40。会員は 1,234,567人。")[0]
        for n in ("`1226`", "`128`", "`40`"):
            self.assertIn(n, added)
        self.assertIn("`1234567人`", added)

    def test_unreadable_file_exits_2(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "no-such-file", "no-such-file"], capture_output=True)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
