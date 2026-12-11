# Artian (機械) and 巨戟 weapons

How Artian weapons are made and upgraded, and what to aim for, for the 武器製作 table of any build that uses one. The numbers, parts and limits come from the game's Artian tables in `data/artian.json` (names in `i18n/<lang>/names.json` → `artian_parts`, `artian_performances`, `artian_bonuses`), which `solve.py --artian` reads. Menu steps, materials and advice come from Game8 (<https://game8.jp/mhwilds/674409>, <https://game8.jp/mhwilds/673616>, <https://game8.jp/mhwilds/749577>); where Game8 and the game tables disagree, the tables win.

## Making an Artian weapon

- 工匠 → 生產/強化機械武器, then the weapon type; 10000z for a rarity 8 weapon. The weapon's rarity is the parts' rarity, at most 8.
- Three parts, which depend on the weapon type. Each part carries a 性能類型 (無屬性, an element or a status) and a production bonus (基礎攻擊力增強 +5 or 會心率增強 +5%, the same for every weapon type).
- 屬性增強 is added when all three parts share one element or status; its size depends on the weapon type (table below). An element or status build always takes three parts of one type.
- On a Charge Blade the 性能類型 decides the phial: an element (火, 水, 雷, 冰, 龍) gives 強屬性瓶; a status (毒, 麻痺, 睡眠, 爆破) or 無屬性 gives 榴彈瓶.
- Usual choices: a raw or saw build takes 麻痺 ×3 with 基礎攻擊力增強 ×3; an element build takes the element ×3 with 基礎攻擊力增強 ×2 and 會心率增強 ×1 (Game8 also suggests 會心率增強 for element builds that use 會心擊【屬性】).

| Weapon | Parts | 屬性增強 |
| --- | --- | --- |
| 大劍 | 刃・刃・筒 | +30 |
| 單手劍 | 刃・筒・盤 | +20 |
| 雙劍 | 刃・刃・盤 | +20 |
| 太刀 | 刃・筒・筒 | +30 |
| 大錘 | 盤・盤・筒 | +30 |
| 狩獵笛 | 盤・裝置・裝置 | +30 |
| 長槍 | 刃・盤・盤 | +30 |
| 銃槍 | 盤・盤・裝置 | +30 |
| 斬擊斧 | 刃・刃・裝置 | +20 |
| 充能斧 | 刃・盤・裝置 | +30 |
| 操蟲棍 | 刃・筒・裝置 | +20 |
| 弓 | 筒・筒・裝置 | +20 |
| 重弩槍 | 盤・筒・裝置 | — |
| 輕弩槍 | 筒・裝置・裝置 | — |

In game the parts are 碎裂的古刃, 壓壞的古筒, 破裂的古盤 and 生鏽的古裝置.

## 復元強化 on an Artian weapon

- Five 復原加成 slots, filled with random bonuses through 復元強化 (materials ニビイロカネ, マダライロカネ, ギンイロカネ, ナナイロカネ). The bonuses are random; the build only states which five to aim for.
- A plain Artian weapon draws tier Ⅰ only. The most of one bonus a weapon can hold: 基礎攻擊力強化Ⅰ 5, 屬性強化Ⅰ 4, 會心率強化Ⅰ 3, 銳利度/裝填強化Ⅰ 2.
- Values: 基礎攻擊力強化Ⅰ +5, 會心率強化Ⅰ +5%, 銳利度/裝填強化Ⅰ sharpness +30 (操蟲棍 +20) or one more round for a bowgun, 屬性強化Ⅰ by weapon type (table in the next section).
- Aims: a raw build 基礎攻擊力強化Ⅰ ×4 and 銳利度/裝填強化Ⅰ ×1 (or 基礎攻擊力強化Ⅰ ×3 to ×5); an element build 屬性強化Ⅰ ×4 and 銳利度/裝填強化Ⅰ ×1, with 屬性強化Ⅰ ×3 plus 銳利度 and 會心 as the fallback.

## 巨戟 Artian weapons

- Needs HR100 and the story 巨戟龍 beaten. A rarity 8 Artian weapon is upgraded in place with three 激化 parts (油蝕遠古刃, 筒, 盤 or 裝置, by weapon type; Game8 calls them 油濁した遺裝置, from 巨戟龍 quests: ★9 罪業長眠於戰火, ★10 特殊任務：討伐巨戟龍), choosing one 激化 type: 攻擊激化, 屬性激化 or 會心激化. The Charge Blade becomes 代價深淵齒輪 (代償のネイディ・ギア).
- Against a shared base the 激化 type gives attack +10 and affinity −15% (攻擊激化), affinity +10% and attack −10 (會心激化), or a higher element and affinity −5% (屬性激化); `data/weapons.json` holds each as its own row.
- The upgrade gives one random series skill and one random group skill, shown as 發動技能. They are rerolled on the weapon's 復元強化 screen (L1/R1 switches to the skill reroll) with 激化 parts. The outcome depends on the weapon's element, so the reroll is done on the weapon of the element the build uses.
- Targets: a 麻痺 saw weapon (攻擊激化) wants 黑蝕龍之力 and 霸主之魂; a fire or dragon weapon for 巨戟龍 farming (屬性激化) wants 巨戟龍的啟示錄 and any group.

## 復原加成 tiers on a 巨戟 weapon

The 巨戟 weapon's 復原加成 come in tiers Ⅰ, Ⅱ, Ⅲ and EX; EX bonuses are rare. By category a weapon holds at most 5 attack, 5 affinity, 4 element and 2 sharpness bonuses. Game8 adds that at most five EX fit and at most two of the same name; the game tables do not state that limit (they cap each EX at 5), so treat it as Game8's report.

| Bonus | Ⅰ | Ⅱ | Ⅲ | EX |
| --- | --- | --- | --- | --- |
| 基礎攻擊力強化 | +5 | +6 | +9 | +12 |
| 會心率強化 | +5% | +6% | +8% | +10% |
| 銳利度/裝填強化 | +30 (bowguns +1 round) | — | — | +50 (bowguns +2 rounds) |
| 屬性強化 | by weapon type | by weapon type | — | by weapon type |

屬性強化 by weapon type (Ⅰ / Ⅱ / EX): 大劍 80/90/110; 太刀, 大錘, 狩獵笛, 長槍, 銃槍 50/60/90; 充能斧 50/60/80; 單手劍, 斬擊斧, 操蟲棍 30/50/80; 雙劍 20/30/50; 弓 30/40/60; the bowguns none. Game8 lists the Charge Blade's EX as +90; the game table gives +80.

Grade the result for the user against the best possible set. For an element Charge Blade:

| Grade | Four element slots | Fifth slot | Element total |
| --- | --- | --- | --- |
| Best | 屬性強化EX ×2 + Ⅱ ×2 | 銳利度/裝填強化EX | +280 |
| Very good | EX ×1 + Ⅱ ×3 | 銳利度EX or 會心率EX/Ⅲ | +260 |
| Enough to stop | Ⅱ ×4 | 銳利度 or 會心率, any tier | +240 |

The best set assumes Game8's two-EX limit; a raw build is graded the same way with 基礎攻擊力強化 (EX ×2 + Ⅲ ×2 at best) and its fifth slot.
