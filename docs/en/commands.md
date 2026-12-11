# Running by hand and the file index

[繁體中文](../commands.md) | English | [日本語](../ja/commands.md)
The Traditional Chinese version ([commands.md](../commands.md)) is authoritative; this page is a translation of it.

Normally you just talk to the AI tool, and it runs these programs itself. This page is for people who want to run them in a terminal, or want to know what each file does.

## How to run

Every program uses the Python 3 standard library only and is run with `python3 -I` (`py -I` on Windows). The paths below are from the root of a clone; an install keeps the same paths inside its home folder (`~/.wilds-codex/` for global, `<project>/.wilds-codex/` for a project). Names (skills, gear, weapons, monsters, materials, quests) can be given in Traditional Chinese, Japanese or English.

## Builds

```bash
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills '弱點特效:5,挑戰者:5,黑蝕一體Ⅰ' --weapon-slots 3-3-3 --top 3
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills '弱點特效:5,挑戰者:5,黑蝕一體Ⅰ' --weapon-slots 3-3-3 --reach farm
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills 'Weakness Exploit:5,Agitator:5' --weapon-slots 3-3-3 --lang en
```

- `--skills`: the target skills and levels; set bonus skills by name.
- `--weapon`: a weapon's game name, which brings its slots and skills; a custom name also needs `--weapon-slots`. Give it twice for a main and a sub weapon that share one armor set (for example `--weapon WeaponA --weapon WeaponB`), and they print as one set.
- `--charm`: adds one Appraised Talisman (the import line `charms.py` prints); repeatable.
- `--owned`: decorations only of the kinds in the owned list; talismans are the Appraised Talismans in the list plus every fixed talisman, and when two are equally good the one you have is used; to use only the talismans in the list, add `--exclude 護石`.
- `--fill`: the skills to fill the free slots with, in priority order; a set bonus skill or group skill name also works, and it places no decoration and only adds to the score. Sets rank by score, then the free slots left after the fill, then defense.
- `--exclude`: drops armor and fixed talismans whose name matches.
- `--reach now|farm`: uses only the armor and fixed talismans the save's progress can make now (`now`) or can farm (`farm`); Steam only.
- `--top N`: prints N sets (1 to 5).

For every option and the output, see [`solver.md`](solver.md).

## Talisman ranking

```bash
python3 -I .agents/skills/mhwilds-build/scripts/charms.py --skills '砲術:3,挑戰者:5' --top 5
```

- `--skills`: the target skills and levels.
- `--top`: how many to list.
- `--rarity`: only the given rarities, for example `7,8`.
- `--item`: the appraisal item; the default is the Glowing Stone.
- `--weapon-weight`: the weight of weapon slots; raise it when the weapon's slots are short.

For the draw rules and the scoring, see [`charm-rules.md`](../../.agents/skills/mhwilds-build/references/charm-rules.md).

## Lookups and progress

```bash
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --gear 痛擊護石Ⅲ --gear 鎖刃龍γ
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --gear 合金充能斧
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --item 雌火龍的紅玉
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --quest 擊退護鎖刃龍
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --quests --star 9
python3 -I .agents/skills/mhwilds-build/scripts/progress.py --reach
python3 -I .agents/skills/mhwilds-build/scripts/monster.py --monster 凍峰龍
```

- `--gear`: a piece of gear's unlock conditions, crafting materials and where the materials come from.
- `--item`: the monsters that drop a material and the quests that reward it.
- `--quest`: a quest's targets, the quests to clear first, the quests it opens and its rewards.
- `--quests`: the quest list, filtered with `--category`, `--star` or `--enemy`.
- `--reach`: reads the save and lists the HR, the open quests, the monsters you can hunt, and the gear you can make now, can farm or have not unlocked; Steam only.

For how to use it and what the game files leave out, see [`progression.md`](../../.agents/skills/mhwilds-build/references/progression.md).

`monster.py` looks up a Large Monster's weak points and needs no save:

- `--monster`: the monster's name; repeatable. The name of a variant such as a Tempered monster counts as its base monster.
- `--lang`: the output language, `zh-Hant`, `ja` or `en`.
- `--json`: prints one JSON array with one object per monster.

For what it lists and its limits, see [`monsters.md`](monsters.md).

## Build records

```bash
python3 -I .agents/skills/mhwilds-build/scripts/sets.py show
python3 -I .agents/skills/mhwilds-build/scripts/sets.py check
```

- `show [key ...]`: shows the recorded builds, with the missing materials on Steam.
- `check`: checks the records for errors.
- `ids <kind> <name ...>`: the game ids of names, for writing a record.

For the details, see [`build-records.md`](build-records.md).

## Save sync

```bash
python3 -I .agents/skills/mhwilds-sync/scripts/sync.py
```

- `--account`: the account ID when the machine has several Steam accounts.
- `--hunter`: 0 to 2 when the save holds several hunters.
- `--save-dir`: reads another save folder or a copy of one.
- `--no-backup`: keeps no save copy this time.

For the details, see [`save-sync.md`](save-sync.md).

## Data update

```bash
python3 -I .agents/skills/update/scripts/pull_data.py
```

- `--repo`, `--branch`: download from the given GitHub repository and branch; the default comes from the install record or the git settings.

## Installer

For the flags of `install.py`, see "Flags" in [`install.md`](install.md).

## File index

This repository holds three public skills, one copy only, in `.agents/skills/`:

- `mhwilds-build`: the build skill. It looks up builds, ranks talismans, solves locally, writes the output and commentary, records builds, and looks up monster weak points; on Steam it limits the gear to what the save's progress allows and lists the missing materials.
- `mhwilds-sync`: the save sync skill. It reads the talismans and decorations you own from a copy of a Steam save, and provides the shared reader of the save (item box, owned gear, cleared quests, met monsters, HR).
- `update`: the update skill. It downloads the latest `data/` and `i18n/` from this repository.

Documents:

- [`README.md`](../../README.md): what it does, how to install it and what to say to the AI; [`README.en.md`](../../README.en.md) and [`README.ja.md`](../../README.ja.md) are the English and Japanese copies. Every page of `docs/` has an English copy in [`docs/en/`](./) and a Japanese copy in [`docs/ja/`](../ja/); the Traditional Chinese version is authoritative.
- [`install.md`](install.md): the installer `install.py`: requirement, prompts (the platform and the Steam save included), scopes, link locations, personal data and `settings.json`, update, uninstall and flags.
- [`solver.md`](solver.md): the solver's command, output and options, including `--reach` and the missing materials.
- [`monsters.md`](monsters.md): what the monster lookup lists, how a build uses it, and its sources and limits.
- [`save-sync.md`](save-sync.md): building from the talismans and decorations you own: the owned list, the platform and the save sync.
- [`build-records.md`](build-records.md): the build record `sets.json` and the commands of `sets.py`.
- [`data.md`](data.md): the limits of the data and its sources.
- [`ai-tools.md`](ai-tools.md): the supported AI tools, where each reads the skills, how to check, and the Windows note.
- [`AGENTS.md`](../../AGENTS.md): the project rules for agents (layout, privacy, working rules, checks, documents), which Codex and Antigravity read directly; [`CLAUDE.md`](../../CLAUDE.md) imports it for Claude Code.

Skills and references:

- [`mhwilds-build/SKILL.md`](../../.agents/skills/mhwilds-build/SKILL.md): the build skill's flow, options and check numbers.
- [`mhwilds-sync/SKILL.md`](../../.agents/skills/mhwilds-sync/SKILL.md): the save sync skill's command, platform and settings, and how the save is read.
- [`update/SKILL.md`](../../.agents/skills/update/SKILL.md): the update skill's command and the files it changes.
- [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md): the fields of `data/`, `i18n/`, `local/sets.json`, the owned list (`local/owned.json`), the user settings (`local/settings.json`) and the install record (`install.json`).
- [`charm-rules.md`](../../.agents/skills/mhwilds-build/references/charm-rules.md): the draw rules and scoring of Appraised Talismans.
- [`artian.md`](../../.agents/skills/mhwilds-build/references/artian.md): crafting, reinforcement and scoring rules for Artian weapons and Gogmazios weapons.
- [`progression.md`](../../.agents/skills/mhwilds-build/references/progression.md): how to use the progress lookup (`--reach` included), which gear needs which progress (HR100, Arch-tempered monsters, events), the gear to exclude, and what the game files do not hold.
- [`builds/`](../../.agents/skills/mhwilds-build/references/builds/): build templates: the Charge Blade saw style (`chargeblade-saw.md`), the Charge Blade against Gogmazios (`chargeblade-gogmazios.md`) and the Hunting Horn support build (`huntinghorn-support.md`).

Data and code:

- [`install.py`](../../install.py): the installer.
- [`data/`](../../data/): the game data tables (keyed by game id): armor, reinforcement rules, decorations, talismans, skills, weapons (with Hunting Horn melodies), Appraised Talisman rules, Artian weapon rules, crafting materials, monster drop tables, monster hitzones and field guide (`monsters.json`: a Large Monster's hitzones, weak points, the blights it inflicts and its recommended element), quests, gear unlock conditions, the Hunter Rank table (`hunter_rank.json`, hunter points to HR), the save id mapping.
- [`i18n/`](../../i18n/): the names, skill effect texts and UI terms in `zh-Hant`, `ja` and `en`.
- [`mhwilds-build/scripts/`](../../.agents/skills/mhwilds-build/scripts/): `solve.py` the build solver, `sets.py` the build records, `charms.py` the Appraised Talisman ranking, `progress.py` the lookup of unlock conditions, material sources, quests and progress, `monster.py` the monster weak point lookup, `reach.py` which works out from the save the quests, monsters and gear within reach (shared by `progress.py`, `solve.py` and `sets.py`), `gamedata.py` which reads `data/` and `i18n/`.
- [`mhwilds-sync/scripts/`](../../.agents/skills/mhwilds-sync/scripts/): `sync.py` the save sync, `savefile.py` the shared reader of the save and the settings file (the sync and the build both read the save through it).
