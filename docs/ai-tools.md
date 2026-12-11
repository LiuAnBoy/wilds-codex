# 支援的 AI 工具

繁體中文 | [English](en/ai-tools.md) | [日本語](ja/ai-tools.md)

三個公開技能（`mhwilds-build`、`mhwilds-sync`、`update`）只有一份，放在 `.agents/skills/`。每個工具從下列位置讀取，不需要各自複製一份。用 `install.py` 安裝時，由它在你選的工具的位置建立這些連結，說明請看 [`install.md`](install.md)。

## 各工具讀取的位置

| 工具 | 全域技能（`install.py` 建立連結） | 專案技能 | 專案規則 |
|---|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/`：每個技能一個指向 `.agents/skills/<名稱>` 的相對符號連結 | `CLAUDE.md`，內容是匯入 `AGENTS.md` 的一行 `@AGENTS.md` |
| Codex | `~/.agents/skills/` | `.agents/skills/` | `AGENTS.md` |
| Antigravity（App、IDE、`agy` CLI） | `~/.gemini/config/skills/` | `.agents/skills/` | `AGENTS.md` |

Antigravity 的三種介面都讀 `~/.gemini/config/skills/`，所以一次安裝就涵蓋 App、IDE 與 CLI。`agy` CLI 取代了 Gemini CLI：Gemini CLI 從 2026 年 6 月 18 日起不再服務個人帳號，`install.py` 也不再為它建立連結，`--tools gemini` 會當成 `antigravity` 安裝。

全域位置的連結指向 `~/.wilds-codex/.agents/skills/<名稱>`，專案安裝的連結指向專案裡 `.wilds-codex/` 的同名資料夾。Linux 與 macOS 是符號連結，Windows 是目錄連接點。

各技能的內容與觸發詞請看 [`mhwilds-build/SKILL.md`](../.agents/skills/mhwilds-build/SKILL.md)、[`mhwilds-sync/SKILL.md`](../.agents/skills/mhwilds-sync/SKILL.md) 與 [`update/SKILL.md`](../.agents/skills/update/SKILL.md)，專案規則請看 [`AGENTS.md`](../AGENTS.md)。

## 確認工具有讀到技能

在這個 repo 的根目錄（或安裝過的專案）開啟工具，請它列出可用的技能，清單裡應該有 `mhwilds-build`、`mhwilds-sync` 與 `update`。安裝或重新安裝之後，要先重新開啟工具才會讀到。

## Windows

Claude Code 透過符號連結讀取技能，所以 clone 之前要先讓 git 支援符號連結：開啟 Windows 的開發人員模式，並執行 `git config --global core.symlinks true`。沒有設定就 clone 的話，`.claude/skills/` 裡的連結會變成一般文字檔，Claude Code 看不到任何公開技能。Codex 與 Antigravity 直接讀 `.agents/skills/`，不受影響。用 `install.py` 安裝則不受這個限制：Windows 上它建立的是目錄連接點，不需要系統管理員權限。
