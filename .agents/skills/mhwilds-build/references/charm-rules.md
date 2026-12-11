# Appraised talisman (鑑定護石) rules

The rules come from the game's appraised talisman tables and are kept in `data/charm_rules.json` (format in `data-format.md`), which `charms.py` reads. The pool names and the explanation of how a draw works follow the Bahamut post 【攻略】護石抽選機制和技能組合詳解 (<https://forum.gamer.com.tw/C.php?bsn=5786&snA=177107>), whose tables match the game's except one skill the post missed (威嚇 Lv3 in 防具一洞-3).

## How a talisman is drawn

1. Rarity, by the appraisal item:

   | Item | R5 | R6 | R7 | R8 |
   | --- | --- | --- | --- | --- |
   | 發光護符 | 59% | 27% | 11% | 3% |
   | 老舊護身符 | — | — | 79% | 21% |

2. One row of that rarity's lottery table, every row equally likely. A row names one skill pool per skill line and one slot pattern; rows repeat to weight a pattern, so a template with several slot patterns is one entry per pattern, each with its `weight` (rows).
3. One skill per line from its pool, at the level the pool gives it, every entry equally likely. The same skill never appears twice on one talisman.

## Pools

| # | Pool | Holds |
| --- | --- | --- |
| 1 | 武器技能-1 | weapon skills, level 1 |
| 2 | 武器技能-2 | weapon skills, level 2 |
| 3 | 武器技能-3 | weapon skills, level 3 |
| 4 | 武器技能-4 | a smaller weapon-skill list at level 2, plus 超會心 at level 1 (the only pool with 超會心) |
| 5 | 防具一洞-1 | skills with level-1 decorations, level 1 |
| 6 | 防具一洞-2 | the same, level 2 |
| 7 | 防具一洞-3 | the same, level 3 |
| 8 | 防具二洞-1 | skills with level-2 decorations, level 1 |
| 9 | 防具二洞-2 | the same, level 2 |
| 10 | 防具三洞-1 | skills with level-3 decorations (挑戰者, 弱點特效, 連擊 …), level 1 |

Skills with more levels get more in a pool (體術 comes at level 2 in pool 5), and weapon skills with few levels get less (飛燕 at level 1 in pool 2).

## R8 combinations

Every R8 talisman has one level-1 weapon slot, plus 0, 1 or 2 level-1 armor slots, in rows of 3, 2 and 1 (50%, 33.3%, 16.7%). The eight templates are equally likely, and their skill lines are one of:

| | Pools | Lines |
| --- | --- | --- |
| A | 4.1.1 | weapon-4, weapon-1, weapon-1 |
| B | 2.1.7 | weapon-2, weapon-1, armor-1-slot level 3 |
| C | 2.1.8 | weapon-2, weapon-1, armor-2-slot level 1 |
| D | 2.1.10 | weapon-2, weapon-1, armor-3-slot level 1 |
| E | 3.7 | weapon-3, armor-1-slot level 3 |
| F | 3.6.5 | weapon-3, armor-1-slot level 2, armor-1-slot level 1 |
| G | 3.8.5 | weapon-3, armor-2-slot level 1, armor-1-slot level 1 |
| H | 3.10 | weapon-3, armor-3-slot level 1 |

So an R8 talisman carries either one level-3 weapon skill or a level-2 plus a level-1 weapon skill. With a level-3 weapon skill it carries at most one level of a level-3-decoration armor skill (H). A talisman with a weapon skill plus 弱點特效 2 or 挑戰者 2 does not exist.

## R5 to R7

They have no weapon slot. Every template of these rarities lists its armor-slot patterns once each, so templates and patterns are equally likely: R5 `[11] [2] [21] [3]`, R6 `[1] [11] [2] [21]`, R7 `[1] [11] [2]`, except the R7 template 2.1.8, whose `[1]` is `[3]`. The full list is in `data/charm_rules.json`.

## Scoring in charms.py

- A target skill level is worth the slot level of the cheapest decoration giving one level of it (`slot / level`), counted up to the level the build asks for. Weapon skills count in weapon-slot levels, armor skills in armor-slot levels.
- The talisman's own slots count at their level.
- Ranking total: `weapon × --weapon-weight + armor`, ties by drop chance.
- Drop chance, per appraisal of the item `--item` names (default 發光護符): the item's rarity odds × the talisman's rows / the rarity's rows × the chance of drawing exactly those skills from each pool.

The post's own advice: aim for "the right level-3 weapon skill + one weapon slot" on R8 rather than a perfect talisman, and look at R5 to R7 talismans that are worth 8 to 9 equivalent slots.
