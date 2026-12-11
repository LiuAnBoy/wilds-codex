"""Load data/ and i18n/<lang>/ into name-keyed tables in one display language.

The data files are keyed by game ids; every name the scripts print comes from
``i18n/<lang>/names.json`` and every effect text from ``i18n/<lang>/effects.json``.
Names typed by the user are accepted in any of the shipped languages and
turned into the display language.

The display language is ``--lang``, else ``local/settings.json`` of the build
skill (``{"lang": "ja"}``), else Traditional Chinese.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

LANGS = ("zh-Hant", "ja", "en")
DEFAULT_LANG = "zh-Hant"
SETTINGS = Path(__file__).resolve().parents[1] / "local" / "settings.json"
# The five resistance skills by element; their per-level numbers come from data/skills.json.
RESIST_SKILL_IDS = ["1425756032", "383104832", "2143068800", "652161472", "-2125233152"]  # fire, water, thunder, ice, dragon
# Not a game rule: the solver's order of extra skills for filling a weapon slot to its own level.
WEAPON_EXTRA_IDS = ["1160639488", "1", "-2096489472"]  # 匠, 攻擊, 看破

# The scripts' own phrases per language. ``%(key)s`` marks a game word, filled by ``ui_text`` from
# the ``terms`` of ``i18n/<lang>/names.json`` (the game's own labels); everything else has no game text.
PARTS = ("weapon", "head", "body", "arms", "waist", "legs", "talisman")
UI = {
    "zh-Hant": {
        "sep": "、", "paren": "{0}（{1}）",
        "parts": {k: f"%({k})s" for k in PARTS},
        "resist": ["火", "水", "雷", "冰", "龍"],
        "found": "找到 {found} 組（{seconds} 秒{timeout}），列出 {shown} 套",
        "timeout": "，已達時間上限",
        "reach_ignored": "--reach 已忽略，配裝不受存檔進度限制",
        "set": "第 {n} 套（%(defense)s {base}（{max}），{free}）",
        "set_one": "%(defense)s {base}（{max}），{free}",
        "set_named": "{title}（%(defense)s {base}（{max}），{free}）",
        "free": "剩餘防具%(slots)s等級合計 {n}",
        "free_after": "，補珠後剩 {n}",
        "score": "，評分 {n}",
        "resist_line": "%(resistances)s：{values}（防具與耐性技能，不含料理）",
        "table": "| 部位 | %(equipment)s | %(defense)s | %(slots)s | %(decoration)s | %(equipment_skills)s |",
        "crafting": "武器製作", "item": "項目", "value": "內容",
        "skills": "%(active_skills)s", "skill": "%(skill)s", "level": "%(skill_level)s", "effect": "效果",
        "bonuses": "%(series_skills)s／%(group_skills)s", "source": "來源", "pieces": "件數",
        "filled": "（補珠）", "floor": "（耐性下限）", "extra": "（附帶）", "fill_mark": "（補）",
        "no_effect": "（效果未收錄）", "appraised": "%(appraised_talisman)s",
        "series": "%(series_skills)s", "group": "%(group_skills)s", "restore": "%(reinforcement_bonus)s",
        "charm_head": "| # | %(talisman)s | 武器格值 | 防具格值 | 合計 | 掉落機率 | 匯入行 |", "any": "任意",
        "charm_item": "掉落機率為鑑定「{item}」時的機率。",
        "weapon": "%(weapon)s",
        "weapon_main": "主武器", "weapon_sub": "副武器",
        "unmet": "警告：{weapon}未達成目標技能：{items}", "unmet_item": "{skill} Lv{have}／Lv{want}",
        "missing": "還缺的素材", "missing_row": "{part} {name}：{items}", "missing_item": "{name} ×{num}",
        "artian_parts": "零件", "artian_element": "%(element)s", "artian_production": "%(production_bonus)s",
        "artian_surge": "巨戟激化類型", "artian_reroll": "發動技能（要洗出的）",
        "artian_restore": "%(reinforcement_bonus)s（目標）",
        "artian_rolled": "%(active_skills)s", "artian_restore_rolled": "%(reinforcement_bonus)s",
        "sets": {
            "status": {"worn": "穿著中", "target": "目標", "idea": "候選"}, "progress": "進度", "note": "備註",
            "over": "{skill} 合計 Lv{total}，超過上限 Lv{max}",
            "restore_max": "{bonus} 有 {count} 個，這把武器最多 {max} 個",
            "restore_category": "{category}類的%(reinforcement_bonus)s有 {count} 個，最多 {max} 個",
            "restore_count": "%(reinforcement_bonus)s有 {count} 個，遊戲是 5 個",
            "no_limit_break": "{name} 沒有限界突破的版本，以原本的防具計算",
            "category": {"attack": "攻擊", "affinity": "會心", "sharpness": "銳利度/裝填", "element": "屬性"},
            "unknown": "未記錄",
        },
        "phial": {"impact": "%(impact_phial)s", "element": "%(element_phial)s"},
        "horn": "狩獵笛%(melody)s", "horn_notes": "%(notes)s", "horn_melodies": "%(melody)s",
        "horn_special": "%(special_performance)s", "horn_echo": "%(echo_bubble)s", "horn_wave": "%(echo_wave)s",
        "notes": {"1": "紫", "2": "紅", "3": "橙", "4": "黃", "5": "綠", "6": "藍", "7": "水藍", "8": "白"},
        "progress": {
            "table": "| 類別 | 星級 | %(quest)s | %(target)s | 前置條件 | 關鍵道具（每次抽獎機率） |",
            "label": "{name}（{info}）", "online": "線上任務", "unnamed": "未命名任務 #{id}", "unknown_mission": "遊戲檔未收錄的任務 #{id}",
            "no_condition": "沒有製作條件。", "hr": "%(hunter_rank)s", "mission": "完成", "enemy": "%(monster)s", "item": "持有",
            "no_reward": "任務獎勵表裡沒有這個道具（可能來自魔物素材或其他來源）",
            "rank_low": "低階", "rank_high": "高階", "bonus": "額外獎勵",
            "tables": {"common": "基本報酬", "target": "目標報酬", "quest": "任務報酬"},
            "src_enemy": "%(monster)s", "src_quest": "%(quest)s", "materials": "素材", "made_from": "由 {name} 製作",
            "no_recipe": "遊戲檔沒有收錄製作素材。", "no_drop": "沒有魔物掉落這個素材。", "no_quest": "沒有任務以它作為獎勵。",
            "more_enemy": "另有 {n} 個魔物來源", "more_quest": "另有 {n} 個任務",
            "target": "%(target)s", "prereq": "先完成的任務", "after_enemy": "先遇見的%(monster)s",
            "unlock_quests": "之後開放的任務", "unlock_armor": "製作條件為完成此任務的防具",
            "unlock_talismans": "製作條件為完成此任務的護石", "unlock_weapons": "製作條件為完成此任務的武器",
            "unlock_none": "沒有任務、防具、護石或武器以它為條件。", "reward_tables": "獎勵表", "no_rewards": "沒有收錄獎勵表。",
            "reach_no_save": "這個平台沒有存檔資料。",
            "reach_unset": "未允許讀取存檔，或尚未設定 Steam 存檔：重新執行 install.py，或執行 install.py --read-save yes。",
            "reach_hr": "%(hunter_rank)s：HR{hr}", "reach_to_next": "，距離下一級還差 {n} 點",
            "reach_overridden": "存檔讀到 HR{save}，但已完成 HR{hr} 的任務，以任務為準",
            "reach_rank": "階級", "reach_story": "主線進度", "reach_story_none": "尚未開始",
            "reach_quests": "開放的任務", "reach_quest_counts": "{open}／{total}，已完成 {done}",
            "reach_monsters": "可狩獵的%(monster)s",
            "reach_items": "可取得的素材", "reach_item_count": "{n} 種",
            "reach_now": "可立即製作", "reach_farm": "素材刷得到", "reach_locked": "尚未解鎖",
            "reach_armor": "防具系列", "reach_talismans": "護石", "reach_weapons": "武器",
            "reach_pieces": "{name} {n} 件", "reach_count": "{name} {n}", "reach_none": "無",
            "reach_block": "{item}：{why}", "reach_more": "另有 {n} 項",
            "block_norecipe": "遊戲檔沒有製作素材", "block_material": "取不到素材：{name}",
            "block_chain": "製作路線的 {weapon}，{why}", "block_via": "{why}（{quest}）",
        },
        "monster": {
            "recommended": "圖鑑推薦屬性", "ranking": "屬性排名", "recommended_mark": "推薦",
            "ranking_head": "| 排名 | %(element)s | 最高值 | 部位 | 平均 | 圖鑑 |",
            "hitzones": "肉質", "hitzone_head": "| 部位 | 狀態 |", "stun": "暈眩",
            "states": {"normal": "一般", "break": "部位破壞"}, "custom": "狀態 {n}",
            "soft": "較軟的部位（等級 4 以上，一般狀態）", "hard": "堅硬部位（等級 2 以下，一般狀態）",
            "weak_points": "%(weak_point)s", "no_part": "未連結部位", "inflicts": "會造成的異常與特殊攻擊",
            "skills": "對策技能", "items": "對策道具", "none": "無",
            "no_hitzone": "遊戲檔沒有收錄這隻%(monster)s的肉質。",
        },
    },
    "ja": {
        "sep": "、", "paren": "{0}（{1}）",
        "parts": {k: f"%({k})s" for k in PARTS},
        "resist": ["火", "水", "雷", "氷", "龍"],
        "found": "{found} 件見つかりました（{seconds} 秒{timeout}）。{shown} 件を表示",
        "timeout": "、時間上限に到達",
        "reach_ignored": "--reach は無視されました。セットはセーブの進行度で絞られていません",
        "set": "{n} 番目（%(defense)s {base}（{max}）、{free}）",
        "set_one": "%(defense)s {base}（{max}）、{free}",
        "set_named": "{title}（%(defense)s {base}（{max}）、{free}）",
        "free": "防具の空き%(slots)s合計 Lv{n}",
        "free_after": "、装飾品追加後 Lv{n}",
        "score": "、スコア {n}",
        "resist_line": "%(resistances)s：{values}（防具と耐性スキル、食事は含まない）",
        "table": "| 部位 | %(equipment)s | %(defense)s | %(slots)s | %(decoration)s | %(equipment_skills)s |",
        "crafting": "武器生産", "item": "項目", "value": "内容",
        "skills": "%(active_skills)s", "skill": "%(skill)s", "level": "%(skill_level)s", "effect": "効果",
        "bonuses": "%(series_skills)s・%(group_skills)s", "source": "由来", "pieces": "部位数",
        "filled": "（追加装飾品）", "floor": "（耐性下限）", "extra": "（付随）", "fill_mark": "（追加）",
        "no_effect": "（効果未収録）", "appraised": "%(appraised_talisman)s",
        "series": "%(series_skills)s", "group": "%(group_skills)s", "restore": "%(reinforcement_bonus)s",
        "charm_head": "| # | %(talisman)s | 武器スロット値 | 防具スロット値 | 合計 | 出現率 | インポート |", "any": "任意",
        "charm_item": "出現率は「{item}」を鑑定した場合の確率。",
        "weapon": "%(weapon)s",
        "weapon_main": "メイン武器", "weapon_sub": "サブ武器",
        "unmet": "警告：{weapon}は目標スキルに届いていません：{items}", "unmet_item": "{skill} Lv{have}／Lv{want}",
        "missing": "不足している素材", "missing_row": "{part} {name}：{items}", "missing_item": "{name} ×{num}",
        "artian_parts": "パーツ", "artian_element": "%(element)s", "artian_production": "%(production_bonus)s",
        "artian_surge": "巨戟激化タイプ", "artian_reroll": "発動スキル（狙う組み合わせ）",
        "artian_restore": "%(reinforcement_bonus)s（目標）",
        "artian_rolled": "%(active_skills)s", "artian_restore_rolled": "%(reinforcement_bonus)s",
        "sets": {
            "status": {"worn": "装備中", "target": "目標", "idea": "候補"}, "progress": "進行状況", "note": "メモ",
            "over": "{skill} 合計 Lv{total}、上限 Lv{max} を超過",
            "restore_max": "{bonus} が {count} 個、この武器は最大 {max} 個",
            "restore_category": "{category}系の%(reinforcement_bonus)sが {count} 個、最大 {max} 個",
            "restore_count": "%(reinforcement_bonus)sが {count} 個、ゲームでは 5 個",
            "no_limit_break": "{name} に限界突破版はないため、元の防具で計算",
            "category": {"attack": "攻撃", "affinity": "会心", "sharpness": "斬れ味/装填", "element": "属性"},
            "unknown": "未記録",
        },
        "phial": {"impact": "%(impact_phial)s", "element": "%(element_phial)s"},
        "horn": "狩猟笛の%(melody)s", "horn_notes": "%(notes)s", "horn_melodies": "%(melody)s",
        "horn_special": "%(special_performance)s", "horn_echo": "%(echo_bubble)s", "horn_wave": "%(echo_wave)s",
        "notes": {"1": "紫", "2": "赤", "3": "橙", "4": "黄", "5": "緑", "6": "青", "7": "水", "8": "白"},
        "progress": {
            "table": "| 分類 | ランク | %(quest)s | %(target)s | 前提条件 | キーアイテム（抽選ごとの確率） |",
            "label": "{name}（{info}）", "online": "オンライン配信クエスト", "unnamed": "名称なしクエスト #{id}", "unknown_mission": "ゲームファイルにないミッション #{id}",
            "no_condition": "生産条件なし。", "hr": "%(hunter_rank)s", "mission": "クリア", "enemy": "%(monster)s", "item": "所持",
            "no_reward": "クエスト報酬表にないアイテム（モンスター素材などから入手）",
            "rank_low": "下位", "rank_high": "上位", "bonus": "ボーナス",
            "tables": {"common": "基本報酬", "target": "ターゲット報酬", "quest": "クエスト報酬"},
            "src_enemy": "%(monster)s", "src_quest": "%(quest)s", "materials": "素材", "made_from": "{name} から生産",
            "no_recipe": "ゲームファイルに生産素材の収録なし。", "no_drop": "この素材を落とすモンスターはいません。", "no_quest": "この素材を報酬にするクエストはありません。",
            "more_enemy": "ほか {n} 件のモンスター", "more_quest": "ほか {n} 件のクエスト",
            "target": "%(target)s", "prereq": "先にクリアするクエスト", "after_enemy": "先に遭遇する%(monster)s",
            "unlock_quests": "続けて開放されるクエスト", "unlock_armor": "生産条件がこのクリアの防具",
            "unlock_talismans": "生産条件がこのクリアのお守り", "unlock_weapons": "生産条件がこのクリアの武器",
            "unlock_none": "これを条件とするクエスト・防具・お守り・武器はありません。", "reward_tables": "報酬テーブル", "no_rewards": "報酬テーブルの収録なし。",
            "reach_no_save": "このプラットフォームにはセーブデータがありません。",
            "reach_unset": "セーブの読み取りが未許可、または Steam のセーブが未設定です。install.py を再実行するか、install.py --read-save yes を実行してください。",
            "reach_hr": "%(hunter_rank)s：HR{hr}", "reach_to_next": "、次のランクまであと {n} ポイント",
            "reach_overridden": "セーブの値は HR{save} ですが、HR{hr} のクエストをクリア済みのためそちらを採用",
            "reach_rank": "ランク", "reach_story": "ストーリー進行", "reach_story_none": "未開始",
            "reach_quests": "開放済みのクエスト", "reach_quest_counts": "{open}／{total}、クリア済み {done}",
            "reach_monsters": "狩猟できる%(monster)s",
            "reach_items": "入手できる素材", "reach_item_count": "{n} 種",
            "reach_now": "今すぐ生産できる", "reach_farm": "素材を集めれば生産できる", "reach_locked": "未開放",
            "reach_armor": "防具シリーズ", "reach_talismans": "お守り", "reach_weapons": "武器",
            "reach_pieces": "{name} {n} 部位", "reach_count": "{name} {n}", "reach_none": "なし",
            "reach_block": "{item}：{why}", "reach_more": "ほか {n} 件",
            "block_norecipe": "ゲームファイルに生産素材なし", "block_material": "入手できない素材：{name}",
            "block_chain": "生産ルートの {weapon}、{why}", "block_via": "{why}（{quest}）",
        },
        "monster": {
            "recommended": "図鑑のおすすめ属性", "ranking": "属性ランキング", "recommended_mark": "おすすめ",
            "ranking_head": "| 順位 | %(element)s | 最高値 | 部位 | 平均 | 図鑑 |",
            "hitzones": "肉質", "hitzone_head": "| 部位 | 状態 |", "stun": "気絶",
            "states": {"normal": "通常", "break": "部位破壊"}, "custom": "状態 {n}",
            "soft": "柔らかい部位（等級 4 以上、通常状態）", "hard": "硬い部位（等級 2 以下、通常状態）",
            "weak_points": "%(weak_point)s", "no_part": "部位に紐づかない", "inflicts": "与える状態異常と特殊攻撃",
            "skills": "対策スキル", "items": "対策アイテム", "none": "なし",
            "no_hitzone": "ゲームファイルにこの%(monster)sの肉質は収録されていません。",
        },
    },
    "en": {
        "sep": ", ", "paren": "{0} ({1})",
        "parts": {k: f"%({k})s" for k in PARTS},
        "resist": ["Fire", "Water", "Thunder", "Ice", "Dragon"],
        "found": "Found {found} sets ({seconds} s{timeout}); showing {shown}",
        "timeout": ", time limit reached",
        "reach_ignored": "--reach was ignored: the sets are not limited to the save's progress",
        "set": "Set {n} (%(defense)s {base} ({max}), {free})",
        "set_one": "%(defense)s {base} ({max}), {free}",
        "set_named": "{title} (%(defense)s {base} ({max}), {free})",
        "free": "free armor slot levels {n}",
        "free_after": ", {n} after filling",
        "score": ", score {n}",
        "resist_line": "%(resistances)s: {values} (armor and resistance skills, food not counted)",
        "table": "| Part | %(equipment)s | %(defense)s | %(slots)s | %(decoration)s | %(equipment_skills)s |",
        "crafting": "Weapon crafting", "item": "Item", "value": "Value",
        "skills": "%(active_skills)s", "skill": "%(skill)s", "level": "%(skill_level)s", "effect": "Effect",
        "bonuses": "%(series_skills)s / %(group_skills)s", "source": "From", "pieces": "Pieces",
        "filled": " (filled)", "floor": " (resistance floor)", "extra": " (extra)", "fill_mark": " (fill)",
        "no_effect": "(effect not recorded)", "appraised": "%(appraised_talisman)s",
        "series": "%(series_skills)s", "group": "%(group_skills)s", "restore": "%(reinforcement_bonus)s",
        "charm_head": "| # | %(talisman)s | Weapon slots value | Armor slots value | Total | Chance | Import line |", "any": "any",
        "charm_item": "Chance is per appraisal of a {item}.",
        "weapon": "%(weapon)s",
        "weapon_main": "Main weapon", "weapon_sub": "Sub weapon",
        "unmet": "Warning: {weapon} misses target skills: {items}", "unmet_item": "{skill} Lv{have}/{want}",
        "missing": "Missing materials", "missing_row": "{part} {name}: {items}", "missing_item": "{name} ×{num}",
        "artian_parts": "Parts", "artian_element": "%(element)s", "artian_production": "%(production_bonus)s",
        "artian_surge": "Focus type", "artian_reroll": "Skills to reroll for",
        "artian_restore": "%(reinforcement_bonus)s (target)",
        "artian_rolled": "%(active_skills)s", "artian_restore_rolled": "%(reinforcement_bonus)s",
        "sets": {
            "status": {"worn": "worn", "target": "target", "idea": "idea"}, "progress": "Progress", "note": "Note",
            "over": "{skill} totals Lv{total}, above its maximum Lv{max}",
            "restore_max": "{count} × {bonus}; this weapon takes at most {max}",
            "restore_category": "{count} {category} %(reinforcement_bonus)s; at most {max}",
            "restore_count": "{count} %(reinforcement_bonus)s; the game gives 5",
            "no_limit_break": "{name} has no limit-broken version; counted as the base piece",
            "category": {"attack": "attack", "affinity": "affinity", "sharpness": "sharpness/reload", "element": "element"},
            "unknown": "not recorded",
        },
        "phial": {"impact": "%(impact_phial)s", "element": "%(element_phial)s"},
        "horn": "Hunting Horn %(melody)s", "horn_notes": "%(notes)s", "horn_melodies": "%(melody)s",
        "horn_special": "%(special_performance)s", "horn_echo": "%(echo_bubble)s", "horn_wave": "%(echo_wave)s",
        "notes": {"1": "Purple", "2": "Red", "3": "Orange", "4": "Yellow", "5": "Green", "6": "Blue", "7": "Aqua",
                  "8": "White"},
        "progress": {
            "table": "| Category | Rank | %(quest)s | %(target)s | Prerequisites | Key items (chance per reward draw) |",
            "label": "{name} ({info})", "online": "Online quest", "unnamed": "Unnamed quest #{id}", "unknown_mission": "Mission #{id} not in the game files",
            "no_condition": "No crafting condition.", "hr": "%(hunter_rank)s", "mission": "Clear", "enemy": "%(monster)s", "item": "Hold",
            "no_reward": "Not in any quest reward table (a monster material or another source)",
            "rank_low": "Low Rank", "rank_high": "High Rank", "bonus": "bonus",
            "tables": {"common": "Base rewards", "target": "Target rewards", "quest": "Quest rewards"},
            "src_enemy": "%(monster)s", "src_quest": "%(quest)s", "materials": "Materials", "made_from": "Made from {name}",
            "no_recipe": "The game tables hold no crafting materials for it.", "no_drop": "No monster drops this material.", "no_quest": "No quest rewards it.",
            "more_enemy": "{n} more monsters", "more_quest": "{n} more quests",
            "target": "%(target)s", "prereq": "Clear first", "after_enemy": "Meet this %(monster)s first",
            "unlock_quests": "Quests it opens", "unlock_armor": "Armor crafted after clearing it",
            "unlock_talismans": "Talismans crafted after clearing it", "unlock_weapons": "Weapons crafted after clearing it",
            "unlock_none": "No quest, armor, talisman or weapon depends on it.", "reward_tables": "Reward tables", "no_rewards": "No reward tables recorded.",
            "reach_no_save": "This platform has no save data.",
            "reach_unset": "Reading the save is not allowed, or no Steam save is set: rerun install.py, or run install.py --read-save yes.",
            "reach_hr": "%(hunter_rank)s: HR{hr}", "reach_to_next": ", {n} points to the next rank",
            "reach_overridden": "The save reads HR{save}, but HR{hr} quests are cleared, so the quests win",
            "reach_rank": "Rank", "reach_story": "Story progress", "reach_story_none": "not started",
            "reach_quests": "Open quests", "reach_quest_counts": "{open} of {total}, {done} cleared",
            "reach_monsters": "Huntable %(monster)s",
            "reach_items": "Obtainable materials", "reach_item_count": "{n}",
            "reach_now": "Craftable now", "reach_farm": "Farmable", "reach_locked": "Locked",
            "reach_armor": "Armor series", "reach_talismans": "Talismans", "reach_weapons": "Weapons",
            "reach_pieces": "{name} {n} pieces", "reach_count": "{name} {n}", "reach_none": "none",
            "reach_block": "{item}: {why}", "reach_more": "{n} more",
            "block_norecipe": "the game tables hold no materials for it", "block_material": "material not obtainable: {name}",
            "block_chain": "{weapon} on its crafting path, {why}", "block_via": "{why} ({quest})",
        },
        "monster": {
            "recommended": "Field guide recommends", "ranking": "Element ranking", "recommended_mark": "recommended",
            "ranking_head": "| Rank | %(element)s | Best | Part | Mean | Guide |",
            "hitzones": "Hitzones", "hitzone_head": "| Part | State |", "stun": "Stun",
            "states": {"normal": "Normal", "break": "Broken"}, "custom": "State {n}",
            "soft": "Soft parts (grade 4 or more, normal state)", "hard": "Hard parts (grade 2 or less, normal state)",
            "weak_points": "%(weak_point)ss", "no_part": "not tied to a part", "inflicts": "Inflicts",
            "skills": "Counter skills", "items": "Counter items", "none": "none",
            "no_hitzone": "The game files hold no hitzones for this %(monster)s.",
        },
    },
}
TERM = re.compile(r"%\((\w+)\)s")


def ui_text(lang: str, terms: dict[str, str]) -> dict:
    """The UI strings of ``lang`` with every ``%(key)s`` game word filled from ``terms``.

    Args:
        lang: Display language.
        terms: The ``terms`` of ``i18n/<lang>/names.json``.

    Returns:
        A copy of ``UI[lang]``.

    Raises:
        ValueError: When ``terms`` lacks a game word (i18n older than the scripts).
    """
    def fill(value):
        if isinstance(value, dict):
            return {k: fill(v) for k, v in value.items()}
        if isinstance(value, list):
            return [fill(v) for v in value]
        return TERM.sub(lambda m: word(m.group(1)), value)

    def word(key: str) -> str:
        if key not in terms:
            raise ValueError(f"i18n/{lang}/names.json has no term {key!r}; run the update skill")
        return terms[key]

    return fill(UI[lang])


def resolve_lang(arg: str | None) -> str:
    """Pick the display language.

    Args:
        arg: ``--lang`` value, if any.

    Returns:
        One of ``LANGS``.

    Raises:
        ValueError: On an unknown language.
    """
    lang = arg
    if not lang and SETTINGS.exists():
        lang = json.loads(SETTINGS.read_text(encoding="utf-8")).get("lang")
    lang = lang or DEFAULT_LANG
    if lang not in LANGS:
        raise ValueError(f"--lang must be one of {', '.join(LANGS)}, got {lang!r}")
    return lang


def transcend_slots(slots: list[int], points: int) -> list[int]:
    """Raise slots the way limit breaking does: one level per slot per round, max 3.

    Args:
        slots: The three slot levels.
        points: Slot levels to add (rarity 5: 3, rarity 6: 2).

    Returns:
        The new slot levels.
    """
    out = list(slots)
    while points and any(s < 3 for s in out):
        for i in range(len(out)):
            if points and out[i] < 3:
                out[i] += 1
                points -= 1
    return out


@dataclass
class Tables:
    """Name-keyed tables in the display language."""

    lang: str
    ui: dict
    armor: list[dict]                  # {id, name, part, rarity, slots, skills, defense, defense_base, resist, limit_break}
    talismans: list[dict]              # {id, name, rarity, skills}
    decorations: list[dict]            # {id, name, kind, slot, skills}
    max_level: dict[str, int]
    weapon_skill: set[str]
    bonus: dict[str, tuple[str, int]]  # bonus name -> (series/group name, pieces)
    set_names: set[str]
    set_kind: dict[str, str]           # series or group name -> "series" or "group"
    weapons: dict[str, dict]           # name -> {type, slots, skills, surge, ...}; 巨戟 rows carry their 激化 type
    effects: dict                      # {"skills": {name: {lv: text}}, "bonuses": {name: text}}
    aliases: dict[str, str] = field(default_factory=dict)  # any-language name -> display name
    variants: dict[str, set[str]] = field(default_factory=dict)  # display name -> names in every language
    resist_skills: list[str] = field(default_factory=list)
    weapon_extra: list[str] = field(default_factory=list)
    surge_variants: dict[str, dict[str, str]] = field(default_factory=dict)  # 巨戟 base name -> {surge: full name}
    surges: dict[str, str] = field(default_factory=dict)       # 激化 type label in any language -> surge key
    surge_names: dict[str, str] = field(default_factory=dict)  # surge key -> display label
    skill_values: dict[str, dict[str, list[int]]] = field(default_factory=dict)  # skill -> {level: game numbers}
    artian: dict = field(default_factory=dict)          # data/artian.json as is
    artian_names: dict = field(default_factory=dict)    # {parts, performances, bonuses}: id or key -> display name
    artian_inputs: dict = field(default_factory=dict)   # performance name, element name or key in any language -> key
    horn_names: dict = field(default_factory=dict)  # {melodies, horn_echoes, horn_waves}: game id -> display name
    skill_names: dict[str, str] = field(default_factory=dict)  # skill id (armor, weapon, series, group) -> display name
    item_names: dict[str, str] = field(default_factory=dict)   # item id -> display name (the id when unnamed)

    def resist_bonus(self, element: int, level: int) -> tuple[int, int]:
        """Resistance and defense a resistance skill adds at ``level``, from the game's skill values.

        Args:
            element: 0 fire, 1 water, 2 thunder, 3 ice, 4 dragon.
            level: Skill level; 0 adds nothing.

        Returns:
            ``(resistance, defense)``.
        """
        values = self.skill_values.get(self.resist_skills[element], {}).get(str(level), [0, 0])
        return values[0], values[1]

    def name(self, text: str) -> str:
        """Return the display-language name for a name typed in any language."""
        return self.aliases.get(text.strip(), text.strip())

    def all_names(self, display: str) -> set[str]:
        """Return a piece's name in every shipped language; a limit-broken ``+`` row keeps its ``+``."""
        if display.endswith("+") and display[:-1] in self.variants:
            return {n + "+" for n in self.variants[display[:-1]]}
        return self.variants.get(display, {display})


def load(root: Path, lang: str) -> Tables:
    """Load ``data/`` and ``i18n/`` under ``root``.

    Args:
        root: Repository root.
        lang: Display language.

    Returns:
        The tables.

    Raises:
        FileNotFoundError: When data/ or i18n/ is missing.
        ValueError: When the i18n files lack a game word the scripts need.
    """
    rd = lambda p: json.loads(p.read_text(encoding="utf-8"))
    data = root / "data"
    all_names = {lg: rd(root / "i18n" / lg / "names.json") for lg in LANGS}
    names = all_names[lang]
    eff = rd(root / "i18n" / lang / "effects.json")
    upgrade = rd(data / "upgrade.json")

    def nm(kind: str, key: str) -> str:
        return names.get(kind, {}).get(key) or all_names[DEFAULT_LANG].get(kind, {}).get(key) or key

    skills = rd(data / "skills.json")
    sk_name = {s["id"]: nm("skills", s["id"]) for s in skills}

    def by_name(sk: dict[str, int]) -> dict[str, int]:
        return {sk_name[i]: lv for i, lv in sk.items() if i in sk_name}

    bonus, set_names = {}, set()
    for s in skills:
        if s["kind"] in ("series", "group"):
            set_names.add(sk_name[s["id"]])
            for b in s["bonuses"]:
                bonus[nm("bonuses", b["key"])] = (sk_name[s["id"]], b["pieces"])

    armor = []
    for a in rd(data / "armor.json"):
        row = {"id": a["id"], "name": nm("armor", a["id"]), "part": a["part"], "rarity": a["rarity"], "slots": a["slots"],
               "skills": by_name(a["skills"]), "defense": a["defense"]["max"], "defense_base": a["defense"]["base"],
               "resist": a["resist"], "limit_break": False}
        armor.append(row)
        if a["defense"]["transcend"] > a["defense"]["max"]:
            # Limit breaking (HR100): rarity 5-8 gain upgrade levels, rarity 5 and 6 also slots.
            slots = transcend_slots(a["slots"], upgrade.get(str(a["rarity"]), {}).get("transcend_slots", 0))
            armor.append({**row, "name": row["name"] + "+", "slots": slots, "defense": a["defense"]["transcend"],
                          "limit_break": True})
    talismans = [{"id": t["id"], "name": nm("talismans", t["id"]), "rarity": t["rarity"], "skills": by_name(t["skills"])}
                 for t in rd(data / "talismans.json")]
    decorations = [{"id": d["id"], "name": nm("decorations", d["id"]), "kind": d["kind"], "slot": d["slot"], "skills": by_name(d["skills"])}
                   for d in rd(data / "decorations.json")]
    def surge_name(lg: str, base: str, surge: str) -> str:
        label = all_names[lg]["surges"][surge]
        return f"{base} ({label})" if lg == "en" else f"{base}（{label}）"

    weapons = {}
    surge_variants: dict[str, dict[str, str]] = {}
    aliases: dict[str, str] = {}
    variants: dict[str, set[str]] = {}
    for w in rd(data / "weapons.json"):
        name = nm("weapons", w["id"])
        if w.get("surge"):
            # A 巨戟 weapon: one row per 激化 type under one name, told apart by the type in brackets.
            full = surge_name(lang, name, w["surge"])
            surge_variants.setdefault(name, {})[w["surge"]] = full
            for lg in LANGS:
                text = surge_name(lg, all_names[lg]["weapons"].get(w["id"], name), w["surge"])
                aliases.setdefault(text, full)
                variants.setdefault(full, set()).add(text)
            name = full
        weapons.setdefault(name, {**w, "skills": by_name(w["skills"])})
    surges = {text: key for lg in LANGS for key, text in all_names[lg]["surges"].items()}
    for lg in LANGS:
        for kind in ("skills", "bonuses", "armor", "talismans", "decorations", "weapons"):
            for key, text in all_names[lg].get(kind, {}).items():
                aliases.setdefault(text, nm(kind, key))
                variants.setdefault(nm(kind, key), set()).add(text)
    artian = rd(data / "artian.json")
    artian_inputs = {}
    for lg in LANGS:
        for key, text in all_names[lg].get("artian_performances", {}).items():
            artian_inputs[text] = key
        for key, text in all_names[lg].get("elements", {}).items():
            # 火屬性 and its short form 火 (Fire stays Fire).
            for form in (text, text.removesuffix("屬性").removesuffix("属性")):
                artian_inputs.setdefault(form, key)
                artian_inputs.setdefault(form.lower(), key)
    artian_inputs.update({k: k for k in artian["performances"]})
    effects = {"skills": {sk_name[i]: lv for i, lv in eff["skills"].items() if i in sk_name},
               "bonuses": {nm("bonuses", k): v for k, v in eff["bonuses"].items()}}
    return Tables(
        lang=lang, ui=ui_text(lang, names.get("terms", {})), armor=armor, talismans=talismans, decorations=decorations,
        max_level={sk_name[s["id"]]: s["max_level"] for s in skills if s["kind"] in ("armor", "weapon")},
        weapon_skill={sk_name[s["id"]] for s in skills if s["kind"] == "weapon"},
        bonus=bonus, set_names=set_names,
        set_kind={sk_name[s["id"]]: s["kind"] for s in skills if s["kind"] in ("series", "group")}, weapons=weapons, effects=effects, aliases=aliases, variants=variants,
        surge_variants=surge_variants, surges=surges, surge_names=dict(names["surges"]),
        resist_skills=[sk_name[i] for i in RESIST_SKILL_IDS], weapon_extra=[sk_name[i] for i in WEAPON_EXTRA_IDS],
        skill_values={sk_name[s["id"]]: s["values"] for s in skills if "values" in s},
        artian=artian, artian_inputs=artian_inputs,
        artian_names={k: {i: nm(f"artian_{k}", i) for i in all_names[DEFAULT_LANG].get(f"artian_{k}", {})}
                      for k in ("parts", "performances", "bonuses")},
        horn_names={kind: {k: nm(kind, k) for k in all_names[DEFAULT_LANG].get(kind, {})}
                    for kind in ("melodies", "horn_echoes", "horn_waves")},
        skill_names=sk_name,
        item_names={k: nm("items", k) for k in all_names[DEFAULT_LANG].get("items", {})},
    )
