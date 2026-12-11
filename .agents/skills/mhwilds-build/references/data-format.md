# data/ and i18n/ format

The solver, the talisman ranker, the progress lookup, the monster lookup and the save sync read UTF-8 JSON from `data/` (keyed by game ids) and `i18n/<lang>/` (names and effect texts) at the repository root; the `update` skill downloads the latest copy. Everything in them comes from the game files, in two kinds:

- **Game tables**, refreshed after a game patch: `armor`, `decorations`, `talismans`, `weapons`, `skills`, `recipes`, `drops`, `monsters`, `quests`, `unlocks`, `save_ids`, `hunter_rank` and everything in `i18n/`.
- **Rule files**, kept as they are and only checked against the game after a patch: `upgrade.json` (armor upgrade and limit breaking), `charm_rules.json` (appraised talismans) and `artian.json` (Artian and 巨戟 weapons).

Ids are the game's own: skills, series and groups by their skill id (an integer, kept as a string key), armor, decorations, talismans and weapons by the GUID of their name text, missions and quests by their mission id, monsters by their enemy id and items by their item id. `data/drops.json` and `data/monsters.json` also keep the game's part type (`part`), named through `names.json`; `data/drops.json` keeps the reward type (`method`) too, which is not named.

## data/armor.json

A list, one object per armor piece.

| Field | Meaning |
| --- | --- |
| `id` | Name GUID |
| `series` | Armor series id (name in `i18n/<lang>/names.json` → `series`) |
| `part` | 0 head, 1 body, 2 arms, 3 waist, 4 legs |
| `rarity` | Rarity 1–8 |
| `defense` | `{base, max, transcend}`: unupgraded, fully upgraded, and fully upgraded after limit breaking, computed from `upgrade.json` |
| `resist` | Fire, water, thunder, ice, dragon |
| `slots` | Three decoration slot levels, 0 = none |
| `skills` | `{skill id: level}`; series and group skills appear here with level 1 per piece |

## data/upgrade.json

A rule file. Per rarity: `max_level`, `defense` (total gained from level 1 to `max_level`, +2 per level), `transcend_level` and `transcend_defense` (limit breaking, HR100, rarity 5–8), and `transcend_slots` (slot levels limit breaking adds: rarity 5 gets 3, rarity 6 gets 2; from Game8, as the game's upgrade table does not hold it). The solver adds a `<name>+` row for every piece limit breaking improves; its slots rise one level per slot per round, left to right, to at most 3, until the points are spent (rarity 5 `③ーー` becomes `③②①`).

## data/skills.json

A list of `{id, kind, max_level, bonuses, values}`. `kind` is `armor`, `weapon`, `series` or `group`. A series or group skill has `bonuses`: `[{pieces, key}]`, where `key` (`"<skill id>:<pieces>"`) names the bonus, such as 黑蝕一體Ⅰ at two pieces. `values`, present when the game gives numbers, holds each level's numbers: `{level: [n, n, n, n]}`. The solver reads them for the five resistance skills, where the first number is the resistance and the second the defense (火耐性 Lv3 `[20, 10, 0, 0]`: resistance +20, defense +10).

## data/decorations.json

A list of `{id, kind, slot, rarity, skills}`. `kind` is `weapon` when every skill on it is a weapon skill, else `armor`; `slot` is the slot level it needs.

## data/talismans.json

The fixed talismans: `{id, rarity, skills}`.

## data/weapons.json

A list of `{id, type, rarity, attack, affinity, defense, element, element_value, slots, skills, surge, horn?}`. `type` is the weapon type key (`chargeaxe`, `whistle`, …), `attack` the raw value (the game shows it times the weapon type's multiplier), `element` one of `fire`, `water`, `ice`, `thunder`, `dragon`, `poison`, `paralysis`, `sleep`, `blast` or null, `element_value` the shown value.

`surge` is null except on the 巨戟 Artian weapons, which the game stores as three rows under one name, one per 激化 type: `attack` (攻擊激化), `affinity` (會心激化) or `element` (屬性激化). The game marks no type on the rows, so they are told apart by their stats against the shared base (raw attack 190, affinity +5%): 攻擊激化 has attack +10 and affinity −15%, 會心激化 affinity +10% and attack −10, 屬性激化 the higher element and affinity −5%, as Game8's 巨戟アーティア page states. All 14 巨戟 weapons follow it. The rows share slots and skills. The solver names them `<name>（<type>）`, such as `代價深淵齒輪（攻擊激化）`.

`horn` is on every Hunting Horn: `{notes, melodies, special, echo, wave?}`. `notes` are the three note numbers (1 紫, 2 紅, 3 橙, 4 黃, 5 綠, 6 藍, 7 水藍, 8 白; the game shows notes only as colors, and the color names follow Game8's horn tree); `melodies` the melodies the three notes play, `special` its special performance (連消帶打之曲, 響鳴之曲 or 生命之曲), all keys of `melodies` in `names.json`; `echo` its 響玉 (`horn_echoes`) and `wave` its 響周波 (`horn_waves`), which eight horns lack a name for in the game files. Which note set a horn has is matched against Game8's horn tree, since no game table pairs the horn's note set with the melody tables' numbering: all 74 horns Game8 lists agree on notes, 響玉 and special performance.

## data/charm_rules.json

A rule file: the appraised talisman tables described in `charm-rules.md`.

- `items`: `{item id: {rarity: odds}}` per appraisal item (822 發光護符, 823 老舊護身符; names in `i18n/<lang>/names.json` → `items`); `default_item` is the one `charms.py` uses unless `--item` names another.
- `pools`: `{pool name: [{skill, level}]}` for the 10 pools (`武器技能-1` … `防具三洞-1`), `skill` a skill id.
- `templates`: `[{rarity, pools, slots}]`; `slots` lists the possible patterns as `{weapon: [levels], armor: [levels], weight}`, where `weight` is the number of lottery rows of the rarity that give this template with this pattern. A talisman's chance within its rarity is its weight over the rarity's total weight.

## data/artian.json

A rule file: how Artian and 巨戟 weapons are built, as `references/artian.md` explains.

- `weapon_types`: `{weapon type: {parts, surge_part}}`, the three part ids the type is built from, in order, and the 激化 part id (names in `artian_parts`).
- `performances`: `{key: {element, chargeaxe_phial}}` for the 性能類型 `none` and each element or status; `chargeaxe_phial` is `element` (強屬性瓶) or `impact` (榴彈瓶).
- `bonuses`: `{bonus id: {category, rare, max, values, ammo?}}` for the production and restoration bonuses (names in `artian_bonuses`). `category` is `attack`, `affinity`, `element` or `sharpness`; `max` is the most of this bonus one weapon holds, `{artian, surge}` for plain and 巨戟 weapons (0: not drawn there); `values` is `{artian|surge: {weapon type: value}}` (element ×10 as shown, affinity in %, sharpness in points); a sharpness bonus adds `ammo`, the rounds it gives a bowgun.
- `category_max`: the most bonuses of one category a weapon holds.

## data/recipes.json

`{armor: {armor id: recipe}, talismans: {talisman id: recipe}, weapons: {weapon id: recipe}}`, the materials each piece of gear is made from. A recipe is `{materials}`, and a weapon's also `from`. `materials` is `[{item, num}]` in the game's recipe order, `item` an `items` key (a string) and `num` the count. `from` is the id of the weapon the game's weapon tree makes it from, or null for a tree root; a weapon recipe lists the materials to make it from that weapon. Gear with no material in its recipe, and weapons the recipe tables do not list (Artian, 巨戟), have no entry. The conditions to craft a piece are in `data/unlocks.json`.

## data/drops.json

`{enemy id: [entry]}`, the drop tables of every monster the game's reward setting lists, one key per enemy id (`_enemyId`), so a subspecies or second form is its own monster; a monster whose tables hold no item has an empty list. An entry is `{method, part?, rank, draws}`, and a bonus entry also has `bonus: true`.

- `method`: the game's reward type code (`RW000` to `RW016`), kept as the code and not named, because the game files hold no table that links the codes to text. Which kind of drop a code stands for is not in the data.
- `part`: the game's part type name (`LEFT_WING`), named by `enemy_parts`, present only when the monster's part-break file ties the table to a part. Only `RW005` tables carry one. Two parts that share one table (a head broken in two stages) each have an entry with the same draws.
- `rank`: `low` holds the game's `Story` columns and `high` its `Ex` columns. The game files name only the columns; the data reads them as low rank and high rank, from the material names (鱗 against 上鱗). A monster with no `low` entry has no `Story` rows in the game files.
- `draws`: `[[{item, num, chance}]]`, `item` an `items` key, `num` the count and `chance` the percent of that draw. A draw is one column of the game's table, and its chances sum to 100. A table with one column has one draw; a table the game marks as getting every column (`ALL_GET`) has up to four, each its own 100, and the data reads each of them as a draw the player always gets, from that lot type's name. A table the game marks `ALL_GET_RND` uses its first column only. How many times a table is drawn per kill, carve or quest is not in the data.
- `bonus`: an entry from the game's separate bonus-reward table (`enemyrewardadddata`); it has one draw with one item, and its `chance` is an independent chance in percent, not a share of 100. These are the only entries whose chances do not sum to 100.

The game keeps one set of tables per enemy id, so tempered, arch-tempered and frenzied monsters are not told apart. A monster with no part-break file in the game keeps its `RW005` tables without a `part`.

## data/monsters.json

`{enemy id: {parts, weak_points, inflicts, recommended}}`, the hitzones and the field guide's rows of the 34 large monsters in the game's field guide (`enemyreportbossdata`), keyed by the same enemy id as `drops.json` and `quests.json`. Small monsters and monsters outside the field guide are not in it. The game keeps one set of hitzones per enemy id, so tempered, arch-tempered and frenzied monsters share their base monster's. 護鎖刃龍 has no hitzone file in the game: it keeps its field-guide rows with empty `parts` and `weak_points`.

- `parts`: `[{part, states}]` in the game file's order. `part` is the game's part type name (`HEAD`), named by `enemy_parts`; the part type `HIDE` is skipped. `states` is `{state: {values, grades}}`, with `state` one of `normal`, `break` or `custom1` to `custom5`, present only when the game sets that state's hitzone. `values` has the nine keys `slash blunt shot fire water thunder ice dragon stun`, the game's hitzone values. `grades` has the same keys without `stun`: the number of the field guide's thresholds the value reaches (0 to 5), against the physical thresholds 1, 20, 40, 60, 80 for `slash`, `blunt` and `shot` and the element thresholds 1, 15, 20, 30, 80 for the five elements. The game names no state besides normal and break, so the lookup prints the custom states as numbered states.
- `weak_points`: `[{part?, values}]` in the game file's order, with equal entries listed once. `part` is the part the weak point is linked to and is absent when the game links none; `values` is a hitzone value set as above. Reading these rows as weak points, and a missing link as a weak point tied to no part, comes from the game's field names (`_WeakPointArray`, `_LinkPartsGuid`), not from any game text.
- `inflicts`: `[{attack, skills, items}]` ordered by type number. `attack` is the field guide's special attack type number as a string, named by `special_attacks`; `skills` are the skill ids that counter it (keys of `data/skills.json`) and `items` the item ids that counter it (`items` keys), both as strings. A counter item of 0 (none) is dropped. The field guide gives no name to type 33 (遊星歐米茄 inflicts it), so the table lists only types with a name and leaves that one out.
- `recommended`: the field guide's recommended weapon attributes as `elements` keys (`fire`, `water`, `thunder`, `ice`, `dragon`, `poison`, `paralysis`, `sleep`, `blast`), named by `weapon_attributes`.

The soft and hard parts the lookup prints come from the grades: soft is grade 4 or more (a value of 60 or more) and hard is grade 2 or less (a value below 40), both read from the field guide's threshold steps. They are not a confirmed threshold of the game's 心眼 skill, whose text says only 堅硬部位. The game files give no star counts, so none are stored.

## data/quests.json

`{mission id: quest}` for the quests and the story and side missions. `category` is the game's own grouping:

| `category` | Game name | Holds |
| --- | --- | --- |
| `main` | 主要使命 | A story mission without quest data: `no`, and `rewards` when the game gives the mission a reward table |
| `side` | 次要使命 | A side mission: `no` only |
| `story` | 關鍵任務 | A story quest |
| `free` | 自由任務 | An optional quest |
| `arena` | 鬥技大會任務 | An arena quest (the two SF6 quests share this mission type) |
| `online` | — | A quest the game files keep only the rewards of (event and challenge quests, distributed online): `rewards` only, no name |

A quest has `no` (its mission number, which also orders the story), `star`, `hr` (the HR it needs), `targets` (`[{enemy}]`, an `enemies` key), `after` (mission ids to clear first; an id the file lacks is a mission the game files give no title) and, when the quest opens after meeting a monster, `after_enemy`.

`rewards` keeps the game's reward tables whole, on any mission or quest the game gives a reward table: `[{table, items}]`, one entry per table. `table` is `common`, `target` or `quest`, the three reward columns of the game's quest reward setting; `items` is `[{item, num, chance}]`, `item` an `items` key and `chance` the percent per reward draw. Rows with no chance are left out, so the chances of each table sum to 100; how many draws a quest makes from a table is not in the data. An `online` quest is kept only when one of its tables holds a key item (an item a recipe needs held, or an appraisal item); its tables are kept whole.

## data/unlocks.json

`{armor: {armor id: condition}, talismans: {talisman id: condition}, weapons: {weapon id: condition}}`, the crafting conditions of every recipe that has any. A condition holds any of `enemy` (that monster; an `enemies` key), `item` (that key item in the box; an `items` key), `mission` (that mission or quest cleared; a `quests.json` key, or an id the game files give no title) and `hr` (the HR needed).

## data/hunter_rank.json

A list of `{hr, point}` in HR order, one row per hunter rank the game has (1 to 999). `point` is the cumulative hunter points the game's rank table gives for that rank, the same unit a save stores. A hunter's HR is the `hr` of the last row whose `point` is at most their points. The points never fall as the rank rises, but they do not always rise: HR 1 to 9 share 0, and a few later ranks share the value of the rank before them.

## data/save_ids.json

The numbers a PC save stores, mapped to the data ids above; `mhwilds-sync` reads it. A save keeps decorations, talisman types, skills, armor series, weapons and missions by their enum serial, which is neither the table order nor the `_Fixed` value the game tables use. The enums' `MAX` and `INVALID` members are counts and markers, not entries, and no map holds them.

- `decorations`: `{serial: decoration id}`.
- `talismans`: `{"<type serial>:<level>": talisman id}` for the fixed talismans.
- `appraised`: `{type serial: rarity}` for the appraised talisman types.
- `skills`: `{serial: skill id}`.
- `armor_series`: `{serial: series id}`, the `series` of `data/armor.json`.
- `weapons`: `{"<weapon type serial>:<weapon serial>": weapon id}`, the type serial in the order of the weapon type keys of `data/weapons.json` (`longsword` 0, `shortsword` 1, `twinsword` 2, `tachi` 3, `hammer` 4, `whistle` 5, `lance` 6, `gunlance` 7, `slashaxe` 8, `chargeaxe` 9, `rod` 10, `bow` 11, `heavybowgun` 12, `lightbowgun` 13) and the weapon serial counted within its type.
- `missions`: `{serial: mission id}`, the key of `data/quests.json`. It lists every mission the game numbers, titled or not, so a prerequisite that has no title can still be checked.

Every decoration, fixed talisman and skill id of the data has an entry, and so has every armor series, every weapon with a recipe and every quest that is not `online`; a save number missing here makes the sync fail rather than skip gear.

## i18n/<lang>/

One folder per language: `zh-Hant` (default), `ja`, `en`.

- `names.json`: `{skills, bonuses, series, armor, decorations, talismans, weapons, weapon_types, elements, surges, items, artian_parts, artian_performances, artian_bonuses, quests, quest_categories, enemies, melodies, horn_echoes, horn_waves, terms, enemy_parts, special_attacks, weapon_attributes}`, each `{id: name}`, all from the game's own text. `surges` names the 激化 types without their trailing 類 or タイプ (攻擊激化, 攻撃激化, Attack Focus); `items` names every item the data files reference: recipe materials, quest rewards, drops, the key items of `unlocks.json`, the appraisal items and the counter items of `monsters.json`. `enemy_parts` is `{part type name: name}` for the parts `drops.json` and `monsters.json` use, so it names the hitzone parts too; the reward type codes of `drops.json` have no names kind, because the game files hold no table that links them to text. `special_attacks` is `{type number: name}` for the field guide's special attacks and blights (咆哮【大】, 冰屬性異常, 凍結狀態) that `monsters.json` lists in `inflicts`; the types the field guide gives no name, type 33 among them, have no entry. `weapon_attributes` is `{element key: name}` for the nine weapon attributes of the field guide (the `recommended` keys of `monsters.json`), which read the same as `elements`. `enemies` names every named monster of the game's enemy table (not only quest targets) and is keyed by enemy id, or `<enemy id>:<variant>` for `tempered` (歷戰個體), `arch_tempered` (歷戰王), `frenzied` (狂龍化) and `extra` (the monster's special form: 闢獸（頭領）, 影蜘蛛複製體). `melodies`, `horn_echoes` and `horn_waves` name the Hunting Horn melodies and special performances, 響玉 and 響周波.
- `terms` in `names.json` holds the game's own labels the scripts print, keyed by a fixed word: the equipment parts (頭部防具, 身體防具, …), 裝飾品, 鑲嵌槽, 防禦力, 耐性, the skill kinds (裝備技能, 系列技能, 組合技能, 發動技能, 技能等級), 機械生產加成, 復原加成, the phials, the Hunting Horn words (音色, 旋律, 特殊演奏, 響玉, 響周波), the quest words (任務, 目標, 獵人等級, 魔物) and the monster lookup's words (`weak_point`, `slash`, `blunt`, `shot`). The scripts' own phrases, and the labels the game has no text for (零件, the 激化 type heading, the note colors, the numbered hitzone states), stay in `scripts/gamedata.py`.
- `effects.json`: `{skills: {skill id: {level: text}}, bonuses: {bonus key: text}}`.

## local/sets.json

The builds made for the user, gitignored, read and checked by `scripts/sets.py`. It holds game ids and the user's choices only; every name and number is computed from `data/` and `i18n/` when shown. Keys (`my-weapon`, `my-set`) are short names the user chooses.

```json
{
  "progress": {"date": "2026-01-01", "notes": ["..."]},
  "weapons": {"<key>": {"status": "owned", "id": "<weapon id>", "decorations": ["<decoration id>", null],
                        "artian": {"parts": [["<performance key>", "<bonus id>"], ["<performance key>", "<bonus id>"],
                                             ["<performance key>", "<bonus id>"]],
                                   "restore": ["<restore id>", "<restore id>"], "series": "<skill id>", "group": null},
                        "note": "..."}},
  "talismans": {"<key>": {"status": "target", "rarity": 8, "skills": {"<skill id>": 3},
                          "armor_slots": [1, 1], "weapon_slots": [1]}},
  "sets": {"<key>": {"title": "...", "status": "worn", "date": "2026-01-01", "weapons": ["<weapon key>"],
                     "armor": {"head": {"id": "<armor id>", "limit_break": true, "decorations": ["<decoration id>"]},
                               "body": {}, "arms": {}, "waist": {}, "legs": {}},
                     "talisman": {"fixed": "<talisman id>"},
                     "note": "..."}}
}
```

All four top-level keys are required. A record of the wrong shape (a missing key, a set without `weapons` or `armor`, an armor part without `id`, a string where an object belongs) is reported as an error naming its key.

- `progress`: the date of the last report and free-text notes (HR, monsters beaten, gear not yet reachable).
- `weapons`: `status` is `owned` or `target`. `id` is a `data/weapons.json` id; a 巨戟 weapon's id picks its 激化 row. `decorations` are weapon decoration ids in the weapon's slot order, largest slot first, `null` for an empty slot; a weapon recorded by `solve.py --save` keeps the game weapon's own slots (a `--weapon-slots` override is not saved).
- `weapons.<key>.artian`: the weapon's series and group skills and, on Artian and 巨戟 weapons, how it was made. `series` and `group` are the rolled (owned) or wanted (target) skill ids, `null` for none. `parts` holds exactly three pairs, one per part in the weapon type's order: the part's `performances` key from `data/artian.json` (such as `fire`) and its production bonus id (`1` 基礎攻擊力增強, `2` 會心率增強), or `null` when not recorded; it is empty or left out when the weapon has only series and group skills. `restore` lists the 復原加成 ids, repeats allowed, empty when not recorded.
- `talismans`: appraised talismans; `skills` maps skill id to level, the slot lists hold the slot levels.
- `sets`: `status` is `worn` (in use in game), `target` (being built) or `idea` (a candidate, as `solve.py --save` records it). `weapons` lists one or more weapon keys that share the set's armor and talisman; the set is shown once, with each weapon's own decorations. `armor` has the five parts; `limit_break` picks the piece's `+` row; `decorations` are armor decoration ids, placed by size. `talisman` is `{"fixed": <talisman id>}` or `{"appraised": <talisman key>}`, with `decorations` (armor) and `weapon_decorations` for the talisman's own slots.

## Inventory file (solve.py --owned)

What a player owns, as game ids, to solve on it: decorations are limited to the kinds the file lists, and its talismans compete with the fixed talismans of `data/talismans.json`, which a solve under `--owned` always includes. `mhwilds-sync` writes the file from a PC save as `local/owned.json` (gitignored); it can also be written by hand. `solve.py` reads only the `decorations` and `talismans` keys; the sync adds the others.

```json
{
  "synced": "2026-01-01T12:00:00", "save_time": "2026-01-01T11:30:00",
  "hunter": "<hunter name>", "hunter_slot": 0,
  "decorations": {"<decoration id>": {"box": 2, "equipped": 1, "total": 3}},
  "talismans": {"fixed": {"<talisman id>": 1},
                "appraised": [{"rarity": 7, "skills": {"<skill id>": 3}, "armor_slots": [1, 1], "weapon_slots": []}]}
}
```

- `synced`, `save_time`: when the sync ran and when the game last wrote the save. `hunter`, `hunter_slot`: the hunter the gear belongs to.
- `decorations`: the decoration kinds owned; the value is free for `solve.py`. The sync gives `box` (loose in the decoration box), `equipped` (set in any piece of the equipment box) and `total`. Decorations can be made again, so the solve limits them by kind, not count.
- `talismans.fixed`: owned fixed talismans by id, with a count. The solve searches every fixed talisman, filtered by `--exclude` and `--reach` like armor, and a fixed talisman listed here is the same piece as the one in the table; it only wins a tie against an equal one it does not own. The count is free for `solve.py`.
- `talismans.appraised`: owned appraised talismans, each with its rarity, skills (skill id to level) and slot levels; identical ones count once in a solve. They are the only appraised talismans the solve uses besides `--charm` lines, and they win a tie against an equal talisman that is not owned. `--exclude 護石` drops every fixed talisman, listed ones included, and leaves only these.

## local/settings.json

The one user settings file, gitignored, in `mhwilds-build/local/` of a clone or an install home. Every script that needs a setting reads it here and nowhere else; `savefile.load_settings` reads it and `savefile.save_settings` merges changed keys into it, so writing one key never drops another.

```json
{"lang": "zh-Hant", "platform": "steam", "read_save": true,
 "save_dir": "<Steam>/userdata/<account>/2246340/remote/win64_save", "account": "<account id>", "hunter": 0}
```

- `lang`: the display language, `zh-Hant`, `ja` or `en`. Written by the agent when the user asks for another language, read by `gamedata.resolve_lang`.
- `platform`: `steam`, `ps5` or `other`. Written by `install.py` (the platform question, `--platform`), by `sync.py` when it settles on a Steam save, or by the agent when the user changes platform. Only `steam` has a readable save; on any other value, or when it is missing, the build and the lookups skip every save-based part.
- `read_save`: `true` when the user allowed reading the save, `false` when they refused. The save is read only when `platform` is `steam` and `read_save` is `true`; an absent field means not allowed, so the sync, the build and the lookups skip the save (the sync and `progress.py --reach` print one line saying how to allow it). Written by `install.py` (the consent question, `--read-save yes|no`, `--save-dir` meaning yes), or by the agent when the user allows reading the save. `no` also removes `save_dir`, `account` and `hunter`.
- `save_dir`: the Steam save folder of the form `.../userdata/<account>/2246340/remote/win64_save`. Written by `install.py` and `sync.py` with `platform: steam` and `read_save: true`.
- `account`: the 32-bit Steam account id, digits, kept as its own field beside `save_dir`, which carries the same id in its path. When the two disagree every reader stops with an error asking to set the save again (rerun `install.py`, or `sync.py --account`).
- `hunter`: the hunter slot to read when the save has several hunters with gear. Written by `sync.py --hunter N`; a new account clears it.

The file holds the account id, so it is written to a temporary file and moved into place with mode 0600, and it never goes into a tracked file or an external request.

## install.json

`install.py` writes it in the install home (`~/.wilds-codex/` or `<project>/.wilds-codex/`), and `update` reads its source from it. It is not in a clone.

```json
{
  "repo": "LiuAnBoy/wilds-codex", "branch": "master", "scope": "global",
  "tools": ["claude", "codex"],
  "links": ["<skills folder>/mhwilds-build"],
  "installed": "2026-12-11T04:00:00"
}
```

- `repo`, `branch`: the GitHub repository and branch the install came from; `update` downloads from them unless `--repo` or `--branch` is given.
- `scope`: `global` or `project`. `tools`: the tools installed for (`claude`, `codex`, `antigravity`), accumulated over reinstalls. An older install may record `gemini`, the retired Gemini CLI key: the next install over it replaces it with `antigravity`, and in the global scope removes its links in `~/.gemini/skills/`.
- `links`: every link path the installer created. Uninstall removes only these, and only while they still point into the home.
- `installed`: local time of the latest install.
