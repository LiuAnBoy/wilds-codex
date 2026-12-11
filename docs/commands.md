# 手動執行與檔案索引

繁體中文 | [English](en/commands.md) | [日本語](ja/commands.md)

平常跟 AI 工具說話就好，AI 會自己執行這些程式。這一頁給想自己在終端機執行的人，以及想知道每個檔案做什麼的人。

## 執行方式

所有程式都只用 Python 3 標準函式庫，一律用 `python3 -I`（Windows 用 `py -I`）執行。下面的路徑以 clone 的根目錄為準；裝好的版本在安裝資料夾裡（全域是 `~/.wilds-codex/`，專案是 `<專案>/.wilds-codex/`），裡面的路徑相同。名稱（技能、裝備、武器、魔物、素材、任務）用繁體中文、日文、英文任一種都可以。

## 配裝

```bash
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills '弱點特效:5,挑戰者:5,黑蝕一體Ⅰ' --weapon-slots 3-3-3 --top 3
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills '弱點特效:5,挑戰者:5,黑蝕一體Ⅰ' --weapon-slots 3-3-3 --reach farm
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills 'Weakness Exploit:5,Agitator:5' --weapon-slots 3-3-3 --lang en
```

- `--skills`：目標技能與等級，套裝技能直接寫名稱。
- `--weapon`：遊戲裡的武器名稱，帶入它的孔位與技能；自訂名稱要另外給 `--weapon-slots`。主武器與副武器共用一套防具時重複給（例如 `--weapon 武器甲 --weapon 武器乙`），合成一套印出。
- `--charm`：加入一顆鑑定護石（匯入行由 `charms.py` 印出），可重複。
- `--owned`：裝飾品只用持有清單裡的種類，護石用清單裡的鑑定護石加上全部固定護石，一樣好時用有的那顆；只想用清單裡的護石時加 `--exclude 護石`。
- `--fill`：空孔要補的技能，依優先順序；也可以寫套裝技能或組合技能名稱，它不放裝飾品，只計入評分。配裝依評分、補完後剩下的空孔、防禦的順序排名。
- `--exclude`：排除名稱符合的防具與固定護石。
- `--reach now|farm`：只用存檔進度現在做得出來（`now`）或刷得到（`farm`）的防具與固定護石，僅限 Steam。
- `--top N`：印出 N 套（1 到 5）。

全部選項與輸出說明請看 [`solver.md`](solver.md)。

## 鑑定護石排名

```bash
python3 -I .agents/skills/mhwilds-build/scripts/charms.py --skills '砲術:3,挑戰者:5' --top 5
```

- `--skills`：目標技能與等級。
- `--top`：列出幾顆。
- `--rarity`：只看指定稀有度，例如 `7,8`。
- `--item`：鑑定用的道具，預設是發光護符。
- `--weapon-weight`：武器孔的權重，武器孔不夠時調高。

抽選規則與評分方式請看 [`charm-rules.md`](../.agents/skills/mhwilds-build/references/charm-rules.md)。

## 查詢與進度

```bash
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --gear 痛擊護石Ⅲ --gear 鎖刃龍γ
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --gear 合金充能斧
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --item 雌火龍的紅玉
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --quest 擊退護鎖刃龍
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --quests --star 9
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --reach
python3 -I .agents/skills/mhwilds-build/scripts/monster.py --monster 凍峰龍
```

- `--gear`：裝備的解鎖條件、製作素材與素材來源。
- `--item`：素材從哪些魔物掉落、哪些任務獎勵。
- `--quest`：任務的目標、前置任務、開放的任務與獎勵。
- `--quests`：任務清單，可加 `--category`、`--star`、`--enemy` 篩選。
- `--reach`：讀存檔，列出 HR、開放的任務、可狩獵的魔物，以及現在做得出來、刷得到與還沒解鎖的裝備，僅限 Steam。

用法與遊戲檔沒有的資訊請看 [`progression.md`](../.agents/skills/mhwilds-build/references/progression.md)。

`monster.py` 查大型魔物的弱點，不需要存檔：

- `--monster`：魔物名稱，可重複；歷戰個體等變體名稱算它的原型魔物。
- `--lang`：輸出語言，`zh-Hant`、`ja` 或 `en`。
- `--json`：印成一個 JSON 陣列，每隻魔物一個物件。

列出的內容與限制請看 [`monsters.md`](monsters.md)。

## 配裝記錄

```bash
python3 -I .agents/skills/mhwilds-build/scripts/sets.py show
python3 -I .agents/skills/mhwilds-build/scripts/sets.py check
```

- `show [名稱 ...]`：顯示記錄的配裝，Steam 上會加上還缺的素材。
- `check`：檢查記錄有沒有錯。
- `ids <種類> <名稱 ...>`：查名稱對應的遊戲 ID，寫記錄時用。

詳細說明請看 [`build-records.md`](build-records.md)。

## 存檔同步

```bash
python3 -I .agents/skills/mhwilds-sync/scripts/sync.py
```

- `--account`：同一台電腦有多個 Steam 帳號時，指定帳號 ID。
- `--hunter`：同一個存檔有多個獵人時，指定 0 到 2。
- `--save-dir`：讀另一個存檔資料夾或它的複本。
- `--no-backup`：這次不另存存檔副本。

詳細說明請看 [`save-sync.md`](save-sync.md)。

## 更新資料

```bash
python3 -I .agents/skills/update/scripts/pull_data.py
```

- `--repo`、`--branch`：從指定的 GitHub repo 與分支下載，預設依安裝記錄或 git 設定。

## 安裝程式

`install.py` 的參數請看 [`install.md`](install.md) 的「參數」。

## 檔案索引

這個 repo 有三個公開技能，只有一份，放在 `.agents/skills/`：

- `mhwilds-build`：配裝技能，查配裝、排護石、本機求解、輸出與評語、記錄、查魔物弱點；在 Steam 上依存檔進度限制可用的裝備，並列出缺少的素材。
- `mhwilds-sync`：存檔同步技能，從 Steam 版存檔的副本讀出持有的護石與裝飾品，並提供讀取存檔（物品箱、持有的裝備、已完成的任務、遇過的魔物、HR）的共用程式。
- `update`：更新技能，從這個 repo 下載最新的 `data/` 與 `i18n/`。

文件：

- [`README.md`](../README.md)：用途、安裝與怎麼跟 AI 說；[`README.en.md`](../README.en.md)、[`README.ja.md`](../README.ja.md) 是英文與日文版。`docs/` 的每一頁在 [`docs/en/`](en/) 與 [`docs/ja/`](ja/) 各有英文與日文版，一律以繁體中文為準。
- [`install.md`](install.md)：安裝程式 `install.py` 的需求、提問（含平台與 Steam 存檔）、範圍、連結位置、個人資料與 `settings.json`、更新、解除安裝與參數。
- [`solver.md`](solver.md)：求解器的指令、輸出與選項，包含 `--reach` 與缺少的素材。
- [`monsters.md`](monsters.md)：魔物查詢列出什麼、配裝怎麼用它，以及資料來源與限制。
- [`save-sync.md`](save-sync.md)：用自己有的護石與裝飾品配裝，持有清單、平台與存檔同步。
- [`build-records.md`](build-records.md)：配裝記錄 `sets.json` 與 `sets.py` 的指令。
- [`data.md`](data.md)：資料的限制與資料來源。
- [`ai-tools.md`](ai-tools.md)：支援的 AI 工具、各工具讀取技能的位置、確認方式與 Windows 注意事項。
- [`AGENTS.md`](../AGENTS.md)：給 agent 的專案規則（目錄、隱私、工作規則、檢查、文件），Codex 與 Antigravity 直接讀它；[`CLAUDE.md`](../CLAUDE.md) 給 Claude Code，匯入 `AGENTS.md`。

技能與參考資料：

- [`mhwilds-build/SKILL.md`](../.agents/skills/mhwilds-build/SKILL.md)：配裝技能的流程、選項與檢查數字。
- [`mhwilds-sync/SKILL.md`](../.agents/skills/mhwilds-sync/SKILL.md)：存檔同步技能的指令、平台與設定，以及存檔讀取方式。
- [`update/SKILL.md`](../.agents/skills/update/SKILL.md)：更新技能的指令與它會改動的檔案。
- [`data-format.md`](../.agents/skills/mhwilds-build/references/data-format.md)：`data/`、`i18n/`、`local/sets.json`、持有清單（`local/owned.json`）、使用者設定（`local/settings.json`）與安裝記錄（`install.json`）的欄位。
- [`charm-rules.md`](../.agents/skills/mhwilds-build/references/charm-rules.md)：鑑定護石的抽選規則與評分方式。
- [`artian.md`](../.agents/skills/mhwilds-build/references/artian.md)：機械武器、巨戟武器的製作、復元強化與評分規則。
- [`progression.md`](../.agents/skills/mhwilds-build/references/progression.md)：進度查詢的用法（含 `--reach`）、哪些裝備需要什麼進度（HR100、歷戰王、活動）、要排除的裝備，以及遊戲檔沒有的資訊。
- [`builds/`](../.agents/skills/mhwilds-build/references/builds/)：配裝模板：盾斧電鋸流（`chargeblade-saw.md`）、盾斧對巨戟龍（`chargeblade-gogmazios.md`）、狩獵笛輔助（`huntinghorn-support.md`）。

資料與程式：

- [`install.py`](../install.py)：安裝程式。
- [`data/`](../data/)：遊戲資料表（以遊戲 ID 為鍵）：防具、強化規則、裝飾品、護石、技能、武器（含狩獵笛旋律）、鑑定護石規則、機械武器規則、製作素材、魔物掉落表、魔物肉質與圖鑑（`monsters.json`，大型魔物的肉質、弱點、會造成的異常與推薦屬性）、任務、裝備解鎖條件、獵人等級表（`hunter_rank.json`，獵人點數對應 HR）、存檔編號對照。
- [`i18n/`](../i18n/)：`zh-Hant`、`ja`、`en` 各語言的名稱、技能效果文字與介面用語。
- [`mhwilds-build/scripts/`](../.agents/skills/mhwilds-build/scripts/)：`solve.py` 配裝求解器、`sets.py` 配裝記錄、`charms.py` 鑑定護石排名、`progress.py` 解鎖條件、素材來源、任務與進度查詢、`monster.py` 魔物弱點查詢、`reach.py` 依存檔算出可到達的任務、魔物與裝備（`progress.py`、`solve.py`、`sets.py` 共用）、`gamedata.py` 讀取 `data/` 與 `i18n/`。
- [`mhwilds-sync/scripts/`](../.agents/skills/mhwilds-sync/scripts/)：`sync.py` 存檔同步、`savefile.py` 讀存檔與設定檔的共用程式（同步與配裝都從這裡讀存檔）。
