#!/usr/bin/env python3
"""Show and check the user's recorded gear in local/sets.json, which holds game ids only.

Every number is computed from data/ at show time, with the solver's own code, so a
recorded set prints exactly like a solved one: defense, resistances, decorations,
skills with their effects, set bonuses, the Artian crafting table and the horn
melodies. Rules the record breaks (a skill past its maximum, Artian bonuses past the
game's limits, a limit break the piece does not have) are printed as warnings; a record
that cannot be resolved (a bad shape, an unknown id, a decoration that does not fit) is
an error.

The file format is in references/data-format.md (local/sets.json).

Usage:
    python3 -I .agents/skills/mhwilds-build/scripts/sets.py show [KEY ...] [--lang en]
    python3 -I .agents/skills/mhwilds-build/scripts/sets.py check
    python3 -I .agents/skills/mhwilds-build/scripts/sets.py ids armor 鎖刃龍頭盔γ+ [NAME ...]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamedata  # noqa: E402
import reach  # noqa: E402
import solve  # noqa: E402

SETS_FILE = Path(__file__).resolve().parents[1] / "local" / "sets.json"
ARMOR_PARTS = solve.PARTS[:5]
STATUSES = ("worn", "target", "idea")
ID_KINDS = ("armor", "decoration", "talisman", "weapon", "skill", "artian_bonus", "performance")


def _bad(value: object, kind: type | tuple, allow_none: bool = False) -> bool:
    """True when ``value`` is not of ``kind`` (a bool is never an int)."""
    if value is None:
        return not allow_none
    return not isinstance(value, kind) or isinstance(value, bool)


def _ids_bad(value: object) -> bool:
    """True when ``value`` is not a list of id strings or nulls."""
    return not isinstance(value, list) or any(_bad(i, str, True) for i in value)


def shape_errors(rec: object) -> list[str]:
    """Problems with the shape of a record, each naming the set, weapon or talisman key.

    Args:
        rec: The parsed ``local/sets.json``.

    Returns:
        One line per problem; empty when every later lookup is safe.
    """
    if not isinstance(rec, dict):
        return ["the record must be a JSON object"]
    out = [f"top-level key {k!r} is missing or not an object" for k in ("progress", "weapons", "talismans", "sets")
           if not isinstance(rec.get(k), dict)]
    progress = rec.get("progress") if isinstance(rec.get("progress"), dict) else {}
    notes = progress.get("notes", [])
    if not isinstance(notes, list) or any(not isinstance(n, str) for n in notes):
        out.append("progress: notes must be a list of strings")
    if _bad(progress.get("date"), str, True):
        out.append("progress: date must be a string")
    for kind in ("weapons", "talismans", "sets"):
        for key, entry in (rec.get(kind) if isinstance(rec.get(kind), dict) else {}).items():
            if isinstance(entry, dict) and _bad(entry.get("status"), str, True):
                out.append(f"{kind[:-1]} {key}: status must be a string")
    for key, w in (rec.get("weapons") if isinstance(rec.get("weapons"), dict) else {}).items():
        if not isinstance(w, dict):
            out.append(f"weapon {key}: must be an object")
            continue
        if _bad(w.get("id"), str):
            out.append(f"weapon {key}: id must be a string")
        if "decorations" in w and _ids_bad(w["decorations"]):
            out.append(f"weapon {key}: decorations must be a list of ids or null")
        art = w.get("artian")
        if art is None:
            continue
        if not isinstance(art, dict):
            out.append(f"weapon {key}: artian must be an object")
            continue
        parts = art.get("parts", [])
        if not isinstance(parts, list) or any(
                not isinstance(p, list) or len(p) != 2 or _bad(p[0], str) or _bad(p[1], str, True) for p in parts):
            out.append(f"weapon {key}: artian parts must be a list of [performance, bonus] pairs")
        if not isinstance(art.get("restore", []), list) or any(_bad(b, str) for b in art.get("restore", [])):
            out.append(f"weapon {key}: artian restore must be a list of ids")
        for field in ("series", "group"):
            if _bad(art.get(field), str, True):
                out.append(f"weapon {key}: artian {field} must be a skill id or null")
    for key, c in (rec.get("talismans") if isinstance(rec.get("talismans"), dict) else {}).items():
        if not isinstance(c, dict):
            out.append(f"talisman {key}: must be an object")
            continue
        sk = c.get("skills")
        if not isinstance(sk, dict) or any(_bad(lv, int) for lv in sk.values()):
            out.append(f"talisman {key}: skills must map skill id to level")
        for field in ("armor_slots", "weapon_slots"):
            if not isinstance(c.get(field, []), list) or any(_bad(x, int) for x in c.get(field, [])):
                out.append(f"talisman {key}: {field} must be a list of slot levels")
    for key, st in (rec.get("sets") if isinstance(rec.get("sets"), dict) else {}).items():
        if not isinstance(st, dict):
            out.append(f"set {key}: must be an object")
            continue
        if not isinstance(st.get("weapons"), list) or any(_bad(k, str) for k in st["weapons"]):
            out.append(f"set {key}: weapons must be a list of weapon keys")
        armor = st.get("armor")
        if not isinstance(armor, dict):
            out.append(f"set {key}: armor must be an object")
            armor = {}
        for part, e in armor.items():
            if not isinstance(e, dict):
                out.append(f"set {key} {part}: must be an object")
            elif e and (_bad(e.get("id"), str) or ("decorations" in e and _ids_bad(e["decorations"]))):
                out.append(f"set {key} {part}: needs a string id and a decorations list of ids")
        tal = st.get("talisman", {})
        if not isinstance(tal, dict):
            out.append(f"set {key}: talisman must be an object")
            continue
        for field in ("fixed", "appraised"):
            if field in tal and _bad(tal[field], str):
                out.append(f"set {key} talisman: {field} must be a string")
        for field in ("decorations", "weapon_decorations"):
            if field in tal and _ids_bad(tal[field]):
                out.append(f"set {key} talisman: {field} must be a list of ids")
    return out


class Book:
    """The recorded gear with the game tables to resolve its ids."""

    def __init__(self, root: Path, lang: str, path: Path = SETS_FILE) -> None:
        self.path = path
        self.root = root
        self.record = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
            "progress": {}, "weapons": {}, "talismans": {}, "sets": {}}
        self.shape = shape_errors(self.record)
        self.data = solve.load(root, lang)
        t = self.data.tables
        self.armor = {(a["id"], a["limit_break"]): a for a in t.armor}
        self.decos = {d["id"]: d for d in t.decorations}
        self.talismans = {c["id"]: c for c in t.talismans}
        self.weapons = {w["id"]: (name, w) for name, w in t.weapons.items()}
        self.skill_ids = {name: i for i, name in t.skill_names.items()}

    @property
    def t(self) -> gamedata.Tables:
        return self.data.tables

    @property
    def ui(self) -> dict:
        return self.data.ui["sets"]

    def save(self) -> None:
        """Write the record back, keys in a fixed order so diffs stay small."""
        order = ["progress", "weapons", "talismans", "sets"]
        out = {k: self.record.get(k, {}) for k in order}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def skill(self, skill_id: str) -> str:
        """Display name of a skill id; raises ValueError on an unknown id."""
        if skill_id not in self.t.skill_names:
            raise ValueError(f"unknown skill id {skill_id!r}")
        return self.t.skill_names[skill_id]

    def deco(self, deco_id: str, kind: str, where: str) -> dict:
        """The decoration row for an id that must be of ``kind`` (armor or weapon).

        Args:
            deco_id: The decoration's game id.
            kind: ``armor`` or ``weapon``.
            where: Text that names the record entry, for the error.

        Returns:
            The decoration row.

        Raises:
            ValueError: On an unknown id or a decoration of the other kind.
        """
        d = self.decos.get(deco_id)
        if d is None:
            raise ValueError(f"{where}: unknown decoration id {deco_id!r}")
        if d["kind"] != kind:
            raise ValueError(f"{where}: {d['name']} is a {d['kind']} decoration, not {kind}")
        return d


def place(decos: list[dict], slots: tuple[int, ...], where: str) -> list[tuple[int, int, dict]]:
    """Put decorations into slots, largest first, and return (slot size, slot index, decoration).

    Raises:
        ValueError: When the decorations do not fit the slots.
    """
    free = sorted(enumerate(slots), key=lambda s: -s[1])
    out = []
    for d in sorted(decos, key=lambda d: -d["slot"]):
        fit = [s for s in free if s[1] >= d["slot"]]
        if not fit:
            raise ValueError(f"{where}: {d['name']} does not fit the free slots {[s for _, s in free] or '—'}")
        slot = min(fit, key=lambda s: s[1])
        free.remove(slot)
        out.append((slot[1], slot[0], d))
    return out


def artian_warnings(book: Book, wtype: str, surge: bool, restore: list[str]) -> list[str]:
    """Warnings for 復原加成 the game tables do not allow on this weapon."""
    art, ui, names = book.t.artian, book.ui, book.t.artian_names["bonuses"]
    kind = "surge" if surge else "artian"
    out = []
    if restore and len(restore) != 5:
        out.append(ui["restore_count"].format(count=len(restore)))
    for b in dict.fromkeys(restore):
        cap = art["bonuses"][b]["max"][kind]
        if restore.count(b) > cap:
            out.append(ui["restore_max"].format(bonus=names[b], count=restore.count(b), max=cap))
    by_cat: dict[str, int] = {}
    for b in restore:
        cat = art["bonuses"][b]["category"]
        by_cat[cat] = by_cat.get(cat, 0) + 1
    for cat, n in by_cat.items():
        if n > art["category_max"].get(cat, n):
            out.append(ui["restore_category"].format(category=ui["category"].get(cat, cat), count=n,
                                                     max=art["category_max"][cat]))
    return out


def weapon_block(book: Book, key: str) -> dict:
    """Resolve a recorded weapon: name, slots, decorations, skills, set skills and its tables.

    Args:
        book: The recorded gear.
        key: The weapon's key in ``weapons``.

    Returns:
        The weapon block: name, weapon row, slots, decoration rows, set skills, Artian rows,
        horn rows, note, warnings and status.

    Raises:
        ValueError: On an unknown key or id, decorations that do not fit, or a bad Artian entry.
    """
    rec = book.record["weapons"].get(key)
    if rec is None:
        raise ValueError(f"unknown weapon key {key!r}")
    if rec.get("id") not in book.weapons:
        raise ValueError(f"weapon {key}: unknown weapon id {rec.get('id')!r}")
    name, w = book.weapons[rec["id"]]
    t, ui = book.t, book.data.ui
    slots = tuple(sorted((x for x in w["slots"] if x), reverse=True))
    ids = rec.get("decorations", [])
    if len(ids) > len(slots):
        raise ValueError(f"weapon {key}: {len(ids)} decorations for {len(slots)} slots")
    rows = []
    for size, deco_id in zip(slots, ids + [None] * (len(slots) - len(ids))):
        if deco_id is None:
            rows.append((size, None))
            continue
        d = book.deco(deco_id, "weapon", f"weapon {key}")
        if d["slot"] > size:
            raise ValueError(f"weapon {key}: {d['name']} does not fit a level-{size} slot")
        rows.append((size, d["name"]))
    sets: dict[str, int] = {}
    detail: list[tuple[str, str]] = []
    note: list[str] = []
    warnings: list[str] = []
    colon = ": " if t.lang == "en" else "："
    artian = rec.get("artian")
    if artian:
        series = book.skill(artian["series"]) if artian.get("series") else None
        group = book.skill(artian["group"]) if artian.get("group") else None
        for s in (series, group):
            if s:
                sets[s] = 1
        # Without parts the entry only carries the weapon's series and group skills.
        picks = [(perf, bonus) for perf, bonus in artian.get("parts", [])]
        if picks and len(picks) != 3:
            raise ValueError(f"weapon {key}: an Artian weapon has 3 parts, got {len(picks)}")
        for perf, bonus in picks:
            if perf not in t.artian["performances"] or (bonus and bonus not in t.artian["bonuses"]):
                raise ValueError(f"weapon {key}: bad Artian part {[perf, bonus]}")
        restore = artian.get("restore", [])
        bad = [b for b in restore if b not in t.artian["bonuses"]]
        if bad:
            raise ValueError(f"weapon {key}: unknown 復原加成 id(s) {bad}")
        if picks:
            surge = bool(w.get("surge"))
            text = solve.restore_text(restore, w["type"], surge, t) if restore else book.ui["unknown"]
            detail = solve.artian_rows(picks, w["type"], text, t.surge_names.get(w.get("surge") or "", ""),
                                       series, group, t, rolled=rec.get("status") == "owned")
            warnings += artian_warnings(book, w["type"], surge, restore)
        note += [f"{ui['series']}{colon}{s}" for s in [series] if s] + [f"{ui['group']}{colon}{g}" for g in [group] if g]
    return {"name": name, "weapon": w, "slots": slots, "rows": rows, "sets": sets, "detail": detail,
            "horn": solve.horn_rows(w, t), "note": ui["sep"].join(note), "warnings": warnings,
            "status": rec.get("status", "")}


def talisman_piece(book: Book, rec: dict, where: str) -> solve.Piece:
    """The set's talisman: a fixed one by id or an appraised one by its key in ``talismans``.

    Args:
        book: The recorded gear.
        rec: The set's ``talisman`` entry.
        where: Text that names the record entry, for the error.

    Returns:
        The talisman as a solver piece.

    Raises:
        ValueError: On an unknown talisman id or key, or an unknown skill id.
    """
    if "fixed" in rec:
        c = book.talismans.get(rec["fixed"])
        if c is None:
            raise ValueError(f"{where}: unknown talisman id {rec['fixed']!r}")
        return solve.Piece(c["name"], 5, (), dict(c["skills"]), 0, id=c["id"])
    entry = book.record["talismans"].get(rec.get("appraised", ""))
    if entry is None:
        raise ValueError(f"{where}: unknown appraised talisman {rec.get('appraised')!r}")
    skills = {book.skill(i): lv for i, lv in entry["skills"].items()}
    return solve.charm_piece(skills, entry.get("armor_slots", []), entry.get("weapon_slots", []), book.data)


def evaluate(book: Book, key: str, weapon_key: str) -> tuple[dict, solve.Problem, dict, list[str]]:
    """Compute one recorded set with one of its weapons.

    Returns:
        The ``solve.describe`` result, the problem it was described with, the weapon block,
        and the warnings.

    Raises:
        ValueError: On an unknown id or decorations that do not fit.
    """
    rec = book.record["sets"][key]
    data, t = book.data, book.t
    wb = weapon_block(book, weapon_key)
    warnings = list(wb["warnings"])
    pieces: list[solve.Piece] = []
    armor_decos: list[tuple[tuple[int, int, int], str]] = []
    for i, part in enumerate(ARMOR_PARTS):
        entry = rec["armor"].get(part)
        if not entry:
            raise ValueError(f"set {key}: no {part} piece")
        row = book.armor.get((entry["id"], bool(entry.get("limit_break"))))
        if row is None and entry.get("limit_break"):
            row = book.armor.get((entry["id"], False))
            if row:
                warnings.append(book.ui["no_limit_break"].format(name=row["name"]))
        if row is None:
            raise ValueError(f"set {key}: unknown armor id {entry['id']!r}")
        if row["part"] != i:
            raise ValueError(f"set {key}: {row['name']} is not a {part} piece")
        piece = solve.armor_piece(row)
        pieces.append(piece)
        decos = [book.deco(d, "armor", f"set {key} {part}") for d in entry.get("decorations", [])]
        armor_decos += [((size, i, j), d["name"]) for size, j, d in place(decos, piece.slots, f"set {key} {part}")]
    tal_rec = rec.get("talisman", {})
    talisman = talisman_piece(book, tal_rec, f"set {key}")
    pieces.append(talisman)
    decos = [book.deco(d, "armor", f"set {key} talisman") for d in tal_rec.get("decorations", [])]
    armor_decos += [((size, 5, j), d["name"]) for size, j, d in place(decos, talisman.slots, f"set {key} talisman")]
    tal_w = [book.deco(d, "weapon", f"set {key} talisman") for d in tal_rec.get("weapon_decorations", [])]
    tal_rows = [(s, None) for s in talisman.weapon_slots]
    for size, j, d in place(tal_w, talisman.weapon_slots, f"set {key} talisman"):
        tal_rows[j] = (size, d["name"])
    used = {(i, j) for (_, i, j), _ in armor_decos}
    r = {"pieces": pieces, "weapon_decos": wb["rows"] + tal_rows, "armor_decos": armor_decos,
         "defense": sum(p.defense for p in pieces), "defense_base": sum(p.defense_base for p in pieces),
         "free_slot_levels": sum(s for i, p in enumerate(pieces) for j, s in enumerate(p.slots) if (i, j) not in used),
         "armor_resist": [sum(p.resist[e] for p in pieces) for e in range(5)]}
    prob = solve.Problem({}, {}, wb["slots"], wb["sets"], weapon_skills=dict(wb["weapon"]["skills"]))
    desc = solve.describe(data, prob, r, wb["name"], [], upgrade=False)
    # Uncapped totals, to warn about levels the cap throws away.
    raw: dict[str, int] = dict(prob.weapon_skills)
    lookup = {d["name"]: d for d in t.decorations}
    for p in pieces:
        for k, v in p.skills.items():
            if k not in data.set_names:
                raw[k] = raw.get(k, 0) + v
    for name in [n for _, n in armor_decos] + [n for _, n in r["weapon_decos"] if n]:
        for k, v in lookup[name]["skills"].items():
            raw[k] = raw.get(k, 0) + v
    warnings += [book.ui["over"].format(skill=k, total=v, max=data.max_level[k])
                 for k, v in raw.items() if v > data.max_level.get(k, v)]
    # A recorded set has no targets: every skill prints without a mark.
    prob.skills = dict(desc["skills"])
    return desc, prob, wb, warnings


def show(book: Book, keys: list[str], snap: dict | None = None) -> str:
    """Render the progress and the named sets (all when none are named).

    Args:
        book: The recorded gear.
        keys: Set keys to show; all sets when empty.
        snap: The ``savefile.snapshot`` of the Steam save; with it each set lists the materials the item
            box lacks, and without it nothing is listed.

    Returns:
        The text to print.

    Raises:
        ValueError: On an unknown set key, or any error ``evaluate`` raises.
    """
    ui, sui = book.data.ui, book.ui
    out = []
    progress = book.record.get("progress") or {}
    if progress and not keys:
        out.append(f"# {sui['progress']}（{progress.get('date', '')}）\n" if book.t.lang != "en"
                   else f"# {sui['progress']} ({progress.get('date', '')})\n")
        out += [f"- {n}" for n in progress.get("notes", [])] + [""]
    for key in keys or list(book.record["sets"]):
        if key not in book.record["sets"]:
            raise ValueError(f"unknown set {key!r}")
        rec = book.record["sets"][key]
        status = sui["status"].get(rec.get("status", ""), rec.get("status", ""))
        out.append(f"# {rec.get('title', key)}（{status}，{rec.get('date', '')}）\n" if book.t.lang != "en"
                   else f"# {rec.get('title', key)} ({status}, {rec.get('date', '')})\n")
        if rec.get("note"):
            out.append(f"{sui['note']}{'：' if book.t.lang != 'en' else ': '}{rec['note']}\n")
        colon = "：" if book.t.lang != "en" else ": "

        def extra_lines(weapon_key: str, warnings: list[str]) -> list[str]:
            weapon_note = book.record["weapons"][weapon_key].get("note")
            return ([f"{sui['note']}{colon}{weapon_note}\n"] if weapon_note else []) + \
                [f"> ⚠ {w}" for w in warnings] + ([""] if warnings else [])

        got = [evaluate(book, key, weapon_key) for weapon_key in rec["weapons"]]
        if not got:
            raise ValueError(f"set {key}: lists no weapons")
        if len(got) == 1:
            desc, prob, wb, warnings = got[0]
            if snap is not None:
                solve.attach_missing([desc], wb["weapon"]["id"], book.data, book.root, snap)
            block = solve.render([desc], book.data, prob, wb["detail"], wb["note"], wb["horn"], titles=[wb["name"]])
            heading, _, rest = block.partition("\n")
            out.append("\n".join([heading, ""] + extra_lines(rec["weapons"][0], warnings)) + rest)
            continue
        # Several weapons print once: the armor and talisman are the set's, each weapon keeps its own decorations.
        desc, prob, wb = got[0][0], got[0][1], got[0][2]
        desc["weapons"] = []
        for (d, _, w, _) in got[1:]:
            desc["weapons"].append({
                "name": w["name"], "rows": [d["rows"][0]], "skills": d["skills"], "set_bonuses": d["set_bonuses"],
                "filled_skills": d["filled_skills"], "unmet": {}, "note": w["note"],
                "weapon_detail": [{"item": k, "value": v} for k, v in w["detail"]],
                "horn": [{"item": k, "value": v} for k, v in w["horn"]]})
        if snap is not None:
            solve.attach_missing([desc], wb["weapon"]["id"], book.data, book.root, snap,
                                 [g[2]["weapon"]["id"] for g in got[1:]])
        prob.skills = {k: v for g in got for k, v in g[0]["skills"].items()}
        titles = [ui["sep"].join(g[2]["name"] for g in got)]
        # Warnings every weapon shares (armor, talisman) print once under the set; the rest stay with their weapon.
        shared = [w for w in dict.fromkeys(got[0][3]) if all(w in g[3] for g in got)]
        set_lines = [f"> ⚠ {w}" for w in shared] + ([""] if shared else [])
        out.append(solve.render_multi([desc], book.data, prob, wb["detail"], wb["note"], wb["horn"], titles=titles,
                                      extras=[extra_lines(k, [w for w in g[3] if w not in shared])
                                              for k, g in zip(rec["weapons"], got)],
                                      set_lines=set_lines))
    return "\n".join(out)


def check(book: Book) -> tuple[list[str], list[str]]:
    """Every set with every weapon, plus each weapon and talisman no set uses, on its own.

    Args:
        book: The recorded gear.

    Returns:
        The errors that stop a show, and the rule warnings. A record with a bad shape
        returns its shape errors alone.
    """
    if book.shape:
        return list(book.shape), []
    errors, warnings = [], []
    listed: set[str] = set()
    used_talismans = {rec.get("talisman", {}).get("appraised") for rec in book.record["sets"].values()
                      if rec["weapons"]}
    for key, rec in book.record["sets"].items():
        if rec.get("status") not in STATUSES:
            errors.append(f"set {key}: status must be one of {', '.join(STATUSES)}")
        if not rec["weapons"]:
            errors.append(f"set {key}: lists no weapons")
        listed.update(rec["weapons"])
        for weapon_key in rec["weapons"]:
            try:
                warnings += [f"{key} / {weapon_key}: {w}" for w in evaluate(book, key, weapon_key)[3]]
            except (ValueError, KeyError) as exc:
                errors.append(f"{key} / {weapon_key}: {exc}")
    for key, rec in book.record["weapons"].items():
        if rec.get("status") not in ("owned", "target"):
            errors.append(f"weapon {key}: status must be owned or target")
        if key in listed:  # already checked with every set that lists it
            continue
        try:
            warnings += [f"weapon {key}: {w}" for w in weapon_block(book, key)["warnings"]]
        except ValueError as exc:
            errors.append(str(exc) if str(exc).startswith(f"weapon {key}") else f"weapon {key}: {exc}")
    for key in book.record["talismans"]:
        if key in used_talismans:  # already checked with every set that uses it
            continue
        try:
            talisman_piece(book, {"appraised": key}, f"talisman {key}")
        except ValueError as exc:
            errors.append(str(exc) if str(exc).startswith(f"talisman {key}") else f"talisman {key}: {exc}")
    return errors, warnings


def save_solved(book: Book, key: str, s: dict, weapon: dict | None, picks: list[tuple[str, str]],
                series: str | None, group: str | None, charms: list[solve.Piece], date: str,
                later: list[dict] | None = None) -> None:
    """Record one ``solve.describe`` result under ``key`` as an idea, with its weapon(s) and talisman.

    The weapon and an appraised talisman are recorded under the same key, as targets. A
    ``--restore`` target is free text and is not recorded: add its ids by hand. The
    weapon's series and group skills are recorded under ``artian`` whether or not Artian
    parts were picked.

    Args:
        book: The recorded gear; the record is written back at the end.
        key: The key for the set, the weapon and an appraised talisman.
        s: One ``solve.describe`` result.
        weapon: The game weapon row, None for a custom weapon.
        picks: The Artian (performance key, bonus id) pairs; empty without ``--artian``.
        series: The weapon's series skill name, if any.
        group: The weapon's group skill name, if any.
        charms: The appraised talismans the solve could use.
        date: The record date, ``YYYY-MM-DD``.
        later: The game rows of the later weapons of a multi-weapon solve, in order; the set's
            ``weapons`` entries (``solve.describe_extra`` results) hold their decorations. Each is
            recorded under ``KEY-2``, ``KEY-3`` and so on, and listed in the set's ``weapons``.

    Raises:
        ValueError: When a key is taken, the record has a bad shape, a weapon is not a game
            weapon, or its solved slots differ from the game weapon's own.
    """
    rec = book.record
    if book.shape:
        raise ValueError(f"{book.path.name} has a bad shape: {book.shape[0]}")
    later = later or []
    keys = [key] + [f"{key}-{n}" for n in range(2, len(later) + 2)]
    for k in keys:
        if any(k in rec.get(kind, {}) for kind in ("sets", "weapons", "talismans")):
            raise ValueError(f"{k!r} is already in {book.path.name}; pick another key")
    if weapon is None:
        raise ValueError("--save needs a game weapon (--weapon)")
    if tuple(s["rows"][0]["slots"]) != tuple(sorted((x for x in weapon["slots"] if x), reverse=True)):
        raise ValueError("--save cannot record a --weapon-slots override: the decorations would not fit the game weapon")
    if len(s.get("weapons", [])) != len(later):
        raise ValueError("--save got a different number of later weapons than the set holds")
    t, mark = book.t, book.data.ui["fill_mark"]
    deco_id = {d["name"]: d["id"] for d in t.decorations}
    armor_by_name = {a["name"]: a for a in t.armor}

    def ids(names: list[str]) -> list[str | None]:
        return [deco_id[n.replace(mark, "")] if n != "—" else None for n in names]

    entry: dict = {"status": "target", "id": weapon["id"], "decorations": ids(s["rows"][0]["decorations"])}
    if picks or series or group:
        entry["artian"] = {"parts": [list(p) for p in picks], "restore": [],
                           "series": book.skill_ids.get(series) if series else None,
                           "group": book.skill_ids.get(group) if group else None}
    armor = {}
    for part, row in zip(ARMOR_PARTS, s["rows"][1:6]):
        a = armor_by_name[row["name"]]
        armor[part] = {"id": a["id"], "limit_break": a["limit_break"],
                       "decorations": [i for i in ids(row["decorations"]) if i]}
    tal_row = s["rows"][6]
    tal_ids = [i for i in ids(tal_row["decorations"]) if i]
    talisman: dict = {"decorations": [i for i in tal_ids if book.decos[i]["kind"] == "armor"],
                      "weapon_decorations": [i for i in tal_ids if book.decos[i]["kind"] == "weapon"]}
    fixed = next((c for c in t.talismans if c["name"] == tal_row["name"]), None)
    if fixed:
        talisman["fixed"] = fixed["id"]
    else:
        charm = next(c for c in charms if c.name == tal_row["name"])
        rec.setdefault("talismans", {})[key] = {
            "status": "target", "skills": {book.skill_ids[k]: v for k, v in charm.skills.items()},
            "armor_slots": list(charm.slots), "weapon_slots": list(charm.weapon_slots)}
        talisman["appraised"] = key
    rec.setdefault("weapons", {})[key] = entry
    for k, row, w in zip(keys[1:], later, s.get("weapons", [])):
        rec["weapons"][k] = {"status": "target", "id": row["id"], "decorations": ids(w["rows"][0]["decorations"])}
    rec.setdefault("sets", {})[key] = {"title": key, "status": "idea", "date": date, "weapons": keys,
                                       "armor": armor, "talisman": talisman, "note": ""}
    book.save()


def find_ids(book: Book, kind: str, name: str) -> list[str]:
    """Game ids of ``kind`` whose name in any language is ``name``; armor ends in ``+`` for limit breaking.

    Args:
        book: The recorded gear, for its tables and root.
        kind: One of ``ID_KINDS``.
        name: The name to look up.

    Returns:
        The matching ids; empty when none match.

    Raises:
        FileNotFoundError: For ``artian_bonus``, when ``i18n/`` is missing.
    """
    t = book.t
    display = t.name(name)
    if kind == "armor":
        return [f"{a['id']}{' (limit_break)' if a['limit_break'] else ''}" for a in t.armor if a["name"] == display]
    if kind == "decoration":
        return [d["id"] for d in t.decorations if d["name"] == display]
    if kind == "talisman":
        return [c["id"] for c in t.talismans if c["name"] == display]
    if kind == "weapon":
        return [w["id"] for n, w in t.weapons.items() if n == display]
    if kind == "skill":
        return [i for i, n in t.skill_names.items() if n == display]
    if kind == "artian_bonus":
        found = [i for i, n in t.artian_names["bonuses"].items() if n == name.strip()]
        for lg in gamedata.LANGS:
            if not found:
                names = json.loads((book.root / "i18n" / lg / "names.json").read_text(encoding="utf-8"))
                found = [i for i, n in names["artian_bonuses"].items() if n == name.strip()]
        return found
    key = t.artian_inputs.get(name.strip()) or t.artian_inputs.get(name.strip().lower())
    return [key] if key else []


def main(argv: list[str] | None = None) -> int:
    """Run a command. Returns 0, or 1 on bad input, missing data or a record with errors."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("show", "check", "ids"))
    ap.add_argument("args", nargs="*", help="show: set keys; ids: a kind then names")
    ap.add_argument("--lang", choices=gamedata.LANGS)
    ap.add_argument("--root")
    a = ap.parse_args(argv)
    try:
        book = Book(solve.root_dir(a.root), gamedata.resolve_lang(a.lang))
        if a.command == "show":
            if book.shape:
                print("\n".join(f"error: {line}" for line in book.shape), file=sys.stderr)
                return 1
            snap = None
            save = solve.open_save()
            if save is not None:
                snap = solve.read_or_warn(book.root, save)
            print(show(book, a.args, snap))
        elif a.command == "check":
            errors, warnings = check(book)
            for line in errors:
                print(f"error: {line}")
            for line in warnings:
                print(f"warning: {line}")
            print(f"{len(book.record['sets']) if isinstance(book.record, dict) and isinstance(book.record.get('sets'), dict) else 0} sets, {len(errors)} errors, {len(warnings)} warnings")
            return 1 if errors else 0
        else:
            if not a.args or a.args[0] not in ID_KINDS:
                raise ValueError(f"ids needs a kind first: {', '.join(ID_KINDS)}")
            missing = 0
            for name in a.args[1:]:
                found = find_ids(book, a.args[0], name)
                missing += not found
                print(f"{name}\t{', '.join(found) or 'not found'}")
            return 1 if missing else 0
    except FileNotFoundError as exc:
        print(f"error: {exc.filename} missing; run the update skill to get data/ and i18n/", file=sys.stderr)
        return 1
    except reach.AccountError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
