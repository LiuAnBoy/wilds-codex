# 用自己有的護石與裝飾品配裝

繁體中文 | [English](en/save-sync.md) | [日本語](ja/save-sync.md)

## 持有清單

預設會用遊戲裡全部的裝飾品與固定護石，再加上依抽選規則排名的鑑定護石。`--owned <持有清單>` 則以你持有的東西為主：

- 裝飾品只用清單裡有的種類。裝飾品可以重複製作，所以只限種類、不限數量。
- 護石用清單裡的鑑定護石，加上全部的固定護石。固定護石和防具一樣是做出來的，所以照 `--exclude` 與 `--reach` 的限制篩選；清單裡的固定護石與固定護石表裡的是同一件，只算一次。鑑定護石排名不再使用，`--charm` 加入的護石照常算，但視為沒有持有。
- 搜尋會挑出較好的那一套；兩顆護石一樣好時，用清單裡有的那一顆，不必另外刷。
- 配裝用到還沒有的固定護石時，會和防具一樣，在缺少的素材底下列出要刷的素材。
- 只想用你手上有的護石時，加 `--exclude 護石`：它會排除全部固定護石（包括清單裡有的），只留下清單裡的鑑定護石。

持有清單的格式在 [`data-format.md`](../.agents/skills/mhwilds-build/references/data-format.md)，可以手寫，也可以從存檔產生。

## 存檔同步

存檔同步（`mhwilds-sync`）只支援 Steam 版，而且要你允許讀取存檔才會讀。流程與指令請看 [`mhwilds-sync/SKILL.md`](../.agents/skills/mhwilds-sync/SKILL.md)：

- 讀不讀存檔由 `.agents/skills/mhwilds-build/local/settings.json` 的兩項設定決定：`platform`（`steam`、`ps5` 或 `other`）與 `read_save`（你是否允許讀取存檔），由安裝程式詢問並記錄，欄位說明在 [`install.md`](install.md)。只有 `platform` 是 `steam` 而且 `read_save` 是 `true` 才讀存檔，沒有 `read_save` 欄位等於不允許。
- 選 PS5 或其他平台時，同步只印一行「這個平台沒有存檔資料」並正常結束。選 Steam 但不允許讀取存檔時，同步什麼都不讀，只印一行說明讀取存檔是關閉的與開啟的方法並正常結束。兩種情況下，配裝與查詢也都略過存檔，照常配裝。
- 要允許（或收回）讀取存檔，重新執行安裝、執行 `install.py --read-save yes|no`，或請 AI 工具允許讀取存檔；要換平台，重新執行安裝、執行 `install.py --platform steam|ps5|other`，或請 AI 工具更新 `platform`。
- 設定檔記錄了存檔資料夾與帳號 ID 時，直接讀那個存檔；允許讀取但還沒有記錄時，自動找到 Steam 的存檔資料夾（Windows、WSL、Linux），讀完並確定是哪一個存檔後，把平台、存檔資料夾與帳號 ID 記進設定檔，換了帳號就清掉原本記錄的獵人。存檔資料夾與帳號 ID 對不上時，同步會停下並顯示錯誤，請你重新設定存檔。
- 先把整個存檔資料夾複製到暫存資料夾，只讀副本；原本的存檔只會被複製，不會被開啟修改或寫入。
- 每天第一次讀取存檔時（同步、配裝或查詢，先到先算），會在 `.agents/skills/mhwilds-build/local/save-backup/<日期>/` 另外保留一份副本。
- 讀出的護石與裝飾品寫進 `.agents/skills/mhwilds-build/local/owned.json`：裝備只存遊戲 ID，另外記錄獵人名稱、同步時間與存檔時間。每個鑑定護石都會先用抽選規則檢查，對不上就不寫入。
- 存檔與備份含有你的 Steam ID 與整個存檔內容，`settings.json` 含有帳號 ID 與存檔路徑，`owned.json` 含有你的獵人名稱與裝備，全部只留在不進 git 的 `local/`。
- 同一台電腦有多個 Steam 帳號時加 `--account <帳號 ID>`，同一個存檔有多個獵人時加 `--hunter <0-2>`，兩者都會記進設定檔；`--save-dir <資料夾> --account <帳號 ID>` 讀一份複製出來的存檔，什麼都不記錄，同樣要先允許讀取存檔。
- 在 Steam 且允許讀取時，配裝求解器、`sets.py show` 與 `progress.py --reach` 每次執行都用同一套方式重新複製並讀取存檔，讀物品箱與進度，再列出還缺的素材與目前進度能做的裝備；見 [`solver.md`](solver.md)。

## 存檔格式的參考

存檔格式（加密、壓縮、欄位結構）與存檔編號參考了 [ree-save-editor](https://github.com/kvasszn/ree-save-editor)；本 repo 的存檔讀取程式為獨立撰寫。其他資料來源見 [`data.md`](data.md)。
