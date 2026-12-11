# 装備構成の記録

[繁體中文](../build-records.md) | [English](../en/build-records.md) | 日本語
繁體中文版（[build-records.md](../build-records.md)）が正本です。このページはその翻訳です。

あなたのために組んだ装備は `.agents/skills/mhwilds-build/local/sets.json` に記録されます。このフォルダは git に入りません。ファイルにはゲーム ID だけを保存します：進行度、武器（アーティア武器のパーツ、復元ボーナス、シリーズスキルとグループスキルを含む）、鑑定護石、装備構成一式。ファイル形式は [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md)、記録とチェックの流れは [`mhwilds-build/SKILL.md`](../../.agents/skills/mhwilds-build/SKILL.md) を参照してください。

## コマンド

- `sets.py show` は毎回 `data/` から防御力、耐性、スキル、シリーズスキルを再計算し、出力はソルバーと同じです。複数の武器を記録した構成は 1 構成にまとめて出力され、形式はソルバーで `--weapon` を複数指定したときと同じです。パーツ表の防具の上にメイン武器とサブ武器が並び、各武器は記録されている自分の装飾品をそのまま使い、メモと警告は各武器の名前の下に出ます。
- `sets.py check` はすべての構成と、どの構成にも使われていない武器と護石をチェックします：ID が存在するか、装飾品が収まるか、スキルが上限を超えていないか、復元ボーナスがゲームの制限を超えていないか。形式の誤りは、どの項目かを一覧で示します。
- `sets.py ids <種類> <名前>` は名前に対応するゲーム ID を調べます。記録を書くときに使います。
