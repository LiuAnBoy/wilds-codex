# 盾斧 對巨戟龍 (Charge Blade against Gogmazios)

Element Charge Blade pair for the 巨戟龍 fight, for a hunter just past HR100 (no γ, `+` or appraised talisman yet). Refresh it from the local tables before each build, and for the monster's demands from the monster lookup (step 3 of the skill).

## What the fight demands

The game files give the element ranking (火屬性 first, with 龍屬性 also recommended by the field guide), the hard parts and the special attacks it inflicts (咆哮【大】, 震動【小】, 火屬性異常) with their counter skills: read them with the monster lookup. What the files do not give comes from the YGtech video 【魔物獵人荒野】聊聊對巨戟龍的看法 (3:06–6:03, read from its subtitles) and Game8's Gogmazios page (<https://game8.jp/mhwilds/722650>), which are the sources of the points below:

- Fire resistance above 20 from the gear: its explosions carry fire blight, which can kill after 大毅力 triggers.
- 耐震 Lv2: slam attacks cause small tremors.
- 心眼: apart from the head and wing legs most parts are hard; melee should bring it.
- One fire weapon and one dragon weapon: fire liquefies the hard parts, dragon suppresses the late ultimate. Status other than blast and KO does nothing, so the 麻痺 saw weapon is the wrong tool here.
- Optional: 適應水域/油泥 Lv1 (沼渡珠), 精靈加護, 迴避距離. Not needed: 束縛耐性, 適應環境. 耳塞 is skipped on a weapon with GP.
- Hunt solo as one player plus seven NPCs: its health is fixed at four-player level.

## Weapons

A fire main weapon and a dragon sub weapon, 強屬性瓶, following Game8's element Artian Charge Blade advice (<https://game8.jp/mhwilds/674409>) and its 巨戟龍 farming Charge Blade. Before the first 巨戟龍 win both are 時間齒輪; after it, upgrade them into 代價深淵齒輪 (屬性激化).

| Item | Fire: 代價深淵齒輪 | Dragon: 時間齒輪 |
| --- | --- | --- |
| Parts (碎裂的古刃・破裂的古盤・生鏽的古裝置) | 火屬性類型＋基礎攻擊力增強 ×2、火屬性類型＋會心率增強 ×1 | 龍屬性類型, same bonuses |
| 機械生產加成 | 屬性增強 +30、基礎攻擊力增強 +5 ×2、會心率增強 +5% | the same |
| 巨戟激化類型 | 屬性激化 | — (屬性激化 when upgraded) |
| 發動技能 to reroll for | 系列技能：巨戟龍的啟示錄、組合技能：任意 | — |
| 復原加成 target | 屬性強化EX×2、屬性強化Ⅱ×2、銳利度/裝填強化EX (element +280) | 屬性強化Ⅰ×4、銳利度/裝填強化Ⅰ×1 (element +200) |
| Weapon decorations | 火炎・速變珠【3】、心眼珠Ⅲ【3】、增彈・匠珠【3】 | 破龍・速變珠【3】、心眼珠Ⅲ【3】、增彈・匠珠【3】 |

The decorations keep 心眼3 and 砲彈裝填2 (the cap) and let 高速變形 drop to Lv1; the other option is 高速變形3 without 心眼. Every level-3 weapon slot takes a level-3 decoration, so the third slot is 增彈・匠珠【3】: 砲彈裝填2 plus 匠1, which lengthens the Artian weapon's short white sharpness. A first roll with element bonuses but the wrong skills is worth keeping: reroll the skills only.

## Solve

`<skill-dir>` is the `mhwilds-build` folder, the one that holds `SKILL.md` and `scripts/`.

```bash
python3 -I <skill-dir>/scripts/solve.py \
  --skills '火屬性攻擊強化:3,高速變形:1,砲彈裝填:2,心眼:1,挑戰者:5,精神抖擻:3,弱點特效:3,無我境界:3,黑蝕一體Ⅰ,耐震:2,精靈加護:3' \
  --weapon 代價深淵齒輪 --weapon-skills 巨戟龍的啟示錄 \
  --artian '火:攻擊,攻擊,會心' --surge 屬性激化 --restore '屬性強化EX×2、屬性強化Ⅱ×2、銳利度/裝填強化EX' \
  --exclude 'γ$' --exclude '\+$' --exclude 巨戟龍 --exclude 女王 --exclude 歐米茄 --exclude 凶惡 --exclude 火蹈 \
  --exclude '^(挑戰|無傷|暴怒|痛擊|全開|轉福|急襲|鎖刃|耐屬|重擊)護石Ⅲ$|^整備護石Ⅳ$|^防禦護石Ⅴ$' \
  --min-resist '火:20' --fill '適應水域/油泥:1,回復速度:2,耐力急速回復:2' --top 3
```

The last `--exclude` drops the fixed talismans that need a 狩獵證γ or 巨戟龍狩獵證S (`references/progression.md`). For the dragon weapon swap 火屬性攻擊強化 for 龍屬性攻擊強化, `--weapon 時間齒輪`, `--artian '龍:攻擊,攻擊,會心'`, `--restore '屬性強化Ⅰ×4、銳利度/裝填強化Ⅰ×1'`, and drop `--surge` and `--weapon-skills` until it is a 巨戟 weapon; the armor is the same. With 巨戟龍的啟示錄 active on the weapon the solver also counts it toward that series bonus.

Best set (game data 2026-12-11): 純潔龍冠β / 黑蝕龍鎧甲α / 護鎖刃龍腕甲β / 千刃龍腰甲β / 黑蝕龍護腿β + 渾身護石Ⅲ, defense 328（424）, including the +10 that 火耐性 Lv3 adds; fire resistance 20 (耐火珠【1】×3), 耐震珠【1】×2, 精靈加護3, 弱點特效3, 黑蝕一體Ⅰ as the only set bonus. 渾身護石Ⅲ needs SF6 票, a reward of the two ★5 SF6 鬥技大會任務. Without it (`--exclude 渾身護石Ⅲ`) the best set is 海龍頭盔β / 獄焰鱆鎧甲β / 護鎖刃龍腕甲β / 黑蝕龍腰甲α / 黑蝕龍護腿β + 挑戰護石Ⅱ at 320（418）.
