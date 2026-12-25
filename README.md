# skills

| スキル | 内容 |
|---|---|
| [ehon-diagram](ehon-diagram/SKILL.md) | あらゆる文書を絵本の原理で図解する。段階的詳細化と段階的抽象化を軸に、1ページ1メッセージのページめくり式図解を作る。HTMLテンプレート（表紙・見開き・ページめくり・裏表紙のある本の体裁と、記号の図の絵本タッチ（顔・服・屋根などの色、手描きの揺れ）と、絵本向けの書体（丸ゴシックと手書き風、使う字だけ埋め込む `scripts/embed_fonts.py`）と、具体の場面をコマ割りの手描き風の絵で描く「絵本モード」の部品入り）と、重なり・はみ出し・コントラストなどを見る描画検査（`scripts/check.mjs`、Playwright が必要）付き。描く前に、各ページで描くものと言うことを決める契約（`storyboard.md`）を書き、`scripts/check_contract.py` で検査する。動作・条件・場所を絵で言う部品（動作のバッジ、条件の関所、窓口・棚の形）と、文字を隠して絵だけで伝わるかを測る絵だけの試読（`scripts/picture_test.mjs`）と、美術の講評で見つけた原因を直す美術の仕上げ（`scripts/art_style.py`：低彩度の配色・絵の版・横長の図の見開き・文字組み）付き。 |
| [six-question-summary](six-question-summary/SKILL.md) | 任意の文書を、論文要約の6項目フォーマット（どんなもの？／どこがすごい？／キモ／検証／議論／次に読むもの）に並べ直す。原文にないことを足さない |
| [trial-reading](trial-reading/SKILL.md) | 文書の変更箇所を、立場の違う読者（主読者・専門家・初学者）に並列で試読させ、誤読・後退・反発を1つの表に統合する |
| [source-check](source-check/SKILL.md) | 要約・図解・書き直しなどの派生物を原文と突き合わせ、落ちた条件・変わった数値・足された主張を、両方の引用つきの表にする。確かめる候補（片方にしかない数値と、条件の文）を書き出すスクリプト付き（Python 3.10以上。なくても使える） |
| [devils-advocate](devils-advocate/SKILL.md) | 反対役。企画・設計・方針に、わざと反対の立場から穴を探し、決める前に確かめるべきことを、確かめ方と案を変える目安つきで重い順に出す。文章を貼るだけで使える。決まったことは decision-log に渡せるメモにする |
| [decision-log](decision-log/SKILL.md) | コードのリポジトリの履歴（PR・issue・レビュー・コミット・コード）から、なぜそうなったか・何が分かっていないかを Decision log に起こす。変える前の照合（`check`）と、人が決めた判断の記録（`record`）もできる。Python 3.10以上と git を使い、`gh` があれば PR の本文も読む |
| [change-history](change-history/SKILL.md) | GitHub のリポジトリのマージ済み PR と直接のコミットから、月ごとの主な変更の表と年表を作る。複数のリポジトリを1か所にまとめることもできる。Python 3.10以上と git、`gh` が必要 |

## claude.ai への導入

このリポジトリは、7つのスキルをまとめたプラグインの配布元（マーケットプレイス）になっている（一覧は [marketplace.json](.claude-plugin/marketplace.json)）。

1. ブラウザで claude.ai の[プラグインの画面](https://claude.ai/customize/plugins)を開き、「Add」→「Add marketplace」で `MichinaoShimizu/skills` を入れる。
2. 一覧に出た `michinao-skills` を追加する。
3. 「Sync automatically」をオンにする。main の変更が自動で届く（オフのときは「Check for updates」で取り込む）。
4. [設定の Capabilities](https://claude.ai/settings/capabilities) で、コードの実行とファイルの作成がオンになっていることを確かめる。

同じスキルを前に ZIP などで入れていたら、二重にならないよう[スキルの画面](https://claude.ai/customize/skills/yours)で古いほうを消す。decision-log と change-history は対象リポジトリの git と `gh` を使うので、Claude Code 向き。

Claude Code だけに入れるなら、`/plugin marketplace add MichinaoShimizu/skills` と `/plugin install michinao-skills@michinao-skills` を実行する（サブエージェントも入る）。

## サブエージェントの導入（decision-log・change-history）

プラグインで入れたときは要らない。スキルのフォルダーを写すだけでも動く。次も写すと、専用のサブエージェントを名前で呼べる。対象リポジトリのルートで実行する（`<skills>` はこのリポジトリの場所）。

```bash
# Claude Code
mkdir -p .claude/skills .claude/agents
cp -R <skills>/decision-log <skills>/change-history .claude/skills/
cp <skills>/decision-log/agents/claude/* <skills>/change-history/agents/claude/* .claude/agents/

# Kiro
mkdir -p .kiro/skills .kiro/agents
cp -R <skills>/decision-log <skills>/change-history .kiro/skills/
cp <skills>/decision-log/agents/kiro/* <skills>/change-history/agents/kiro/* .kiro/agents/
```

この2つは [decision-continuity](https://github.com/MichinaoShimizu/decision-continuity) の v0.14.0（`fb4b40f`）から取り込んだもので、正本はこのリポジトリ。直すときはここを直す。

## テスト

このリポジトリのファイルを変えたら、このリポジトリのルートで `python3 -m unittest discover -s tests` を実行して確かめる（スキルを使うだけなら要らない）。PR と main への push では、GitHub Actions（[test.yml](.github/workflows/test.yml)）が同じテストを走らせる。手元に Node.js と Playwright がなければ ehon-diagram の描画検査が、PyYAML がなければフロントマターの検査が、自動で飛ばされる（GitHub Actions ではどちらも必ず走る）。

## 外部パッケージ

検査スクリプトや参照文書と一体で動くため、本体は配布元のリポジトリに置く。ここでは一覧だけを載せる。

### [verify-docs](https://github.com/MichinaoShimizu/verify-docs)

Markdown文書群の構造（参照切れ・孤立・サイズ・重複）を検査し、是正する。Node.js 22以上が必要。

| スキル | 内容 |
|---|---|
| [verify-docs](https://github.com/MichinaoShimizu/verify-docs/blob/main/.agents/skills/verify-docs/SKILL.md) | 参照切れ・孤立文書・サイズ超過・同一段落の重複を検知し、文書の置き場所と参照関係を整える |
| [dedupe-docs](https://github.com/MichinaoShimizu/verify-docs/blob/main/.agents/skills/dedupe-docs/SKILL.md) | 言い換えを含む重複を見つけ、正本を一つ選び、他の説明を正本への案内に置き換える |
| [tighten-docs](https://github.com/MichinaoShimizu/verify-docs/blob/main/.agents/skills/tighten-docs/SKILL.md) | 対象読者・条件・手順の順序を保ったまま、冗長な表現を削って文書を短くする |

導入・更新は、対象リポジトリのルートで次を実行する（更新時は末尾を `| bash -s -- --update` にする）。

```bash
curl -fsSL https://raw.githubusercontent.com/MichinaoShimizu/verify-docs/main/install.sh | bash
```

スキルだけを写すと、検査スクリプトと参照文書が欠けて動かない。必ず上の手順で導入する。
