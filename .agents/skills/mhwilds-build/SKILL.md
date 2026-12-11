---
name: mhwilds-build
description: Build a Monster Hunter Wilds armor set for the weapon or playstyle the user names - plan the build from the local templates and game tables, rank the appraised talismans (鑑定護石) that are legal under the talisman rule table, and solve the sets locally from the game tables in data/ and i18n/, printing each set as a weapon-to-talisman table with defense, recommended decorations in the free slots, its skills and set bonuses, then a closing assessment, in the user's language. Also looks up what unlocks a piece of gear, the materials it is made from, which monsters drop a material and which quests reward it, and a quest's targets, prerequisites and rewards, and looks up a large monster's weaknesses (the elements and parts that work, the blights and special attacks it inflicts and what counters them) from the game's hitzone tables. Use when the user says 配裝, 幫我配, 我要玩, 終局裝備, 護石, 鑑定護石, 盾斧, 電鋸流, 狩獵笛, 素材, 掉落, 哪裡拿, 怎麼製作, 解鎖, 任務獎勵, 弱點, 肉質, 弱什麼屬性, or names an MH Wilds weapon, build, material, quest or monster.
---

# MH Wilds build

Every set is solved on this machine by `scripts/solve.py` from the game tables in `data/` and `i18n/`, and nothing in the build contacts a website: what a playstyle wants comes from the templates in `references/` and the local tables, and what a monster demands from `scripts/monster.py`.

## When to use

- The user wants a set (「幫我配一套裝備」, 「請幫我配出一套終局的盾斧裝備」, 「我要玩電鋸流」): run the Workflow, which starts by settling what is missing from the request.
- The user asks which talisman to farm or to use for a build, or what to put in the free slots.
- The user asks how to make, upgrade or reroll an Artian (機械) or 巨戟 weapon: answer from `references/artian.md`.
- The user asks what unlocks a piece of gear or which quest gives it (「γ 裝要打什麼」「這個護石怎麼解鎖」): answer with `scripts/progress.py --gear` and `references/progression.md`.
- The user asks what a piece of gear is made from or where a material comes from (「合金充能斧要什麼素材」「雌火龍的紅玉哪裡拿」): answer with `scripts/progress.py --gear` for the recipe and `--item` for one material.
- The user asks about a quest: its targets, what to clear first, what it opens or what it rewards (「擊退護鎖刃龍有什麼獎勵」): answer with `scripts/progress.py --quest`.
- The user asks about a monster: what it is weak to, which parts are soft or hard, what it inflicts and what counters it (「凍峰龍弱什麼屬性」「凍峰龍哪裡比較軟」「打凍峰龍要帶什麼耐性」): answer with `scripts/monster.py`.
- The user asks about, saves or changes a build recorded for them: `scripts/sets.py` and `local/sets.json`.
- The user asks for a build from their own talismans (用我的存檔配, 用我現有的護石, 看我現在的護石能配出什麼): the Workflow with the talisman answer set to their own, which solves on the appraised talismans they hold plus the fixed talismans they can craft; the `mhwilds-sync` skill syncs first.
- The user asks how far they are: `progress.py --reach` (Steam only). Builds already follow the save's progress by default (Workflow step 1).
- Not for refreshing `data/` and `i18n/`: that is the `update` skill.

## Language

Output follows the display language: Traditional Chinese (`zh-Hant`) by default, or Japanese (`ja`) or English (`en`). The setting is changeable: when the user asks for another language (「改成英文」, "switch to Japanese"), set the `lang` key of `local/settings.json` to the code, keeping every other key of the file (the platform, save folder and account live there too; format in `references/data-format.md`), and answer in that language from then on; `--lang` overrides it for one run. Skill, armor, weapon, element, monster and talisman names may be typed in any of the three languages; the scripts print them, and the Artian crafting and horn melody rows, in the display language. Your own prose (the 評語) follows the same language. `references/` stays in English with Traditional Chinese game names.

## Workflow

In every command in this file and in `references/`, `<skill-dir>` is the folder that holds this `SKILL.md` (the skill's base directory): substitute its absolute path.

On Steam with a configured save (`platform: steam` and `read_save: true`, with `save_dir` and `account`, in `local/settings.json`), `solve.py`, `sets.py show` and `progress.py --reach` each copy the save fresh on every run (never the original), read the item box and list what a set still lacks. On PS5, another platform, no platform set or no `read_save: true`, they read no save: `solve.py` and `sets.py show` say nothing about it, and `progress.py --reach` prints one line.

Everything the user reads, the questions, the sets and the 評語, is in plain words in the display language. Never name a script, an option, a flag or a file path to the user; say what the build does instead (「只用你現在做得出來的裝備」, not the option that does it).

1. **Settle the request.** A build needs four answers. Take each one the user's words already give, then ask the rest together in one short message, each with a few example answers, and ask only once. Whatever the user leaves unanswered takes its default; say in one line which defaults were used.
   - **Weapon**: 「想用哪種武器？說武器種類就好，也可以指定某一把。」 No default: without a weapon nothing can be solved.
   - **Direction**: 「想走什麼方向？例如：打得痛、輔助隊友、耐打好活，或某種打法（電鋸流）。有主要想打的魔物也可以說。」 Default: the strongest general build for that weapon.
   - **Talismans**: 「護石要用最好的，還是以你身上有的護石為主（做得出來的固定護石也一起考慮）？」 Default, the best: the fixed talismans plus the top appraised talismans of step 4 (appraised ones only from HR100). Their own: run `mhwilds-sync` first, then solve on the appraised talismans their save holds together with the fixed talismans, which are crafted like armor; the better set wins, a talisman the save holds wins a tie, and a fixed talisman they do not hold yet comes with the materials to farm. A player who wants only the talismans they hold also leaves the fixed ones out. This needs Steam with reading the save allowed, and without it say so in one line and use the best.
   - **Progress**: on Steam with a configured save the default is only the armor and fixed talismans the save can craft now. Ask only when the request points past that (終局, 最強, 畢業), with two choices: 「要照目前階段做得出來的配，還是不管進度、直接配終局？」. The answer picks one; a user who volunteers 「刷得到的也算」 gets gear craftable now or farmable. Without a save, ask 「HR 到 100 了嗎？打過歷戰王了嗎？」 when the answer changes the gear, and exclude what they cannot make yet (step 3).
2. **Data and recorded builds.** `data/` and `i18n/` hold the game tables (`references/data-format.md`). When they are missing, or the user says the game updated, run the `update` skill first. When `local/sets.json` exists, read the builds recorded for the user with `sets.py show`.
3. **Plan the build.** Plan it from `references/builds/<style>.md` when a template covers the style, the game tables in `data/` and, for a build against a target monster, the lookup in Monster lookup. A style no template covers is built from the tables and the user's words, and the new template is written back to `references/builds/`. Turn the plan into:
   - target skills with levels (names from `i18n/<lang>/names.json`; series and group bonuses by bonus name, such as `黑蝕一體Ⅰ`);
   - the weapon: its game name, and its series and group skill when it has them (巨戟 weapons do). A game weapon brings its own slots and weapon skills; a custom name needs `--weapon-slots`. A Hunting Horn's melodies come from its three notes, and `solve.py --weapon` prints them for any game horn; pick horns by the melodies the build needs. A build with a main and a sub weapon (two horns) names both;
   - for an Artian (機械) or 巨戟 weapon, how to craft and upgrade it, following `references/artian.md`: the weapon type's three parts with each one's 性能類型 and 基礎攻擊力增強 or 會心率增強, the five 復原加成 to aim for, and on a 巨戟 weapon the 激化 type and the series and group skills to reroll for. Give only which bonuses to aim for, not how the random 復元強化 works; when the user shows a weapon's bonuses, grade them against the table there;
   - for a build against one monster, what that monster demands, read from `monster.py`: the element is the top of its ranking (the one the field guide recommends, when it agrees); the counter skills of the blights and special attacks it inflicts become target skills or, for a resistance, `--min-resist` floors; and 心眼 is a target when the parts the weapon hits most are on the hard list;
   - the fill list: the comfort and survival skills worth putting in free slots for this style, in priority order (damage first where a free weapon slot allows it, then survival such as 精靈加護, then comfort), and any series or group bonus the build would like but does not require, by name: the fill list is also what ranks the sets (step 5);
   - the player's progress, per the step 1 answer. On Steam with a configured save, `progress.py --reach` shows the HR, the open quests and which gear is craftable now, farmable or locked; the solve takes `--reach now` for the current stage, `--reach farm` for 刷得到的也算, and neither for no limit. Without a save, when the user is below a stage (for example before HR100), check what unlocks each candidate piece and which quests supply it with `progress.py --gear`, and exclude what they cannot craft yet with `--exclude`. `references/progression.md` gives the exclusions and what the game files leave out.
4. **Rank talismans.** Skip this step when appraised talismans are not unlocked yet (before HR100), or when the user chose their own talismans.

   ```bash
   python3 -I <skill-dir>/scripts/charms.py --skills '<name:lv,...>' --top 5 [--weapon-weight 1.5] [--rarity 7,8] [--item 老舊護身符] [--lang en]
   ```

   Raise `--weapon-weight` when the weapon's slots are the bottleneck. The table gives each talisman's slot value, its chance per appraisal of the item `--item` names (default 發光護符) and its import line. Series and group bonuses in the list are skipped.
5. **Solve.** With the best talismans, solve once on the fixed talismans and every decoration, then again with the top appraised talismans of step 4 added as `--charm` lines, and keep the better result. With their own talismans, solve once with `--owned local/owned.json` after `mhwilds-sync` has written it: the search takes the appraised talismans the save holds and the fixed talismans together, and the decorations of the kinds the save holds. Apply the progress answer of step 1 in both cases. The answer is exactly one set built from the step 1 answers: never add a second version for another progress stage, another talisman source or another target list unless the user asks for it. When the user asks for several sets, pass the count as `--top N`, at most 5, and tell the user 5 is the most when they ask for more. When the targets find no set, drop or lower the least important target skills, say which ones in plain words, and solve again.

   ```bash
   python3 -I <skill-dir>/scripts/solve.py --skills '<name:lv,...,bonus>' \
     --weapon '<weapon name>' [--weapon '<second weapon name>' ...] \
     [--weapon-slots 3-3-3] [--weapon-skills '<series>,<group>'] \
     [--artian '火:攻擊,攻擊,會心' --restore '<復原加成>' [--surge 屬性激化]] \
     [--charm '<import line>' ...] [--owned FILE] \
     --fill '<skill:cap,...,bonus>' [--exclude '<regex>' ...] [--min-resist '火:20'] [--reach now|farm] [--lang en] [--top N]
   ```

   The search finds every set that meets the targets and keeps the 200 best by fully upgraded defense; the solver fills each of those with `--fill`, scores it and ranks them by that score. It prints the best set, or with `--top N` the best N sets that differ in at least two parts (`--distinct`), highest score first. The ranking keys, in order, are the score, the free slot levels left after the fill, the fully upgraded defense, and a talisman the player owns. The score is 1 point for each level a `--fill` skill ends above its target, up to its cap, plus, for each series or group bonus named in `--fill`, the pieces of its highest active tier up to the tier listed (tier Ⅰ 2, group 3, tier Ⅱ 4), minus what the targets already require of that set; without `--fill` every score is 0 and the order is free slot levels, then defense. Each set has a heading with defense, free slots and, when a fill list is given, the score (評分), a line with the five elemental resistances (armor plus resistance skills, food not counted), and a table from the weapon to the talisman (equipment, defense, slots, decorations, the piece's skills; the weapon row's skill cell lists its own skills, series skill, group skill and 復原加成); then the activated skills with their effects, the skills the armor brings beyond the targets marked （附帶） and those the fill raised marked （補珠）; then the active series and group bonuses with their effects; then, on Steam with a configured save, the missing materials.

   Defense reads `base（fully upgraded）`, per piece and for the set; the 200 candidates are taken by the fully upgraded total. The set total includes the defense a resistance skill adds at Lv3 (+10, from the game's skill values). A name ending in `+` is the piece after limit breaking (HR100): its upgraded value includes the extra levels, and rarity 5 and 6 pieces gain slots. Before HR100 exclude them with `--exclude '\+$'`.

   Weapon:
   - A game weapon named by `--weapon` adds its slots (unless `--weapon-slots` is given), its weapon skills, which count toward the targets (ask for the level the set should end at), and its weapon type. A name that is not a game weapon needs `--weapon-slots`.
   - `--weapon` may be given more than once, for a main and a sub weapon that share one armor set. The first weapon drives the search. Each later weapon keeps the armor, the armor decorations, the talisman and the talisman's weapon-slot decorations, and only re-places decorations in its own weapon slots to reach the targets the rest leaves unmet; a warning line names the targets a later weapon still misses. Several weapons print as one set: the part table lists the weapons as 主武器 and 副武器 rows above the armor rows, and a Hunting Horn table has one column per horn. The options that describe one weapon (`--weapon-slots`, `--weapon-skills`, `--artian`, `--restore`, `--surge`) are refused with several weapons (exit 1), so the solver's several-weapon output has no 武器製作 table; `sets.py show` prints one under the part table for each recorded Artian or 巨戟 weapon. Skills and set bonuses print once when every weapon has the same row, and a row that differs is marked with the weapon's name. The missing materials list the armor once and each weapon on its own line. Every weapon must be a game weapon.
   - `--weapon-skills` gives the weapon's series skill, group skill or both, in any order and any language (`黑蝕龍之力,霸主之魂`); each counts as one piece toward its set bonus. On a 巨戟 weapon they are the skills to reroll for.
   - The game keeps each 巨戟 weapon as three rows, one per 激化 type (攻擊激化, 會心激化, 屬性激化), which differ in attack, affinity and element but not in slots or skills; the solver names them `<name>（<type>）`, and either that name or `--weapon '<name>' --surge <type>` picks one.
   - An Artian or 巨戟 weapon gets `--artian` and `--restore`, which print a 武器製作 table under the part table, from `data/artian.json`: the weapon type's three parts in order, each with its 性能類型 and production bonus; the element and, on a Charge Blade, the phial; the production bonuses, with 屬性增強 at the weapon type's value when the three parts share one element or status; the 激化 type and the skills to reroll for; then the 復原加成 target. `--artian` takes the parts in that order, `'火:攻擊,攻擊,會心'` for one type or `'火:攻擊,火:攻擊,龍:會心'` per part, where a type is an element or status, or 無 for none, and a bonus 攻擊 or 會心 (any language). Write `--restore` with the game's bonus names (基礎攻擊力強化EX×2、銳利度/裝填強化EX).
   - A game Hunting Horn adds a 狩獵笛旋律 table: its notes, the melodies they play, its special performance (連消帶打之曲, 響鳴之曲 or 生命之曲), 響玉 and 響周波, from the game's horn tables.

   Decorations:
   - Each armor decoration goes in the smallest free slot it fits, largest decoration first, so the free slot levels count every level left.
   - `--fill` puts recommended decorations in the free slots, marked （補）, in priority order: exact-size slots first, then any slot that fits; the skills it raises are marked （補珠）. A series or group bonus name in the list places no decoration: it only adds to the score the pieces of its highest active tier up to the tier listed, minus what the targets require, so it is weighed against the fill skills rather than always ranking a set first.
   - Every weapon slot ends with a decoration of its own level: a smaller decoration in a larger slot is swapped for a slot-sized one that keeps its skills, preferring one that adds a skill (增彈珠Ⅱ【2】 in a level-3 slot becomes 增彈・匠珠【3】), and an empty weapon slot gets the largest decoration that fits. The extra skill follows the fill list, then 匠, 攻擊, 看破, skipping skills already at their maximum. A swap can still push a skill past its maximum; `sets.py check` shows it once the set is recorded.

   Options:
   - `--charm '<import line>'` adds an appraised talisman, repeatable.
   - `--owned FILE` solves on a player's inventory (format in `references/data-format.md`; `mhwilds-sync` writes it from a PC save as `local/owned.json`). Decorations are limited to the kinds the file lists, by kind and not by count. The talismans are the appraised ones the file lists plus every fixed talisman, which `--exclude` and `--reach` filter like armor; a fixed talisman the file lists is the same piece as the fixed one, kept once. The better set wins, and a talisman the file lists wins a tie against an equal one it does not. A fixed talisman the set uses that the save does not hold lists its materials under the missing materials, like armor. `--exclude 護石` drops every fixed talisman, owned ones included, so only the appraised talismans of the file remain: the way to use only the talismans the player holds. The step 4 ranking is left out; `--charm` lines still add and count as not owned.
   - `--exclude` drops armor and fixed talismans whose name in any language matches, for gear the player cannot craft yet (`'γ$'`, `'\+$'`, a series name, or `護石` for every fixed talisman). Repeatable.
   - `--reach now|farm` is Steam only: it keeps the armor pieces and fixed talismans whose group in `progress.py --reach` is craftable now (`now`) or craftable now or farmable (`farm`), by game id; a `+` row also needs HR100. Appraised talismans, `--charm` lines and the named weapon are not filtered, and `--exclude` still applies on top. On another platform, or when the save cannot be read, the flag is ignored. When the progress allows no set, the exit code is 3.
   - `--min-resist` sets resistance floors (`火:20` or `fire:20`); where the armor falls short the solver adds the resistance skill's decorations (Lv1/2/3 give +6/+12/+20) and marks that skill （耐性下限）.
   - `--save KEY[:N]` records printed set N, default 1 (see Recorded builds). With several weapons the weapons are recorded as KEY, KEY-2, KEY-3 and so on.
   - `--top N` prints N sets, 1 to 5 (default 1; any other count exits 1). Also `--distinct`, `--time-limit` (search seconds, default 60) and `--json`, the same data as JSON. Each set carries `score`, the fill score above (0 with no fill list). On Steam with a read save each set also carries `missing`, a list of `{part, name, materials: [{item, name, num}]}` with one entry per row that lacks something, empty when nothing is missing, and absent when no save was read. With several weapons a set keeps the first weapon's fields (its weapon row, skills and set bonuses), and the first weapon's `horn` and `weapon_detail` rows stay top-level keys beside `sets`, as with one weapon. The set gains `weapons`, one object per later weapon: `name`, `rows` (only that weapon's own row), `skills`, `set_bonuses`, `filled_skills`, `unmet` (the targets it misses), its own `horn` and `weapon_detail` rows, and on Steam its own `missing`. With one weapon `--json` has no `weapons` key.

   Missing materials, Steam only: under each set, one line per row that lacks something, from the weapon to the talisman, as `part name: material ×count`. The item box is drawn down row by row, so a material two pieces share counts once; a piece the save already holds needs nothing; a weapon also lists the materials of the weapons it is upgraded from, back to the first one the save holds. Pieces with no recipe in the game files (Artian and 巨戟 weapons, a custom weapon name, appraised talismans) and the limit-break step of a `+` piece add nothing; armor upgrade materials and zenny are not in the data. Only counts are printed; where to get a material is asked for separately with `progress.py --item`. An account that disagrees with the save folder stops the run with an `error:` line (exit 1); any other read failure prints one `warning:` line on stderr, the sets print without the missing materials and the exit code is unchanged.

   To find which extra series or group bonus a set can still take, solve once per bonus with it added to the targets (bonus names are under `bonuses` in `i18n/<lang>/names.json`), and compare defense and the bonuses lost. A bonus that is only wanted, not required, goes into `--fill` instead, and the ranking weighs it against the other skills.
6. **Present.** The answer is the gear and nothing else. Show the set in full as printed: the part table, the horn or Artian table, every activated skill with its effect, the （附帶） and （補珠） skills included, every series and group bonus with its effect, and on Steam the missing materials. Never shorten it to a summary. A build with a main and a sub weapon is solved in one command with both weapons and presented as the one merged set, never as one full set per weapon. Then end with a `## 評語` section (in the display language) of at most three short lines in plain words:
   - what the set is strong at and what it gives up;
   - the talisman it needs, and whether the player has it or must make or appraise it;
   - with several sets the user asked for, which one you recommend.

   Nothing else goes in the answer: no monster weaknesses, no where to hunt it, no where a material drops, no alternatives for another priority, no notes on what changed. Answer those only when the user asks, from `monster.py`, `progress.py --quests --enemy` or `progress.py --item`. Say nothing about materials on a platform other than Steam.

   To compare talismans, solve again with one more skill on top: the talisman that still finds sets is the better one.
7. **Record the build.** When the user keeps a build made for them, wears or changes it, or reports a weapon roll or their progress, write it to `local/sets.json` as described in Recorded builds, run `sets.py check`, and show the set with `sets.py show <key>`. Nothing about the user's gear goes in a tracked file.

## Recorded builds

`local/sets.json` holds the builds made for the user, with their progress, weapons and appraised talismans, as game ids only; its format is in `references/data-format.md`. Every number is computed when shown, with the solver's own code, so a recorded set prints like a solved one and follows game updates and the display language.

```bash
python3 -I <skill-dir>/scripts/sets.py show [KEY ...] [--lang en]
python3 -I <skill-dir>/scripts/sets.py check
python3 -I <skill-dir>/scripts/sets.py ids armor 鎖刃龍頭盔γ+ [NAME ...]
```

- `show` prints the progress and every set, or the named ones: the part table, resistances, skills with effects, set bonuses, the Artian crafting table (rolled skills and 復原加成 on an owned weapon, targets on a target one) and the horn melodies, with the set's and the weapon's notes. A set that lists several weapons prints once, in the merged layout of `solve.py` with several `--weapon`s: each weapon keeps its own recorded decorations, and its notes and warnings stand under its name. On Steam with a configured save it reads the save once per run and adds each set's missing materials as `solve.py` prints them, so a recorded set shows what is still lacking. A record of the wrong shape prints `error:` lines naming its keys and exits 1; an account that disagrees with the save folder is an `error:` line and exit 1, and any other read failure a `warning:` line with the sets printed without the materials.
- `check` checks every set with each weapon it lists, and on its own each weapon and appraised talisman no set uses, so every record is checked once. Within a set it stops at the first error (the weapon, then the armor, then the talisman), so fix and rerun until it is clean. It reports errors (a record of the wrong shape, a set with no weapon, an unknown id, a decoration that does not fit or is of the wrong kind, a piece in the wrong part, an Artian weapon without three parts, a bad status) and warnings (a skill past its maximum, 復原加成 past the game's limits for the weapon, a limit break the piece does not have). Exit 1 on errors. It reads no save.
- `ids <kind> <name> ...` gives the game id of a name in any language, for writing the file: kinds `armor` (a name ending in `+` lists the limit-broken row), `decoration`, `talisman`, `weapon`, `skill`, `artian_bonus`, `performance`. It reads no save.
- `solve.py ... --save KEY[:N]` records printed set N (default 1) as an `idea`, with its weapon (series and group skills included) and any appraised talisman under the same key as targets; with several weapons the later ones are recorded under KEY-2, KEY-3 and so on, each with its own decorations, and all are listed in the set's `weapons`. A `--restore` target is not recorded, add its ids by hand. It refuses a key already in use, and a set solved with `--weapon-slots` different from the game weapon's own slots.

Record what the user reports even when it breaks a game rule: the warning shows it, and the note says what is unconfirmed.

## Progress lookup

```bash
python3 -I <skill-dir>/scripts/progress.py --gear '<armor, series, talisman or weapon>' [--gear ...] [--lang en]
python3 -I <skill-dir>/scripts/progress.py --item '<material>' [--item ...]
python3 -I <skill-dir>/scripts/progress.py --quest '<quest or mission>' [--quest ...]
python3 -I <skill-dir>/scripts/progress.py --quests [--category free] [--star 9] [--enemy '<monster>']
python3 -I <skill-dir>/scripts/progress.py --reach [--lang en]
```

- `--gear` prints each piece's crafting conditions (a monster, a key item to hold, a mission to clear, an HR) and the quests that meet them, with each key item's chance per reward draw; then the recipe's materials, each with at most three monsters that drop it and three quests that reward it (highest chance first) and a count of the rest; a weapon also prints the weapon it is made from.
- `--item` takes a material and prints the monsters that drop it, as the monster, its rank, the game's reward type code (`RW004`), the part when the table is tied to one, and `×num chance%` for every draw the item appears in; then the quests that reward it with the reward table and chance. The reward type codes are the game's own and carry no name in the game files, so they are printed as they are and never read as a kind of drop. This is where the user goes after the build lists a missing material.
- `--quest` takes a quest or mission and prints its own information (the target monsters, the quests to clear first, the monster to meet first), the quests it opens, the armor, talismans and weapons whose crafting condition is clearing it, and its reward tables in full.
- `--quests` prints the quests by the game's categories (主要使命, 關鍵任務, 次要使命, 自由任務, 鬥技大會任務, and 線上任務 for the event and challenge quests whose only trace in the game files is a reward table).
- `--reach` is Steam only. It reads the item box and progress of the configured save and prints the HR (with the points to the next rank), the rank, the story step, the open quests, the huntable large monsters (the monsters some quest targets, each name once; small creatures and the training barrel are left out), the obtainable materials (the rewards of the open quests and the drops of the huntable monsters, each named material once, with the count, in item id order), then the armor series, fixed talismans and weapons in three groups: craftable now, farmable, and locked with the step that blocks each. On another platform, with no save set or reading off, it prints one line saying so and exits 0.

Online quests carry no name in the game files and the drop methods are unnamed codes; `references/progression.md` fills in what the game files leave out from other sources.

## Monster lookup

```bash
python3 -I <skill-dir>/scripts/monster.py --monster '<monster>' [--monster ...] [--lang en] [--json]
```

`--monster` takes a large monster's name in any language and is repeatable; a variant name (凍峰龍（歷戰個體）) resolves to its base monster, because the game files hold one set of hitzones per enemy id. The lookup covers the 34 monsters of the game's field guide, from `data/monsters.json`. For each monster it prints, in the display language:

- the elements the field guide recommends;
- the five elements ranked by their highest normal-state value on any part, then by their mean over all parts, each row with its best value, its part and the field guide's mark;
- the hitzone table, one row per part and state (the game names no state besides normal and break, so the others print as 狀態 1 …), with the nine values 斬擊, 打擊, 射擊, the five elements and 暈眩;
- the soft parts (grade 4 or more, a value of 60 or more) and the hard parts (grade 2 or less, a value below 40) for 斬擊, 打擊 and 射擊 in the normal state. The grade is the number of the field guide's thresholds a value reaches (physical 1, 20, 40, 60, 80; element 1, 15, 20, 30, 80), and the hard cut at grade 2 is that table's step, not a confirmed threshold of 心眼, whose skill text says only 堅硬部位;
- the weak points, each with its part (未連結部位 when the game links none) and its 斬擊, 打擊 and 射擊 values;
- every special attack and blight it inflicts (咆哮, 風壓, the 屬性異常, 凍結狀態, …) with the counter skills and counter items the field guide gives each;
- for 護鎖刃龍, whose hitzones the game files lack, one line saying so, then the field-guide rows.

The field guide does not name a few attack types (遊星歐米茄 inflicts one of them), so the list shows the named ones only. The game files give no star counts, so the lookup prints values and the recommended mark, never stars. `--json` prints a list with one object per monster: `id`, `name`, `recommended`, `elements`, `parts`, `soft`, `hard`, `weak_points` and `inflicts`.

Exit codes: 0 done, 1 an unknown name, a name that is not a monster, a monster outside `data/monsters.json`, or missing data.

## Files

- `scripts/solve.py`: the local solver. It prunes pieces that cannot matter, searches the parts depth-first with skill, set and slot-value bounds, places decorations (armor decorations in armor slots, weapon decorations in the weapon's slots and the talisman's weapon slot), fills the 200 best sets by defense with `--fill`, scores each by the fill and ranks them by score, free slot levels, defense and the owned talisman, fills every weapon slot to its own level, places each later `--weapon` on the first set's armor and talisman, prints the Artian crafting and horn melody tables and the merged set of several weapons, keeps only gear the save's progress allows with `--reach`, and lists each set's missing materials on Steam. Exit codes: 0 sets found, 1 bad input, missing data or an account that disagrees with the save folder, 3 no set fits.
- `scripts/sets.py`: shows and checks the recorded builds in `local/sets.json`, through the solver's own describe and render code, and `show` adds the missing materials on Steam. Exit codes: 0 done, 1 bad input, missing data or a record with errors.
- `scripts/reach.py`: the reachable scope, shared by `progress.py --reach`, `solve.py --reach` and the missing materials, so the three never disagree. `compute` turns one save snapshot into the open quests, the rank, the huntable monsters, the obtainable materials and a group (`now`, `farm`, `locked`) for every armor piece, `+` row, fixed talisman and weapon; `shortfall` lists the materials the item box lacks for the rows of a set; `configured_save` and `read_snapshot` open the configured Steam save through `savefile.py`. It reads `data/quests.json`, `unlocks.json`, `recipes.json`, `drops.json` and `hunter_rank.json`.
- `scripts/charms.py`: enumerates every legal appraised talisman, scores it in equivalent slots, and prints the import line `solve.py --charm` takes: `skill,lv,skill,lv,skill,lv,a1,a2,a3,w1,w2,w3` (three skill pairs, three armor slot levels, three weapon slot levels; empty name and 0 for none).
- `scripts/progress.py`: what unlocks a piece of gear, what it is made from, which monsters drop a material and which quests reward it, a quest's targets, prerequisites and rewards, the quest list, and the reachable scope of a Steam save, from `data/unlocks.json`, `data/recipes.json`, `data/drops.json` and `data/quests.json`. Exit codes: 0 done, 1 bad input, missing data or an unreadable save.
- `scripts/monster.py`: what a large monster is weak to, from `data/monsters.json`: the element ranking, the soft and hard parts, the hitzone table, the weak points, and the blights and special attacks it inflicts with their counters. Exit codes: 0 done, 1 unknown monster or missing data.
- `scripts/gamedata.py`: loads `data/` and `i18n/` into name-keyed tables in the display language, keeping each row's game id, maps names typed in any language, names the 巨戟 rows by 激化 type, tells series skills from group skills, holds the UI strings, the item names, the limit-break slot rule (points per rarity from `data/upgrade.json`) and the resistance skill numbers (from `data/skills.json`). The UI strings are the scripts' own phrases; the game words in them (頭部防具, 裝飾品, 組合技能, …) are filled from the `terms` in `i18n/<lang>/names.json`, and only the words the game has no text for, such as the horn note colors and the missing-materials line, are written in the script.
- `../mhwilds-sync/scripts/savefile.py`: the one save reader the build, the sync and the installer share, reached by that sibling path (the three skills always sit side by side, in a clone and in an install home). It reads `local/settings.json`, runs the account check, copies the save (never the original), decrypts it and turns one hunter into a snapshot of game ids.
- `references/data-format.md`: the files in `data/` and `i18n/`, `local/settings.json`, `local/sets.json`, and the `--owned` inventory file (`local/owned.json`).
- `references/artian.md`: how Artian and 巨戟 weapons are made and upgraded (parts per weapon type, bonus values and limits from `data/artian.json`), and the grades to judge a rolled weapon by.
- `references/charm-rules.md`: the talisman rules and the scoring.
- `references/progression.md`: how to use the progress lookup, which gear needs which progress (HR100, 歷戰王, events), the exclusions to use, and what the game files leave out.
- `references/builds/`: one template per playstyle, with its targets, weapon, talisman advice and fill list. Templates are generic: they never record the user's own gear.
- `local/`: gitignored because the repository is public. `settings.json` holds the display language (`lang`), the platform (`platform`), the consent to read the save (`read_save`) and, for a Steam save, the save folder (`save_dir`), the Steam account id (`account`) and the hunter slot (`hunter`) when the save has several; `sets.json` holds the builds made for the user; `owned.json` and `save-backup/` hold the save sync's inventory and save copies. Nothing read from the save is kept beyond those.

## Checks

With the game data of 2026-12-11:

- The regression search in `references/builds/chargeblade-saw.md` gives exactly two sets, 276（454）, with 挑戰護石Ⅲ or 痛擊護石Ⅲ; it has no fill list, so its headings show no score.
- The endgame saw search in `references/builds/chargeblade-saw.md` (with the R8 砲術3 talisman and its fill list) ranks 312（462） first with score 10: 鎖刃龍頭盔γ+ / 護雷顎龍鎧甲β+ / 巨戟龍腕甲α+ / 凍峰龍腰甲γ+ / 黑蝕龍護腿β+, 12 free slot levels before the fill. The next two sets are 312（462） and 294（460）, each at score 9.
- The Gogmazios search in `references/builds/chargeblade-gogmazios.md` ranks first 328（424） with 渾身護石Ⅲ, 10 of it from 火耐性 Lv3, at score 1.
- The horn search in `references/builds/huntinghorn-support.md` ranks first 340（470） at score 4, and its 狩獵笛旋律 table lists 紫、綠、水藍 with 體力回復【大】 and 生命之曲.
- The two-horn search, `solve.py --skills '體力回復量上升:3,回復速度:3,精靈加護:3,迴避距離上升:3,快吃:3,挑戰者:5,超回復力Ⅰ,廣域化:3,吹笛名人:2,毅力【果斷】' --weapon 母熊神護闢轟笛 --weapon 鎖刃笛加拉哈德 --exclude 女王 --fill '耐力急速回復:3,攻擊:5,迴避性能:3'`, prints one set at 340（470） and score 4 with 主武器 母熊神護闢轟笛 and 副武器 鎖刃笛加拉哈德 above the armor, and both horns as columns of the 狩獵笛旋律 table.
- `charms.py --skills '砲術:3,挑戰者:5'` ranks R8 挑戰者1 / 砲術3 [W111] first at 9.0, with a chance of 1/576,000 per 發光護符.
- `progress.py --gear 痛擊護石Ⅲ` names 鎖刃龍狩獵證γ and two online quests at 8% per draw.
- `progress.py --gear 合金充能斧` lists 鎖刃龍 with four quests, the weapon it is made from (鍛鐵充能斧Ⅲ), and 歷戰狩獵之證Ⅰ ×5 with three quests and a count of 3 more.
- `progress.py --item 雌火龍的紅玉` lists three sources, all 雌火龍 at high rank: `RW004` with ×1 100%、×1 7%、×1 3%、×1 3%, `RW001` with ×1 7% and `RW000` with ×1 5%, and no quest that rewards it.
- `progress.py --quest 擊退護鎖刃龍` prints the target 護鎖刃龍, the three free quests it opens (怨嘆的白色夜叉, 不滅之王應否存在, 願你展開白羽雙翅) and a 基本報酬 table that starts with 上鎧玉 ×1 22%.
- `monster.py --monster 凍峰龍` recommends 火屬性; its ranking has 火屬性 first with a best value of 20 on 頭部 and a mean of 7.7, and the next four elements best at 5 or 0; the 頭部 normal row reads 斬擊 65、打擊 65、射擊 45; 軀幹 is a hard part for 斬擊 and 打擊; and it inflicts 咆哮【大】 (耳塞), 冰屬性異常 (冰耐性、屬性異常耐性; item 打消果實) and 凍結狀態 (束縛耐性; item 消散劑).
- A set saved with `solve.py --save` prints the same parts, decorations, defense and free slot levels with `sets.py show`.
- On a Steam machine the solver and `sets.py show` add the missing-materials lines under each set and nothing else changes; the numbers above are the same with or without a save.

Rerun them after changing the solver or the data.
