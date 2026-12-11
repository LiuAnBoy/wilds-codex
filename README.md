# wilds-codex

繁體中文 | [English](README.en.md) | [日本語](README.ja.md)

魔物獵人荒野（Monster Hunter Wilds）的配裝技能，支援 Claude Code、Codex 與 Antigravity（App、IDE，以及取代 Gemini CLI 的 `agy` CLI）。

- **配裝**：說出想玩的武器或玩法，就從遊戲資料配出整套裝備，附上裝飾品、技能、套裝技能與評語，也能記錄下來。機械武器另附製作與復原加成目標，狩獵笛另附旋律表。
- **護石**：列出鑑定護石能抽到的最佳組合。
- **查詢**：裝備的解鎖條件與製作素材、素材從哪隻魔物或哪個任務拿、任務的目標與獎勵，以及魔物的弱點、肉質與會造成的異常。
- **讀取存檔（僅限 Steam）**：以你持有的鑑定護石與裝飾品配裝，做得出來的固定護石也一起比較，兩者一樣好時優先用你已有的；只挑目前進度做得出來的裝備，並列出還缺的素材，包括還沒有的固定護石要刷的素材。

輸出支援繁體中文（預設）、日文、英文。全部在你的電腦上執行，只用 Python 3 標準函式庫，程式不連任何外部網站（只有安裝與更新資料時從 GitHub 下載）。存檔與個人資料只留在本機，不會上傳。

## 安裝

需要 Python 3.9 或更新的版本：用 `python3 --version`（Linux、macOS）或 `py --version`（Windows）確認，沒有的話到 <https://www.python.org/downloads/> 下載。

下載 `install.py` 並執行；檔案下載到一個新建的私有暫存資料夾（不是目前的資料夾），並用 Python 的 `-I`（隔離）參數執行，專案安裝請在專案資料夾裡執行（或加 `--dir`）。Linux、macOS（bash、zsh）：

```bash
d=$(mktemp -d) && curl -fsSL https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -o "$d/install.py" && python3 -I "$d/install.py"
```

Windows PowerShell：

```powershell
$d = Join-Path $env:TEMP "wilds-codex-install-$([guid]::NewGuid())"; try { New-Item -ItemType Directory $d -ErrorAction Stop | Out-Null; Invoke-WebRequest https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -OutFile "$d\install.py" -ErrorAction Stop; py -I "$d\install.py" } catch { Write-Error $_ }
```

它依序問三件事：要裝給哪些 AI 工具（方向鍵移動、空白鍵勾選、Enter 確認）、範圍（預設全域，或只裝在目前的專案）、玩的平台（Steam、PS5 或其他）。完整說明請看 [`docs/install.md`](docs/install.md)。

### 讀取存檔（Steam）

選 Steam 時會再問「允許讀取存檔？」（預設否）。允許後可以：

- 用你持有的護石與裝飾品配裝。
- 依你的進度，只用做得出來或刷得到的裝備配裝。
- 配裝後列出每套還缺的素材。

> [!WARNING]
> 存檔含有你的 Steam ID，讀到的內容只留在這台電腦的 `local/`，不會上傳或提交。只讀存檔的複本，Steam 資料夾裡的原始存檔不會被更動。

之後想改，重新執行安裝、執行 `install.py --read-save yes|no`，或請 AI 工具允許讀取存檔。PS5 與其他平台讀不到存檔，以上三項都不提供，配裝照常進行。

### 解除安裝

解除安裝會保留你的個人資料。Linux、macOS：

```bash
python3 -I ~/.wilds-codex/install.py uninstall
```

Windows PowerShell：

```powershell
py -I "$HOME\.wilds-codex\install.py" uninstall
```

## 怎麼用

裝好後開啟 AI 工具，直接說：

- 配裝：「幫我配一套裝備」「我要玩電鋸流」，缺什麼 AI 會再問你。
- 打指定魔物：「配一套打凍峰龍的火屬性充能斧」，屬性與技能都從本機的遊戲資料查，不上網。
- 查素材與任務：「雌火龍的紅玉哪裡拿」「合金充能斧要什麼素材」「γ 裝要打什麼任務」「擊退護鎖刃龍有什麼獎勵」。
- 查魔物：「凍峰龍弱什麼屬性」「凍峰龍哪裡比較硬」「凍峰龍會造成什麼異常」。
- 換語言：「改成英文」或 "switch to Japanese"。
- 換平台：「我換成 Steam」或 "I play on PS5 now"。
- 更新資料：遊戲改版後說「更新資料」。

### 需要讀取存檔（Steam）

下面這些要先允許讀取存檔；沒允許時都會略過存檔，直接配。

- 允許讀取：「允許讀取我的存檔」。
- 用自己的護石配：「用我身上的護石」「看我現在的護石能配出什麼」。
- 看進度：「我現在進度到哪」。
- 照進度配：配裝自動只用你現在做得出來的裝備，說「不管進度」就不限。
- 缺什麼素材：配裝後自動列出，再問「這個素材哪裡拿」。

想自己在終端機執行程式，或想知道每個檔案做什麼，請看 [`docs/commands.md`](docs/commands.md)。
