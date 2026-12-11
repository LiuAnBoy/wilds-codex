# 盾斧 電鋸流 (Charge Blade, saw style)

Endgame template plus a pre-HR100 variant, checked against Game8 (updated 2026-12-09: its ★5 "巨戟アーティア＋鑑定護石" build and its ★3 "超回復力採用型" build) and chasgamers (updated 2026-09-10). Refresh it from the local tables before each build, and for a target monster from the monster lookup (step 3 of the skill).

## Weapon

- Endgame: 代價深淵齒輪 (Japanese 代償のネイディ・ギア), the 巨戟 Artian Charge Blade, 攻擊激化 type. Series skill 黑蝕龍之力, group skill 霸主之魂, both random when the weapon is made and rerolled with 激化 parts on its 復元強化 screen (L1/R1). Needs HR100.
- Before HR100: 時間齒輪 (Japanese テンプス・ギア), plain Artian, no series or group.
- Three level-3 weapon slots either way (the game data gives them with `--weapon`): 超心珠Ⅲ【3】, 速變・匠珠【3】, 增彈・匠珠【3】 → 超會心3, 高速變形3, 砲彈裝填2, 匠2.

## Artian crafting

The saw uses 榴彈瓶, so the parts are 麻痺 (a status gives 榴彈瓶 on an Artian Charge Blade; see `references/artian.md`):

| Item | 代價深淵齒輪 (endgame) | 時間齒輪 (before HR100) |
| --- | --- | --- |
| Parts (碎裂的古刃・破裂的古盤・生鏽的古裝置) | 麻痺屬性類型＋基礎攻擊力增強 ×3 | 麻痺屬性類型＋基礎攻擊力增強 ×3 |
| 機械生產加成 | 屬性增強 +30、基礎攻擊力增強 +5 ×3 | 屬性增強 +30、基礎攻擊力增強 +5 ×3 |
| 巨戟激化類型 | 攻擊激化 | — |
| 發動技能 to reroll for | 系列技能：黑蝕龍之力、組合技能：霸主之魂 | — |
| 復原加成 target | 基礎攻擊力強化EX×2、基礎攻擊力強化Ⅲ×2、銳利度/裝填強化EX | 基礎攻擊力強化Ⅰ×4、銳利度/裝填強化Ⅰ×1 |

The commands below pass these with `--artian`, `--restore` and `--surge`; `--weapon` gives the weapon type, so the parts follow the Charge Blade's. The endgame target assumes Game8's report of at most two EX of one name; the game tables cap attack bonuses at five in all.

## Target skills

弱點特效5, 挑戰者5, 精神抖擻3, 無我境界3, 黑蝕一體Ⅰ, 無窮盡Ⅰ (keeps 精神抖擻 up), 超會心3, 高速變形3, 砲彈裝填2, 匠2, 砲術3. 毅力【果斷】 comes with 霸主之魂 in most sets. Optional on top: 連擊.

Before HR100 drop 砲術3 (it needs an appraised talisman) and 無窮盡Ⅰ (with it the best set falls to 284（402）).

## Talisman

The weapon slots are full, so 砲術3 has to come from an appraised R8 talisman. Without one the build has no set.

- Aim for: R8 砲術3 + 挑戰者1 or 弱點特效1 (combination H, 3.10), any slot version. 高速變形3 + 挑戰者1 works the same way, with 砲術珠Ⅲ moving to the weapon.
- The versions with one or two extra level-1 armor slots also fit 連擊3 on top; the weapon-slot-only version does not.
- Before HR100: 挑戰護石Ⅱ or 痛擊護石Ⅱ. Both need 歷戰狩獵之證Ⅲ, which quests give only at ★9 HR100 and online; whether field tempered monsters drop it earlier is not in the data (`references/progression.md`). 痛擊護石Ⅲ needs 鎖刃龍狩獵證γ, from the 歷戰王鎖刃龍 quests.

## Solve

In every command, `<skill-dir>` is the `mhwilds-build` folder, the one that holds `SKILL.md` and `scripts/`.

Endgame:

```bash
python3 -I <skill-dir>/scripts/solve.py \
  --skills '弱點特效:5,挑戰者:5,精神抖擻:3,無我境界:3,黑蝕一體Ⅰ,無窮盡Ⅰ,超會心:3,高速變形:3,砲彈裝填:2,匠:2,砲術:3' \
  --weapon 代價深淵齒輪 --weapon-skills 黑蝕龍之力,霸主之魂 \
  --artian '麻痺:攻擊,攻擊,攻擊' --surge 攻擊激化 --restore '基礎攻擊力強化EX×2、基礎攻擊力強化Ⅲ×2、銳利度/裝填強化EX' \
  --charm '挑戰者,1,砲術,3,,0,1,1,0,1,0,0' --top 3 \
  --fill '超會心:5,耐力急速回復:3,精靈加護:3,回復速度:2,體力回復量上升:3,快吃:3'
```

Best set (game data 2026-12-11, ranked first by fill score 10): 鎖刃龍頭盔γ+ / 護雷顎龍鎧甲β+ / 巨戟龍腕甲α+ / 凍峰龍腰甲γ+ / 黑蝕龍護腿β+, defense 312（462）, with 無窮盡Ⅰ, 黑蝕一體Ⅰ and 毅力【果斷】. Its 12 free slot levels take the fill to 超會心4, 耐力急速回復3, 精靈加護3, 回復速度2 and 體力回復量上升1, which uses them all. The next sets are 312（462） and 294（460） at score 9.

### Without 女王: the 加速再生 variant

The best set above holds no 女王 piece, so `--exclude 女王` leaves it unchanged. Adding `加速再生Ⅰ` to the targets (with `--exclude 女王`) gives 308（458）: 護雷顎龍頭盔β+ / 鎖刃龍鎧甲β+ / 巨戟龍腕甲α+ / 鎖刃龍腰甲β+ / 黑蝕龍護腿β+, with 無窮盡Ⅰ, 黑蝕一體Ⅰ and 加速再生Ⅰ (heals while hits keep landing, which the saw does), and no 毅力【果斷】. Its 8 free slot levels go to 超會心, 耐力急速回復, 精靈加護, 回復速度 and 體力回復量上升.

The other extra bonuses that keep 312（462）: 超回復力Ⅰ ＋ 龍都的庇護 (純潔龍冠β+ / 純潔龍鎧β+ / 巨戟龍腕甲α+ / 護雷顎龍腰甲β+ / 黑蝕龍護腿β+) costs 毅力【果斷】, and 守護的液膜Ⅰ costs it too and only works while a specialized tool (mantle) is in use.

### Before HR100

Gear excluded per `references/progression.md`; the last `--exclude` drops the fixed talismans that need a 狩獵證γ or 巨戟龍狩獵證S:

```bash
python3 -I <skill-dir>/scripts/solve.py \
  --skills '弱點特效:5,挑戰者:5,精神抖擻:3,無我境界:3,黑蝕一體Ⅰ,超會心:3,高速變形:3,砲彈裝填:2,匠:2' \
  --weapon 時間齒輪 \
  --artian '麻痺:攻擊,攻擊,攻擊' --restore '基礎攻擊力強化Ⅰ×4、銳利度/裝填強化Ⅰ×1' \
  --exclude 'γ$' --exclude '\+$' --exclude 巨戟龍 --exclude 女王 --exclude 歐米茄 --exclude 凶惡 --exclude 火蹈 \
  --exclude '^(挑戰|無傷|暴怒|痛擊|全開|轉福|急襲|鎖刃|耐屬|重擊)護石Ⅲ$|^整備護石Ⅳ$|^防禦護石Ⅴ$' \
  --fill '耐力急速回復:3,精靈加護:3,回復速度:2,體力回復量上升:3' --top 3
```

Best set (game data 2026-12-11, ranked first by fill score 6): 海龍頭盔β / 純潔龍鎧β / 護鎖刃龍腕甲β / 黑蝕龍腰甲α / 黑蝕龍護腿β + 挑戰護石Ⅱ, defense 318（414）, with 黑蝕一體Ⅰ as its only set bonus; its 6 free slot levels take the fill to 回復速度2, 精靈加護3 and 體力回復量上升1.

Without the talismans that need 歷戰狩獵之證Ⅲ (add `--exclude '^(挑戰|無傷|暴怒|痛擊|全開|連擊|反攻|鎖刃|渾身)護石Ⅱ$|^(愛菇|潛力|逆襲|反攻|整備)護石Ⅲ$|^(潛力|迴避)護石Ⅳ$|^體術護石Ⅴ$|^屬(吸|變)護石Ⅰ$'`) the best set is 分析眼鏡α / 純潔龍鎧β / 護鎖刃龍腕甲β / 黑蝕龍腰甲β / 黑蝕龍護腿β + 挑戰護石Ⅰ at 320（414）, with 黑蝕一體Ⅰ only; 分析眼鏡α needs 祝謠目錄, a festival item.

### Fill list and regression

Fill list: 超會心 first in the endgame set, because the talisman's level-1 weapon slot takes 超心珠【1】 for 超會心4; then 耐力急速回復, which the saw's stamina use wants; then survival (精靈加護, 回復速度, 體力回復量上升) and 快吃. 耳塞 is left out.

Regression check, the older template without series or group (two sets, 276（454）, 挑戰護石Ⅲ or 痛擊護石Ⅲ):

```bash
python3 -I <skill-dir>/scripts/solve.py \
  --skills '弱點特效:5,挑戰者:5,精神抖擻:3,黑蝕一體Ⅰ,連擊強化Ⅰ,超會心:3,無我境界:3,砲彈裝填:2,連擊:3' \
  --weapon-slots 3-3-3 --distinct 1 --top 5
```

## Sources

- Game8 チャアク最強装備 (both builds and their Artian bonuses): <https://game8.jp/mhwilds/668371>
- Game8 巨戟アーティア (restoration bonus limits): <https://game8.jp/mhwilds/749577>
- GameWith チャアク (element to phial pairing): <https://gamewith.jp/mhwilds/484939>
- chasgamers チャアク装備: <https://chasgamers.com/mhws-chargeaxe-equipment/>
- mhchargeblade.net builds (stopped updating 2025-04, mechanics only): <https://mhchargeblade.net/mhws/builds/>
