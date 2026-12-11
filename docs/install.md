# 安裝

繁體中文 | [English](en/install.md) | [日本語](ja/install.md)

`install.py` 是單一檔案的安裝程式：下載這個 repo，把三個公開技能（`mhwilds-build`、`mhwilds-sync`、`update`）與 `data/`、`i18n/` 裝到一個資料夾，再替你選的 AI 工具建立連結。不需要 clone、npm 或任何套件管理工具。

## 需求

需要 Python 3.9 或更新的版本，只用標準函式庫，不必安裝其他套件。用下列指令確認版本：

- Linux、macOS：`python3 --version`
- Windows：`py --version`

沒有的話，從 <https://www.python.org/downloads/> 下載安裝。

## 安裝

Linux、macOS（bash、zsh）：

```bash
d=$(mktemp -d) && curl -fsSL https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -o "$d/install.py" && python3 -I "$d/install.py"
```

Windows PowerShell：

```powershell
$d = Join-Path $env:TEMP "wilds-codex-install-$([guid]::NewGuid())"; try { New-Item -ItemType Directory $d -ErrorAction Stop | Out-Null; Invoke-WebRequest https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -OutFile "$d\install.py" -ErrorAction Stop; py -I "$d\install.py" } catch { Write-Error $_ }
```

`install.py` 下載到一個新建的私有暫存資料夾（不是目前的資料夾），並用 Python 的 `-I`（隔離）參數執行；專案安裝要在專案資料夾裡執行（或加 `--dir`）。

已經 clone 了這個 repo 的話，在 clone 裡執行 `python3 install.py`，會從 clone 複製，不再下載；每個 `local/` 與 `__pycache__/` 都不會被複製。安裝完成後請重新開啟 AI 工具。

## 安裝時的提問

不加 `--tools` 與 `--scope` 時，`install.py` 依序問兩件事：

1. 安裝給哪些 AI 工具：Claude Code、Codex、Antigravity（App、IDE、agy CLI）。方向鍵移動，空白鍵勾選或取消，Enter 確認，至少要勾一個。
2. 安裝範圍：全域（預設已選）或專案（目前所在的資料夾）。

只給 `--tools` 時，這兩個問題都跳過，並安裝到全域；要裝到專案，同時加 `--scope project`。沒有終端機可以互動時（例如在腳本裡執行），必須給 `--tools`，詳見「參數」。

有終端機、也沒有給 `--platform` 時，接著問第三件事，不論前兩個問題有沒有跳過：

3. 玩的平台：Steam、PS5 或其他。預設停在目前已記錄的選擇，沒有記錄就停在 Steam。

選 Steam 時，在搜尋任何存檔之前，安裝程式先印出讀取存檔的好處，下面接著警告，再問是否允許讀取存檔：

```text
讀取存檔 / Reading your save
  好處 / What you get:
  - 用你持有的護石與裝飾品配裝。
  - 依你的進度，只用做得出來或刷得到的裝備配裝。
  - 配裝後列出每套還缺的素材。
  警告 / Warning:
  - 存檔裡有你的 Steam ID；讀到的內容只留在這台電腦的 local/，不會上傳或提交。
  - 只讀存檔的複本，Steam 資料夾裡的原始存檔不會被更動。
允許讀取存檔？ / Allow reading your save? [y/N]
```

（實際畫面每句都有中英對照。）預設是否，只有明確回答 `y` 或 `yes` 才算允許。

- 允許：記錄 `read_save: true`，檔案複製完成後，到 Steam 已知的位置（Windows、WSL、Linux、Proton）找遊戲存檔，並把存檔資料夾與帳號 ID 記進 `settings.json`（見下一節）：
  - 找到一個存檔：直接記錄，並印出存檔路徑與帳號 ID。
  - 找到多個帳號的存檔：列出來讓你選一個。
  - 找不到：請你輸入路徑。路徑必須在 Steam 的 `userdata` 底下，而且資料夾裡有 `data001Slot.bin`，帳號 ID 就是從這個路徑取得；輸入後會印出存檔路徑與帳號 ID，等你確認才進行下一步，不對就重新輸入。留空代表先不記錄存檔，只記錄平台與同意，之後執行 `sync.py` 時會再找一次。
- 不允許：記錄 `platform: steam` 與 `read_save: false`，並移除 `save_dir`、`account` 與 `hunter`，不搜尋任何存檔。之後的行為與其他平台相同：所有讀存檔的流程都略過，存檔同步只印一行說明讀取存檔是關閉的與開啟的方法，並正常結束。

不論回答什麼，安裝程式都會印出之後可以更改：重新執行安裝、執行 `install.py --read-save yes|no`，或請 AI 工具允許讀取存檔（AI 工具會對安裝資料夾執行 `install.py --read-save yes`，或直接把 `settings.json` 的 `read_save` 設為 `true`）。

選 PS5 或其他時，只記錄平台，不問讀取存檔。這兩個平台讀不到存檔，所以所有讀存檔的流程都略過：配裝、`sets.py show` 與 `progress.py --reach` 不讀存檔，也不顯示缺少的素材，存檔同步只印一行「這個平台沒有存檔資料」並正常結束。

之後要換平台，可以重新執行安裝（會再問一次，並停在目前的選擇）、執行 `install.py --platform steam|ps5|other`，或請 AI 工具直接更新 `settings.json` 的 `platform`。沒有終端機時：只給 `--platform steam`，同意記為 `read_save: false`、不搜尋存檔；`--read-save yes|no` 或 `--save-dir` 直接回答這個問題。沒有終端機、也沒有給 `--platform` 或 `--read-save` 時，平台相關設定維持原樣。

## 範圍與連結位置

全域安裝讓所有專案共用；專案安裝只給目前資料夾的專案用。每個選到的工具，在它自己的技能資料夾裡，為每個技能建立一個連結，指向安裝資料夾裡的 `.agents/skills/<名稱>`：

| 工具 | 全域 | 專案 |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |
| Antigravity（App、IDE、agy CLI） | `~/.gemini/config/skills/` | `.agents/skills/` |

專案範圍裡，Codex 與 Antigravity 共用同一組 `.agents/skills/` 連結。Linux 與 macOS 用符號連結，Windows 用目錄連接點（junction），兩者都不需要系統管理員權限。

連結的路徑上如果已經有東西、而且不是 `install.py` 建立的，就不會動它，只在結尾回報為「略過」。

Gemini CLI 已由 Antigravity CLI（`agy`）取代，安裝程式不再為它建立連結：`--tools gemini` 與 `--tools agy` 都當成 `antigravity`。舊版安裝記錄過 Gemini CLI 的話，重新安裝會改裝 Antigravity；全域安裝還會移除舊的 `~/.gemini/skills/` 連結（只移除指向安裝資料夾的），以免 agy CLI 把技能列兩次。

## 安裝資料夾與個人資料

全域安裝的資料夾是 `~/.wilds-codex/`，專案安裝的是 `<專案>/.wilds-codex/`。它保留這個 repo 的目錄結構，內容有：

- `.agents/skills/`：三個技能。
- `data/`、`i18n/`：遊戲資料表與各語言文字。
- `install.py`：安裝程式的副本，解除安裝時用它，也用來之後更改讀取存檔的設定（`--read-save yes|no`）。
- `install.json`：安裝記錄，欄位如下。

| 欄位 | 內容 |
|---|---|
| `repo` | 下載來源的 GitHub repo。 |
| `branch` | 下載來源的分支。 |
| `scope` | `global` 或 `project`。 |
| `tools` | 已安裝的工具。 |
| `links` | 建立過的每個連結路徑。 |
| `installed` | 最近一次安裝的時間。 |

個人資料放在 `.wilds-codex/.agents/skills/mhwilds-build/local/`：使用者設定 `settings.json`、配裝記錄、持有清單、存檔副本。安裝會在那裡寫入內容為 `*` 的 `.gitignore`，所以專案安裝不會把個人資料提交進專案的 git。安裝、重新安裝與一般的解除安裝都不會動 `local/`。

`settings.json` 是唯一的使用者設定檔，所有需要設定的腳本都只從這裡讀，欄位如下。

| 欄位 | 內容 | 誰寫入 |
|---|---|---|
| `lang` | 顯示語言：`zh-Hant`、`ja` 或 `en`。 | AI 工具，在你要求換語言時。 |
| `platform` | `steam`、`ps5` 或 `other`。只有 `steam` 讀得到存檔，其他值或沒有這個欄位時，所有讀存檔的部分都略過。 | 安裝程式、`sync.py`，或你要求換平台時的 AI 工具。 |
| `read_save` | `true` 代表你允許讀取存檔，`false` 代表拒絕。只有 `platform` 是 `steam` 而且 `read_save` 是 `true` 時才讀存檔；沒有這個欄位等於不允許，同步、配裝與查詢都略過存檔。選「否」會一併移除 `save_dir`、`account` 與 `hunter`。 | 安裝程式（提問、`--read-save`），或你允許讀取存檔時的 AI 工具。 |
| `save_dir` | Steam 存檔資料夾：`<Steam>/userdata/<帳號 ID>/2246340/remote/win64_save`。 | 安裝程式、`sync.py`。 |
| `account` | 32 位元的 Steam 帳號 ID（數字），自成一個欄位，與 `save_dir` 路徑裡的帳號 ID 相同。兩者不一致時，每個讀存檔的指令都會停下並顯示錯誤，請你重新設定存檔（重新執行安裝，或 `sync.py --account`）。 | 安裝程式、`sync.py`。 |
| `hunter` | 一個存檔有多個有裝備的獵人時，要讀哪一個（0 到 2）。換了帳號就會清掉。 | `sync.py --hunter`。 |

寫入一個欄位只動那個欄位，只有兩個例外：換了帳號會清掉 `hunter`，選「否」會移除 `save_dir`、`account` 與 `hunter`。檔案含有你的帳號 ID，權限是只有本人可讀寫（0600），只留在不進 git 的 `local/`。讀取存檔時，每天第一次讀取（同步、配裝或查詢，先到先算）會在 `local/save-backup/<日期>/` 另外保留一份存檔副本，這些副本也含有你的 Steam ID，同樣只留在 `local/`。欄位格式的完整說明在 [`data-format.md`](../.agents/skills/mhwilds-build/references/data-format.md)。

## 更新

更新有兩種：

- 重新執行安裝：換掉技能、`data/` 與 `i18n/` 為最新版，保留 `local/`，並補上新選的工具的連結。
- 遊戲改版後只更新資料：對 AI 工具說「更新資料」，`update` 技能會下載最新的 `data/` 與 `i18n/`；它從 `install.json` 讀取下載來源。

## 解除安裝

Linux、macOS，全域：

```bash
python3 -I ~/.wilds-codex/install.py uninstall
```

Linux、macOS，專案（在專案資料夾裡執行）：

```bash
python3 -I .wilds-codex/install.py uninstall --scope project
```

Windows PowerShell 不會展開 `~`，所以寫完整路徑。全域：

```powershell
py -I "$HOME\.wilds-codex\install.py" uninstall
```

專案（在專案資料夾裡執行）：

```powershell
py -I .wilds-codex\install.py uninstall --scope project
```

只會移除 `install.py` 自己建立的連結（而且只在連結仍指向安裝資料夾時）與它複製的檔案，保留 `local/`。`<安裝資料夾>/install.py` 與 `install.json` 也會留在 `local/` 旁邊，所以之後仍可執行 `python3 -I ~/.wilds-codex/install.py uninstall --purge`（Windows：`py -I "$HOME\.wilds-codex\install.py" uninstall --purge`），把全部刪乾淨。要在這次就連 `local/` 一起刪除，加 `--purge`，它會要求輸入 `yes` 確認；加 `--yes` 則不再詢問。

## 參數

```bash
python3 install.py [install|uninstall] [--tools claude,codex,antigravity] \
  [--scope global|project] [--dir <專案資料夾>] [--source <clone>] \
  [--platform steam|ps5|other] [--read-save yes|no] [--save-dir <資料夾>] [--purge] [--yes]
```

| 參數 | 作用 |
|---|---|
| `--tools` | 以逗號分隔的工具：`claude`、`codex`、`antigravity`（`gemini` 與 `agy` 也代表 `antigravity`）。給了就前兩個問題都跳過，範圍預設為全域，除非同時給 `--scope project`。 |
| `--scope` | `global`（預設）或 `project`。給了就不再問第二個問題。 |
| `--dir` | `--scope project` 的專案資料夾，預設是目前的資料夾。 |
| `--source` | 從這個 clone 複製，不下載。 |
| `--platform` | `steam`、`ps5` 或 `other`。給了就不再問平台，沒有終端機也能設定。沒有終端機而且只給 `steam`（沒有 `--read-save`、`--save-dir`）時，記錄 `read_save: false`，不搜尋存檔。 |
| `--read-save` | `yes` 或 `no`：直接回答「允許讀取存檔？」，不再顯示提問。單獨給它（不加 `--tools`、`--platform`、`--save-dir`、`--source`）時，只改既有安裝的 `settings.json` 裡這個答案，不需要終端機，也不問工具與範圍、不複製檔案、不下載：`yes` 在還沒有存檔記錄時才去找存檔，`no` 移除 `save_dir`、`account` 與 `hunter`。寫入的位置依序是：這個 `install.py` 所在、有 `install.json` 的安裝資料夾；`--scope`（與 `--dir`）指定的安裝資料夾；它所在的 repo。與 `--platform ps5|other` 一起給，或那個安裝沒有記錄 Steam 平台，會顯示錯誤。 |
| `--save-dir` | 只用於 Steam：存檔的 `win64_save` 資料夾，或含有 `userdata` 的 Steam 資料夾，不再自動搜尋；同樣必須在 Steam 的 `userdata` 底下，且有 `data001Slot.bin`。單獨給它就等於 `--platform steam --read-save yes`，與其他平台或 `--read-save no` 一起給會顯示錯誤。底下有多個帳號的存檔而沒有終端機可選時，請改給其中一個帳號的 `win64_save` 資料夾。 |
| `--purge` | 只用於 `uninstall`：連 `local/` 一起刪除。 |
| `--yes` | 只與 `--purge` 一起用：不再詢問。 |

結束代碼：0 完成；1 參數錯誤、沒有選任何工具、`--read-save` 與非 Steam 平台並用（或那個安裝沒有記錄 Steam 平台），或 `--save-dir` 底下找不到存檔；2 下載、壓縮檔或檔案錯誤。每個錯誤只印一行 `error:`。

## Windows

用 `py` 執行（上面的 PowerShell 指令已經是）。Windows 的連結是目錄連接點，不需要系統管理員權限。選單的方向鍵、空白鍵與 Enter 用法與 Linux、macOS 相同。
