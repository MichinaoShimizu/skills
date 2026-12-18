# skills

| スキル | 内容 |
|---|---|
| [ehon-diagram](ehon-diagram/SKILL.md) | あらゆる文書を絵本の原理で図解する。段階的詳細化と段階的抽象化を軸に、1ページ1メッセージのページめくり式図解を作る。HTMLテンプレート（表紙・見開き・ページめくり・裏表紙のある本の体裁と、記号の図の絵本タッチ（顔・服・屋根などの色、手描きの揺れ）と、絵本向けの書体（丸ゴシックと手書き風、使う字だけ埋め込む `scripts/embed_fonts.py`）と、具体の場面をコマ割りの手描き風の絵で描く「絵本モード」の部品入り）と、重なり・はみ出し・コントラストなどを見る描画検査（`scripts/check.mjs`、Playwright が必要）付き。描く前に、各ページで描くものと言うことを決める契約（`storyboard.md`）を書き、`scripts/check_contract.py` で検査する。動作・条件・場所を絵で言う部品（動作のバッジ、条件の関所、窓口・棚の形）と、文字を隠して絵だけで伝わるかを測る絵だけの試読（`scripts/picture_test.mjs`）と、美術の講評で見つけた原因を直す美術の仕上げ（`scripts/art_style.py`：低彩度の配色・絵の版・横長の図の見開き・文字組み）付き。 |
| [six-question-summary](six-question-summary/SKILL.md) | 任意の文書を、論文要約の6項目フォーマット（どんなもの？／どこがすごい？／キモ／検証／議論／次に読むもの）に並べ直す。原文にないことを足さない |
| [trial-reading](trial-reading/SKILL.md) | 文書の変更箇所を、立場の違う読者（主読者・専門家・初学者）に並列で試読させ、誤読・後退・反発を1つの表に統合する |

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
