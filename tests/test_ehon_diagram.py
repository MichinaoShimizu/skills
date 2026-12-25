"""ehon-diagram の検査：見本とテンプレートが、同梱の検査スクリプトに通るか。検査が崩れを見つけるか。"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

EHON = pathlib.Path(__file__).resolve().parents[1] / "ehon-diagram"
CONTRACT = EHON / "examples" / "order-relay.storyboard.md"


def check_contract(*args):
    return subprocess.run([sys.executable, str(EHON / "scripts" / "check_contract.py"), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")


class ContractTests(unittest.TestCase):
    def test_example_contract_and_book_agree(self):
        r = check_contract(CONTRACT, "--html", EHON / "examples" / "order-relay.html")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_book_with_a_missing_page_is_rejected(self):
        html = (EHON / "examples" / "order-relay.html").read_text(encoding="utf-8")
        start = html.rindex('<section class="page"', 0, html.index("</main>"))
        end = html.index("</section>", start) + len("</section>")
        with tempfile.TemporaryDirectory() as tmp:
            book = pathlib.Path(tmp) / "book.html"
            book.write_text(html[:start] + html[end:], encoding="utf-8")
            r = check_contract(CONTRACT, "--html", book)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)


class SyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name) / "ehon-diagram"
        shutil.copytree(EHON, self.dir)

    def sync(self, *args):
        """fonttools を読めない環境をまねて、見本を作り直す。"""
        blocked = self.dir.parent / "blocked"
        (blocked / "fontTools").mkdir(parents=True)
        (blocked / "fontTools" / "__init__.py").write_text("raise ImportError\n", encoding="utf-8")
        r = subprocess.run([sys.executable, "scripts/sync_examples.py", *args], cwd=self.dir, capture_output=True,
                           text=True, encoding="utf-8", env={**os.environ, "PYTHONPATH": str(blocked), "PYTHONUTF8": "1"})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return {p.name: (p.read_text(encoding="utf-8"), (EHON / "examples" / p.name).read_text(encoding="utf-8"))
                for p in sorted((self.dir / "examples").glob("*.html"))}

    def test_sync_without_fonttools_keeps_embedded_fonts(self):
        for name, (new, old) in self.sync().items():
            with self.subTest(book=name):
                self.assertIn("font/woff2", old)
                self.assertEqual(new, old, "見本が template.html と合っていないか、書体が消えた")

    def test_help_changes_nothing(self):
        for name, (new, old) in self.sync("--help").items():
            with self.subTest(book=name):
                self.assertEqual(new, old)


class RenderTests(unittest.TestCase):
    """Playwright がない環境では飛ばす。EHON_RENDER_REQUIRED=1（CI）では飛ばさずに失敗させる。"""

    def render(self, path):
        with tempfile.TemporaryDirectory() as tmp:
            try:
                r = subprocess.run(["node", str(EHON / "scripts" / "check.mjs"), str(path), "--json", "--out", tmp],
                                   capture_output=True, text=True, encoding="utf-8")
                missing = r.returncode == 2 and "playwright" in r.stderr
            except FileNotFoundError:
                r, missing = None, True
        if missing:
            if os.environ.get("EHON_RENDER_REQUIRED"):
                self.fail("node か Playwright がない")
            self.skipTest("node か Playwright がない")
        self.assertIn(r.returncode, (0, 1), r.stdout + r.stderr)
        return json.loads(r.stdout)

    def test_examples_and_template_have_no_errors(self):
        for path in (EHON / "template.html", *sorted((EHON / "examples").glob("*.html"))):
            with self.subTest(book=path.name):
                errors = [i for i in self.render(path)["issues"] if i["level"] == "error"]
                self.assertEqual(errors, [])

    def test_broken_fixture_is_detected(self):
        self.assertGreater(self.render(EHON / "scripts" / "fixtures" / "broken.html")["errors"], 0)


if __name__ == "__main__":
    unittest.main()
