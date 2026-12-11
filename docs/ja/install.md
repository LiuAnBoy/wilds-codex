# インストール

[繁體中文](../install.md) | [English](../en/install.md) | 日本語
繁體中文版（[install.md](../install.md)）が正本です。このページはその翻訳です。

`install.py` は 1 ファイルのインストーラーです。このリポジトリをダウンロードし、3 つの公開スキル（`mhwilds-build`、`mhwilds-sync`、`update`）と `data/`、`i18n/` を 1 つのフォルダーに置き、選んだ AI ツール向けにリンクを作ります。clone も npm もほかのパッケージ管理ツールも不要です。

## 必要なもの

Python 3.9 以降が必要です。標準ライブラリだけを使うので、ほかに入れるものはありません。バージョンは次のコマンドで確認します。

- Linux、macOS：`python3 --version`
- Windows：`py --version`

入っていない場合は <https://www.python.org/downloads/> からダウンロードしてインストールします。

## インストール

Linux、macOS（bash、zsh）：

```bash
d=$(mktemp -d) && curl -fsSL https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -o "$d/install.py" && python3 -I "$d/install.py"
```

Windows PowerShell：

```powershell
$d = Join-Path $env:TEMP "wilds-codex-install-$([guid]::NewGuid())"; try { New-Item -ItemType Directory $d -ErrorAction Stop | Out-Null; Invoke-WebRequest https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -OutFile "$d\install.py" -ErrorAction Stop; py -I "$d\install.py" } catch { Write-Error $_ }
```

`install.py` は新しく作った専用の一時フォルダー（現在のフォルダーではありません）にダウンロードされ、Python の `-I`（分離）オプションで実行されます。プロジェクトインストールは、プロジェクトのフォルダーの中で実行します（または `--dir` を付けます）。

すでにこのリポジトリを clone している場合は、clone の中で `python3 install.py` を実行します。clone からコピーし、ダウンロードはしません。`local/` と `__pycache__/` はコピーされません。インストール後は AI ツールを開き直してください。

## 質問の内容

`--tools` と `--scope` を付けないと、`install.py` は次の 2 つを順に尋ねます。

1. どの AI ツール向けにインストールするか：Claude Code、Codex、Antigravity（App、IDE、agy CLI）。矢印キーで移動し、スペースキーで選択を切り替え、Enter で確定します。少なくとも 1 つ選ぶ必要があります。
2. 範囲：グローバル（あらかじめ選択済み）またはプロジェクト（現在のフォルダー）。

`--tools` だけを指定すると、この 2 つの質問は省略され、グローバルにインストールされます。プロジェクトにインストールするには `--scope project` も付けます。対話できる端末がない場合（スクリプト内での実行など）は、`--tools` を指定する必要があります。「オプション」を参照してください。

端末があり、`--platform` も指定していないときは、最初の 2 つの質問を省略したかどうかにかかわらず、続けて 3 つ目を尋ねます。

3. 遊んでいるプラットフォーム：Steam、PS5、その他。すでに記録されている選択から始まり、記録がなければ Steam から始まります。

Steam を選ぶと、セーブデータを探す前に、インストーラーがセーブデータを読む利点を表示し、その下に警告を続け、セーブデータを読むことを許可するかどうかを尋ねます。

```text
讀取存檔 / Reading your save
  好處 / What you get:
  - 所持している護石と装飾品で装備を組む。
  - 進行度に合わせて、作れる装備と素材を集めれば作れる装備だけで組む。
  - 装備構成のあとで、各構成にまだ足りない素材を表示する。
  警告 / Warning:
  - セーブデータにはあなたの Steam ID が含まれます。読み取った内容はこのパソコンの local/ にだけ残り、アップロードもコミットもされません。
  - 読むのはセーブデータのコピーだけで、Steam のフォルダーにある元のセーブデータは変更されません。
允許讀取存檔？ / Allow reading your save? [y/N]
```

（実際の画面では、各行が繁体字中国語と英語で表示されます。）既定は「いいえ」で、明示的な `y` または `yes` だけが許可になります。

- はい：`read_save: true` を記録し、ファイルのコピーが終わったあとで、インストーラーが Steam の既知の場所（Windows、WSL、Linux、Proton）でゲームのセーブデータを探し、セーブデータのフォルダーとアカウント ID を `settings.json` に記録します（次の節を参照）。
  - セーブデータが 1 つ見つかった場合：そのまま記録し、セーブデータのパスとアカウント ID を表示します。
  - 複数のアカウントのセーブデータが見つかった場合：一覧を表示し、1 つ選びます。
  - 見つからなかった場合：パスの入力を求めます。パスは Steam の `userdata` の中にあり、フォルダーに `data001Slot.bin` がある必要があります。アカウント ID はこのパスから取得します。入力するとセーブデータのパスとアカウント ID を表示し、確認を待ってから次に進みます。違っていれば入力し直します。空のまま答えると、プラットフォームと許可だけを記録し、あとで `sync.py` を実行したときにもう一度探します。
- いいえ：`platform: steam` と `read_save: false` を記録し、`save_dir`、`account`、`hunter` を削除します。セーブデータは探しません。以後は他のプラットフォームと同じ扱いで、セーブデータを読むすべての処理を省き、セーブ同期は、セーブデータの読み取りがオフであることと有効にする方法を 1 行で表示して正常終了します。

どちらを選んでも、あとから変更できることをインストーラーが表示します：インストーラーを再実行する、`install.py --read-save yes|no` を実行する、または AI ツールにセーブデータの読み取りを許可してもらう（AI ツールはインストール先フォルダーで `install.py --read-save yes` を実行するか、`settings.json` の `read_save` を `true` にします）。

PS5 またはその他を選ぶと、プラットフォームだけを記録し、セーブデータの読み取りは尋ねません。これらのプラットフォームはセーブデータを読めないので、セーブデータを読むすべての処理を省きます。装備構成、`sets.py show`、`progress.py --reach` はセーブデータを読まず、不足素材も表示せず、セーブ同期は「このプラットフォームにはセーブデータがありません」という 1 行だけを表示して正常終了します。

あとからプラットフォームを変えるには、インストーラーを再実行する（もう一度尋ね、現在の選択から始まります）、`install.py --platform steam|ps5|other` を実行する、または AI ツールに `settings.json` の `platform` を更新してもらいます。端末がないときは、`--platform steam` だけなら `read_save: false` を記録してセーブデータは探さず、`--read-save yes|no` または `--save-dir` がこの質問に答えます。端末がなく `--platform` も `--read-save` も指定していないときは、プラットフォームに関する設定はそのままです。

## 範囲とリンクの場所

グローバルインストールはすべてのプロジェクトで共有され、プロジェクトインストールは現在のフォルダーのプロジェクトだけで使われます。選んだツールごとに、そのツール自身のスキルフォルダーにスキルごとのリンクが 1 つ作られ、インストール先フォルダーの `.agents/skills/<名前>` を指します。

| ツール | グローバル | プロジェクト |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |
| Antigravity（App、IDE、agy CLI） | `~/.gemini/config/skills/` | `.agents/skills/` |

プロジェクトの範囲では、Codex と Antigravity は同じ 1 組の `.agents/skills/` リンクを共有します。Linux と macOS ではシンボリックリンク、Windows ではディレクトリジャンクションを使い、どちらも管理者権限は不要です。

リンクのパスにすでに何かがあり、それが `install.py` の作ったものでない場合は、触れずに残し、最後に「スキップ」として報告します。

Gemini CLI は Antigravity CLI（`agy`）に置き換えられたため、インストーラーはそのリンクを作らなくなりました。`--tools gemini` と `--tools agy` はどちらも `antigravity` として扱います。古いインストールが Gemini CLI を記録していれば、再インストールで代わりに Antigravity をインストールし、グローバルの場合は古い `~/.gemini/skills/` のリンク（インストール先フォルダーを指すものだけ）も削除して、agy CLI がスキルを二重に表示しないようにします。

## インストール先フォルダーと個人データ

インストール先フォルダーは、グローバルでは `~/.wilds-codex/`、プロジェクトでは `<プロジェクト>/.wilds-codex/` です。このリポジトリのディレクトリ構成をそのまま保ち、次を収めます。

- `.agents/skills/`：3 つのスキル。
- `data/`、`i18n/`：ゲームのデータテーブルと各言語の文章。
- `install.py`：インストーラーのコピー。アンインストールと、あとからセーブデータの読み取り設定を変えるとき（`--read-save yes|no`）に使います。
- `install.json`：インストールの記録。フィールドは次のとおりです。

| フィールド | 内容 |
|---|---|
| `repo` | ダウンロード元の GitHub リポジトリ。 |
| `branch` | ダウンロード元のブランチ。 |
| `scope` | `global` または `project`。 |
| `tools` | インストール済みのツール。 |
| `links` | 作成したすべてのリンクのパス。 |
| `installed` | 直近のインストールの時刻。 |

個人データは `.wilds-codex/.agents/skills/mhwilds-build/local/` に置かれます。ユーザー設定 `settings.json`、装備構成の記録、所持リスト、セーブデータのコピーです。インストールはそこに内容が `*` の `.gitignore` を書くので、プロジェクトインストールでも個人データがプロジェクトの git にコミットされることはありません。インストール、再インストール、通常のアンインストールは `local/` に触れません。

`settings.json` は唯一のユーザー設定ファイルで、設定が必要なスクリプトはすべてここだけから読みます。フィールドは次のとおりです。

| フィールド | 内容 | 書き込むもの |
|---|---|---|
| `lang` | 表示言語：`zh-Hant`、`ja`、`en`。 | 別の言語を頼んだときの AI ツール。 |
| `platform` | `steam`、`ps5`、`other`。セーブデータを読めるのは `steam` だけで、それ以外の値やフィールドがないときは、セーブデータを読むすべての処理を省きます。 | インストーラー、`sync.py`、またはプラットフォームの変更を頼んだときの AI ツール。 |
| `read_save` | セーブデータの読み取りを許可したときは `true`、断ったときは `false`。セーブデータを読むのは `platform` が `steam` で `read_save` が `true` のときだけです。フィールドがないときは未許可として扱い、同期、装備構成、検索はセーブデータを読みません。「いいえ」を選ぶと `save_dir`、`account`、`hunter` も削除されます。 | インストーラー（質問、`--read-save`）、またはセーブデータの読み取りを許可したときの AI ツール。 |
| `save_dir` | Steam のセーブデータのフォルダー：`<Steam>/userdata/<アカウント ID>/2246340/remote/win64_save`。 | インストーラー、`sync.py`。 |
| `account` | 32 ビットの Steam アカウント ID（数字）。独立したフィールドで、`save_dir` のパスにあるアカウント ID と同じ値です。両者が食い違うと、セーブデータを読むすべてのコマンドがエラーで止まり、セーブデータの設定をやり直すよう求めます（インストーラーを再実行するか、`sync.py --account`）。 | インストーラー、`sync.py`。 |
| `hunter` | 1 つのセーブデータに装備を持つハンターが複数いるときに、どのハンターを読むか（0〜2）。アカウントが変わると消去されます。 | `sync.py --hunter`。 |

1 つのフィールドを書き込んでも、そのフィールドしか変わりません。例外は 2 つで、アカウントが変わると `hunter` が消去され、「いいえ」を選ぶと `save_dir`、`account`、`hunter` が削除されます。このファイルにはアカウント ID が入っているので、本人だけが読み書きできる権限（0600）で保存され、git に入らない `local/` にだけ置かれます。セーブデータを読むとき、その日の最初の読み取り（同期、装備構成、検索のうち最初に実行されたもの）では、セーブデータのコピーが `local/save-backup/<日付>/` にも残ります。このコピーにもあなたの Steam ID が含まれ、`local/` にだけ置かれます。フィールドの詳しい説明は [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md) にあります。

## 更新

更新には 2 つの方法があります。

- インストールをもう一度実行する：スキル、`data/`、`i18n/` を最新版に置き換え、`local/` は残し、新しく選んだツールのリンクを追加します。
- ゲームのアップデート後にデータだけ更新する：AI ツールに「更新資料」（データを更新）と話しかけると、`update` スキルが最新の `data/` と `i18n/` をダウンロードします。ダウンロード元は `install.json` から読み取ります。

## アンインストール

Linux、macOS、グローバル：

```bash
python3 -I ~/.wilds-codex/install.py uninstall
```

Linux、macOS、プロジェクト（プロジェクトのフォルダーで実行）：

```bash
python3 -I .wilds-codex/install.py uninstall --scope project
```

Windows PowerShell は `~` を展開しないので、フルパスで書きます。グローバル：

```powershell
py -I "$HOME\.wilds-codex\install.py" uninstall
```

プロジェクト（プロジェクトのフォルダーで実行）：

```powershell
py -I .wilds-codex\install.py uninstall --scope project
```

`install.py` が作ったリンク（インストール先フォルダーを指している間だけ）とコピーしたファイルだけを削除し、`local/` は残します。`<インストール先フォルダー>/install.py` と `install.json` も `local/` の隣に残るので、あとから `python3 -I ~/.wilds-codex/install.py uninstall --purge`（Windows：`py -I "$HOME\.wilds-codex\install.py" uninstall --purge`）を実行してすべて削除できます。今回の実行で `local/` も削除するには `--purge` を付けます。`yes` の入力を求められ、`--yes` を付けると確認を省略します。

## オプション

```bash
python3 install.py [install|uninstall] [--tools claude,codex,antigravity] \
  [--scope global|project] [--dir <プロジェクトのフォルダー>] [--source <clone>] \
  [--platform steam|ps5|other] [--read-save yes|no] [--save-dir <フォルダー>] [--purge] [--yes]
```

| オプション | 働き |
|---|---|
| `--tools` | カンマ区切りのツール：`claude`、`codex`、`antigravity`（`gemini` と `agy` も `antigravity` を意味します）。指定すると最初の 2 つの質問が省略され、`--scope project` も指定しない限り範囲はグローバルです。 |
| `--scope` | `global`（既定）または `project`。指定すると 2 つ目の質問を省略します。 |
| `--dir` | `--scope project` のプロジェクトのフォルダー。既定は現在のフォルダー。 |
| `--source` | ダウンロードせず、この clone からコピーします。 |
| `--platform` | `steam`、`ps5`、`other`。指定するとプラットフォームを尋ねず、端末がなくても設定できます。端末がなく `steam` だけを指定した場合（`--read-save` も `--save-dir` もなし）は、`read_save: false` を記録し、セーブデータは探しません。 |
| `--read-save` | `yes` または `no`：「セーブデータの読み取りを許可しますか？」に答え、質問は表示されません。単独で指定すると（`--tools`、`--platform`、`--save-dir`、`--source` なし）、既存のインストールの `settings.json` にあるこの答えだけを変えます。端末は不要で、ツールや範囲の質問も、ファイルのコピーも、ダウンロードもありません。`yes` はセーブデータの記録がまだないときだけセーブデータを探し、`no` は `save_dir`、`account`、`hunter` を削除します。書き込み先は次の順です：この `install.py` がある、`install.json` を持つインストール先フォルダー、`--scope`（と `--dir`）が指すインストール先フォルダー、`install.py` があるリポジトリ。`--platform ps5\|other` と一緒に指定した場合、またはそのインストールに Steam が記録されていない場合はエラーになります。 |
| `--save-dir` | Steam 専用：探す代わりに、セーブデータの `win64_save` フォルダー、または `userdata` を含む Steam のフォルダーを指定します。こちらも Steam の `userdata` の中にあり、`data001Slot.bin` がある必要があります。単独で指定すると `--platform steam --read-save yes` と同じ意味になり、別のプラットフォームや `--read-save no` と一緒に指定するとエラーになります。その下に複数のアカウントのセーブデータがあり、選ぶための端末がないときは、代わりに 1 つのアカウントの `win64_save` フォルダーを指定します。 |
| `--purge` | `uninstall` 専用：`local/` も削除します。 |
| `--yes` | `--purge` と一緒にだけ使えます：確認しません。 |

終了コード：0 完了、1 引数エラー、ツール未選択、Steam 以外のプラットフォームでの `--read-save`（または Steam が記録されていないインストール）、または `--save-dir` の下にセーブデータがない、2 ダウンロード、アーカイブ、ファイルのエラー。エラーは `error:` の 1 行だけを出力します。

## Windows

`py` で実行します（上の PowerShell のコマンドはすでにそうなっています）。Windows のリンクはディレクトリジャンクションで、管理者権限は不要です。メニューの矢印キー、スペースキー、Enter の使い方は Linux、macOS と同じです。
