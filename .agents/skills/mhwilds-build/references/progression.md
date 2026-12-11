# What needs which progress

What unlocks a piece of gear, what it is made from and where the materials come from is read from the game files: `data/unlocks.json` holds the crafting conditions of each armor piece, fixed talisman and weapon, `data/recipes.json` their materials, `data/drops.json` the drop tables of each monster, and `data/quests.json` the quests with their star, HR, targets, prerequisites and reward tables (`references/data-format.md`). `scripts/progress.py` answers from them. This file adds what the game files do not hold, from Game8, Famitsu, Gamepedia and Gamerch pages written for the 2025-12 fourth title update, and the tables say which column is which.

## Looking it up

`<skill-dir>` is the `mhwilds-build` folder, the one that holds `SKILL.md` and `scripts/`.

```bash
python3 -I <skill-dir>/scripts/progress.py --gear '<armor, series, talisman or weapon>' [--gear ...] [--lang en]
python3 -I <skill-dir>/scripts/progress.py --item '<material>' [--item ...]
python3 -I <skill-dir>/scripts/progress.py --quest '<quest or mission>' [--quest ...]
python3 -I <skill-dir>/scripts/progress.py --quests [--category free] [--star 9] [--enemy 鎖刃龍]
python3 -I <skill-dir>/scripts/progress.py --reach
```

### Conditions, sources and quests

`--gear` prints each piece's conditions and the quests that meet them:

- **魔物**: the recipe needs that monster; the quests listed target it (any variant), lowest star first.
- **持有**: the recipe needs that key item in the box; the quests listed reward it, with the chance per reward draw (a quest makes several draws).
- **完成**: the recipe needs that mission or quest cleared.
- **獵人等級**: an HR floor (fixed talismans only; armor recipes carry none).

It then lists the recipe's materials. Each material shows at most three monsters that drop it and three quests that reward it, highest chance first, and a count of the others. A weapon also shows the weapon it is made from.

`--item` takes a material and lists every monster that drops it and every quest that rewards it. A monster line reads `monster（rank code part）: ×num chance%、…`, with one `×num chance%` for each draw the item appears in. A bonus entry's chance is its own, not a share of 100. The code is the game's reward type code (`RW000` to `RW016`). The game files have no table that names these codes, so they are printed as they are and not read as carving, part breaks or any other kind of drop; only a table that carries a part is tied to that part of the monster, and the part is printed with it.

`--quest` takes a quest or mission and prints its targets, the quests to clear first, the monster to meet first, the quests it opens, the gear whose recipe needs it cleared, and its reward tables.

`--quests` prints the quest table. Categories are the game's own: 主要使命 and 次要使命 (story and side missions, listed by name only), 關鍵任務 (story quests), 自由任務 and 鬥技大會任務, plus 線上任務 for the quests whose only trace in the game files is a reward table.

### What the save reaches (`--reach`)

`--reach` works only on a Steam save. Each run copies the save from the folder in `local/settings.json` (never the original, and nothing read from it is kept beyond the sync's daily backup copy), reads the hunter's item box and progress, and prints what that hunter can reach:

- **Hunter rank**: the rank the save's hunter points reach (`data/hunter_rank.json`), with the points to the next rank. When a cleared quest needs a higher HR than the points give, the cleared quest wins and the line says so, because the point reading is not confirmed against the game screen.
- **Rank and story**: the rank is 高階 once any quest of ★5 or more is open or cleared, else 低階. The story step is the last cleared 主要使命 by its mission number.
- **Open quests**, by the game's categories: non-online quests whose prerequisite quests are cleared, whose monster to meet first has been met, and whose HR is at most the hunter's, counted together with the cleared ones. Online quests never count as open, because the game files hold no name, star or availability for them.
- **Huntable monsters**: the targets of the open quests and the monsters the save has met; the list prints the large monsters only.
- **Obtainable materials**: the drops of the huntable monsters at the hunter's rank (high rank adds the high-rank tables to the low-rank ones) and the rewards of the open quests. The list prints each named material once, with the count, in item id order.

Every armor piece, fixed talisman and weapon is then in one group:

- **Craftable now**: unlocked, and either owned or with every material in the item box. A weapon needs the materials of its whole chain, back to the first weapon the hunter owns or to the root of its tree, in the box together.
- **Farmable**: unlocked, and every material the box lacks can be obtained from the open quests and the huntable monsters.
- **Locked**: with the first step that blocks it. The step is a condition of the piece or of a weapon on its chain (HR, a mission to clear, a monster to slay or capture once, a key item to hold), a material that no open quest or huntable monster gives, or a missing recipe; where the game files hold a quest that meets the step, it is named beside it. An Artian or 巨戟 weapon, and any other piece the game files give no recipe, is locked for lack of a recipe unless the hunter owns it.

Armor is printed as series with the number of their pieces in each group, fixed talismans by name, and weapons as a count per weapon type. For a locked entry the three most common blocking steps are printed. Without a configured Steam save (another platform, or no save set) `--reach` prints one line saying so and exits 0; an account that disagrees with the save folder, or a save that cannot be read, is an `error:` line and exit 1.

## What the game files leave out

- **Online quests.** Event and challenge quests (歷戰王 events, 零式, festival quests) are distributed online. The game files keep their reward tables but no name, star, HR or target, so `progress.py` shows them as 未命名任務 #id. Their names below come from Game8, which says every 歷戰王 event quest has been permanent since 2026-02-18; check in game that they are still up.
- **Drop methods.** The drop tables carry the game's reward type codes with no text for them, so what kind of drop a code stands for is not in the data. How many times a table is drawn per kill, and the difference between tempered, arch-tempered and frenzied monsters, are not in the data either.
- **Untitled missions.** Missions #5898 (festival armor and the arena quests need it), #11150 (before 英雄之證) and #14202 (before the three ★9 multi-monster quests) have no title in the game files.
- **Limit breaking and Artian.** `+` armor (限界突破), Artian and 巨戟 weapons have no recipe or unlock entry.

## Needs HR100

| Gear | Game files | Other sources | Exclude with |
| --- | --- | --- | --- |
| γ armor of 獄焰鱆, 凍峰龍 and 鎖刃龍 | Hold the monster's 狩獵證γ, which only online quests reward | Their 歷戰王 quests are ★9 and ★10, HR100 (Game8) | `'^(?!煌雷龍\|波衣龍).*γ$'` (all γ but the two below) |
| `+` armor (限界突破) | — | 限界突破 at the smithy unlocks at HR100, fourth title update (Game8) | `'\+$'` |
| 巨戟龍 armor | Monster 巨戟龍; the one quest with it is 亡靈不問明日戰火 (關鍵任務 ★9 HR100) | — | `巨戟龍` |
| 巨戟 weapons | — | Gogmazios quests need HR100 (Famitsu, Game8) | (weapon choice) |
| 女王 armor | Clear 向英傑獻上愛意 (次要使命) | That side mission comes at HR100, after 亡靈不問明日戰火 (Game8) | `女王` |
| 歐米茄 armor (歐米茄服裝α) | Hold 歐米茄資料2.0 and monster 遊星歐米茄; 歐米茄資料2.0 only from an online quest | 零式オメガプラネテス event quest, ★9, HR100 (Game8) | `歐米茄` |
| Appraised talismans (鑑定護石) | 發光護符 from the ★9 HR100 自由任務, 亡靈不問明日戰火 and online quests; 老舊護身符 from 英雄之證 (★10 HR100) and online quests | — | no `--charm` |
| Fixed talismans holding a 狩獵證γ (挑戰護石Ⅲ, 無傷護石Ⅲ, 暴怒護石Ⅲ, 痛擊護石Ⅲ, 全開護石Ⅲ, 轉福護石Ⅲ, 急襲護石Ⅲ, 鎖刃護石Ⅲ, 整備護石Ⅳ, 防禦護石Ⅴ) or 巨戟龍狩獵證S (耐屬護石Ⅲ, 重擊護石Ⅲ) | As listed | 痛擊護石Ⅲ needs 歷戰王鎖刃龍, as the user reported | `'^(挑戰\|無傷\|暴怒\|痛擊\|全開\|轉福\|急襲\|鎖刃\|耐屬\|重擊)護石Ⅲ$\|^整備護石Ⅳ$\|^防禦護石Ⅴ$'` |

In the regex column, `\|` is a plain `|` on the command line. The templates use the exact talisman list; the broader `'護石Ⅲ$'` would also drop the Ⅲ talismans that need only high rank materials or SF6 票, such as 渾身護石Ⅲ, which the Gogmazios template's best set uses.

## Available before HR100

| Gear | Game files | Other sources |
| --- | --- | --- |
| 煌雷龍 γ and 波衣龍 γ | Hold the monster's 狩獵證γ, which only online quests reward | ★8 歷戰王レダウ quests 無言の閃耀 and 吹き荒べ、閃煌の嵐, ★8 歷戰王ウズトゥナ quests 漣の古き都に眠れば愛し and 啼き濡れろ、怒りの叢雨, HR50; the ★10 versions need HR100 (Game8) |
| 凶惡 armor (series 暗黑騎士之證), 攻勢護石Ⅲ, 連擊護石Ⅲ | Monster 遊星歐米茄 (凶惡) or hold 歐米茄資料1.0 (talismans); 遊星歐米茄 is in 來自行星的侵略者 (關鍵任務 ★8 HR41) and 彷徨的侵略武器 (自由任務 ★8 HR41); 歐米茄資料1.0 is no quest reward | — |
| 渾身護石Ⅲ | Hold SF6 票, which 汝是否為真正強者 and 覺悟的證明，強者之證 (鬥技大會任務 ★5 HR21) reward | — |
| 純潔龍 armor | Hold 白熾龍狩獵證S, no quest reward | From HR51, after story 6-2 (Gamepedia) |
| 護雷顎龍 armor α/β | Monster 護雷顎龍: 翩翩起舞的薔薇與雷電 (關鍵任務 ★5 HR20), 狩獵護雷顎龍 (自由任務 ★5 HR21) | — |
| 黑蝕龍 armor | Monster 黑蝕龍: 身披黑衣之龍 (關鍵任務 ★6 HR30), 深淵之霧暗蝕生靈 (自由任務 ★6 HR30) | — |
| Artian Charge Blade 時間齒輪 | — | After chapter 4; sources differ between 4-3 and 5-1 (Gamerch) |
| Tempered monsters in the field | — | HR21 to HR41 by monster (Game8) |

Not confirmed before HR100: the 19 fixed talismans holding 歷戰狩獵之證Ⅲ, among them every Ⅱ of 挑戰, 痛擊, 無傷, 暴怒, 全開, 連擊, 反攻 and 鎖刃 (`progress.py --gear` lists them). Quests reward that item only at ★9 HR100 and online; tempered monsters in the field may drop it, which the data does not cover. 渾身護石Ⅱ also needs HR41.

Seasonal festival armor needs a festival ticket and mission #5898 (火蹈: 慶典票【火蹈】). Game8 dates 交わりの祭事【踊火の儀】 2026-07-08 to 2026-08-19; exclude such armor (`火蹈`) outside its festival.

## Sources

- 歷戰王 list and quest HR: <https://game8.jp/mhwilds/678879>, 歷戰王レダウ <https://game8.jp/mhwilds/678872>, 歷戰王ウズトゥナ <https://game8.jp/mhwilds/700797>, トゥナムルγ <https://game8.jp/mhwilds/707221>
- Tempered monsters: <https://game8.jp/mhwilds/674524>
- Gogmazios HR100: <https://www.famitsu.com/article/202512/60950>, <https://game8.jp/mhwilds/769102>
- 女王 armor: <https://game8.jp/mhwilds/763140>, <https://game8.jp/mhwilds/763168>
- Omega: <https://game8.jp/mhwilds/723718>
- 純潔龍: <https://gamepedia.jp/mh-wilds/?p=11596>
- Artian: <https://gamerch.com/mhwilds/906232>
- 限界突破: <https://game8.jp/mhwilds/749580>
