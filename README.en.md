# wilds-codex

[繁體中文](README.md) | English | [日本語](README.ja.md)
The Traditional Chinese version ([README.md](README.md)) is authoritative; this page is a translation of it.

Armor-build skills for Monster Hunter Wilds, for Claude Code, Codex and Antigravity (the App, the IDE and the `agy` CLI, which replaced Gemini CLI).

- **Builds**: name the weapon or playstyle you want, and it builds the whole set from the game data, with decorations, skills, set bonus skills and a commentary, and can record it. Artian weapons also get crafting and Reinforcement Bonus targets, and the Hunting Horn gets a melody table.
- **Talismans**: lists the best combinations an Appraised Talisman can roll.
- **Lookups**: gear unlock conditions and crafting materials, which monster or quest gives a material, a quest's targets and rewards, and a monster's weak points, hitzones and the blights it inflicts.
- **Reading the save (Steam only)**: builds from the Appraised Talismans and decorations you own, and also compares the fixed talismans you can craft, using the one you already have when both are equally good; picks only the gear your current progress can make, and lists the materials still missing, including those to farm for a fixed talisman you do not have yet.

Output is in Traditional Chinese (default), Japanese or English. Everything runs on your own computer with the Python 3 standard library alone, and the programs contact no outside website (only installing and updating the data download from GitHub). Your save and personal data stay on this machine and are never uploaded.

## Install

Python 3.9 or later is required: check it with `python3 --version` (Linux, macOS) or `py --version` (Windows), and download it from <https://www.python.org/downloads/> if it is missing.

Download `install.py` and run it; it is downloaded into a new private temporary folder (not the current folder) and run with Python's `-I` (isolated) flag, and for a project install you run it from inside the project folder (or pass `--dir`). Linux, macOS (bash, zsh):

```bash
d=$(mktemp -d) && curl -fsSL https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -o "$d/install.py" && python3 -I "$d/install.py"
```

Windows PowerShell:

```powershell
$d = Join-Path $env:TEMP "wilds-codex-install-$([guid]::NewGuid())"; try { New-Item -ItemType Directory $d -ErrorAction Stop | Out-Null; Invoke-WebRequest https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -OutFile "$d\install.py" -ErrorAction Stop; py -I "$d\install.py" } catch { Write-Error $_ }
```

It asks three things in order: which AI tools to install for (arrow keys move, space toggles, Enter confirms), the scope (global by default, or only the current project), and the platform you play on (Steam, PS5 or other). For the full description see [`docs/en/install.md`](docs/en/install.md).

### Reading the save (Steam)

With Steam it also asks "Allow reading your save?" (default no). Once allowed, you can:

- Build from the talismans and decorations you own.
- Build with only the gear your progress lets you make or farm.
- See the materials each set still lacks after a build.

> [!WARNING]
> The save holds your Steam ID; what is read stays only in `local/` on this machine and is never uploaded or committed. Only a copy of the save is read; the original in the Steam folder is never changed.

To change it later, run the installer again, run `install.py --read-save yes|no`, or ask the AI tool to allow reading the save. PS5 and other platforms have no readable save, so none of the three is offered, while builds work as usual.

### Uninstall

Uninstalling keeps your personal data. Linux, macOS:

```bash
python3 -I ~/.wilds-codex/install.py uninstall
```

Windows PowerShell:

```powershell
py -I "$HOME\.wilds-codex\install.py" uninstall
```

## How to use it

After the install, open an AI tool and say, for example:

- Build: 「幫我配一套裝備」 (build me a set), 「我要玩電鋸流」 (I want the saw style); the AI asks for whatever is missing.
- Build against a given monster: 「配一套打凍峰龍的火屬性充能斧」 (build a Fire-element Charge Blade against Jin Dahaad); the element and skills are looked up from the game data on this machine, with no web search.
- Look up materials and quests: 「雌火龍的紅玉哪裡拿」 (where do I get Rathian Ruby), 「合金充能斧要什麼素材」 (what materials does Regas Hyper need), 「γ 裝要打什麼任務」 (which quests do I need for γ armor), 「擊退護鎖刃龍有什麼獎勵」 (what does Repel the Guardian Arkveld reward).
- Look up a monster: 「凍峰龍弱什麼屬性」 (what element is Jin Dahaad weak to), 「凍峰龍哪裡比較硬」 (which parts of Jin Dahaad are harder), 「凍峰龍會造成什麼異常」 (what blights does Jin Dahaad inflict).
- Change language: 「改成英文」 or "switch to Japanese".
- Change platform: 「我換成 Steam」 or "I play on PS5 now".
- Update data: after a game update, say 「更新資料」 (update the data).

### Needs reading the save (Steam)

These need reading the save allowed first; without it the save is skipped and the build goes ahead.

- Allow reading: 「允許讀取我的存檔」 (allow reading my save).
- Build from your own talismans: 「用我身上的護石」 (use my talismans), 「看我現在的護石能配出什麼」 (what can my talismans build).
- See your progress: 「我現在進度到哪」 (where is my progress).
- Build to your progress: builds automatically use only the gear you can make now; say 「不管進度」 (ignore progress) to drop the limit.
- Missing materials: listed automatically after each build; then ask 「這個素材哪裡拿」 (where do I get this material).

To run the scripts yourself in a terminal, or to see what each file does, see [`docs/en/commands.md`](docs/en/commands.md).
