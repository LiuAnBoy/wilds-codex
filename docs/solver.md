# 求解器

繁體中文 | [English](en/solver.md) | [日本語](ja/solver.md)

配裝求解器是 `.agents/skills/mhwilds-build/scripts/solve.py`，全部在本機從 `data/` 與 `i18n/` 的遊戲資料表計算，不連任何配裝網站。完整流程與選項請看 [`mhwilds-build/SKILL.md`](../.agents/skills/mhwilds-build/SKILL.md)，資料檔的欄位請看 [`data-format.md`](../.agents/skills/mhwilds-build/references/data-format.md)。

## 指令

```bash
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills '<技能:等級,...,套裝技能>' \
  --weapon '<武器名稱>' [--weapon-slots 3-3-3] [--weapon-skills '<系列技能>,<組合技能>'] \
  [--artian '火:攻擊,攻擊,會心' --restore '<復原加成>' [--surge 屬性激化]] \
  [--charm '<護石匯入行>' ...] [--owned <持有清單>] \
  [--fill '<技能:上限,...>'] [--exclude '<正規表示式>' ...] [--min-resist '火:20'] \
  [--reach now|farm] [--top N]
```

## 輸出與選項

- 預設只印出最好的一套；`--top N` 印出 N 套，N 為 1 到 5，超出範圍會顯示錯誤並結束。問 AI 配裝時，說要幾套就會給幾套，沒說就給一套。
- 防禦顯示為「基礎（升滿）」，以升滿的總防禦排名，耐性技能 Lv3 加的防禦也算在內。名稱結尾的 `+` 是限界突破（HR100 後）的版本。
- `--weapon` 是遊戲武器時，會帶入它的鑲嵌槽與武器技能；`--weapon-skills` 填系列技能、組合技能或兩者，順序不拘。
- `--artian`、`--restore`、`--surge` 會在表格下方印出機械武器、巨戟武器的製作與復原加成目標。
- `--fill` 把推薦的裝飾品放進剩下的空孔；武器孔一律補滿到該孔的等級。
- `--exclude` 排除還做不出來的防具與固定護石（例如 `'γ$'`、`'\+$'`、`護石`）；`--min-resist` 設定耐性下限，不足時自動補耐性珠。
- `--reach now|farm` 只在 Steam 且允許讀取存檔時有效，依存檔的進度限制可用的防具與固定護石：`now` 只留下現在物品箱裡的素材做得出來（或已經持有）的，`farm` 再加上缺的素材可以從已開放的任務與可狩獵的魔物拿到的。鑑定護石、`--charm` 與指定的武器不受限制，`--exclude` 照常疊加；進度下沒有任何一套時結束代碼為 3。`+` 版本還需要 HR100。其他平台、不允許讀取存檔或讀不到存檔時，這個選項直接忽略。進度的算法請看 [`progression.md`](../.agents/skills/mhwilds-build/references/progression.md)。
- 缺少的素材只在 Steam 且允許讀取存檔時顯示：每套配裝的表格下方，從武器到護石，每件還缺東西的裝備一行，寫出素材與缺幾個，只列數量，不列從哪裡掉落（要問再用 `progress.py --item` 查）。每次執行都重新複製並讀取存檔（原本的存檔不會被動到，讀到的內容也不會留在 `local/`，所以數量是即時的；只有每天第一次讀取時，會在 `local/save-backup/<日期>/` 另外保留一份存檔副本）。物品箱的素材由上往下逐件扣掉，兩件裝備共用的素材只算一次；已持有的裝備不缺任何東西；武器還會算上往回升級的前幾把，直到存檔裡持有的那一把。沒有製作素材的裝備（機械武器、巨戟武器、自訂的武器名稱、鑑定護石）與 `+` 版本的限界突破不列入，防具強化素材與金幣也不在資料裡。其他平台或不允許讀取存檔時不讀存檔，也不顯示這幾行；存檔讀取失敗時只在標準錯誤印出一行警告，配裝照常輸出。`--json` 在讀到存檔時，每套多一個 `missing` 清單，什麼都不缺時為空清單。
- `--save <名稱>[:第幾套]` 把印出的某一套存成候選配裝（預設第 1 套）。
