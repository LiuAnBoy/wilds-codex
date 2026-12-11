---
name: mhwilds-sync
description: Sync the user's owned talismans (fixed and appraised) and decorations from their MH Wilds Steam (PC) save into mhwilds-build/local/owned.json, and build sets from them. Use when the user says 同步存檔, 同步護石, 同步珠子, 更新我的護石, 更新我的裝飾品, sync my save, or asks for a build from their save or their own gear (用我的存檔配, 用我現有的護石, 用我有的珠子, 從存檔配). Steam version only. Not for refreshing data/ (that is update).
---

# MH Wilds save sync

Reads a copy of the player's PC save and writes the talismans and decorations they own, as game ids, for `mhwilds-build` to solve with. It never modifies a save.

## When to use

- The user asks to sync or refresh their own talismans or decorations from the game.
- The user asks for a build from their save or their own gear: see Building from the save.
- Only the Steam (PC) version has a save the scripts can read, and only when the user allowed reading it. Two settings in `mhwilds-build/local/settings.json` decide: `platform` (`steam`, `ps5` or `other`, recorded by the installer) and `read_save` (true when the user said yes to reading the save; an absent field means no). The save is read only when `platform` is `steam` and `read_save` is true. On `ps5` or `other` the sync prints one line that this platform has no save data and exits 0; say that only the Steam version is supported, and build without the save. On Steam with reading off the sync reads nothing, prints one line saying so and how to allow it, and exits 0; the build and the lookups skip the save the same way.
- The user allows reading the save (「允許讀取存檔」, "you can read my save"): run `python3 -I <install home>/install.py --read-save yes` (the install home is the folder that holds `install.json`, `data/`, `i18n/` and `.agents/`: `~/.wilds-codex/`, or `<project>/.wilds-codex/`; in a clone run `python3 -I install.py --read-save yes` at its root). Given alone it needs no terminal and never prompts, even in one, copies and downloads nothing, changes only `read_save` in that home's `local/settings.json` and finds the save when none is recorded; it stops with an error when that home does not record the Steam platform. Or set `"read_save": true` in `local/settings.json` in place, keeping every other key. Refusing or withdrawing is `--read-save no`, which also drops `save_dir`, `account` and `hunter`. Never set it without the user's word: the installer's warning says what reading means.
- The user changes platform (「我換成 Steam」, "I play on PS5 now"): update the `platform` key in `local/settings.json` in place, keeping every other key, or send them to `install.py --platform steam|ps5|other`.
- Not for the game tables: `data/` and `i18n/` come from the `update` skill.

## Command

`<skill-dir>` is the folder that holds this `SKILL.md` (the skill's base directory): substitute its absolute path.

```bash
python3 -I <skill-dir>/scripts/sync.py [--account STEAMID32] [--hunter N] [--save-dir DIR] [--no-backup]
```

- The settings come first. The sync reads `mhwilds-build/local/settings.json` (`platform`, `read_save`, `save_dir`, `account`, `hunter`; format in `mhwilds-build/references/data-format.md`) and checks it before it touches any save: a `save_dir` of the Steam shape `.../userdata/<id>/2246340/remote/win64_save` whose `<id>` differs from `account` stops with an `error:` line asking to set the save again (rerun the installer, or run the sync with `--account`), exit 1. On `ps5` or `other` it prints one line that this platform has no save data and exits 0. Without `read_save: true` it reads nothing, prints one line that reading the save is off and how to turn it on, and exits 0.
- With `platform: steam`, `read_save` true, `save_dir` and `account` set, it reads that save. With `read_save` true and no save recorded, it finds `userdata/<account>/2246340/remote/win64_save` under Steam (Windows, WSL `/mnt/c/...`, Linux, Proton), takes the steamid64 from the folder name (a folder reached through two Steam paths, `~/.steam/steam` usually a symlink, counts once), and once it has settled on one save and read it, records `platform: steam`, `save_dir` and `account` in the settings file; a new account clears the recorded `hunter`. Several accounts with a save need `--account`, which also sets the save again when the recorded one is wrong. Several hunters with gear need `--hunter` (0-2), which is recorded as `hunter` and used on later runs.
- Never work on the original save. The script copies the save folder to a temporary folder and reads only that copy; the Steam folder is opened for copying and nothing else, and never written. The first read of a day (the sync, the build or the lookup, whichever comes first) also keeps the copy in `mhwilds-build/local/save-backup/<YYYYMMDD>/` (`--no-backup` skips it on the sync). Any other look at a save, by hand or by another tool, also works on a copy.
- `--save-dir DIR --account ID` reads a copied `win64_save` folder instead and records nothing; reading must still be allowed.
- `owned.json` is written to a temporary file and then moved into place, so a failed run leaves the previous file as it was. It is readable by the user only (0600).
- Exit codes: 0 synced, or the platform has no save, or reading the save is off; 1 the sync failed: settings that disagree, bad options (a non-numeric `--account`, a hunter slot the save lacks), a save that cannot be read or mapped (wrong account, numbers `data/save_ids.json` lacks, an appraised talisman no rule allows), or `owned.json` that cannot be written; 2 no Steam save found.

The save and the backups hold the user's Steam id and the whole save; `settings.json` holds the account id and the save folder path (which carries it); `owned.json` holds the hunter's name, the sync and save times and the gear as game ids, but no Steam id. All of them stay in the gitignored `mhwilds-build/local/` and never go into a tracked file or an external request.

## Building from the save

A build has two modes, chosen by the user's words:

- **Unrestricted (the default).** 「幫我配」 and any request that does not mention the save or the user's own gear: the `mhwilds-build` workflow as written, with every decoration and fixed talisman in the game and the appraised talismans ranked by `charms.py`. `owned.json` is not read.
- **From the save.** The request mentions the save or the user's own gear (用我的存檔、用我現有的、我有的護石／珠子、從存檔): sync first, then run the `mhwilds-build` workflow with `--owned <skill-dir>/../mhwilds-build/local/owned.json` on every `solve.py` call and without step 4's talisman ranking. The solve uses the decoration kinds the save holds. For talismans it searches the appraised ones the save holds together with every fixed talisman, which is crafted like armor and follows the progress limit. The better set wins, a talisman the save holds wins a tie, and a fixed talisman the save lacks comes with its missing materials. A player who wants only the talismans they hold adds `--exclude 護石`, which drops every fixed talisman and leaves the appraised ones. Say in the answer that the sets come from the save and when it was written (`save_time`).

When a sync fails, say why and offer the unrestricted build; do not fall back silently. When reading the save is off, say so and offer to allow it (see When to use) or the unrestricted build.

## Output: mhwilds-build/local/owned.json

Kept apart from `sets.json` (the builds made for the user), and overwritten on every sync. Its format is the inventory file in `mhwilds-build/references/data-format.md`: decorations by id with `box`, `equipped` and `total` counts, fixed talismans by id with a count, and each appraised talisman with its rarity, skills and slots, plus the sync time, the save time and the hunter. Every appraised talisman is checked against `data/charm_rules.json` before writing; one no rule can roll means the save was misread, and nothing is written.

## How the save is read

- `scripts/savefile.py` is the one reader every script uses (this sync, and the build's progress lookup, solver and recorded builds). It holds the copy-then-read step with the daily backup, the container (`DSSS`, version 2, flags 0x18), decryption (a SplitMix64 stream from a game seed and the steamid64, each output fed back as the next state; per block an AES-128-OFB key and iv, after 0x210 bytes of key metadata), raw deflate, then the self-describing class stream (field names are murmur3 hashes with seed `0xffffffff`; only the fields it names are kept, and `HunterPoint` comes back as raw bytes). It also holds the settings access (`load_settings`, `save_settings`, `check_settings`, `configured`, which returns a save only for `platform: steam` with `read_save` true), the Steam folder search, and `snapshot`, which turns one hunter into game ids. Standard library only, AES included. The format follows the open-source ree-save-editor (github.com/kvasszn/ree-save-editor); the code here is written independently. `SaveError` is the one error it raises.
- `scripts/sync.py` keeps what is particular to the sync: the talismans and decorations (`owned`), the appraised talisman check and the settings it records.
- Equipment box entries: `Category_Gender` 141 is an empty slot, 21 a talisman, 0 and 1 armor, 13 a weapon. A talisman's `FreeVal0` is its type serial and `FreeVal1` its level; an appraised type keeps its skills in `BowgunCustomizeId` as `level*1000 + skill serial` and its slots as one decimal `s1 s2 s3 flag`, the flag 1 marking the first slot as a weapon slot (R8; not yet confirmed on a real R8 talisman). `EquipmentAccessoryIdArray` holds the set decorations.
- `snapshot` also reads the item box (`ItemIdFixed` and `Num`), armor (`FreeVal0` the series serial, `FreeVal1` the part), weapons (`FreeVal0` the type serial, `FreeVal1` the weapon serial; Artian rows, which carry `GrindingNum` or `BonusByCreating`, are skipped), the cleared missions (a 1024-bit set by mission serial), the monsters met, slain and captured, and the hunter points, which become HR through `data/hunter_rank.json`. A save number that `data/save_ids.json` lacks raises `SaveError`.
- `data/save_ids.json` maps the save's numbers to data ids (format in `mhwilds-build/references/data-format.md`). It is regenerated with the other game tables after a game update.

## After a game update

1. Run `update` for the new `data/`, `save_ids.json` included.
2. Sync once and check the summary against the game. A sync that fails on numbers `data/save_ids.json` lacks means the published data is older than the game: say so and offer the unrestricted build until the data is updated.
