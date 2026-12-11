# Solver

[繁體中文](../solver.md) | English | [日本語](../ja/solver.md)
The Traditional Chinese version ([solver.md](../solver.md)) is authoritative; this page is a translation of it.

The build solver is `.agents/skills/mhwilds-build/scripts/solve.py`. It calculates everything locally from the game data tables in `data/` and `i18n/` and contacts no build website. For the full flow and options see [`mhwilds-build/SKILL.md`](../../.agents/skills/mhwilds-build/SKILL.md), and for the fields of the data files see [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md).

## Command

```bash
python3 -I .agents/skills/mhwilds-build/scripts/solve.py --skills '<skill:level,...,set bonus>' \
  --weapon '<weapon name>' [--weapon '<sub weapon name>'] \
  [--weapon-slots 3-3-3] [--weapon-skills '<set bonus skill>,<group skill>'] \
  [--artian 'Fire:Attack,Attack,Affinity' --restore '<Reinforcement Bonus>' [--surge 'Element Focus']] \
  [--charm '<talisman import line>' ...] [--owned <inventory file>] \
  [--fill '<skill:cap,...>'] [--exclude '<regular expression>' ...] [--min-resist 'Fire:20'] \
  [--reach now|farm] [--top N]
```

## Output and options

- By default only the best set is printed; `--top N` prints N sets, where N is 1 to 5, and a number outside that range prints an error and stops. When you ask the AI for a build, it gives as many sets as you ask for, and one set when you do not say.
- Defense is shown as "base (fully upgraded)" and sets are ranked by the fully upgraded total, which includes the defense that Lv3 of a resistance skill adds. A `+` at the end of a name marks the limit-broken version (after HR100).
- When `--weapon` is a game weapon, its slots and weapon skills are filled in; `--weapon-skills` takes set bonus skills, group skills or both, in any order.
- `--weapon` can be given more than once, for a main and a sub weapon that share one armor set (for example two Hunting Horns). The first weapon drives the search. Each later weapon keeps the same armor, armor decorations, talisman and the decorations in the talisman's weapon slot, and only re-places the decorations in its own weapon slots to reach the targets that are still unmet. A target it still misses prints one warning line naming the weapon and the skill. Every weapon must be a game weapon; the options that describe a single weapon (`--weapon-slots`, `--weapon-skills`, `--artian`, `--restore`, `--surge`) are refused with several weapons (exit code 1).
- Several weapons print as one set, not one set per weapon: the part table lists the "Main weapon" and "Sub weapon" rows inside the table, above the armor rows, and the Hunting Horn melody table has one column per horn. The `--artian` options are refused with several weapons, so the solver's output has no "Weapon crafting" table; an Artian or Gogmazios weapon recorded in a build gets its own "Weapon crafting" table under the part table from `sets.py show`. A skill or set bonus row that is the same for every weapon prints once, and a row that differs carries the weapon's name; defense and resistances come from the armor and print once. Missing materials list the armor once and each weapon on its own line. `--save` records every weapon, as `<name>`, `<name>-2` and so on; with `--json`, each set gains a `weapons` list with one object for each weapon after the first.
- `--artian`, `--restore` and `--surge` print the crafting and Reinforcement Bonus targets for Artian weapons and Gogmazios weapons under the table.
- `--fill` puts the recommended decorations into the remaining empty slots; weapon slots are always filled up to the level of the slot.
- `--exclude` removes armor and fixed talismans that cannot be made yet (for example `'γ$'`, `'\+$'`, `Charm`); `--min-resist` sets a lower bound for resistances and adds resistance decorations automatically when it is not met.
- `--reach now|farm` works on Steam with reading the save allowed, and limits the armor and fixed talismans to what the save's progress allows: `now` keeps only what you already own or can make from the materials in your item box right now, and `farm` adds what you can make once you farm the missing materials from the open quests and the monsters you can hunt. Appraised talismans, `--charm` and the named weapon are not limited, and `--exclude` still applies on top; when the progress allows no set at all, the exit code is 3. A `+` version also needs HR100. On another platform, when reading the save is not allowed, or when the save cannot be read, the option is ignored. How the progress is worked out is in [`progression.md`](../../.agents/skills/mhwilds-build/references/progression.md).
- Missing materials are shown on Steam with reading the save allowed only: under each set's tables, from the weapon to the talisman, one line for every piece of gear that still lacks something, giving the material and how many are missing. Only counts are listed, not where a material drops (ask for that with `progress.py --item`). The save is copied and read afresh on every run (the original save is not touched and nothing read from it is kept in `local/`, so the counts are live; only the first read of each day also keeps a copy of the save in `local/save-backup/<date>/`). The materials in the item box are drawn down piece by piece, so a material that two pieces share counts once; a piece you already own lacks nothing; a weapon also counts the materials of the weapons it is upgraded from, back to the first one the save holds. Gear with no crafting materials (Artian weapons, Gogmazios weapons, a custom weapon name, Appraised Talismans) and the limit-break step of a `+` version are not counted, and armor upgrade materials and zenny are not in the data. Other platforms, and Steam with reading not allowed, read no save and show none of these lines; when the save cannot be read, one warning line goes to standard error and the build is printed as usual. With `--json`, each set carries an extra `missing` list when the save was read, and an empty list when nothing is missing.
- `--save <name>[:set number]` saves one of the printed sets as a candidate build (set 1 by default).
