#!/usr/bin/env python3
"""What a large monster is weak to, from data/monsters.json: the elements ranked by hitzone, the soft and hard
parts, the weak points, and the blights and special attacks it inflicts with their counters.

    monster.py --monster 凍峰龍
    monster.py --monster ジン・ダハド --lang ja
    monster.py --monster 'Jin Dahaad' --monster 火龍 --json

``--monster`` takes a monster name in any language (repeatable); a variant name such as 凍峰龍（歷戰個體）
resolves to its base monster, because the game files hold one set of hitzones per enemy id. For each monster
it prints, in the display language: the elements the field guide recommends; the five elements ranked by
their highest normal-state value on any part, then by their mean over all parts, then in the order fire,
water, thunder, ice, dragon, each with its best value and part and the field guide's mark; the hitzone table
(one row per part and state, nine values); the soft parts (grade 4 or more) and hard parts (grade 2 or less)
for slash, blunt and shot from the normal state; the weak points; and every special attack or blight it
inflicts with the counter skills and items. A monster whose hitzones the game files lack prints one line
saying so, then the field-guide rows. ``--json`` prints one JSON array instead, one object per monster: ``id``, ``name``,
``recommended``, ``elements`` (``[{element, best, part, mean}]``), ``parts``, ``soft`` and ``hard``
(``{slash|blunt|shot: [part keys]}``), ``weak_points`` and ``inflicts`` (``[{attack, name, skills, items}]``,
skills and items by display name).

Exit codes: 0 done, 1 unknown name, a name that is not a monster, a monster outside data/monsters.json, or
missing data.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gamedata import LANGS, resolve_lang, ui_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
ELEMENTS = ("fire", "water", "thunder", "ice", "dragon")
PHYSICAL = ("slash", "blunt", "shot")
VALUES = PHYSICAL + ELEMENTS + ("stun",)
SOFT_GRADE = 4  # grade at or above this is soft (value 60 and up)
HARD_GRADE = 2  # grade at or below this is hard (value below 40)


class Monsters:
    """The monster table and the names in the display language."""

    def __init__(self, root: Path, lang: str) -> None:
        """Load the tables.

        Args:
            root: Repository root.
            lang: Display language.

        Raises:
            OSError: When a data file is missing.
            ValueError: When the i18n files lack a game word, or a file is not JSON.
        """
        rd = lambda p: json.loads(p.read_text(encoding="utf-8"))
        self.table = rd(root / "data" / "monsters.json")
        self.all_names = {lg: rd(root / "i18n" / lg / "names.json") for lg in LANGS}
        self.names = self.all_names[lang]
        ui = ui_text(lang, self.names.get("terms", {}))
        self.ui = ui["monster"]
        self.terms = self.names["terms"]
        self.sep = ui["sep"]
        self.paren = ui["paren"]

    def nm(self, kind: str, key: str) -> str:
        """A name in the display language, else Traditional Chinese, else the key."""
        return self.names.get(kind, {}).get(key) or self.all_names["zh-Hant"].get(kind, {}).get(key) or key

    def resolve(self, text: str) -> list[str] | None:
        """Base enemy ids named ``text`` in any language, in table order.

        Returns:
            None when no enemy has that name; else the ids (empty when none is in monsters.json).
        """
        text = text.strip()
        ids = {k.split(":")[0] for lg in LANGS for k, v in self.all_names[lg].get("enemies", {}).items() if v == text}
        if not ids:
            return None
        return [k for k in self.table if k in ids]

    def state_label(self, state: str) -> str:
        """The display label of a state key (``normal``, ``break``, ``custom3``)."""
        if state in self.ui["states"]:
            return self.ui["states"][state]
        return self.ui["custom"].format(n=state.removeprefix("custom"))


def normal_parts(m: dict) -> list[tuple[str, dict]]:
    """``[(part key, normal-state state row)]`` in file order for the parts that have a normal state."""
    return [(p["part"], p["states"]["normal"]) for p in m["parts"] if "normal" in p["states"]]


def rank_elements(m: dict) -> list[dict]:
    """The five elements ranked: highest normal value, then mean, then fire/water/thunder/ice/dragon.

    Returns:
        ``[{element, best, part, mean}]`` best first; ``part`` is the first part that reaches ``best``.
    """
    rows = normal_parts(m)
    out = []
    for order, el in enumerate(ELEMENTS):
        vals = [(s["values"][el], part) for part, s in rows]
        best, part = max(vals, key=lambda v: v[0])
        out.append((-best, -sum(v for v, _ in vals) / len(vals), order,
                    {"element": el, "best": best, "part": part,
                     "mean": round(sum(v for v, _ in vals) / len(vals), 1)}))
    return [o[3] for o in sorted(out, key=lambda o: o[:3])]


def split_parts(m: dict) -> tuple[dict, dict]:
    """The soft and hard part keys for slash, blunt and shot from the normal state.

    Returns:
        ``(soft, hard)``, each ``{kind: [part keys]}`` in file order without repeats.
    """
    soft = {k: [] for k in PHYSICAL}
    hard = {k: [] for k in PHYSICAL}
    for part, s in normal_parts(m):
        for k in PHYSICAL:
            g = s["grades"][k]
            if g >= SOFT_GRADE and part not in soft[k]:
                soft[k].append(part)
            if g <= HARD_GRADE and part not in hard[k]:
                hard[k].append(part)
    return soft, hard


def record(d: Monsters, eid: str) -> dict:
    """The ``--json`` object of one monster."""
    m = d.table[eid]
    soft, hard = split_parts(m)
    inflicts = [{"attack": a["attack"], "name": d.nm("special_attacks", a["attack"]),
                 "skills": [d.nm("skills", s) for s in a["skills"]],
                 "items": [d.nm("items", i) for i in a["items"]]} for a in m["inflicts"]]
    return {"id": eid, "name": d.nm("enemies", eid), "recommended": m["recommended"],
            "elements": rank_elements(m) if normal_parts(m) else [], "parts": m["parts"],
            "soft": soft, "hard": hard, "weak_points": m["weak_points"], "inflicts": inflicts}


def print_monster(d: Monsters, eid: str) -> None:
    """Print the lookup of one monster as Markdown."""
    ui, t = d.ui, d.terms
    m = d.table[eid]
    part = lambda key: d.nm("enemy_parts", key)
    el_name = lambda el: d.nm("elements", el)
    join = lambda names: d.sep.join(names) or ui["none"]
    print(f"## {d.nm('enemies', eid)}\n")
    print(f"- {ui['recommended']}: {join(el_name(e) for e in m['recommended'])}")
    if not m["parts"]:
        print(f"\n{ui['no_hitzone']}")
    else:
        print(f"\n### {ui['ranking']}\n")
        print(ui["ranking_head"])
        print("|" + " --- |" * 6)
        for i, r in enumerate(rank_elements(m) if normal_parts(m) else [], 1):
            mark = ui["recommended_mark"] if r["element"] in m["recommended"] else ""
            print(f"| {i} | {el_name(r['element'])} | {r['best']} | {part(r['part'])} | {r['mean']} | {mark} |")
        print(f"\n### {ui['hitzones']}\n")
        cols = [t[k] for k in PHYSICAL] + [el_name(e) for e in ELEMENTS] + [ui["stun"]]
        print(ui["hitzone_head"] + "".join(f" {c} |" for c in cols))
        print("|" + " --- |" * (2 + len(VALUES)))
        for p in m["parts"]:
            for state, s in p["states"].items():
                vals = "".join(f" {s['values'][k]} |" for k in VALUES)
                print(f"| {part(p['part'])} | {d.state_label(state)} |{vals}")
        soft, hard = split_parts(m)
        for title, group in ((ui["soft"], soft), (ui["hard"], hard)):
            print(f"\n### {title}\n")
            for k in PHYSICAL:
                print(f"- {t[k]}: {join(part(x) for x in group[k])}")
        print(f"\n### {ui['weak_points']}\n")
        print("| " + " | ".join([t["weak_point"]] + [t[k] for k in PHYSICAL]) + " |")
        print("|" + " --- |" * 4)
        for w in m["weak_points"]:
            label = part(w["part"]) if "part" in w else ui["no_part"]
            print(f"| {label} | " + " | ".join(str(w["values"][k]) for k in PHYSICAL) + " |")
    print(f"\n### {ui['inflicts']}\n")
    for a in m["inflicts"]:
        bits = []
        if a["skills"]:
            bits.append(f"{ui['skills']}: {join(d.nm('skills', s) for s in a['skills'])}")
        if a["items"]:
            bits.append(f"{ui['items']}: {join(d.nm('items', i) for i in a['items'])}")
        name = d.nm("special_attacks", a["attack"])
        print(f"- {d.paren.format(name, ' / '.join(bits)) if bits else name}")
    if not m["inflicts"]:
        print(f"- {ui['none']}")
    print()


def main(argv: list[str] | None = None) -> int:
    """Run the lookup."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--monster", action="append", default=[], required=True,
                    help="monster name in any language (repeatable); a variant name resolves to its base monster")
    ap.add_argument("--lang", help="display language: " + ", ".join(LANGS))
    ap.add_argument("--json", action="store_true", help="print one JSON array, one object per monster")
    ap.add_argument("--root", default=str(ROOT), help="repository root")
    args = ap.parse_args(argv)
    try:
        d = Monsters(Path(args.root), resolve_lang(args.lang))
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    ids: list[str] = []
    for text in args.monster:
        found = d.resolve(text)
        if found is None:
            print(f"error: unknown monster {text!r}", file=sys.stderr)
            return 1
        if not found:
            print(f"error: {text!r} is not in data/monsters.json (the field guide lists large monsters only)", file=sys.stderr)
            return 1
        ids += [i for i in found if i not in ids]
    try:
        if args.json:
            print(json.dumps([record(d, i) for i in ids], ensure_ascii=False, indent=2))
        else:
            for i in ids:
                print_monster(d, i)
    except KeyError as exc:
        print(f"error: monsters.json or names.json lacks {exc}; run the update skill", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
