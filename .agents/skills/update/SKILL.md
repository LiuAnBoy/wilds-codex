---
name: update
description: Update this repository's Monster Hunter Wilds tables (data/*.json - armor, upgrade rules, decorations, talismans, skills, weapons, appraised talisman rules, Artian rules, quests, gear unlocks, monsters' hitzones and field guide rows, the hunter rank table and the save number map - and the names and effect texts in i18n/<lang>/) to the latest version published in the repository on GitHub. Use when the user says 更新, 更新資料, update the data, or when mhwilds-build or mhwilds-sync reports data/ or i18n/ missing or old.
---

# Update the data

`data/` holds the game tables `mhwilds-build` solves from and `mhwilds-sync` maps a save with, and `i18n/<lang>/` their names and effect texts (format in `../mhwilds-build/references/data-format.md`). The repository owner refreshes them after a game patch and pushes them; this skill downloads that latest copy.

## Command

`<skill-dir>` is the folder that holds this `SKILL.md` (the skill's base directory): substitute its absolute path.

```bash
python3 -I <skill-dir>/scripts/pull_data.py
```

The source is the GitHub repository and branch from `--repo` and `--branch` when given, else from the `install.json` that `install.py` wrote in the root (its fields are in `../mhwilds-build/references/data-format.md`), else from the git remote.

| Flag | Effect |
| --- | --- |
| (none) | Download from the repository and branch in the root's `install.json`; without that file, from the `origin` remote's GitHub repository, on `origin/HEAD` or else the current branch. |
| `--repo owner/name` | Download from another GitHub repository; it wins over `install.json` and git. |
| `--branch NAME` | Download from another branch; it wins over `install.json` and git. |
| `--root DIR` | Use another repository root. |

Exit codes: 0 done, 1 no GitHub source found (pass `--repo`), 2 a download, a check or a write failed.

## What it changes

Only the fifteen `data/*.json` files (the monster table, the hunter rank table and the save number map among them) and `i18n/{zh-Hant,ja,en}/{names,effects}.json`. Every file is downloaded and checked first; nothing is replaced unless all of them pass:

- each `names.json` holds every name kind `data-format.md` lists, `terms` included;
- `save_ids.json` holds all seven of its maps, and `hunter_rank.json` is a rank list whose points do not fall;
- `monsters.json` is a table whose rows hold the lists `parts`, `weak_points`, `inflicts` and `recommended`. Each part has a name and states keyed `normal`, `break` or `custom1` to `custom5`, and a monster with parts has a `normal` state on at least one of them. Each state's `values` holds exactly the nine hitzone keys and its `grades` the eight without `stun`, all whole numbers, and so does each weak point's `values`. Each attack has a type string and string lists `skills` and `items`, and each recommended element is a string.

Every new file is then written to a temporary file beside its target before any is moved into place, and a write error removes all the temporary files, so a failed download, check or write leaves the old tables in place. Only an error while moving the written files into place can leave some of them replaced; rerun the update then. The summary prints each file as `same`, `updated` or `added`.

In a clone, `git pull` brings the same files; this skill is for copies with local changes or without git.
