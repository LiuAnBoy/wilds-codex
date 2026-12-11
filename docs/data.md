# 資料

繁體中文 | [English](en/data.md) | [日本語](ja/data.md)

`data/` 與 `i18n/` 的檔案與欄位請看 [`data-format.md`](../.agents/skills/mhwilds-build/references/data-format.md)，更新方式請看 [`update/SKILL.md`](../.agents/skills/update/SKILL.md)。

## 資料的限制

資料只有遊戲檔裡有的部分。活動任務、挑戰任務是線上發布的，遊戲檔只留獎勵表，沒有名稱。魔物掉落表（`data/drops.json`）只留遊戲檔的內容：掉落方式是遊戲的獎勵類型代碼（`RW000` 到 `RW016`），遊戲檔沒有代碼對應文字的表，所以只留代碼、不命名；只有帶 `part` 的表與魔物的部位綁定。這些缺口由 [`progression.md`](../.agents/skills/mhwilds-build/references/progression.md) 以外部資料補充。

魔物肉質與圖鑑表（`data/monsters.json`）只涵蓋魔物圖鑑的大型魔物，每個魔物編號一份肉質，歷戰個體等變體沿用原型的數值；護鎖刃龍在遊戲檔裡沒有肉質，所以只有圖鑑的內容。遊戲檔沒有星數，表裡只存肉質值與依圖鑑門檻算出的等級。細節請看 [`monsters.md`](monsters.md)。

## 資料來源

| 來源 | 用途 |
|---|---|
| 遊戲檔案 | `data/` 的防具、強化規則、裝飾品、護石、鑑定護石抽選表、技能、武器數值與狩獵笛旋律、機械武器規則、製作素材、魔物掉落表、魔物肉質與圖鑑（弱點、會造成的異常、推薦屬性）、任務與裝備解鎖條件、獵人等級（HR）所需的點數表、存檔編號對照，`i18n/` 的名稱、效果文字與介面用語 |
| [ree-save-editor](https://github.com/kvasszn/ree-save-editor) | 存檔格式（加密、壓縮、欄位結構）與存檔編號的參考；本 repo 的存檔讀取程式為獨立撰寫 |
| [巴哈：護石抽選機制和技能組合詳解](https://forum.gamer.com.tw/C.php?bsn=5786&snA=177107) | 鑑定護石抽選機制的說明與技能池的命名 |
| [Game8](https://game8.jp/mhwilds/) | 機械武器的操作與建議、配裝模板、狩獵笛音色的顏色名稱、限界突破的鑲嵌槽規則、巨戟武器各激化類型的數值差異、線上任務（歷戰王、活動）的名稱與條件 |
| [chasgamers](https://chasgamers.com/mhws-chargeaxe-equipment/) | 盾斧配裝參考 |

遊戲內容與文字版權屬 CAPCOM。
