#!/usr/bin/env python3
"""Rank the appraised talismans (鑑定護石) that are legal under the rule table.

Every legal talisman is one template of ``data/charm_rules.json`` (rarity, one
skill pool per skill line), one of its slot patterns, and one distinct skill
per line. This script enumerates them against a set of target skills, scores
each by the decoration slots it saves, and prints the top N with the import
line ``solve.py --charm`` takes.

Scoring (equivalent slot levels):
    * A target skill level on the talisman is worth the slot level of the
      cheapest decoration that gives one level of that skill
      (``min(slot / level)`` over ``data/decorations.json``), counted only up
      to the level the build asks for.
    * A talisman's own slots are worth their levels: a level-1 weapon slot is
      1 weapon-slot level, an armor slot its level in armor-slot levels.
    * Weapon and armor values are reported separately. The ranking total is
      ``weapon * --weapon-weight + armor`` (weight 1.0 by default). Ties break
      by the higher drop chance.

Drop chance, from the game's lottery tables in ``charm_rules.json``: the
appraisal item's rarity odds (``--item``), then one row of that rarity drawn
evenly, each template-and-slot pattern counted by its ``weight`` (rows), then
one skill per line drawn evenly from its pool, the lines of one pool never
repeating a skill. The game stores no weight inside a pool, so the even draw
there is the one reading the tables allow.

Usage:
    python3 -I .agents/skills/mhwilds-build/scripts/charms.py --skills '砲術:3,挑戰者:5' [--top 5] [--rarity 7,8] [--item 823] [--json]
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamedata  # noqa: E402

ANY = None  # placeholder for a skill line outside the targets


def root_dir(arg: str | None) -> Path:
    """Return the repository root (four levels above this script unless given)."""
    return Path(arg).resolve() if arg else Path(__file__).resolve().parents[4]


def parse_targets(text: str) -> dict[str, int]:
    """Parse ``'name:lv,name:lv'`` into {skill: level}.

    An entry without ``:`` is a series or group bonus such as ``黑蝕一體Ⅰ``,
    which no talisman gives, so it is skipped; this lets the same skill list
    go to ``solve.py`` and to this script.

    Raises:
        ValueError: On an entry whose level is not a positive integer.
    """
    targets: dict[str, int] = {}
    for item in filter(None, (s.strip() for s in text.split(","))):
        name, sep, lv = item.rpartition(":")
        if not sep:
            continue
        if not lv.isdigit() or int(lv) < 1:
            raise ValueError(f"expected name:level, got {item!r}")
        targets[name.strip()] = int(lv)
    return targets


def skill_values(decos: list[dict]) -> dict[str, float]:
    """Return {skill: slot levels one skill level costs} from the decorations."""
    best: dict[str, float] = {}
    for d in decos:
        for skill, level in d["skills"].items():
            if level > 0:
                cost = d["slot"] / level
                best[skill] = min(best.get(skill, math.inf), cost)
    return best


def enumerate_charms(rules: dict, targets: dict[str, int], values: dict[str, float],
                     weapon_skills: set[str], rarities: set[int] | None,
                     weapon_weight: float = 1.0, item: str | None = None) -> list[dict]:
    """Enumerate distinct talismans and score them.

    Args:
        rules: Parsed ``charm_rules.json``.
        targets: {skill: wanted level}.
        values: {skill: slot levels per skill level}.
        weapon_skills: Names of weapon skills (valued in weapon-slot levels).
        rarities: Rarities to keep, or None for all.
        weapon_weight: Multiplier on weapon-slot value in the ranking total,
            for builds whose weapon slots are the bottleneck.
        item: Appraisal item id whose rarity odds give the drop chance; the
            rules' default item when None.

    Returns:
        A list of talisman dicts, merged across templates that yield the same
        talisman (their chances summed).
    """
    pools = rules["pools"]
    odds = {int(k): v for k, v in rules["items"][item or rules["default_item"]].items()}
    rows = defaultdict(int)  # lottery rows per rarity; one is drawn evenly
    for t in rules["templates"]:
        rows[t["rarity"]] += sum(s["weight"] for s in t["slots"])

    merged: dict[tuple, dict] = {}
    for t in rules["templates"]:
        r = t["rarity"]
        if rarities and r not in rarities:
            continue
        # Options per line: each target skill the pool holds, or ANY.
        options = []
        for pool in t["pools"]:
            opts = [(e["skill"], e["level"]) for e in pools[pool] if e["skill"] in targets]
            opts.append((ANY, 0))
            options.append(opts)
        for combo in itertools.product(*options):
            named = [c for c in combo if c[0] != ANY]
            if len({c[0] for c in named}) != len(named):
                continue  # one skill never appears twice on a talisman
            by_pool: dict[str, list] = defaultdict(list)
            for pool, c in zip(t["pools"], combo):
                by_pool[pool].append(c)
            # Lines drawing from one pool form an unordered set: keep only the
            # canonical order, or (A, B) and (B, A) would count the set twice.
            if any(p != sorted(p, key=lambda c: (c[0] == ANY, c[0])) for p in by_pool.values()):
                continue
            # Chance of this pick set: per pool, the given skills plus
            # (lines - given) skills from outside the target set.
            chance = odds.get(r, 0.0) / rows[r]
            for pool, picks in by_pool.items():
                size = len(pools[pool])
                nontarget = sum(1 for e in pools[pool] if e["skill"] not in targets)
                given = sum(1 for c in picks if c[0] != ANY)
                free = len(picks) - given
                chance *= math.comb(nontarget, free) / math.comb(size, len(picks))
            for slot in t["slots"]:
                w = slot["weight"]
                key = (tuple(sorted(named)), tuple(slot["weapon"]), tuple(slot["armor"]))
                entry = merged.get(key)
                if entry is None:
                    entry = merged[key] = {
                        "rarity": r,
                        "skills": [{"skill": s, "level": lv} for s, lv in sorted(named)],
                        "any_skills": len(combo) - len(named),
                        "weapon_slots": list(slot["weapon"]),
                        "armor_slots": sorted(slot["armor"], reverse=True),
                        "chance": 0.0,
                    }
                else:
                    entry["rarity"] = max(entry["rarity"], r)
                    entry["any_skills"] = max(entry["any_skills"], len(combo) - len(named))
                entry["chance"] += chance * w

    out = []
    for c in merged.values():
        weapon = float(sum(c["weapon_slots"]))
        armor = float(sum(c["armor_slots"]))
        for s in c["skills"]:
            v = values.get(s["skill"], 0.0) * min(s["level"], targets[s["skill"]])
            if s["skill"] in weapon_skills:
                weapon += v
            else:
                armor += v
        total = weapon * weapon_weight + armor
        c["score"] = {"weapon": round(weapon, 2), "armor": round(armor, 2), "total": round(total, 2)}
        c["import_line"] = import_line(c)
        out.append(c)
    out.sort(key=lambda c: (-c["score"]["total"], -c["chance"]))
    return out


def import_line(charm: dict) -> str:
    """Format a talisman as the import line ``solve.py --charm`` takes.

    ``skill,lv,skill,lv,skill,lv,a1,a2,a3,w1,w2,w3``; unnamed (ANY) lines are
    left empty, since any skill there does not change the search for targets.
    """
    skills = [(s["skill"], s["level"]) for s in charm["skills"]]
    skills += [("", 0)] * (3 - len(skills))
    armor = (charm["armor_slots"] + [0, 0, 0])[:3]
    weapon = (charm["weapon_slots"] + [0, 0, 0])[:3]
    cells = [x for s, lv in skills for x in (s, str(lv))] + [str(x) for x in armor + weapon]
    return ",".join(cells)


def describe(c: dict, any_label: str) -> str:
    """One human-readable label for a talisman."""
    parts = [f"{s['skill']}{s['level']}" for s in c["skills"]]
    parts += [f"({any_label})"] * c["any_skills"]
    slots = "".join(f"W{x}" for x in c["weapon_slots"]) + "".join(str(x) for x in c["armor_slots"])
    return f"R{c['rarity']} " + " / ".join(parts) + (f" [{slots}]" if slots else "")


def main(argv: list[str] | None = None) -> int:
    """Print the top talismans. Returns 0, or 1 on bad input or missing data."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skills", required=True, help="target skills, 'name:level,...', in any shipped language")
    ap.add_argument("--lang", choices=gamedata.LANGS, help="output language; default local/settings.json, else zh-Hant")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--rarity", help="comma-separated rarities to keep, e.g. 7,8")
    ap.add_argument("--item", help="appraisal item, by id or name in any language; default: the rules' default item")
    ap.add_argument("--weapon-weight", type=float, default=1.0,
                    help="multiplier on weapon-slot value in the ranking (default 1.0)")
    ap.add_argument("--json", action="store_true", help="print a JSON list")
    ap.add_argument("--root")
    args = ap.parse_args(argv)

    root = root_dir(args.root)
    try:
        t = gamedata.load(root, gamedata.resolve_lang(args.lang))
        rules = json.loads((root / "data" / "charm_rules.json").read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        print(f"error: {exc.filename} missing; run the update skill to get data/ and i18n/", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    ids = {i: n for i, n in ((str(k), v) for k, v in json.loads(
        (root / "i18n" / t.lang / "names.json").read_text(encoding="utf-8"))["skills"].items())}
    for pool in rules["pools"].values():
        for e in pool:
            e["skill"] = ids.get(str(e["skill"]), str(e["skill"]))
    try:
        targets = {t.name(k): v for k, v in parse_targets(args.skills).items()}
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    unknown = [k for k in targets if k not in t.max_level]
    if unknown:
        print("error: unknown skills: " + ", ".join(unknown), file=sys.stderr)
        return 1
    rarities = {int(x) for x in args.rarity.split(",")} if args.rarity else None
    item_names = {lg: json.loads((root / "i18n" / lg / "names.json").read_text(encoding="utf-8")).get("items", {})
                  for lg in gamedata.LANGS}
    item = rules["default_item"]
    if args.item:
        found = [i for i in rules["items"] if args.item.strip() in {i, *(item_names[lg].get(i) for lg in gamedata.LANGS)}]
        if not found:
            print(f"error: unknown appraisal item {args.item!r}; known: "
                  + ", ".join(f"{i} {item_names[t.lang].get(i, '')}" for i in rules["items"]), file=sys.stderr)
            return 1
        item = found[0]

    ranked = enumerate_charms(rules, targets, skill_values(t.decorations), t.weapon_skill, rarities,
                              args.weapon_weight, item)[: args.top]
    if args.json:
        print(json.dumps(ranked, ensure_ascii=False, indent=1))
        return 0
    print(t.ui["charm_item"].format(item=item_names[t.lang].get(item, item)) + "\n")
    print(t.ui["charm_head"])
    print("|---|---|---|---|---|---|---|")
    for i, c in enumerate(ranked, 1):
        s = c["score"]
        print(f"| {i} | {describe(c, t.ui['any'])} | {s['weapon']} | {s['armor']} | {s['total']} | "
              f"1/{round(1 / c['chance']):,} | `{c['import_line']}` |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
