# 配裝記錄

繁體中文 | [English](en/build-records.md) | [日本語](ja/build-records.md)

幫你配好的裝備記在 `.agents/skills/mhwilds-build/local/sets.json`，這個資料夾不進 git。檔案裡只存遊戲 ID：進度、武器（含機械武器的零件、復原加成與系列、組合技能）、鑑定護石、整套配裝。檔案格式請看 [`data-format.md`](../.agents/skills/mhwilds-build/references/data-format.md)，記錄與檢查的流程請看 [`mhwilds-build/SKILL.md`](../.agents/skills/mhwilds-build/SKILL.md)。

## 指令

- `sets.py show` 每次都從 `data/` 重算防禦、耐性、技能與套裝技能，輸出和求解器相同。記了多把武器的配裝只印一套，格式與求解器多把 `--weapon` 時相同：部位表裡、防具列的上方列出主武器與副武器，每把武器保留自己記錄的裝飾品，武器的備註與警告寫在各自的武器名稱下，每把武器都一樣的警告（例如防具或護石的警告）只在整套的標題下印一次。
- `sets.py check` 檢查每一套，以及沒有被任何一套用到的武器與護石：ID 是否存在、裝飾品放不放得下、技能有沒有超過上限、復原加成有沒有超過遊戲限制。格式錯誤會列出是哪一筆。
- `sets.py ids <種類> <名稱>` 查名稱對應的遊戲 ID，寫記錄時用。
