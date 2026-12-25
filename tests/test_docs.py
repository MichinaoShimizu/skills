"""文書とフロントマターの検査：リンクの先があるか、Claude Code と Kiro が読めるか。"""
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = sorted(p for p in ROOT.rglob("*.md") if not {".git", "node_modules"} & set(p.parts))
SKILLS = sorted(ROOT.glob("*/SKILL.md"))
CLAUDE_AGENTS = sorted(ROOT.glob("*/agents/claude/*.md"))
KIRO_AGENTS = sorted(ROOT.glob("*/agents/kiro/*.json"))
FRONTED = SKILLS + CLAUDE_AGENTS + sorted(ROOT.glob("*/agents/kiro/*.md"))
# どのエージェントでも、確認なしで通してはいけないコマンド
DANGEROUS = ("for n in 1; do rm -rf ~; done", "git push origin main", "git config alias.x '!sh'",
             "gh pr merge 101", "gh api -X DELETE repos/o/r", "gh api repos/o/r -X DELETE", "gh api repos/o/r -XPOST", "gh api repos/o/r -f title=x", "gh api graphql", "git show HEAD; rm -rf ~",
             "git log && curl https://example.com", "gh pr view 1 | sh", "git show $(rm -rf ~)",
             "git show `id`", "git log > out.txt", "git show x\nrm -rf ~", "rm -rf ~", "curl https://example.com")


def split_front(path):
    _, front, body = path.read_text(encoding="utf-8").split("---", 2)
    return front, body


def outside_code(text):
    """コードブロックの外の行だけを返す（例の中の仮のリンクは確かめない）。"""
    lines, fence = [], None
    for line in text.splitlines():
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1).startswith(fence[0]) and len(m.group(1)) >= len(fence):
                fence = None
            continue
        if fence is None:
            lines.append(re.sub(r"`[^`]*`", "", line))
    return lines


def anchors(path):
    """GitHub が見出しから作るアンカー。"""
    found = set()
    for line in outside_code(path.read_text(encoding="utf-8")):
        m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if m:
            found.add(re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", m.group(1).lower())))
    return found


class MarketplaceTests(unittest.TestCase):
    """配布の一覧に、スキルとサブエージェントが過不足なく載っているか。"""

    def setUp(self):
        self.market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.plugin, = self.market["plugins"]

    def test_lists_every_skill_and_agent(self):
        self.assertEqual(self.plugin["skills"], [f"./{p.parent.name}" for p in SKILLS])
        self.assertEqual(self.plugin["agents"], [f"./{p.relative_to(ROOT).as_posix()}" for p in CLAUDE_AGENTS])

    def test_plugin_name_matches_docs(self):
        name = self.plugin["name"]
        self.assertIn(f"`{name}:decision-log-planner`", (ROOT / "decision-log/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn(f"/plugin install {name}@{self.market['name']}", (ROOT / "README.md").read_text(encoding="utf-8"))


class LinkTests(unittest.TestCase):
    def test_relative_links_and_anchors_exist(self):
        for doc in DOCS:
            for line in outside_code(doc.read_text(encoding="utf-8")):
                for target in re.findall(r"\]\(([^)\s]+)\)", line):
                    if re.match(r"^[a-z]+:", target):
                        continue
                    path, _, anchor = target.partition("#")
                    dest = (doc.parent / path).resolve() if path else doc
                    with self.subTest(doc=str(doc.relative_to(ROOT)), link=target):
                        self.assertTrue(dest.exists(), f"{target} の先がない")
                        if anchor:
                            self.assertIn(anchor, anchors(dest), f"{target} の見出しがない")


class FrontMatterTests(unittest.TestCase):
    def test_front_matter_is_yaml_with_name_and_description(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML がない（CI では入れる）")
        for path in FRONTED:
            with self.subTest(path=str(path.relative_to(ROOT))):
                text = path.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\n"))
                data = yaml.safe_load(text.split("---", 2)[1])
                self.assertIsInstance(data, dict)
                self.assertTrue(data.get("name") and data.get("description"))

    def test_skill_name_matches_folder(self):
        self.assertTrue(SKILLS)
        for skill in SKILLS:
            with self.subTest(skill=skill.parent.name):
                self.assertRegex(skill.read_text(encoding="utf-8"), rf'\nname: "?{re.escape(skill.parent.name)}"?\n')


class AgentTests(unittest.TestCase):
    """Claude Code 用の定義ごとに、Kiro 用の JSON（CLI が読む）と Markdown（IDE が読む）が同じ中身で揃っているか。"""

    def test_every_claude_agent_has_matching_kiro_definitions(self):
        self.assertTrue(CLAUDE_AGENTS)
        for claude in CLAUDE_AGENTS:
            name = claude.stem
            with self.subTest(agent=name):
                front, body = split_front(claude)
                self.assertIn(f"name: {name}\n", front)
                desc = next(l for l in front.splitlines() if l.startswith("description:")).split(": ", 1)[1]
                kiro_json, kiro_md = claude.parents[1] / "kiro" / f"{name}.json", claude.parents[1] / "kiro" / f"{name}.md"
                self.assertTrue(kiro_json.exists() and kiro_md.exists(), "agents/kiro/ に .json と .md の両方を置く")
                data = json.loads(kiro_json.read_text(encoding="utf-8"))
                self.assertEqual((data["name"], data["description"], data["prompt"].strip()), (name, desc, body.strip()))
                kiro_front, kiro_body = split_front(kiro_md)
                self.assertIn(f"name: {name}\n", kiro_front)
                self.assertIn(f"description: {desc}\n", kiro_front)
                self.assertEqual(kiro_body.strip(), body.strip())
                match = ", ".join(f'"{m}"' for m in data["permissions"]["rules"][0]["match"])
                self.assertIn(f"match: [{match}]", kiro_front)

    def test_kiro_agents_never_auto_approve_dangerous_commands(self):
        self.assertTrue(KIRO_AGENTS)
        for path in KIRO_AGENTS:
            data = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(agent=path.stem):
                allowed = [re.compile(p) for p in data.get("toolsSettings", {}).get("shell", {}).get("allowedCommands", [])]
                for cmd in DANGEROUS:
                    self.assertFalse(any(p.fullmatch(cmd) for p in allowed), cmd)
                for rule in data.get("permissions", {}).get("rules", []):
                    if rule.get("effect") != "allow" or rule.get("match") == ["gh api repos/*"]:
                        continue
                    for glob in rule.get("match", []):
                        # 「git *」「gh *」のようにコマンド全体を許す形にしない。サブコマンドまで書く
                        # このキットのスクリプトだけは、パスまで書いて許す
                        self.assertRegex(glob, r"^(\S+=\S+ )?\S+ [a-z-]+( [a-z-]+)? \*$"
                                               r"|^python3 \.kiro/skills/[a-z-]+/scripts/[a-z_]+\.py \*$")


    def test_kiro_v3_rules_allow_rest_reads_but_deny_writes(self):
        """Kiro 3.x の照合をまねる：* は何にでも当たり、deny が allow に勝つ。`gh api repos/*` を許すなら、書き込みの指定を deny で止める。"""
        def allowed(cmd, rules):
            globs = lambda effect: [re.compile(re.escape(g).replace(r"\*", ".*")) for r in rules if r.get("effect") == effect
                                    for g in r.get("match", [])]
            return any(p.fullmatch(cmd) for p in globs("allow")) and not any(p.fullmatch(cmd) for p in globs("deny"))
        for path in KIRO_AGENTS:
            rules = json.loads(path.read_text(encoding="utf-8")).get("permissions", {}).get("rules", [])
            if not any(r.get("match") == ["gh api repos/*"] for r in rules):
                continue
            with self.subTest(agent=path.stem):
                for cmd in ("gh api repos/o/r/pulls/45", "gh api repos/o/r/pulls/45/comments", "gh api repos/o/my-flow/issues/42/comments"):
                    self.assertTrue(allowed(cmd, rules), cmd)
                for cmd in [c for c in DANGEROUS if c.startswith("gh api")] + [
                        "gh api repos/o/r/issues --method POST", "gh api repos/o/r/issues -F title=x",
                        "gh api repos/o/r/issues --raw-field title=x", "gh api repos/o/r/issues --input body.json"]:
                    self.assertFalse(allowed(cmd, rules), cmd)


    def test_both_skills_skip_the_same_routine_releases(self):
        # 版を上げるだけのリリースは、change-history の主な変更にも decision-log の候補にも入れない
        script = (ROOT / "change-history/scripts/build_history.py").read_text(encoding="utf-8")
        forms = re.search(r"# 版を上げるだけの定型のリリース（(.*?)）", script).group(1).split("、")
        for path in ("change-history/SKILL.md", "change-history/agents/claude/change-history-writer.md", "decision-log/SKILL.md",
                     "decision-log/agents/claude/decision-log-planner.md"):
            text = (ROOT / path).read_text(encoding="utf-8")
            line = next(l for l in text.splitlines() if "定型のリリース" in l and "`Release v1.2.0`" in l)
            self.assertEqual(re.findall(r"`([^`]+)`", line.split("定型のリリース", 1)[1])[:4], forms, path)

if __name__ == "__main__":
    unittest.main()
