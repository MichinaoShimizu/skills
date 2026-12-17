# order-relay を分業モードで作った一式

[分業モード](../../roles/README.md)を通しで試した記録。1人で作った [order-relay.html](../order-relay.html) と同じ題材を、
構成作家・イラストレーター・コピーライターのサブエージェントに分けて作った。

| ファイル | 書いた役 |
|---|---|
| [source.md](source.md) | 原文（架空の仕様書。order-relay.html に合わせて後から書き起こした） |
| [storyboard.md](storyboard.md) | 構成作家（契約）。p4 の言うことは、組み上げの後に編集者が直した |
| [copy.md](copy.md) | コピーライター（差し戻し1回の後） |
| [book.html](book.html) | イラストレーターの `figures.html` に、編集者が `merge_copy.py` で文を差し込んだもの |

検査：`check.mjs` はエラー0・警告0。`check_contract.py storyboard.md --html book.html` はエラー0・警告7。
警告のうち6件は、試した後に足した「言うことに動作の言葉を入れない」の警告で、この契約が古い決まりで書かれたことを示す。
残る1件は p4 の「在庫を確かめる」（p8 の札の言葉。p4 では「在庫はある？」の関門として描いている）。

試して分かったことと、それを受けて直した決まりは [roles/README.md](../../roles/README.md) の「通しで試した結果」にある。
