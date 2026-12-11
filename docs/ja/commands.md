# 手動での実行とファイル索引

[繁體中文](../commands.md) | [English](../en/commands.md) | 日本語
繁體中文版（[commands.md](../commands.md)）が正本です。このページはその翻訳です。

ふだんは AI ツールに話しかけるだけで、AI がこれらのプログラムを実行します。このページは、ターミナルで自分で実行したい人や、各ファイルの役割を知りたい人のためのものです。

## 実行のしかた

すべてのプログラムは Python 3 の標準ライブラリだけを使い、`python3 -I`（Windows では `py -I`）で実行します。下のパスは clone のルートからのものです。インストールした場合は、インストール先フォルダー（グローバルは `~/.wilds-codex/`、プロジェクトは `<プロジェクト>/.wilds-codex/`）の中に同じパスがあります。名前（スキル、装備、武器、モンスター、素材、クエスト）は繁體中文、日本語、英語のどれでも指定できます。

## 装備構成

```bash
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills '弱點特效:5,挑戰者:5,黑蝕一體Ⅰ' --weapon-slots 3-3-3 --top 3
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills '弱點特效:5,挑戰者:5,黑蝕一體Ⅰ' --weapon-slots 3-3-3 --reach farm
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills 'Weakness Exploit:5,Agitator:5' --weapon-slots 3-3-3 --lang en
```

- `--skills`：目標スキルとレベル。シリーズスキルは名前で書きます。
- `--weapon`：ゲーム内の武器名。その武器のスロットとスキルが入ります。独自の名前には `--weapon-slots` も必要です。メイン武器とサブ武器が同じ防具一式を共有するときは 2 回指定し（例：`--weapon 武器A --weapon 武器B`）、1 構成にまとめて出力されます。
- `--charm`：鑑定護石を 1 つ加えます（インポート行は `charms.py` が表示します）。繰り返し指定できます。
- `--owned`：装飾品は所持リストにある種類だけを使い、護石は所持リストにある鑑定護石にすべての固定護石を加えて使います。同じ強さなら持っているほうを使います。リストにある護石だけを使いたいときは `--exclude 護石` を付けます。
- `--fill`：空きスロットに入れるスキル。優先順に書きます。シリーズスキルやグループスキルの名前も書けますが、装飾品は入れず、スコアにだけ加わります。構成は、スコア、装飾品を入れたあとに残る空きスロット、防御力の順に並びます。
- `--exclude`：名前が一致する防具と固定の護石を除きます。
- `--reach now|farm`：セーブデータの進行度で今作れる（`now`）、または素材を集めれば作れる（`farm`）防具と固定の護石だけを使います。Steam のみ。
- `--top N`：N 件の構成を表示します（1 から 5）。

すべてのオプションと出力は [`solver.md`](solver.md) を参照してください。

## 鑑定護石の順位付け

```bash
python3 -I .agents/skills/mhwilds-build/scripts/charms.py --skills '砲術:3,挑戰者:5' --top 5
```

- `--skills`：目標スキルとレベル。
- `--top`：表示する数。
- `--rarity`：指定したレア度だけ。例：`7,8`。
- `--item`：鑑定に使うアイテム。既定は光るお守り。
- `--weapon-weight`：武器スロットの重み。武器のスロットが足りないときに上げます。

抽選ルールと採点方法は [`charm-rules.md`](../../.agents/skills/mhwilds-build/references/charm-rules.md) を参照してください。

## 検索と進行度

```bash
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --gear 痛擊護石Ⅲ --gear 鎖刃龍γ
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --gear 合金充能斧
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --item 雌火龍的紅玉
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --quest 擊退護鎖刃龍
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --quests --star 9
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --reach
python3 -I .agents/skills/mhwilds-build/scripts/monster.py --monster 凍峰龍
```

- `--gear`：装備の解放条件、生産素材、素材の入手元。
- `--item`：素材を落とすモンスターと、報酬でもらえるクエスト。
- `--quest`：クエストの目標、先に完了するクエスト、開放されるクエスト、報酬。
- `--quests`：クエスト一覧。`--category`、`--star`、`--enemy` で絞り込めます。
- `--reach`：セーブデータを読み、HR、開放済みのクエスト、狩猟できるモンスター、そして今作れる装備、素材を集めれば作れる装備、未開放の装備を表示します。Steam のみ。

使い方とゲームファイルにない情報は [`progression.md`](../../.agents/skills/mhwilds-build/references/progression.md) を参照してください。

`monster.py` は大型モンスターの弱点を調べます。セーブデータは不要です。

- `--monster`：モンスター名。複数回指定できます。歴戦の個体などの変種の名前は、その原型のモンスターとして扱います。
- `--lang`：出力の言語。`zh-Hant`、`ja`、`en`。
- `--json`：モンスターごとに 1 つのオブジェクトを持つ、1 つの JSON 配列として出力します。

表示する内容と制限は [`monsters.md`](monsters.md) を参照してください。

## 装備構成の記録

```bash
python3 -I .agents/skills/mhwilds-build/scripts/sets.py show
python3 -I .agents/skills/mhwilds-build/scripts/sets.py check
```

- `show [名前 ...]`：記録した装備構成を表示します。Steam では足りない素材も付けます。
- `check`：記録に誤りがないか確認します。
- `ids <種類> <名前 ...>`：名前に対応するゲーム ID。記録を書くときに使います。

詳しくは [`build-records.md`](build-records.md) を参照してください。

## セーブ同期

```bash
python3 -I .agents/skills/mhwilds-sync/scripts/sync.py
```

- `--account`：同じパソコンに Steam アカウントが複数あるときに、アカウント ID を指定します。
- `--hunter`：同じセーブデータにハンターが複数いるときに、0 から 2 で指定します。
- `--save-dir`：別のセーブデータのフォルダー、またはそのコピーを読みます。
- `--no-backup`：今回はセーブデータのコピーを残しません。

詳しくは [`save-sync.md`](save-sync.md) を参照してください。

## データの更新

```bash
python3 -I .agents/skills/update/scripts/pull_data.py
```

- `--repo`、`--branch`：指定した GitHub リポジトリとブランチからダウンロードします。既定はインストール記録か git の設定に従います。

## インストーラー

`install.py` のオプションは [`install.md`](install.md) の「オプション」を参照してください。

## ファイル索引

このリポジトリには公開スキルが 3 つあり、コピーは 1 つだけで `.agents/skills/` にあります。

- `mhwilds-build`：装備構成スキル。構成の検索、護石の順位付け、ローカルでの求解、出力と講評、記録、モンスターの弱点の検索を行います。Steam ではセーブデータの進行度で使える装備を絞り、不足素材を表示します。
- `mhwilds-sync`：セーブ同期スキル。Steam 版セーブデータのコピーから、所持している護石と装飾品を読み取り、セーブデータの共用の読み取りプログラム（アイテムボックス、所持している装備、クリア済みのクエスト、出会ったモンスター、HR）も提供します。
- `update`：更新スキル。このリポジトリから最新の `data/` と `i18n/` をダウンロードします。

ドキュメント：

- [`README.md`](../../README.md)：用途、インストール、AI への話しかけ方。[`README.en.md`](../../README.en.md)、[`README.ja.md`](../../README.ja.md) は英語版と日本語版です。`docs/` の各ページには [`docs/en/`](../en/) に英語版、[`docs/ja/`](./) に日本語版があります。いずれも繁體中文版が正本です。
- [`install.md`](install.md)：インストーラー `install.py` の必要条件、質問（プラットフォームと Steam のセーブデータを含む）、範囲、リンクの場所、個人データと `settings.json`、更新、アンインストール、オプション。
- [`solver.md`](solver.md)：ソルバーのコマンド、出力、オプション。`--reach` と不足素材を含みます。
- [`monsters.md`](monsters.md)：モンスター検索が表示するもの、装備構成での使い方、出典と制限。
- [`save-sync.md`](save-sync.md)：自分が持っている護石と装飾品で組む方法。所持リスト、プラットフォーム、セーブ同期。
- [`build-records.md`](build-records.md)：装備構成の記録 `sets.json` と `sets.py` のコマンド。
- [`data.md`](data.md)：データの制限とデータの出典。
- [`ai-tools.md`](ai-tools.md)：対応する AI ツール、各ツールがスキルを読む場所、確認方法、Windows の注意事項。
- [`AGENTS.md`](../../AGENTS.md)：エージェント向けのプロジェクトルール（ディレクトリ、プライバシー、作業ルール、チェック、ドキュメント）。Codex と Antigravity はこれを直接読みます。[`CLAUDE.md`](../../CLAUDE.md) は Claude Code 向けで、`AGENTS.md` を取り込みます。

スキルと参考資料：

- [`mhwilds-build/SKILL.md`](../../.agents/skills/mhwilds-build/SKILL.md)：装備構成スキルの流れ、オプション、チェック用の数値。
- [`mhwilds-sync/SKILL.md`](../../.agents/skills/mhwilds-sync/SKILL.md)：セーブ同期スキルのコマンド、プラットフォームと設定、セーブデータの読み取り方。
- [`update/SKILL.md`](../../.agents/skills/update/SKILL.md)：更新スキルのコマンドと、変更されるファイル。
- [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md)：`data/`、`i18n/`、`local/sets.json`、所持リスト（`local/owned.json`）、ユーザー設定（`local/settings.json`）、インストール記録（`install.json`）のフィールド。
- [`charm-rules.md`](../../.agents/skills/mhwilds-build/references/charm-rules.md)：鑑定護石の抽選ルールと採点方法。
- [`artian.md`](../../.agents/skills/mhwilds-build/references/artian.md)：アーティア武器とゴグマジオス武器の生産、復元強化、採点ルール。
- [`progression.md`](../../.agents/skills/mhwilds-build/references/progression.md)：進行度の検索の使い方（`--reach` を含む）、どの装備にどの進行度（HR100、歴戦王、イベント）が必要か、除外する装備、ゲームファイルにない情報。
- [`builds/`](../../.agents/skills/mhwilds-build/references/builds/)：装備構成テンプレート：チャージアックス電鋸流（`chargeblade-saw.md`）、チャージアックスでゴグマジオスと戦う構成（`chargeblade-gogmazios.md`）、狩猟笛サポート（`huntinghorn-support.md`）。

データとプログラム：

- [`install.py`](../../install.py)：インストーラー。
- [`data/`](../../data/)：ゲームのデータテーブル（ゲーム ID をキーとする）：防具、強化ルール、装飾品、護石、スキル、武器（狩猟笛の旋律を含む）、鑑定護石のルール、アーティア武器のルール、生産素材、モンスターのドロップテーブル、モンスターの肉質と図鑑（`monsters.json`、大型モンスターの肉質、弱点、与える状態異常、おすすめ属性）、クエスト、装備の解放条件、ハンターランクの表（`hunter_rank.json`、ハンターポイントと HR の対応）、セーブデータ ID の対応表。
- [`i18n/`](../../i18n/)：`zh-Hant`、`ja`、`en` の各言語の名前、スキル効果の文章、UI 用語。
- [`mhwilds-build/scripts/`](../../.agents/skills/mhwilds-build/scripts/)：`solve.py` 装備構成ソルバー、`sets.py` 装備構成の記録、`charms.py` 鑑定護石のランキング、`progress.py` 解放条件、素材の入手元、クエスト、進行度の検索、`monster.py` モンスターの弱点の検索、`reach.py` セーブデータから到達できるクエスト、モンスター、装備を割り出す（`progress.py`、`solve.py`、`sets.py` が共用）、`gamedata.py` が `data/` と `i18n/` を読み込みます。
- [`mhwilds-sync/scripts/`](../../.agents/skills/mhwilds-sync/scripts/)：`sync.py` セーブ同期、`savefile.py` セーブデータと設定ファイルの共用の読み取りプログラム（同期も装備構成もここからセーブデータを読みます）。
