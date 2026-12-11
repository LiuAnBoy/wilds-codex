# Installation

[繁體中文](../install.md) | English | [日本語](../ja/install.md)
The Traditional Chinese version ([install.md](../install.md)) is authoritative; this page is a translation of it.

`install.py` is a single-file installer. It downloads this repository, puts the three public skills (`mhwilds-build`, `mhwilds-sync`, `update`) with `data/` and `i18n/` into one folder, and creates links for the AI tools you choose. No clone, npm or other package manager is needed.

## Requirement

Python 3.9 or later is required. It uses only the standard library, so nothing else needs to be installed. Check the version with:

- Linux, macOS: `python3 --version`
- Windows: `py --version`

If it is missing, download and install it from <https://www.python.org/downloads/>.

## Install

Linux, macOS (bash, zsh):

```bash
d=$(mktemp -d) && curl -fsSL https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -o "$d/install.py" && python3 -I "$d/install.py"
```

Windows PowerShell:

```powershell
$d = Join-Path $env:TEMP "wilds-codex-install-$([guid]::NewGuid())"; try { New-Item -ItemType Directory $d -ErrorAction Stop | Out-Null; Invoke-WebRequest https://raw.githubusercontent.com/LiuAnBoy/wilds-codex/master/install.py -OutFile "$d\install.py" -ErrorAction Stop; py -I "$d\install.py" } catch { Write-Error $_ }
```

`install.py` is downloaded into a new private temporary folder (not the current folder) and run with Python's `-I` (isolated) flag; for a project install, run it from inside the project folder (or pass `--dir`).

If you already cloned this repository, run `python3 install.py` inside the clone: it copies from the clone and downloads nothing, and no `local/` or `__pycache__/` folder is copied. Restart the AI tools after the install.

## The prompts

Without `--tools` and `--scope`, `install.py` asks two things in order:

1. Which AI tools to install for: Claude Code, Codex, Antigravity (App, IDE, agy CLI). Arrow keys move, the space bar toggles, Enter confirms, and at least one must be chosen.
2. The scope: global (preselected) or project (the current folder).

With `--tools` alone, these two prompts are skipped and the install is global; add `--scope project` to install into a project. When there is no terminal to ask on (for example in a script), `--tools` must be given; see "Flags".

When there is a terminal and `--platform` is not given, it then asks a third thing, whether or not the first two were skipped:

3. The platform you play on: Steam, PS5 or other. It starts on the choice already recorded, or on Steam when none is.

With Steam, before searching for any save, the installer prints what reading the save gives, then a warning below it, and asks whether reading the save is allowed:

```text
讀取存檔 / Reading your save
  好處 / What you get:
  - Build from the talismans and decorations you own.
  - Build with only the gear your progress lets you make or farm.
  - List the materials each set still lacks.
  警告 / Warning:
  - The save holds your Steam ID; what is read stays only in local/ on this machine, never uploaded or committed.
  - Only a copy is read; the original save in the Steam folder is never changed.
允許讀取存檔？ / Allow reading your save? [y/N]
```

(On screen every line is shown in Traditional Chinese and in English.) The default is no; only an explicit `y` or `yes` allows it.

- Yes: `read_save: true` is recorded, and after the files are copied the installer looks for the game save in Steam's known locations (Windows, WSL, Linux, Proton) and records the save folder and the account ID in `settings.json` (see the next section):
  - One save found: it is recorded as it is, and the save path and the account ID are printed.
  - Saves of several accounts found: they are listed and you pick one.
  - None found: you are asked to type the path. The path must lie inside Steam's `userdata` folder and the folder must hold `data001Slot.bin`; the account ID is taken from that path. The save path and the account ID are printed and the installer waits for your confirmation before going on; if it is wrong you type the path again. An empty answer records the platform and the consent alone, and `sync.py` searches again later.
- No: `platform: steam` and `read_save: false` are recorded, `save_dir`, `account` and `hunter` are removed, and no save is searched for. From then on it behaves like the other platforms: every part that reads the save is skipped, and the save sync prints one line saying that reading the save is off and how to turn it on, and ends normally.

Either way, the installer prints that this can be changed later: run the installer again, run `install.py --read-save yes|no`, or ask the AI tool to allow reading the save (the AI tool runs `install.py --read-save yes` on the home folder, or sets `read_save` to `true` in `settings.json`).

With PS5 or other, only the platform is recorded and reading the save is not asked. These platforms have no readable save, so every part that reads the save is skipped: builds, `sets.py show` and `progress.py --reach` do not read a save and show no missing materials, and the save sync prints one line saying this platform has no save data and ends normally.

To change the platform later, run the installer again (it asks again, starting on the current choice), run `install.py --platform steam|ps5|other`, or ask the AI tool to update `platform` in `settings.json`. With no terminal: `--platform steam` alone records `read_save: false` and searches for no save, and `--read-save yes|no` or `--save-dir` answers the question. With no terminal and neither `--platform` nor `--read-save`, the platform settings are left as they are.

## Scopes and where the links go

A global install is shared by every project; a project install serves only the project in the current folder. For each chosen tool, one link per skill is created in that tool's own skills folder, pointing to `.agents/skills/<name>` in the home folder:

| Tool | Global | Project |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |
| Antigravity (App, IDE, agy CLI) | `~/.gemini/config/skills/` | `.agents/skills/` |

In the project scope, Codex and Antigravity share one set of `.agents/skills/` links. Linux and macOS use symlinks and Windows uses directory junctions; neither needs administrator rights.

If something already exists at a link path and `install.py` did not create it, it is left alone and reported as skipped at the end.

Gemini CLI was replaced by the Antigravity CLI (`agy`), and the installer no longer makes links for it: `--tools gemini` and `--tools agy` both mean `antigravity`. When an older install recorded Gemini CLI, a reinstall installs Antigravity instead, and a global one also removes the old `~/.gemini/skills/` links (only those pointing into the home folder), so that the agy CLI does not list the skills twice.

## The home folder and personal data

The home folder is `~/.wilds-codex/` for a global install and `<project>/.wilds-codex/` for a project install. It keeps this repository's layout and holds:

- `.agents/skills/`: the three skills.
- `data/`, `i18n/`: the game tables and the texts in each language.
- `install.py`: a copy of the installer, used to uninstall and to change the save-reading setting later (`--read-save yes|no`).
- `install.json`: the install record, with these fields.

| Field | Content |
|---|---|
| `repo` | The GitHub repository the files were downloaded from. |
| `branch` | The branch they were downloaded from. |
| `scope` | `global` or `project`. |
| `tools` | The tools installed for. |
| `links` | Every link path that was created. |
| `installed` | The time of the latest install. |

Personal data lives in `.wilds-codex/.agents/skills/mhwilds-build/local/`: the user settings `settings.json`, the build records, the owned list and the save copies. The install writes a `.gitignore` containing `*` there, so a project install never commits personal data into the project's git. Install, reinstall and a plain uninstall never touch `local/`.

`settings.json` is the one user settings file, and every script that needs a setting reads it here and nowhere else. Its fields are:

| Field | Content | Written by |
|---|---|---|
| `lang` | The display language: `zh-Hant`, `ja` or `en`. | The AI tool, when you ask for another language. |
| `platform` | `steam`, `ps5` or `other`. Only `steam` has a readable save; with any other value, or when the field is missing, every part that reads the save is skipped. | The installer, `sync.py`, or the AI tool when you ask to change platform. |
| `read_save` | `true` when you allowed reading the save, `false` when you refused. The save is read only when `platform` is `steam` and `read_save` is `true`; a missing field means not allowed, and the sync, builds and lookups skip the save. Answering no also removes `save_dir`, `account` and `hunter`. | The installer (the question, `--read-save`), or the AI tool when you allow reading the save. |
| `save_dir` | The Steam save folder: `<Steam>/userdata/<account ID>/2246340/remote/win64_save`. | The installer, `sync.py`. |
| `account` | The 32-bit Steam account ID (digits), kept as its own field and equal to the account ID in the path of `save_dir`. When the two disagree, every command that reads the save stops with an error asking you to set the save again (run the installer again, or `sync.py --account`). | The installer, `sync.py`. |
| `hunter` | Which hunter to read (0 to 2) when a save has several hunters with gear. A new account clears it. | `sync.py --hunter`. |

Writing one field touches only that field, with two exceptions: a new account clears `hunter`, and answering no removes `save_dir`, `account` and `hunter`. The file holds your account ID, so it is readable and writable by you only (0600) and stays in `local/`, which is not in git. While the save is read, the first read of each day (the sync, a build or a lookup, whichever comes first) also keeps a copy of the save in `local/save-backup/<date>/`; those copies hold your Steam ID too and stay in `local/`. The full field description is in [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md).

## Update

There are two ways to update:

- Run the install again: it replaces the skills, `data/` and `i18n/` with the latest version, keeps `local/`, and adds links for any newly chosen tool.
- Update only the data after a game patch: tell the AI tool 「更新資料」 (update the data), and the `update` skill downloads the latest `data/` and `i18n/`; it reads the download source from `install.json`.

## Uninstall

Linux, macOS, global:

```bash
python3 -I ~/.wilds-codex/install.py uninstall
```

Linux, macOS, project (run in the project folder):

```bash
python3 -I .wilds-codex/install.py uninstall --scope project
```

Windows PowerShell does not expand `~`, so write the full path. Global:

```powershell
py -I "$HOME\.wilds-codex\install.py" uninstall
```

Project (run in the project folder):

```powershell
py -I .wilds-codex\install.py uninstall --scope project
```

It removes only the links `install.py` created (and only while they still point into the home folder) and the files it copied, and keeps `local/`. `<home folder>/install.py` and `install.json` also stay beside `local/`, so `python3 -I ~/.wilds-codex/install.py uninstall --purge` (Windows: `py -I "$HOME\.wilds-codex\install.py" uninstall --purge`) can still delete everything later. To delete `local/` in this run, add `--purge`; it asks you to type `yes`, and `--yes` skips the question.

## Flags

```bash
python3 install.py [install|uninstall] [--tools claude,codex,antigravity] \
  [--scope global|project] [--dir <project folder>] [--source <clone>] \
  [--platform steam|ps5|other] [--read-save yes|no] [--save-dir <folder>] [--purge] [--yes]
```

| Flag | Effect |
|---|---|
| `--tools` | Comma-separated tools: `claude`, `codex`, `antigravity` (`gemini` and `agy` also mean `antigravity`). Given, the first two prompts are skipped and the scope is global unless `--scope project` is also given. |
| `--scope` | `global` (default) or `project`. Given, the second prompt is skipped. |
| `--dir` | The project folder for `--scope project`; default is the current folder. |
| `--source` | Copy from this clone instead of downloading. |
| `--platform` | `steam`, `ps5` or `other`. Given, the platform is not asked, and it can be set with no terminal. With no terminal and `steam` alone (no `--read-save`, no `--save-dir`), `read_save: false` is recorded and no save is searched for. |
| `--read-save` | `yes` or `no`: answers "Allow reading your save?" and the question is not shown. Given alone (none of `--tools`, `--platform`, `--save-dir`, `--source`), it changes only that answer in the `settings.json` of an existing install, with no terminal needed, no tools or scope prompts, nothing copied and nothing downloaded: `yes` searches for a save only when none is recorded yet, and `no` removes `save_dir`, `account` and `hunter`. It writes to, in this order: the install home this `install.py` sits in (the folder that holds `install.json`); the install home that `--scope` (and `--dir`) names; the repository it sits in. Given with `--platform ps5\|other`, or when that install does not record the Steam platform, it is an error. |
| `--save-dir` | Steam only: the `win64_save` folder of the save, or a Steam folder that holds `userdata`, instead of searching; it must also lie inside Steam's `userdata` and hold `data001Slot.bin`. Given alone it means `--platform steam --read-save yes`, and given with another platform or with `--read-save no` it is an error. When several accounts have a save under it and there is no terminal to choose on, give the `win64_save` folder of one account instead. |
| `--purge` | `uninstall` only: delete `local/` as well. |
| `--yes` | Only together with `--purge`: do not ask. |

Exit codes: 0 done; 1 bad arguments, no tool chosen, `--read-save` with a platform other than Steam (or an install that does not record Steam), or no save found under `--save-dir`; 2 a download, archive or file error. Every error prints one `error:` line.

## Windows

Run it with `py` (the PowerShell command above already does). The links on Windows are directory junctions, which need no administrator rights. The arrow keys, space bar and Enter work in the menu as on Linux and macOS.
