#!/usr/bin/env python3
"""What unlocks a piece of gear, what it is made from, where a material comes from, and which quests there are,
from data/quests.json, unlocks.json, recipes.json and drops.json.

    progress.py --gear 鎖刃龍頭盔γ --gear 痛擊護石Ⅲ --gear 合金充能斧
    progress.py --item 雌火龍的紅玉
    progress.py --quest 擊退護鎖刃龍
    progress.py --quests [--category free] [--star 9] [--enemy 鎖刃龍]
    progress.py --reach

``--gear`` takes armor pieces, armor series, fixed talismans and weapons in any language. For each it prints
the recipe's conditions (a monster, a key item to hold, a mission to clear, an HR for talismans),
then the quests that meet each one: the quests targeting that monster, the quests rewarding that
item with their chance per reward draw, the mission itself. Then it prints the recipe's materials, each with
at most three monster sources and three quests (highest chance first) and a count of the rest; a weapon also
prints the weapon it is made from.
``--item`` takes a material (any item name) and prints the monsters that drop it (rank, the game's reward type
code, part, and ``×num chance%`` for every draw it appears in; a bonus entry's chance is independent, not a
share of 100) and the quests that reward it, with the reward table and chance.
``--quest`` takes a quest or mission name and prints its own information (the target monsters, the quests to
clear first and the monster to meet first), the quests that list it under ``after``, the armor, talismans and
weapons whose crafting condition is clearing it, and its reward tables in full.
``--quests`` prints the quest list (key items only in its reward column).
``--reach`` reads the item box and progress of the configured Steam save (a fresh copy, never the original) and prints
the HR, the rank, the story step, the open quests, the huntable monsters and the gear in three groups (craftable now,
farmable, locked with the step that blocks it). Without a Steam save, or with reading the save not allowed, it prints one line saying so and exits 0.

Exit codes: 0 done, 1 bad input, missing data or an unreadable save.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reach  # noqa: E402
from gamedata import LANGS, resolve_lang, ui_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
SYNC_SCRIPTS = Path(__file__).resolve().parents[2] / "mhwilds-sync" / "scripts"
CATEGORY_ORDER = ["main", "story", "side", "free", "arena", "online"]
GROUPS = ("now", "farm", "locked")
MAX_BLOCKS = 3  # blocking steps printed for one locked entry before "n more"


class Data:
    """The quest and unlock tables with names in the display language."""

    def __init__(self, root: Path, lang: str) -> None:
        rd = lambda p: json.loads(p.read_text(encoding="utf-8"))
        self.quests = rd(root / "data" / "quests.json")
        self.unlocks = rd(root / "data" / "unlocks.json")
        self.armor = rd(root / "data" / "armor.json")
        self.charm_rules = rd(root / "data" / "charm_rules.json")
        self.recipes = rd(root / "data" / "recipes.json")
        self.drops = rd(root / "data" / "drops.json")
        self.weapon_types = {w["id"]: w["type"] for w in rd(root / "data" / "weapons.json")}
        self.all_names = {lg: rd(root / "i18n" / lg / "names.json") for lg in LANGS}
        self.names = self.all_names[lang]
        ui = ui_text(lang, self.names.get("terms", {}))
        self.ui = ui["progress"]
        self.sep = ui["sep"]
        self.paren = ui["paren"]

    def nm(self, kind: str, key: str) -> str:
        """A name in the display language, else Traditional Chinese, else the key."""
        return (self.names.get(kind, {}).get(key) or self.all_names["zh-Hant"].get(kind, {}).get(key) or key)

    def find(self, kind: str, text: str) -> list[str]:
        """Keys of ``kind`` whose name in any language is ``text``."""
        text = text.strip()
        return sorted({k for lg in LANGS for k, v in self.all_names[lg].get(kind, {}).items() if v == text})

    def held_items(self) -> set[str]:
        """Items the game asks the player to hold: the unlock items of gear and the appraisal items."""
        held = {c["item"] for kind in self.unlocks.values() for c in kind.values() if "item" in c}
        return held | set(self.charm_rules["items"])

    def held_rewards(self, mid: str, item: str | None = None) -> list[dict]:
        """The reward rows of a quest that are key items (only ``item`` when given), in table order."""
        keep = {item} if item else self.held_items()
        return [i for t in self.quests[mid].get("rewards", []) for i in t["items"] if i["item"] in keep]

    def category(self, key: str) -> str:
        return self.ui["online"] if key == "online" else self.nm("quest_categories", key)

    def quest_label(self, mid: str) -> str:
        """``name（category ★n HRn）``, or the bare id for a mission the game files do not name."""
        q = self.quests.get(mid)
        if not q:
            return self.ui["unknown_mission"].format(id=mid)
        name = self.names.get("quests", {}).get(mid) or self.ui["unnamed"].format(id=mid)
        bits = [self.category(q["category"])]
        if "star" in q:
            bits += [f"★{q['star']}", f"HR{q['hr']}"]
        return self.ui["label"].format(name=name, info=" ".join(bits))

    def enemy_quests(self, enemy: str) -> list[str]:
        """Quests with ``enemy`` (any variant) among their targets, lowest star first."""
        hits = [mid for mid, q in self.quests.items()
                if any(t["enemy"].split(":")[0] == enemy for t in q.get("targets", []))]
        return sorted(hits, key=lambda m: (self.quests[m]["star"], self.quests[m]["hr"], m))

    def item_quests(self, item: str) -> list[tuple[str, list[dict]]]:
        """Quests rewarding ``item``: ``[(mission id, [reward rows])]``, named quests first."""
        hits = []
        for mid in self.quests:
            rows = self.held_rewards(mid, item)
            if rows:
                hits.append((mid, rows))
        return sorted(hits, key=lambda h: (self.quests[h[0]]["category"] == "online",
                                           self.quests[h[0]].get("star", 99), h[0]))

    def drop_sources(self, item: str) -> list[tuple[str, dict, list[dict]]]:
        """Drop entries holding ``item``: ``[(enemy id, entry, [{num, chance}])]``, highest chance first.

        The row list of an entry has one row for every draw the item appears in, highest chance first.
        """
        hits = []
        for eid, entries in self.drops.items():
            for e in entries:
                rows = sorted(({"num": i["num"], "chance": i["chance"]} for draw in e["draws"] for i in draw
                               if i["item"] == item), key=lambda r: -r["chance"])
                if rows:
                    hits.append((eid, e, rows))
        return sorted(hits, key=lambda h: (-h[2][0]["chance"], self.nm("enemies", h[0]), h[0], h[1]["rank"]))

    def reward_sources(self, item: str) -> list[tuple[str, list[dict]]]:
        """Quests whose reward tables hold ``item``: ``[(mission id, [{table, num, chance}])]``.

        Named quests come first, each group by highest chance, then by category and star.
        """
        hits = []
        for mid, q in self.quests.items():
            rows = [{"table": t["table"], "num": i["num"], "chance": i["chance"]}
                    for t in q.get("rewards", []) for i in t["items"] if i["item"] == item]
            if rows:
                hits.append((mid, sorted(rows, key=lambda r: -r["chance"])))
        return sorted(hits, key=lambda h: (mid_unnamed(self, h[0]), -h[1][0]["chance"],
                                           self.quests[h[0]]["category"] == "online",
                                           self.quests[h[0]].get("star", 99), h[0]))

    def drop_line(self, eid: str, entry: dict, rows: list[dict]) -> str:
        """``monster（rank code part bonus）: ×num chance%…`` for one drop entry."""
        bits = [self.ui["rank_" + entry["rank"]], entry["method"]]
        if "part" in entry:
            bits.append(self.nm("enemy_parts", entry["part"]))
        if entry.get("bonus"):
            bits.append(self.ui["bonus"])
        chances = self.sep.join(f"×{r['num']} {r['chance']}%" for r in rows)
        return f"{self.paren.format(self.nm('enemies', eid), ' '.join(bits))}: {chances}"

    def reward_line(self, mid: str, rows: list[dict]) -> str:
        """``quest label: table ×num chance%…`` for one rewarding quest."""
        chances = self.sep.join(f"{self.ui['tables'][r['table']]} ×{r['num']} {r['chance']}%" for r in rows)
        return f"{self.quest_label(mid)}: {chances}"


def mid_unnamed(d: Data, mid: str) -> bool:
    """True for a mission the game files give no name."""
    return not d.names.get("quests", {}).get(mid)


def gear_ids(d: Data, text: str) -> list[tuple[str, str]]:
    """``[(kind, id)]`` for an armor piece, a series, a talisman or a weapon name."""
    text = text.strip().removesuffix("+")
    out = [("armor", k) for k in d.find("armor", text)] + [("talismans", k) for k in d.find("talismans", text)]
    out += [("weapons", k) for k in d.find("weapons", text)]
    for series in d.find("series", text):
        out += [("armor", a["id"]) for a in d.armor if a["series"] == series]
    return out


def print_gear(d: Data, text: str) -> bool:
    """Print what unlocks one gear name. Returns False when the name is unknown."""
    found = gear_ids(d, text)
    if not found:
        return False
    shown = set()
    for kind, gid in found:
        cond = d.unlocks[kind].get(gid, {})
        # Pieces that share a name and a recipe condition (the game keeps some twice) print once.
        recipe = d.recipes[kind].get(gid)
        key = (d.nm(kind, gid), json.dumps([cond, recipe], sort_keys=True))
        if key in shown:
            continue
        shown.add(key)
        print(f"### {d.nm(kind, gid)}\n")
        if not cond:
            print(d.ui["no_condition"])
        if "hr" in cond:
            print(f"- {d.ui['hr']}: HR{cond['hr']}")
        if "mission" in cond:
            print(f"- {d.ui['mission']}: {d.quest_label(cond['mission'])}")
        if "enemy" in cond:
            quests = d.enemy_quests(cond["enemy"])
            print(f"- {d.ui['enemy']}: {d.nm('enemies', cond['enemy'])}")
            for mid in quests[:6]:
                print(f"  - {d.quest_label(mid)}")
        if "item" in cond:
            print(f"- {d.ui['item']}: {d.nm('items', cond['item'])}")
            if not d.item_quests(cond["item"]):
                print(f"  - {d.ui['no_reward']}")
            for mid, rows in d.item_quests(cond["item"]):
                chances = d.sep.join(f"×{r['num']} {r['chance']}%" for r in rows)
                print(f"  - {d.quest_label(mid)}: {chances}")
        print_recipe(d, kind, recipe)
        print()
    return True


def print_recipe(d: Data, kind: str, recipe: dict | None) -> None:
    """Print a recipe's source weapon and materials, each with up to three monster and quest sources."""
    if not recipe:
        print(f"- {d.ui['materials']}: {d.ui['no_recipe']}")
        return
    if recipe.get("from"):
        print(f"- {d.ui['made_from'].format(name=d.nm('weapons', recipe['from']))}")
    print(f"- {d.ui['materials']}")
    for m in recipe["materials"]:
        print(f"  - {d.nm('items', m['item'])} ×{m['num']}")
        best = {}
        for hit in d.drop_sources(m["item"]):
            best.setdefault(hit[0], hit)  # one source per monster: its best chance
        drops, quests = list(best.values()), d.reward_sources(m["item"])
        for eid, entry, rows in drops[:3]:
            print(f"    - {d.ui['src_enemy']} {d.drop_line(eid, entry, rows)}")
        for mid, rows in quests[:3]:
            print(f"    - {d.ui['src_quest']} {d.reward_line(mid, rows)}")
        if len(drops) > 3:
            print(f"    - {d.ui['more_enemy'].format(n=len(drops) - 3)}")
        if len(quests) > 3:
            print(f"    - {d.ui['more_quest'].format(n=len(quests) - 3)}")
        if not drops and not quests:
            print(f"    - {d.ui['no_drop']} {d.ui['no_quest']}")


def print_item(d: Data, text: str) -> bool:
    """Print where a material comes from. Returns False when the name is unknown."""
    ids = d.find("items", text)
    for item in ids:
        print(f"### {d.nm('items', item)}\n")
        drops, quests = d.drop_sources(item), d.reward_sources(item)
        print(f"- {d.ui['src_enemy']}")
        for eid, entry, rows in drops:
            print(f"  - {d.drop_line(eid, entry, rows)}")
        if not drops:
            print(f"  - {d.ui['no_drop']}")
        print(f"- {d.ui['src_quest']}")
        for mid, rows in quests:
            print(f"  - {d.reward_line(mid, rows)}")
        if not quests:
            print(f"  - {d.ui['no_quest']}")
        print()
    return bool(ids)


def print_quest(d: Data, text: str) -> bool:
    """Print a quest's targets, the quests to clear first and the monster to meet first, what clearing it opens and
    its reward tables. Returns False when the name is unknown."""
    ids = d.find("quests", text)
    for mid in ids:
        print(f"### {d.quest_label(mid)}\n")
        q = d.quests[mid]
        if q.get("targets"):
            print(f"- {d.ui['target']}: {d.sep.join(d.nm('enemies', t['enemy']) for t in q['targets'])}")
        if q.get("after"):
            print(f"- {d.ui['prereq']}")
            for a in q["after"]:
                print(f"  - {d.quest_label(a)}")
        if "after_enemy" in q:
            print(f"- {d.ui['after_enemy']}: {d.nm('enemies', q['after_enemy'])}")
        opened = sorted((m for m, q in d.quests.items() if mid in q.get("after", [])),
                        key=lambda m: (d.quests[m]["category"] == "online", d.quests[m].get("no", ""), m))
        gear = {kind: sorted({d.nm(kind, g) for g, c in d.unlocks[kind].items() if c.get("mission") == mid})
                for kind in ("armor", "talismans", "weapons")}
        if opened:
            print(f"- {d.ui['unlock_quests']}")
            for m in opened:
                print(f"  - {d.quest_label(m)}")
        for kind in gear:
            if gear[kind]:
                print(f"- {d.ui['unlock_' + kind]}")
                for name in gear[kind]:
                    print(f"  - {name}")
        if not opened and not any(gear.values()):
            print(f"- {d.ui['unlock_none']}")
        print(f"- {d.ui['reward_tables']}")
        tables = d.quests[mid].get("rewards", [])
        for t in tables:
            print(f"  - {d.ui['tables'][t['table']]}")
            for i in sorted(t["items"], key=lambda i: -i["chance"]):
                print(f"    - {d.nm('items', i['item'])} ×{i['num']} {i['chance']}%")
        if not tables:
            print(f"  - {d.ui['no_rewards']}")
        print()
    return bool(ids)


def print_quests(d: Data, category: str | None, star: int | None, enemy: str | None) -> None:
    """Print the quest table, filtered."""
    enemies = set(d.find("enemies", enemy)) if enemy else None
    rows = []
    for mid, q in d.quests.items():
        if category and q["category"] != category:
            continue
        if star is not None and q.get("star") != star:
            continue
        if enemies is not None and not any(t["enemy"].split(":")[0] in enemies for t in q.get("targets", [])):
            continue
        rows.append((CATEGORY_ORDER.index(q["category"]), q.get("star", 0), q.get("hr", 0), q.get("no", ""), mid))
    print(d.ui["table"])
    print("|" + " --- |" * 6)
    for _, _, _, _, mid in sorted(rows):
        q = d.quests[mid]
        name = d.names.get("quests", {}).get(mid) or d.ui["unnamed"].format(id=mid)
        targets = d.sep.join(d.nm("enemies", t["enemy"]) for t in q.get("targets", []))
        after = d.sep.join(d.quest_label(a) for a in q.get("after", []))
        if "after_enemy" in q:
            after = d.sep.join(x for x in (after, d.nm("enemies", q["after_enemy"])) if x)
        star_hr = f"★{q['star']} HR{q['hr']}" if "star" in q else ""
        rewards = d.sep.join(f"{d.nm('items', r['item'])}×{r['num']} {r['chance']}%" for r in d.held_rewards(mid))
        print(f"| {d.category(q['category'])} | {star_hr} | {name} | {targets} | {after} | {rewards} |")


def block_text(d: Data, b: dict) -> str:
    """The blocking step of a locked entry: the condition, the quest that meets it and the weapon it blocks."""
    ui, need = d.ui, b["need"]
    why = {"hr": lambda: f"{ui['hr']} HR{b['id']}",
           "mission": lambda: f"{ui['mission']}: {d.quest_label(b['id'])}",
           "enemy": lambda: f"{ui['enemy']}: {d.nm('enemies', b['id'])}",
           "item": lambda: f"{ui['item']}: {d.nm('items', b['id'])}",
           "material": lambda: ui["block_material"].format(name=d.nm("items", b["id"])),
           "norecipe": lambda: ui["block_norecipe"]}[need]()
    if b.get("quest") and need != "mission":
        why = ui["block_via"].format(why=why, quest=d.quest_label(b["quest"]))
    if b.get("step"):
        why = ui["block_chain"].format(weapon=d.nm("weapons", b["step"]), why=why)
    return why


def blocks_text(d: Data, blocks: list[dict]) -> str:
    """The distinct blocking steps of a set of locked pieces, most common first, at most ``MAX_BLOCKS``."""
    count: dict[str, int] = {}
    for b in blocks:
        text = block_text(d, b)
        count[text] = count.get(text, 0) + 1
    ranked = sorted(count, key=lambda t: (-count[t], t))
    shown = d.sep.join(ranked[:MAX_BLOCKS])
    if len(ranked) > MAX_BLOCKS:
        shown += d.sep + d.ui["reach_more"].format(n=len(ranked) - MAX_BLOCKS)
    return shown


def print_reach(d: Data, r: reach.Reach) -> None:
    """Print the reachable scope: progress first, then the three gear groups."""
    ui = d.ui
    to_next = ui["reach_to_next"].format(n=r.to_next) if r.to_next is not None else ""
    print(f"### {ui['reach_hr'].format(hr=r.hr)}{to_next}\n")
    if r.hr_overridden:
        print(f"- {ui['reach_overridden'].format(save=r.hr_save, hr=r.hr)}")
    print(f"- {ui['reach_rank']}: {ui['rank_' + r.rank]}")
    story = d.quest_label(r.story) if r.story else ui["reach_story_none"]
    print(f"- {ui['reach_story']}: {story}")
    print(f"- {ui['reach_quests']}")
    cleared = set(r.cleared)
    for cat in CATEGORY_ORDER:
        total = [m for m, q in d.quests.items() if q["category"] == cat and "star" in q]
        if not total or cat == "online":
            continue
        opened = [m for m in r.quests if d.quests[m]["category"] == cat]
        done = [m for m in opened if m in cleared]
        counts = ui["reach_quest_counts"].format(open=len(opened), total=len(total), done=len(done))
        todo = d.sep.join(f"{d.names.get('quests', {}).get(m) or ui['unnamed'].format(id=m)}★{d.quests[m]['star']}"
                          for m in opened if m not in cleared)
        print(f"  - {d.paren.format(d.category(cat), counts)}")
        if todo:
            print(f"    - {todo}")
    # Only the large monsters the game hunts by quest (a target of some quest), once per name; the
    # small creatures and the training barrel the save lists as met are left out.
    large = {t["enemy"].split(":")[0] for q in d.quests.values() for t in q.get("targets", [])}
    names = dict.fromkeys(d.nm("enemies", e) for e in r.monsters if e in large and e in d.names.get("enemies", {}))
    print(f"- {ui['reach_monsters']}: {d.sep.join(names) or ui['reach_none']}")
    # The obtainable materials, once per name, in item id order; an item the game has no name for is left out.
    mats = dict.fromkeys(d.nm("items", i) for i in sorted(r.items) if i in d.names.get("items", {}))
    label = d.paren.format(ui["reach_items"], ui["reach_item_count"].format(n=len(mats)))
    print(f"- {label}: {d.sep.join(mats) or ui['reach_none']}")
    for group in GROUPS:
        print(f"\n### {ui['reach_' + group]}\n")
        print_group(d, r, group)


def print_group(d: Data, r: reach.Reach, group: str) -> None:
    """Print one gear group: armor series with their piece counts, fixed talismans and weapons per type."""
    ui, locked = d.ui, group == "locked"
    series: dict[str, list[str]] = {}
    for a in d.armor:
        if r.gear["armor"].get(a["id"]) == group:
            series.setdefault(a["series"], []).append(a["id"])
    lines = []
    for s, pieces in series.items():
        item = ui["reach_pieces"].format(name=d.nm("series", s), n=len(pieces))
        lines.append(ui["reach_block"].format(item=item, why=blocks_text(d, [r.blocks["armor"][p] for p in pieces]))
                     if locked else item)
    print(f"- {ui['reach_armor']}" + ("" if lines else f": {ui['reach_none']}"))
    for line in lines:
        print(f"  - {line}")
    names = [(d.nm("talismans", t), t) for t, g in r.gear["talismans"].items() if g == group and d.nm("talismans", t) != t]
    print(f"- {ui['reach_talismans']}" + ("" if names and locked else f": {d.sep.join(n for n, _ in names) or ui['reach_none']}"))
    if locked:
        for name, t in names:
            print(f"  - {ui['reach_block'].format(item=name, why=blocks_text(d, [r.blocks['talismans'][t]]))}")
    types: dict[str, list[str]] = {}
    for w, g in r.gear["weapons"].items():
        if g == group and w in d.weapon_types:
            types.setdefault(d.weapon_types[w], []).append(w)
    lines = []
    for t, ws in sorted(types.items(), key=lambda kv: d.nm("weapon_types", kv[0])):
        item = ui["reach_count"].format(name=d.nm("weapon_types", t), n=len(ws))
        lines.append(ui["reach_block"].format(item=item, why=blocks_text(d, [r.blocks["weapons"][w] for w in ws]))
                     if locked else item)
    if locked or not lines:
        print(f"- {ui['reach_weapons']}" + ("" if lines else f": {ui['reach_none']}"))
        for line in lines:
            print(f"  - {line}")
    else:
        print(f"- {ui['reach_weapons']}: {d.sep.join(lines)}")


def run_reach(d: Data, root: Path) -> int:
    """Read the configured Steam save and print the reachable scope.

    Args:
        d: The loaded tables.
        root: Repository root.

    Returns:
        0 when the scope or the one-line answer for a platform with no save was printed, 1 on an error.
    """
    sys.path.insert(0, str(SYNC_SCRIPTS))
    try:
        import savefile
    except ImportError:
        print("error: the mhwilds-sync skill is missing next to this skill; reinstall", file=sys.stderr)
        return 1
    try:
        if savefile.load_settings().get("platform") in ("ps5", "other"):
            print(d.ui["reach_no_save"])
            return 0
        save = reach.configured_save()
        if save is None:
            print(d.ui["reach_unset"])
            return 0
        scope = reach.compute(root, reach.read_snapshot(root, save))
    except (savefile.SaveError, reach.ReachError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print_reach(d, scope)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the lookup."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gear", action="append", default=[],
                    help="armor piece, series, fixed talisman or weapon (any language): conditions, materials and their sources")
    ap.add_argument("--item", action="append", default=[], help="material (any language): the monsters that drop it and the quests that reward it")
    ap.add_argument("--quest", action="append", default=[], help="quest or mission (any language): its targets, the quests to clear first, the monster to meet first, what it opens and its reward tables")
    ap.add_argument("--quests", action="store_true", help="print the quest list")
    ap.add_argument("--reach", action="store_true", help="read the Steam save and print the HR, the open quests, the huntable monsters and which gear is craftable now, farmable or locked")
    ap.add_argument("--category", choices=CATEGORY_ORDER, help="with --quests: one category")
    ap.add_argument("--star", type=int, help="with --quests: one quest star")
    ap.add_argument("--enemy", help="with --quests: quests targeting this monster (any language)")
    ap.add_argument("--lang", help="display language: " + ", ".join(LANGS))
    ap.add_argument("--root", default=str(ROOT), help="repository root")
    args = ap.parse_args(argv)
    try:
        d = Data(Path(args.root), resolve_lang(args.lang))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if not (args.gear or args.item or args.quest or args.quests or args.reach):
        print("error: give --gear, --item, --quest, --quests or --reach", file=sys.stderr)
        return 1
    if args.enemy and not d.find("enemies", args.enemy):
        print(f"error: unknown monster {args.enemy!r}", file=sys.stderr)
        return 1
    for g in args.gear:
        if not print_gear(d, g):
            print(f"error: unknown armor, series, talisman or weapon {g!r}", file=sys.stderr)
            return 1
    for name in args.item:
        if not print_item(d, name):
            print(f"error: unknown item {name!r}", file=sys.stderr)
            return 1
    for name in args.quest:
        if not print_quest(d, name):
            print(f"error: unknown quest {name!r}", file=sys.stderr)
            return 1
    if args.quests:
        print_quests(d, args.category, args.star, args.enemy)
    if args.reach:
        return run_reach(d, Path(args.root))
    return 0


if __name__ == "__main__":
    sys.exit(main())
