# 狩獵笛 回血輔助 (Hunting Horn, healing and support)

Two horns on one armor set, built 2026-12-11: one horn heals, the other buffs. It assumes HR100 without 女王 gear and without an appraised talisman. Refresh it from the local tables before each build, and for a target monster from the monster lookup (step 3 of the skill).

## Horns

A horn's melodies come from its three notes (音色). `solve.py --weapon` prints them for any game horn in its 狩獵笛旋律 table, from the game's horn tables: notes, melodies, special performance, 響玉 and 響周波. Attack is the shown value (raw × 4.2).

| Item | Healing: 母熊神護闢轟笛 | Support: 鎖刃笛加拉哈德 |
| --- | --- | --- |
| Japanese name | 護闢轟笛ガルグマピリ | 鎖刃笛ギャラハッド |
| Attack, element, affinity | 1050, none, -15% | 882, 龍 400, 0% |
| Slots | 3-2-1 | 3-2-1 |
| Weapon skills | 吹笛名人1, 奪取耐力3 | 吹笛名人2, KO術2 |
| 音色 | 紫、綠、水藍 | 紫、紅、橙 |
| 旋律 | 自我強化、體力回復【小】、體力回復【大】、聽覺保護【大】 | 自我強化、攻擊力上升【大】、後仰無效、延長全旋律效果、銳利度回復 |
| 特殊演奏 | 生命之曲 (heals every hunter 50, raised by 體力回復量上升) | 響鳴之曲 |
| 響玉 | 體力持續回復 | 防禦力及屬性耐性上升 |
| 響周波 | 響周波【打】 | 響周波【龍】 |
| Weapon decorations | 攻擊珠Ⅲ【3】、鼓笛珠【2】、攻擊珠【1】 (攻擊4, 吹笛名人2) | 攻擊珠Ⅲ【3】、攻擊珠Ⅱ【2】 (攻擊5); the level-1 slot is free |

紫、綠、水藍 is the only note set with 體力回復【大】. The other healing horns: 女王之笛 (紫、紅、綠: 體力回復加速【大】 and 攻擊力上升【大】) needs 女王, and 桃毛戰鼓 (紫、藍、綠: 防禦力上升【大】, 體力回復【中】＆解毒) heals less. For the support horn, 毒笛狂想曲【狂奏】 (紫、水藍、橙: 全狀態異常無效, 精靈王加護) is the pick when the monster's status attacks matter more than damage.

## Target skills

體力回復量上升3 (raises melody heals and 生命之曲), 回復速度3, 精靈加護3, 迴避距離上升3, 快吃3, 廣域化3 (shares potions and other items with the party), 挑戰者5, 超回復力Ⅰ, 毅力【果斷】, and 吹笛名人 at its maximum of 2. `--weapon` brings the horn's own skills: the healing horn carries 吹笛名人1, so a decoration adds the second level; the support horn carries 2. 吹笛名人 stops working when the weapon is switched.

## Solve

`<skill-dir>` is the `mhwilds-build` folder, the one that holds `SKILL.md` and `scripts/`.

```bash
python3 -I <skill-dir>/scripts/solve.py \
  --skills '體力回復量上升:3,回復速度:3,精靈加護:3,迴避距離上升:3,快吃:3,挑戰者:5,超回復力Ⅰ,廣域化:3,吹笛名人:2,毅力【果斷】' \
  --weapon 母熊神護闢轟笛 --weapon 鎖刃笛加拉哈德 --exclude 女王 \
  --fill '耐力急速回復:3,攻擊:5,迴避性能:3' --top 3
```

The first `--weapon` drives the search and the second horn re-places only its own weapon slots on the same armor and talisman, so each set prints once: 主武器 and 副武器 rows above the armor, and both horns as columns of the 狩獵笛旋律 table.

Best set (game data 2026-12-11, ranked first by fill score 4), shared by both horns: 純潔龍冠α+ (早復珠【1】、友愛珠【1】) / 凍峰龍鎧甲γ+ (治癒珠【1】×2) / 煌雷龍腕甲γ+ (友愛珠【1】×2) / 純潔龍腰帶β+ (治癒珠【1】) / 獄焰鱆護腿γ+ (跳躍珠【2】) + 加護護石Ⅲ, defense 340（470）, or 340（430） without limit breaking, set bonuses 超回復力Ⅰ and 毅力【果斷】, with 怨恨2 on top. No free armor slot is left. Without 廣域化, three 早氣珠【2】 in the freed slots give 耐力急速回復3 instead.

The solver fills each horn's weapon slots on its own. On the healing horn it picks 鼓笛・攻擊珠【3】、攻擊珠Ⅱ【2】、攻擊珠【1】, the same 攻擊4 and 吹笛名人2 as the table's choice, and the skill table marks the 攻擊 each horn reaches under its name. On the support horn it picks 攻擊珠Ⅲ【3】、攻擊珠Ⅱ【2】、攻擊珠【1】, 攻擊 6 of 5, so the level-1 slot adds nothing there.

Without 毅力【果斷】 in the targets the best set (純潔龍冠α+ / 巨戟龍鎧甲α+ / 獵戶星腕甲α+ / 千刃龍腰甲β+ / 純潔龍靴β+ + 挑戰護石Ⅲ, 334（468）, fill score 6) drops it. A third set bonus on top of 超回復力Ⅰ also costs 毅力【果斷】: 束縛反攻Ⅰ is the trade worth a look, at 338（468）; 龍都的庇護 and 龍乳活性 fall to 278（464）; 宣戰呼應Ⅰ raises element, useless on these horns.

## Sources

- Game files: horn stats, skills, names, notes, melodies, special performances, 響玉 and 響周波 (`data/weapons.json`, `i18n/`).
- Game8 狩猟笛最強装備 (its クイーンリコーダー healer build): <https://game8.jp/mhwilds/668367>
- Game8 狩猟笛の派生表 (the note colors' names, which the game shows only as colors): <https://game8.jp/mhwilds/672093>
- Game8 生命の調べ (heal 50, raised by 體力回復量上升): <https://game8.jp/mhwilds/687519>
