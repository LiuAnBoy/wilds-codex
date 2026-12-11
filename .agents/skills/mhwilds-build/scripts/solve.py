#!/usr/bin/env python3
"""Local MH Wilds armor-set solver over this repo's data/*.json.

Finds armor sets (head, body, arms, waist, legs, talisman) plus a decoration
assignment that reach the target skills, the series/group bonuses, given
the weapon's slots and its series/group skills. Runs
offline: no request leaves the machine.

Model:
    * Points come from armor and talisman skills, and from decorations placed
      in slots. Armor decorations go in armor slots, weapon decorations in the
      weapon's slots and a talisman's weapon slot.
    * A series or group bonus is active when enough pieces carry its series or
      group name; the weapon's own series and group each count as one piece.
    * Pieces that cannot matter (not better than another piece of the same part
      on any target skill, needed set, slot or defense) are pruned first.
    * The solver finds sets in defense order (armor plus Lv3 resistance-skill defense). The best CANDIDATES
      of them are filled and scored: each level a --fill skill ends above its target, and the pieces of each
      --fill bonus beyond what the targets require, is a point. Sets are ranked by score, then free slot
      levels after the fill, then defense, then an owned talisman.

Usage:
    python3 -I .agents/skills/mhwilds-build/scripts/solve.py \\
        --skills '弱點特效:5,挑戰者:5,黑蝕一體Ⅰ' --weapon-slots 3-3-3 \\
        --weapon-skills 黑蝕龍之力,霸主之魂 [--charm '<import line>' ...] [--owned FILE] \\
        [--top N (1-5, default 1)] [--distinct 2] [--reach now|farm] [--json]

On Steam with `read_save` allowed and a configured save, the save is copied and read once per run (never the original), each set lists
the materials the item box still lacks (``missing`` under ``--json``), and ``--reach`` keeps only the armor and
fixed talismans the save's progress allows. Otherwise (another platform, or reading not allowed) both are skipped without a word.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamedata  # noqa: E402
import reach  # noqa: E402

PARTS = ["head", "body", "arms", "waist", "legs", "talisman"]
MAX_TOP = 5  # the most sets one solve prints
CANDIDATES = 200  # the best sets by defense that are filled, scored and re-ranked
REACH_GROUPS = {"now": ("now",), "farm": ("now", "farm")}  # --reach value -> the reach groups it keeps
CHARM_LINE = re.compile(r"^([^,]*,\d,){3}[0-3],[0-3],[0-3],[0-3],[0-3],[0-3]$")


def root_dir(arg: str | None) -> Path:
    """Return the repository root (four levels above this script unless given)."""
    return Path(arg).resolve() if arg else Path(__file__).resolve().parents[4]


@dataclass
class Piece:
    """One armor piece or talisman. ``defense`` is fully upgraded, ``defense_base`` unupgraded."""

    name: str
    part: int
    slots: tuple[int, ...]
    skills: dict[str, int]
    defense: int
    weapon_slots: tuple[int, ...] = ()
    custom: bool = False
    resist: tuple[int, ...] = (0, 0, 0, 0, 0)  # fire, water, thunder, ice, dragon
    defense_base: int = 0
    id: str = ""                # game id; empty for an appraised talisman
    limit_break: bool = False   # the limit-broken (``+``) row of an armor piece


def armor_piece(a: dict) -> Piece:
    """Turn a ``gamedata`` armor row into a piece."""
    return Piece(a["name"], a["part"], tuple(sorted((x for x in a["slots"] if x > 0), reverse=True)),
                 dict(a["skills"]), a["defense"], resist=tuple(a["resist"]), defense_base=a["defense_base"],
                 id=a["id"], limit_break=a["limit_break"])


@dataclass
class Data:
    """Everything the solver reads from data/ and i18n/, keyed by display-language names."""

    pieces: list[Piece]
    armor_decos: list[dict]
    weapon_decos: list[dict]
    max_level: dict[str, int]
    weapon_skill: set[str]
    bonus: dict[str, tuple[str, int]]  # bonus name -> (series/group name, pieces)
    set_names: set[str]
    tables: gamedata.Tables

    @property
    def ui(self) -> dict:
        """UI strings of the display language."""
        return self.tables.ui


def load(root: Path, lang: str) -> Data:
    """Load data/*.json and i18n/<lang>/ through ``gamedata``.

    Args:
        root: Repository root.
        lang: Display language.

    Returns:
        The pieces, decorations and tables.

    Raises:
        FileNotFoundError: When data/ or i18n/ is missing.
        ValueError: When the i18n files lack a game word the scripts need.
    """
    t = gamedata.load(root, lang)
    pieces = [armor_piece(a) for a in t.armor]
    pieces += [Piece(c["name"], 5, (), dict(c["skills"]), 0, id=c["id"]) for c in t.talismans]
    return Data(
        pieces=pieces,
        armor_decos=[d for d in t.decorations if d["kind"] == "armor"],
        weapon_decos=[d for d in t.decorations if d["kind"] == "weapon"],
        max_level=t.max_level, weapon_skill=t.weapon_skill, bonus=t.bonus, set_names=t.set_names, tables=t,
    )


def parse_charm(line: str, data: Data) -> Piece:
    """Turn a talisman import line into a talisman piece; skill names may be in any language."""
    c = line.split(",")
    skills = {data.tables.name(c[i]): int(c[i + 1]) for i in (0, 2, 4) if c[i] and int(c[i + 1]) > 0}
    unknown = [s for s in skills if s not in data.max_level]
    if unknown:
        raise ValueError("unknown talisman skill(s): " + ", ".join(unknown))
    return charm_piece(skills, [int(x) for x in c[6:9]], [int(x) for x in c[9:12]], data)


def read_owned(path: Path, data: Data) -> tuple[list[Piece], set[str]]:
    """Read what a player owns from a JSON file and limit the decorations to it.

    The file is ``{"decorations": {decoration id: ...}, "talismans": {"fixed": {talisman id: count},
    "appraised": [{"skills": {skill id: level}, "armor_slots": [..], "weapon_slots": [..]}]}}``.
    Decorations are limited by kind only (a placed decoration can be made again); the
    decoration lists of ``data`` are filtered in place. Identical appraised talismans count once.

    Args:
        path: The JSON file.
        data: Loaded data; its decoration lists are filtered in place.

    Returns:
        The owned talismans as pieces, and their keys: a fixed talisman by its game id, an appraised
        one by its piece name (which encodes its skills and slots). The table of fixed talismans still
        takes part in the search; the keys tell the solver which talismans need no crafting.

    Raises:
        ValueError: On a file that is not that shape or names an unknown id.
    """
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read --owned {path}: {exc}") from exc
    if not isinstance(doc, dict) or not isinstance(doc.get("talismans"), dict) or \
            not isinstance(doc.get("decorations"), dict):
        raise ValueError(f"--owned {path} must hold 'decorations' and 'talismans'")
    fixed, appraised = doc["talismans"].get("fixed", {}), doc["talismans"].get("appraised", [])
    if not isinstance(fixed, dict) or not isinstance(appraised, list):
        raise ValueError(f"--owned {path}: 'fixed' must be an object and 'appraised' a list")
    for c in appraised:
        if not isinstance(c, dict) or not isinstance(c.get("skills"), dict):
            raise ValueError(f"--owned {path}: each appraised talisman needs a 'skills' object")
        if not all(isinstance(v, int) and not isinstance(v, bool) for v in c["skills"].values()):
            raise ValueError(f"--owned {path}: appraised skill levels must be integers")
        for key in ("armor_slots", "weapon_slots"):
            sl = c.get(key, [])
            if not isinstance(sl, list) or not all(isinstance(x, int) and not isinstance(x, bool) and 1 <= x <= 3
                                                   for x in sl):
                raise ValueError(f"--owned {path}: '{key}' must be a list of slot levels 1-3")
    t = data.tables
    known = {d["id"] for d in t.decorations}
    unknown = [d for d in doc["decorations"] if d not in known]
    if unknown:
        raise ValueError(f"--owned: unknown decoration id(s) {unknown[:5]}")
    keep = set(doc["decorations"])
    data.armor_decos[:] = [d for d in data.armor_decos if d["id"] in keep]
    data.weapon_decos[:] = [d for d in data.weapon_decos if d["id"] in keep]
    by_id = {c["id"]: c for c in t.talismans}
    pieces, seen = [], set()
    for tid in fixed:
        if tid not in by_id:
            raise ValueError(f"--owned: unknown talisman id {tid!r}")
        c = by_id[tid]
        pieces.append(Piece(c["name"], 5, (), dict(c["skills"]), 0, id=c["id"]))
    for c in appraised:
        unknown = [s for s in c["skills"] if s not in t.skill_names]
        if unknown:
            raise ValueError(f"--owned: unknown skill id(s) {unknown}")
        key = (tuple(sorted(c["skills"].items())), tuple(sorted(c.get("armor_slots", []))),
               tuple(sorted(c.get("weapon_slots", []))))
        if key in seen:
            continue
        seen.add(key)
        pieces.append(charm_piece({t.skill_names[s]: lv for s, lv in c["skills"].items()},
                                  c.get("armor_slots", []), c.get("weapon_slots", []), data))
    return pieces, {p.id or p.name for p in pieces}


def charm_piece(skills: dict[str, int], armor_slots: list[int], weapon_slots: list[int], data: Data) -> Piece:
    """An appraised talisman as a piece, named by its skills and slots.

    Args:
        skills: Skill name in the display language -> level.
        armor_slots: Armor slot levels; zeros are ignored.
        weapon_slots: Weapon slot levels; zeros are ignored.
        data: Loaded data, for the label.
    """
    armor = tuple(sorted((x for x in armor_slots if x > 0), reverse=True))
    weapon = tuple(sorted((x for x in weapon_slots if x > 0), reverse=True))
    label = " ".join(f"{k}{v}" for k, v in skills.items())
    slot_text = "".join(f"W{x}" for x in weapon) + "".join(str(x) for x in armor)
    name = data.ui["paren"].format(data.ui["appraised"], label + (" " + slot_text if slot_text else ""))
    return Piece(name, 5, armor, skills, 0, weapon, True)


@dataclass
class Problem:
    """A solved-for request."""

    skills: dict[str, int]            # target skill -> level
    sets: dict[str, int]              # series/group name -> pieces needed
    weapon_slots: tuple[int, ...]
    weapon_sets: dict[str, int] = field(default_factory=dict)  # weapon's series/group -> 1
    min_resist: dict[int, int] = field(default_factory=dict)   # resistance index -> minimum total
    weapon_skills: dict[str, int] = field(default_factory=dict)  # the weapon's own skills


def parse_request(text: str, data: Data) -> tuple[dict[str, int], dict[str, int], list[str]]:
    """Parse ``'name:lv,bonus'`` into skill targets, set-piece targets and the bonus names.

    Args:
        text: The request, such as ``'砲術:3,黑蝕一體Ⅰ'``; names may be in any language.
        data: Loaded data.

    Returns:
        Skill name -> level, series/group name -> pieces needed, and the bonus names in request order.

    Raises:
        ValueError: On an unknown name or a bad level.
    """
    skills: dict[str, int] = {}
    sets: dict[str, int] = {}
    bonuses: list[str] = []
    for item in filter(None, (s.strip() for s in text.split(","))):
        name, sep, lv = item.rpartition(":")
        if not sep:
            name, lv = item, ""
        name = data.tables.name(name)
        if name in data.bonus:
            set_name, pieces = data.bonus[name]
            sets[set_name] = max(sets.get(set_name, 0), pieces)
            bonuses.append(name)
            continue
        if name not in data.max_level:
            raise ValueError(f"unknown skill {name!r}")
        if not lv.isdigit() or not 1 <= int(lv) <= data.max_level[name]:
            raise ValueError(f"{name} needs a level 1..{data.max_level[name]}, got {lv!r}")
        skills[name] = int(lv)
    return skills, sets, bonuses


class Solver:
    """Depth-first search over parts with pruning and a decoration check."""

    def __init__(self, data: Data, prob: Problem, extra_charms: list[Piece],
                 owned: set[str] | None = None, exclude: list[re.Pattern] | None = None,
                 only: set[tuple[str, bool]] | None = None) -> None:
        """Prepare the candidates.

        Args:
            data: Loaded data.
            prob: The request.
            extra_charms: Talismans to add: appraised ones, and owned fixed ones (these obey ``exclude``);
                an owned fixed talisman whose id the table of fixed talismans already holds adds no second candidate.
            owned: Keys of the talismans the player owns: a fixed talisman by its game id, an appraised one
                by its piece name. The table of fixed talismans always takes part; of two talismans equal on
                every pruning axis the owned one is kept, and ``owned_key`` orders results by it.
            exclude: Name patterns of armor pieces and fixed talismans the
                player does not have yet (for example ``γ$`` or ``\\+$``);
                appraised talismans from ``extra_charms`` are never excluded.
            only: ``(game id, limit_break)`` of the armor pieces and fixed talismans to keep (``--reach``);
                None keeps all. Appraised talismans are never filtered.
        """
        self.data, self.prob = data, prob
        self.owned = owned or set()
        self.targets = list(prob.skills)
        # Resistance skills a --min-resist floor may need on top of the targets.
        self.res_skills = [data.tables.resist_skills[e] for e in prob.min_resist]
        # Cheapest decoration per target or resistance skill: (deco, levels it gives).
        self.armor_deco = self._cheapest(data.armor_decos)
        self.armor_deco_skills = {d["name"]: d["skills"] for d in data.armor_decos}
        # Weapon decorations that give a target skill, most target levels first,
        # so the search prefers one 超心珠Ⅲ【3】 over 超心珠【1】 + 超心珠Ⅱ【2】.
        self.weapon_cands = sorted(
            (d for d in data.weapon_decos if any(k in prob.skills for k in d["skills"])),
            key=lambda d: (-sum(v for k, v in d["skills"].items() if k in prob.skills), d["slot"]))
        self.cost = {s: (self.armor_deco[s]["slot"] / self.armor_deco[s]["skills"][s])
                     for s in self.armor_deco if s in prob.skills}
        def kept(p: Piece) -> bool:
            if only is not None and p.id and (p.id, p.limit_break) not in only:
                return False
            return not any(rx.search(n) for rx in exclude or [] for n in data.tables.all_names(p.name))

        # Owned fixed talismans (carrying an id) come in through extra_charms and obey --exclude too.
        pieces = [p for p in data.pieces if kept(p)]
        table_ids = {p.id for p in data.pieces if p.part == 5 and p.id}
        pieces += [c for c in extra_charms if (not c.id or (c.id not in table_ids and kept(c)))]
        self.cands = [self._prune([p for p in pieces if p.part == part]) for part in range(6)]
        if not any(p.name == "—" for p in self.cands[5]):
            self.cands[5].append(Piece("—", 5, (), {}, 0))
            self.cands[5] = self._prune(self.cands[5])
        self.weapon_memo: dict[tuple, list | None] = {}

    def owned_key(self, p: Piece) -> bool:
        """Sort key: False for an owned talisman, so it comes first among equals."""
        return (p.id or p.name) not in self.owned

    def _cheapest(self, decos: list[dict]) -> dict[str, dict]:
        best: dict[str, dict] = {}
        for d in decos:
            if len(d["skills"]) != 1:
                continue
            (s, lv), = d["skills"].items()
            if (s in self.prob.skills or s in self.res_skills) and s not in self.data.weapon_skill:
                cur = best.get(s)
                if cur is None or (d["slot"] / lv, d["slot"]) < (cur["slot"] / cur["skills"][s], cur["slot"]):
                    best[s] = d
        return best

    def _vector(self, p: Piece) -> tuple:
        pts = tuple(min(p.skills.get(s, 0), self.prob.skills[s]) for s in self.targets)
        sets = tuple(p.skills.get(n, 0) for n in self.prob.sets)
        # Resistance and resistance-skill points count only under a --min-resist floor.
        res = tuple(p.resist[e] for e in self.prob.min_resist) + tuple(p.skills.get(s, 0) for s in self.res_skills)
        return pts, sets, p.slots, p.weapon_slots, p.defense, res

    @staticmethod
    def _slots_ge(a: tuple, b: tuple) -> bool:
        a, b = list(a) + [0] * 3, list(b) + [0] * 3
        return all(x >= y for x, y in zip(a[:3], b[:3]))

    def _prune(self, pieces: list[Piece]) -> list[Piece]:
        """Drop pieces another piece of the part beats or equals on every axis."""
        vecs = [(p, self._vector(p)) for p in pieces]
        vecs.sort(key=lambda pv: (-sum(pv[1][0]) - sum(pv[1][1]), -sum(pv[1][2]), -pv[1][4], self.owned_key(pv[0])))
        kept: list[tuple[Piece, tuple]] = []
        for p, v in vecs:
            dominated = False
            for q, w in kept:
                if (all(x >= y for x, y in zip(w[0], v[0])) and all(x >= y for x, y in zip(w[1], v[1]))
                        and self._slots_ge(w[2], v[2]) and self._slots_ge(w[3], v[3]) and w[4] >= v[4]
                        and all(x >= y for x, y in zip(w[5], v[5]))):
                    dominated = True
                    break
            if not dominated:
                kept.append((p, v))
        return [p for p, _ in kept]

    # --- decoration checks -------------------------------------------------

    def _armor_assign(self, need: dict[str, int], slots: list[tuple[int, int, int]]) -> list | None:
        """Place armor decorations; return [(slot ref, deco name)] or None.

        Args:
            need: Armor-skill levels still missing.
            slots: (size, piece index, slot index) of every armor slot.
        """
        items: list[tuple[int, str]] = []
        for s, k in need.items():
            if k <= 0:
                continue
            d = self.armor_deco.get(s)
            if d is None:
                return None
            items += [(d["slot"], d["name"])] * math.ceil(k / d["skills"][s])
        if len(items) > len(slots):
            return None
        items.sort(reverse=True)
        order = sorted(slots, reverse=True)
        if any(size > order[i][0] for i, (size, _) in enumerate(items)):
            return None
        # Largest decoration first, each into the smallest slot it fits, so no level is wasted.
        free, out = list(order), []
        for size, name in items:
            slot = min((s for s in free if s[0] >= size), key=lambda s: s[0])
            free.remove(slot)
            out.append((slot, name))
        return out

    def _weapon_assign(self, need: tuple, slots: tuple[int, ...]) -> list | None:
        """Choose weapon decorations, one per slot, covering ``need``; memoized."""
        key = (need, slots)
        if key in self.weapon_memo:
            return self.weapon_memo[key]
        result = self._weapon_dfs(dict(need), list(slots), [])
        self.weapon_memo[key] = result
        return result

    def _weapon_dfs(self, need: dict[str, int], slots: list[int], chosen: list) -> list | None:
        if all(v <= 0 for v in need.values()):
            return chosen + [None] * len(slots)
        if not slots:
            return None
        size, rest = slots[0], slots[1:]
        for d in self.weapon_cands:
            if d["slot"] > size or not any(need.get(k, 0) > 0 for k in d["skills"]):
                continue
            nxt = dict(need)
            for k, v in d["skills"].items():
                if k in nxt:
                    nxt[k] -= v
            got = self._weapon_dfs(nxt, rest, chosen + [d["name"]])
            if got is not None:
                return got
        return self._weapon_dfs(need, rest, chosen + [None])

    # --- search -------------------------------------------------------------

    def solve(self, limit: int, time_limit: float) -> list[dict]:
        """Search for sets that meet the targets.

        Args:
            limit: The most sets to return.
            time_limit: Seconds after which the search stops.

        Returns:
            Up to ``limit`` raw sets in the search order: best defense (armor plus resistance-skill
            defense) first, then free slot levels, then an owned talisman. The caller fills, scores and
            re-ranks them.
        """
        prob = self.prob
        order = sorted(range(6), key=lambda i: len(self.cands[i]))
        # Optimistic per-part maxima for pruning.
        max_val = {}
        max_pts = {}
        max_set = {}
        for i in range(6):
            max_val[i] = max((sum(p.slots) + sum(min(p.skills.get(s, 0), prob.skills[s]) * self.cost.get(s, 0)
                                                 for s in self.targets)) for p in self.cands[i])
            max_pts[i] = {s: max(p.skills.get(s, 0) for p in self.cands[i]) for s in self.targets}
            max_set[i] = {n: max(p.skills.get(n, 0) for p in self.cands[i]) for n in prob.sets}
        suffix_val = [0.0] * 7
        suffix_pts = [dict.fromkeys(self.targets, 0) for _ in range(7)]
        suffix_set = [dict.fromkeys(prob.sets, 0) for _ in range(7)]
        for k in range(5, -1, -1):
            i = order[k]
            suffix_val[k] = suffix_val[k + 1] + max_val[i]
            suffix_pts[k] = {s: suffix_pts[k + 1][s] + max_pts[i][s] for s in self.targets}
            suffix_set[k] = {n: suffix_set[k + 1][n] + max_set[i][n] for n in prob.sets}

        found: list[dict] = []
        deadline = time.monotonic() + time_limit
        chosen: list[Piece | None] = [None] * 6

        def deficit_cost(pts: dict[str, int]) -> float:
            return sum(max(0, prob.skills[s] - pts[s]) * self.cost[s] for s in self.cost)

        def dfs(k: int, pts: dict[str, int], sets: dict[str, int], slot_sum: int) -> None:
            if time.monotonic() > deadline:
                return
            # Prune: sets, skills without armor decorations, and slot value.
            for n, need in prob.sets.items():
                if sets[n] + suffix_set[k][n] < need:
                    return
            for s in self.targets:
                if s not in self.cost and s not in self.data.weapon_skill and pts[s] + suffix_pts[k][s] < prob.skills[s]:
                    return
            if deficit_cost(pts) > slot_sum + suffix_val[k] + 1e-9:
                return
            if k == 6:
                self._finish(chosen, pts, found)
                return
            part = order[k]
            for p in self.cands[part]:
                chosen[part] = p
                npts = {s: pts[s] + p.skills.get(s, 0) for s in self.targets}
                nsets = {n: sets[n] + p.skills.get(n, 0) for n in prob.sets}
                dfs(k + 1, npts, nsets, slot_sum + sum(p.slots))
            chosen[part] = None

        start_sets = {n: prob.weapon_sets.get(n, 0) for n in prob.sets}
        dfs(0, {s: prob.weapon_skills.get(s, 0) for s in self.targets}, start_sets, 0)
        found.sort(key=lambda r: (-(r["defense"] + r["skill_defense"]), -r["free_slot_levels"],
                                  self.owned_key(r["pieces"][5])))
        self.timed_out = time.monotonic() > deadline
        return found[:limit]

    def _finish(self, chosen: list[Piece], pts: dict[str, int], found: list[dict]) -> None:
        prob = self.prob
        defense = sum(p.defense for p in chosen)
        defense_base = sum(p.defense_base for p in chosen)
        talisman = chosen[5]
        w_need = tuple(sorted((s, prob.skills[s] - pts[s]) for s in self.targets
                              if s in self.data.weapon_skill and prob.skills[s] > pts[s]))
        # The weapon's slots first, the talisman's weapon slots last, as ``describe`` reads the rows.
        w_slots = tuple(sorted(prob.weapon_slots, reverse=True)) + tuple(sorted(talisman.weapon_slots, reverse=True))
        weapon = self._weapon_assign(w_need, w_slots) if w_need else [None] * len(w_slots)
        if weapon is None:
            return
        a_need = {s: prob.skills[s] - pts[s] for s in self.targets if s not in self.data.weapon_skill}
        resist = [sum(p.resist[e] for p in chosen) for e in range(5)]
        for e, floor in prob.min_resist.items():
            # Lowest resistance-skill level that lifts the armor's total to the floor.
            skill = self.data.tables.resist_skills[e]
            level = next((lv for lv in range(self.data.max_level.get(skill, 0) + 1)
                          if resist[e] + self.data.tables.resist_bonus(e, lv)[0] >= floor), None)
            if level is None:
                return
            have = sum(p.skills.get(skill, 0) for p in chosen)
            a_need[skill] = max(a_need.get(skill, 0), max(level, prob.skills.get(skill, 0)) - have)
        slots = [(size, i, j) for i, p in enumerate(chosen) for j, size in enumerate(p.slots)]
        armor = self._armor_assign(a_need, slots)
        if armor is None:
            return
        used = {(i, j) for (_, i, j), _ in armor}
        free = sum(size for size, i, j in slots if (i, j) not in used)
        # Lv3 resistance skills add defense: levels come from the pieces and the placed armor decorations.
        levels = dict(prob.weapon_skills)
        for p in chosen:
            for k, v in p.skills.items():
                levels[k] = levels.get(k, 0) + v
        for _, name in armor:
            for k, v in self.armor_deco_skills[name].items():
                levels[k] = levels.get(k, 0) + v
        skill_defense = sum(
            self.data.tables.resist_bonus(e, min(levels.get(sk, 0), self.data.max_level.get(sk, 0)))[1]
            for e, sk in enumerate(self.data.tables.resist_skills))
        found.append({"pieces": list(chosen), "weapon_decos": list(zip(w_slots, weapon)),
                      "armor_decos": armor, "defense": defense, "defense_base": defense_base,
                      "skill_defense": skill_defense, "free_slot_levels": free, "armor_resist": resist})


def single_decos(decos: list[dict]) -> dict[str, dict]:
    """Return {skill: the smallest single-skill decoration giving it}."""
    best: dict[str, dict] = {}
    for d in decos:
        if len(d["skills"]) == 1:
            (s, _), = d["skills"].items()
            if s not in best or d["slot"] < best[s]["slot"]:
                best[s] = d
    return best


def fill_free_slots(data: Data, fill: list[tuple[str, int]], totals: dict[str, int],
                    armor_free: list[tuple[int, int, int]], weapon_free: list[tuple[int, int]],
                    per_piece: dict[int, list[str]], w_rows: list) -> tuple[set[str], int]:
    """Place recommended decorations in the free slots, in ``fill`` priority order.

    The first pass only uses slots whose level equals the decoration's, so a
    level-1 decoration never takes a level-2 slot a later level-2 decoration
    needs; the second pass uses any slot that fits, smallest first.

    Args:
        data: Loaded data.
        fill: (skill, level cap) in priority order.
        totals: Skill levels so far; updated in place.
        armor_free: Free armor slots as (size, piece index, slot index); consumed.
        weapon_free: Free weapon slots as (size, index into ``w_rows``); consumed.
        per_piece: Decoration names per piece index; appended to.
        w_rows: (size, decoration name or None) per weapon slot; updated in place.

    Returns:
        The skills the fill raised, and the free armor slot levels left.
    """
    armor_best, weapon_best = single_decos(data.armor_decos), single_decos(data.weapon_decos)
    raised: set[str] = set()
    for exact in (True, False):
        for skill, cap in fill:
            cap = min(cap, data.max_level.get(skill, cap))
            is_weapon = skill in data.weapon_skill
            deco = (weapon_best if is_weapon else armor_best).get(skill)
            if deco is None:
                continue
            pool = weapon_free if is_weapon else armor_free
            while totals.get(skill, 0) < cap:
                fits = sorted((s for s in pool if (s[0] == deco["slot"] if exact else s[0] >= deco["slot"])),
                              key=lambda s: s[0])
                if not fits:
                    break
                slot = fits[0]
                pool.remove(slot)
                name = deco["name"] + data.ui["fill_mark"]
                if is_weapon:
                    w_rows[slot[1]] = (w_rows[slot[1]][0], name)
                else:
                    per_piece[slot[1]].append(name)
                totals[skill] = totals.get(skill, 0) + deco["skills"][skill]
                raised.add(skill)
    return raised, sum(s[0] for s in armor_free)


def upgrade_weapon_slots(data: Data, fill: list[tuple[str, int]], totals: dict[str, int],
                         w_rows: list) -> set[str]:
    """Fill every weapon slot with a decoration of the slot's own level.

    A level-2 decoration in a level-3 slot wastes a level: a level-3
    decoration that gives at least the same skills plus one more replaces it.
    An empty slot gets the largest decoration that fits. The extra skill is
    chosen by the fill list's order, then 匠, 攻擊 and 看破, and only while it
    is below its maximum level.

    Args:
        data: Loaded data.
        fill: (skill, level cap) in priority order.
        totals: Skill levels so far; updated in place.
        w_rows: (size, decoration name or None) per weapon slot; updated in place.

    Returns:
        The skills the swaps raised.
    """
    lookup = {d["name"]: d for d in data.weapon_decos}
    order = [s for s, _ in fill] + [s for s in data.tables.weapon_extra if s not in dict(fill)]
    raised: set[str] = set()
    for k, (size, name) in enumerate(w_rows):
        base = lookup.get((name or "").replace(data.ui["fill_mark"], "")) if name else {"slot": 0, "skills": {}}
        if base is None or base["slot"] >= size:
            continue
        best, best_key = None, (len(order), 0)
        for d in data.weapon_decos:
            if not base["slot"] < d["slot"] <= size:
                continue
            if any(d["skills"].get(s, 0) < v for s, v in base["skills"].items()):
                continue
            extra = [s for s in d["skills"] if s not in base["skills"]
                     and s in order and totals.get(s, 0) < data.max_level.get(s, 0)]
            key = (min((order.index(s) for s in extra), default=len(order)), -d["slot"])
            if key < best_key:
                best, best_key = d, key
        if best is None:
            continue
        w_rows[k] = (size, best["name"] + data.ui["fill_mark"])
        for s, v in best["skills"].items():
            gain = v - base["skills"].get(s, 0)
            if gain > 0:
                totals[s] = min(totals.get(s, 0) + gain, data.max_level.get(s, totals.get(s, 0) + gain))
                raised.add(s)
    return raised


def describe(data: Data, prob: Problem, r: dict, weapon_name: str, fill: list[tuple[str, int]],
             upgrade: bool = True) -> dict:
    """Turn a raw solution into per-part rows, skill totals and active set bonuses.

    With ``fill``, free slots get recommended decorations first (marked （補）).
    With ``upgrade``, weapon slots are filled to their own level; a recorded set
    passes False so its decorations stay as the player placed them.
    """
    pieces: list[Piece] = r["pieces"]
    per_piece: dict[int, list[str]] = {i: [] for i in range(6)}
    for (_, i, _), name in r["armor_decos"]:
        per_piece[i].append(name)
    totals: dict[str, int] = dict(prob.weapon_skills)
    set_count: dict[str, int] = dict(prob.weapon_sets)
    for p in pieces:
        for k, v in p.skills.items():
            if k in data.set_names:
                set_count[k] = set_count.get(k, 0) + v
            else:
                totals[k] = totals.get(k, 0) + v
    deco_lookup = {d["name"]: d for d in data.armor_decos + data.weapon_decos}
    weapon_decos = [n for _, n in r["weapon_decos"] if n]
    talisman_w = len(pieces[5].weapon_slots)
    for n in [n for _, n in r["armor_decos"]] + weapon_decos:
        for k, v in deco_lookup[n]["skills"].items():
            totals[k] = totals.get(k, 0) + v
    totals = {k: min(v, data.max_level.get(k, v)) for k, v in totals.items()}
    bonuses = [(b, s, n) for b, (s, n) in data.bonus.items() if set_count.get(s, 0) >= n]
    w_rows = list(r["weapon_decos"])
    raised: set[str] = set()
    free_after = r["free_slot_levels"]
    if fill:
        used = {(i, j) for (_, i, j), _ in r["armor_decos"]}
        armor_free = [(size, i, j) for i, p in enumerate(pieces) for j, size in enumerate(p.slots)
                      if (i, j) not in used]
        weapon_free = [(size, k) for k, (size, name) in enumerate(w_rows) if name is None]
        raised, free_after = fill_free_slots(data, fill, totals, armor_free, weapon_free, per_piece, w_rows)
    if upgrade:
        raised |= upgrade_weapon_slots(data, fill, totals, w_rows)
    # Weapon decorations: the weapon's own slots first, the talisman's weapon slot last.
    own = [n or "—" for _, n in w_rows[: len(w_rows) - talisman_w]] if talisman_w else [n or "—" for _, n in w_rows]
    tal_w = [n or "—" for _, n in w_rows[len(w_rows) - talisman_w:]] if talisman_w else []
    rows = [{"part": "weapon", "name": weapon_name, "slots": list(prob.weapon_slots), "decorations": own,
             "skills": dict(prob.weapon_skills)}]
    for i, p in enumerate(pieces):
        decos = per_piece[i] + tal_w if i == 5 else per_piece[i]
        rows.append({"part": PARTS[i], "name": p.name, "id": p.id or None, "slots": list(p.slots),
                     "weapon_slots": list(p.weapon_slots), "decorations": decos, "skills": p.skills,
                     "defense": p.defense, "defense_base": p.defense_base})
    # Resistance skills add resistance, and at Lv3 also defense (the game's skill values).
    res_levels = [totals.get(data.tables.resist_skills[e], 0) for e in range(5)]
    resist = {data.ui["resist"][e]: r["armor_resist"][e] + data.tables.resist_bonus(e, res_levels[e])[0] for e in range(5)}
    skill_defense = sum(data.tables.resist_bonus(e, res_levels[e])[1] for e in range(5))
    return {"rows": rows, "defense": r["defense"] + skill_defense, "defense_base": r["defense_base"] + skill_defense,
            "skill_defense": skill_defense, "free_slot_levels": r["free_slot_levels"],
            "free_after_fill": free_after, "filled_skills": sorted(raised), "resist": resist,
            # Requested skills in request order, then the extra ones.
            "skills": dict(sorted(totals.items(), key=lambda kv: (
                list(prob.skills).index(kv[0]) if kv[0] in prob.skills else len(prob.skills), kv[0]))),
            "set_bonuses": [{"name": b, "set": s, "pieces": n, "count": set_count[s]} for b, s, n in bonuses]}


def place_weapon_decos(data: Data, need: dict[str, int], slots: list[int]) -> list[str | None]:
    """Choose one weapon decoration (or none) per slot to cover as many of ``need`` levels as possible.

    The search is exhaustive over the decorations that give a needed skill; ties go to the choice that
    spends the smaller slots.

    Args:
        data: Loaded data (its weapon decorations are already limited to the owned ones).
        need: Skill -> levels still missing.
        slots: The weapon's slot levels.

    Returns:
        A decoration name or None per slot, in the order of ``slots``.
    """
    cands = [d for d in data.weapon_decos if any(need.get(k, 0) > 0 for k in d["skills"])]
    best, best_key = [None] * len(slots), (0, 0)
    if not cands or not slots:
        return best
    options = [[None] + [d for d in cands if d["slot"] <= size] for size in slots]
    for combo in itertools.product(*options):
        got: dict[str, int] = {}
        for d in combo:
            for k, v in (d["skills"].items() if d else ()):
                got[k] = got.get(k, 0) + v
        met = sum(min(got.get(k, 0), n) for k, n in need.items() if n > 0)
        key = (-met, sum(d["slot"] for d in combo if d))
        if key < best_key:
            best, best_key = [d["name"] if d else None for d in combo], key
    return best


def describe_extra(data: Data, prob: Problem, first: dict, weapon: dict, weapon_name: str,
                   fill: list[tuple[str, int]]) -> dict:
    """Place a later weapon on the armor and talisman of ``first`` and describe it.

    The armor pieces, their decorations (fill marks included), the talisman and its weapon-slot
    decorations stay as ``first`` has them; only the weapon's own slots get decorations, chosen to
    reach the target skills the rest leaves unmet, then the ``fill`` and the weapon-slot upgrade as
    ``describe`` does for the first weapon.

    Args:
        data: Loaded data.
        prob: The request (the first weapon's problem; its targets are the targets).
        first: The first weapon's set from ``describe``.
        weapon: The later weapon's game row.
        weapon_name: Its display name.
        fill: (skill, level cap) in priority order.

    Returns:
        ``name``, ``rows`` (the weapon row), ``skills``, ``set_bonuses``, ``filled_skills``, and ``unmet``
        (target skill -> [have, want]) for each target the weapon leaves short.
    """
    mark = data.ui["fill_mark"]
    deco_lookup = {d["name"]: d for d in data.armor_decos + data.weapon_decos}
    slots = sorted((x for x in weapon["slots"] if x), reverse=True)
    own_skills = dict(weapon["skills"])
    totals: dict[str, int] = dict(own_skills)
    set_count: dict[str, int] = {}
    marked: set[str] = set()
    for r in first["rows"][1:]:
        for k, v in r["skills"].items():
            if k in data.set_names:
                set_count[k] = set_count.get(k, 0) + v
            else:
                totals[k] = totals.get(k, 0) + v
        for n in r["decorations"]:
            if n == "—":
                continue
            for k, v in deco_lookup[n.replace(mark, "")]["skills"].items():
                totals[k] = totals.get(k, 0) + v
                if n.endswith(mark):
                    marked.add(k)
    need = {k: v - min(totals.get(k, 0), data.max_level.get(k, v)) for k, v in prob.skills.items()}
    chosen = place_weapon_decos(data, need, slots)
    w_rows = list(zip(slots, chosen))
    lookup = {d["name"]: d for d in data.weapon_decos}
    for n in chosen:
        for k, v in (lookup[n]["skills"].items() if n else ()):
            totals[k] = totals.get(k, 0) + v
    totals = {k: min(v, data.max_level.get(k, v)) for k, v in totals.items()}
    raised: set[str] = set()
    if fill:
        free = [(size, k) for k, (size, n) in enumerate(w_rows) if n is None]
        raised, _ = fill_free_slots(data, fill, totals, [], free, {}, w_rows)
    raised |= upgrade_weapon_slots(data, fill, totals, w_rows)
    row = {"part": "weapon", "name": weapon_name, "slots": slots, "decorations": [n or "—" for _, n in w_rows],
           "skills": own_skills}
    bonuses = [{"name": b, "set": g, "pieces": n, "count": set_count[g]}
               for b, (g, n) in data.bonus.items() if set_count.get(g, 0) >= n]
    order = list(prob.skills)
    return {"name": weapon_name, "rows": [row],
            "skills": dict(sorted(totals.items(), key=lambda kv: (
                order.index(kv[0]) if kv[0] in order else len(order), kv[0]))),
            "set_bonuses": bonuses, "filled_skills": sorted(raised | marked),
            "unmet": {k: [totals.get(k, 0), v] for k, v in prob.skills.items() if totals.get(k, 0) < v}}


def score_set(s: dict, prob: Problem, fill: list[tuple[str, int]], fill_bonus: dict[str, tuple[str, int]]) -> int:
    """Score one described set by how far it ends above its targets in the ``--fill`` list.

    Args:
        s: One set from ``describe``.
        prob: The problem, for the targets and the pieces each set already requires.
        fill: (skill, level cap) pairs.
        fill_bonus: Listed bonus name -> (series or group name, pieces of that tier).

    Returns:
        One point per fill skill level above its target (up to the cap), plus for each listed bonus the
        pieces of the highest active tier of its set up to the listed tier, minus the pieces the targets
        require of that set (never below 0).
    """
    points = sum(max(0, min(s["skills"].get(k, 0), cap) - prob.skills.get(k, 0)) for k, cap in dict(fill).items())
    for set_name, pieces in fill_bonus.values():
        active = [b["pieces"] for b in s["set_bonuses"] if b["set"] == set_name and b["pieces"] <= pieces]
        if active:
            points += max(0, max(active) - prob.sets.get(set_name, 0))
    return points


def pick_distinct(results: list[dict], top: int, distinct: int) -> list[dict]:
    """Take the best sets that differ from every kept set in at least ``distinct`` parts."""
    kept: list[dict] = []
    for r in results:
        names = [p.name for p in r["pieces"]]
        if all(sum(a != b for a, b in zip(names, [p.name for p in k["pieces"]])) >= distinct for k in kept):
            kept.append(r)
        if len(kept) == top:
            break
    return kept


# --artian bonus words in any shipped language -> production bonus id in data/artian.json.
ARTIAN_PICK = {"攻擊": "1", "攻撃": "1", "attack": "1", "會心": "2", "会心": "2", "affinity": "2"}
ARTIAN_ELEMENT_BONUS = "3"  # 屬性增強: added when all three parts share one element or status


def parse_artian(spec: str, weapon_type: str, t: gamedata.Tables) -> list[tuple[str, str]]:
    """Parse ``--artian`` into (performance key, production bonus id) per part.

    Args:
        spec: The three parts in the weapon type's part order, as ``'火:攻擊,攻擊,會心'`` (one
            performance type for all) or ``'火:攻擊,火:攻擊,龍:會心'`` (one per part). A type is an
            element or status, or 無 for none, in any shipped language.
        weapon_type: Weapon type key (``chargeaxe``).
        t: The tables.

    Returns:
        Three (performance, bonus id) pairs.

    Raises:
        ValueError: On a malformed ``spec`` or an unknown weapon type.
    """
    art = t.artian
    if weapon_type not in art["weapon_types"]:
        raise ValueError("--artian needs a game Artian weapon named with --weapon")
    part_names = [t.artian_names["parts"][p] for p in art["weapon_types"][weapon_type]["parts"]]
    picks: list[tuple[str, str]] = []
    performance = ""
    for token in (s.strip() for s in spec.split(",")):
        perf, sep, bonus = token.rpartition(":")
        if sep:
            text = perf.strip()
            performance = t.artian_inputs.get(text) or t.artian_inputs.get(text.lower()) or (
                "none" if text.lower() in ("無", "無屬性", "none", "raw") else "")
        bonus_id = ARTIAN_PICK.get(bonus.strip().lower()) or ARTIAN_PICK.get(bonus.strip())
        if performance not in art["performances"] or not bonus_id:
            raise ValueError(f"--artian must look like '火:攻擊,攻擊,會心' (types: 無 or an element or status), got {spec!r}")
        picks.append((performance, bonus_id))
    if len(picks) != 3:
        raise ValueError(f"--artian needs three parts ({'・'.join(part_names)}), got {spec!r}")
    return picks


def artian_rows(picks: list[tuple[str, str | None]], weapon_type: str, restore: str, surge: str,
                series: str | None, group: str | None, t: gamedata.Tables,
                rolled: bool = False) -> list[tuple[str, str]]:
    """Build the 武器製作 rows of an Artian or 巨戟 weapon from ``data/artian.json``.

    Args:
        picks: (performance key, production bonus id) per part in the weapon type's part order;
            a recorded weapon may leave a bonus None when it is not known.
        weapon_type: Weapon type key (``chargeaxe``); it picks the parts and the bonus values.
        restore: The 復原加成 text: a target, or a recorded weapon's bonuses.
        surge: The 巨戟 激化 type label, empty for a plain Artian weapon.
        series: The 巨戟 weapon's series skill (to reroll for, or rolled).
        group: The 巨戟 weapon's group skill (to reroll for, or rolled).
        t: The tables.
        rolled: True for a recorded weapon: the skills and 復原加成 are what it has, not targets.

    Returns:
        (item, value) rows in display order, in the display language.
    """
    ui, names, art = t.ui, t.artian_names, t.artian
    part_names = [names["parts"][p] for p in art["weapon_types"][weapon_type]["parts"]]
    colon = ": " if t.lang == "en" else "："
    plus = " + " if t.lang == "en" else "＋"
    rows = [(ui["artian_parts"], ui["sep"].join(
        f"{part}{colon}{names['performances'][perf]}" + (f"{plus}{names['bonuses'][b]}" if b else "")
        for part, (perf, b) in zip(part_names, picks)))]
    main = picks[0][0]
    phial = art["performances"][main]["chargeaxe_phial"] if weapon_type == "chargeaxe" else None
    paren = (lambda s: f" ({s})") if t.lang == "en" else (lambda s: f"（{s}）")
    rows.append((ui["artian_element"], names["performances"][main] + (paren(ui["phial"][phial]) if phial else "")))

    def value(bonus_id: str) -> int:
        return art["bonuses"][bonus_id]["values"]["artian"][weapon_type]

    bonus = []
    shared = {perf for perf, _ in picks}
    if len(shared) == 1 and art["performances"][main]["element"] and value(ARTIAN_ELEMENT_BONUS):
        bonus.append(f"{names['bonuses'][ARTIAN_ELEMENT_BONUS]} +{value(ARTIAN_ELEMENT_BONUS)}")
    for _, b in picks:
        if b:
            unit = "%" if art["bonuses"][b]["category"] == "affinity" else ""
            bonus.append(f"{names['bonuses'][b]} +{value(b)}{unit}")
    rows.append((ui["artian_production"], ui["sep"].join(bonus)))
    if surge:
        rows.append((ui["artian_surge"], surge))
        rows.append((ui["artian_rolled" if rolled else "artian_reroll"],
                     f"{ui['series']}{colon}{series or ui['any']}{ui['sep']}{ui['group']}{colon}{group or ui['any']}"))
    if restore:
        rows.append((ui["artian_restore_rolled" if rolled else "artian_restore"], restore))
    return rows


def restore_text(ids: list[str], weapon_type: str, surge: bool, t: gamedata.Tables) -> str:
    """The 復原加成 of a recorded weapon, as ``name +value×n`` in the game's numbers.

    Args:
        ids: Restoration bonus ids from ``data/artian.json``, in any order, repeats allowed.
        weapon_type: Weapon type key.
        surge: True for a 巨戟 weapon, whose bonus values differ.
        t: The tables.

    Returns:
        The bonuses joined with the display separator.
    """
    art, names = t.artian, t.artian_names["bonuses"]
    out = []
    for b in dict.fromkeys(ids):
        values = art["bonuses"][b]["values"]["surge" if surge else "artian"]
        unit = "%" if art["bonuses"][b]["category"] == "affinity" else ""
        count = ids.count(b)
        out.append(f"{names[b]} +{values.get(weapon_type, 0)}{unit}" + (f"×{count}" if count > 1 else ""))
    return t.ui["sep"].join(out)


def horn_rows(weapon: dict, t: gamedata.Tables) -> list[tuple[str, str]]:
    """The 狩獵笛旋律 rows of a game Hunting Horn: notes, melodies, special performance, echo bubble and wave.

    Args:
        weapon: The weapon row, with the ``horn`` block from ``data/weapons.json``.
        t: The tables.

    Returns:
        (item, value) rows in the display language; empty for a weapon without horn data.
    """
    horn = weapon.get("horn")
    if not horn:
        return []
    ui, names = t.ui, t.horn_names
    rows = [(ui["horn_notes"], ui["sep"].join(ui["notes"][str(n)] for n in horn["notes"])),
            (ui["horn_melodies"], ui["sep"].join(names["melodies"][m] for m in horn["melodies"])),
            (ui["horn_special"], names["melodies"][horn["special"]])]
    if horn.get("echo"):
        rows.append((ui["horn_echo"], names["horn_echoes"][horn["echo"]]))
    if horn.get("wave"):
        rows.append((ui["horn_wave"], names["horn_waves"][horn["wave"]]))
    return rows


def unread_warning(exc: Exception, ignored: str) -> None:
    """Print the ``warning:`` line for a save that cannot be read.

    Args:
        exc: The reason.
        ignored: The UI phrase saying ``--reach`` was ignored, or empty when ``--reach`` was not given.
    """
    print(f"warning: {exc}; no missing materials are shown" + (f"; {ignored}" if ignored else ""), file=sys.stderr)


def open_save(ignored: str = "") -> tuple | None:
    """The configured Steam save, after the account check; None when the build reads no save.

    Args:
        ignored: The UI phrase saying ``--reach`` was ignored, appended to the warning; empty without ``--reach``.

    Returns:
        ``reach.configured_save()``, or None for another platform, no settings, or a missing sync skill
        (which prints one ``warning:`` line).

    Raises:
        reach.AccountError: When the save folder and the account in the settings disagree.
    """
    try:
        return reach.configured_save()
    except reach.AccountError:
        raise
    except reach.ReachError as exc:
        unread_warning(exc, ignored)
        return None


def read_or_warn(root: Path, save: tuple, ignored: str = "") -> dict | None:
    """Read the save once into a snapshot; on a failure print one ``warning:`` line and return None.

    Args:
        root: Repository root.
        save: The result of ``open_save``.
        ignored: The UI phrase saying ``--reach`` was ignored, appended to the warning; empty without ``--reach``.

    Returns:
        The snapshot, or None when the save could not be read (the build goes on without the save).
    """
    try:
        return reach.read_snapshot(root, save)
    except reach.ReachError as exc:
        unread_warning(exc, ignored)
        return None


def attach_missing(sets: list[dict], weapon_id: str | None, data: Data, root: Path, snap: dict,
                   later_ids: list[str] | None = None) -> None:
    """Add ``missing`` to each set: the materials the item box lacks, one entry per row that lacks any.

    Rows go in the printed order (weapon, head to legs, talisman) and the box is drawn down row by row.
    A weapon without a game id (a custom name) and an appraised talisman add nothing. With ``later_ids``
    the later weapons follow the first one in that order, and each gets its own ``missing`` list in its
    ``weapons`` entry of the set.

    Args:
        sets: Sets from ``describe``; ``missing`` is added in place.
        weapon_id: The game id of the set's weapon, or None.
        data: Loaded data, for the item names.
        root: Repository root.
        snap: The ``savefile.snapshot`` of the save.
        later_ids: The game ids of the later weapons, in order, for a set with several weapons.
    """
    later_ids = later_ids or []
    names = data.tables.item_names
    for s in sets:
        rows: list[tuple[str, str] | None] = [("weapons", weapon_id) if weapon_id else None]
        rows += [("weapons", i) for i in later_ids]
        rows += [(("talismans" if r["part"] == "talisman" else "armor"), r["id"]) if r.get("id") else None
                 for r in s["rows"][1:]]
        shown = [s["rows"][0]] + [w["rows"][0] for w in s.get("weapons", [])] + s["rows"][1:]
        entries = [
            {"part": row["part"], "name": row["name"],
             "materials": [{"item": m["item"], "name": names.get(m["item"], m["item"]), "num": m["num"]}
                           for m in got["missing"]]} if got["missing"] else None
            for row, got in zip(shown, reach.shortfall(root, snap, rows))]
        n = len(later_ids)
        for w, entry in zip(s.get("weapons", []), entries[1:1 + n]):
            w["missing"] = [entry] if entry else []
        s["missing"] = [e for e in [entries[0]] + entries[1 + n:] if e]


def set_head(ui: dict, s: dict, n: int, total: int, titles: list[str] | None, show_score: bool = False) -> str:
    """The ``## `` heading text of one set: its defense, free slots and score, numbered or titled.

    Args:
        ui: UI strings.
        s: One set from ``describe``.
        n: The set's number, from 1.
        total: How many sets are printed.
        titles: One title per set for recorded sets, or None.
        show_score: Whether to add the set's score (a solve with a non-empty ``--fill`` list).

    Returns:
        The heading text, without the ``## `` prefix.
    """
    free = ui["free"].format(n=s["free_slot_levels"])
    if s["filled_skills"]:
        free += ui["free_after"].format(n=s["free_after_fill"])
    if show_score:
        free += ui["score"].format(n=s["score"])
    stats = {"base": s["defense_base"], "max": s["defense"], "free": free}
    if titles:
        return ui["set_named"].format(title=titles[n - 1], **stats)
    if total == 1:
        return ui["set_one"].format(**stats)
    return ui["set"].format(n=n, **stats)


def part_row(ui: dict, r: dict, label: str, weapon_note: str = "") -> str:
    """One Markdown row of the part table.

    Args:
        ui: UI strings.
        r: A row from ``describe``.
        label: The part cell.
        weapon_note: Text added to a weapon row's skill cell.

    Returns:
        The Markdown table row.
    """
    slots = "-".join(str(x) for x in r["slots"]) or "—"
    if r.get("weapon_slots"):
        slots = "-".join(f"W{x}" for x in r["weapon_slots"]) + (f" / {slots}" if r["slots"] else "")
    skills = ui["sep"].join(f"{k}{v}" for k, v in r["skills"].items())
    if r["part"] == "weapon":
        skills = ui["sep"].join(x for x in (skills, weapon_note) if x)
    defense = ui["paren"].format(r["defense_base"], r["defense"]) if r.get("defense") else "—"
    decos = ui["sep"].join(r["decorations"]) or "—"
    return f"| {label} | {r['name']} | {defense} | {slots} | {decos} | {skills or '—'} |"


def render(sets: list[dict], data: Data, prob: Problem,
           weapon_detail: list[tuple[str, str]] | None = None, weapon_note: str = "",
           horn_detail: list[tuple[str, str]] | None = None, titles: list[str] | None = None,
           show_score: bool = False) -> str:
    """Render the sets as Markdown in the display language.

    Args:
        sets: Sets from ``describe``.
        data: Loaded data, for the UI strings and effect texts.
        prob: The request.
        weapon_detail: ``(item, value)`` rows of an Artian weapon's crafting
            choices (element, production bonus, restoration bonus, ...),
            printed under each set's part table; empty for other weapons.
        weapon_note: Text added to the weapon row's skill cell: its series and
            group skills and the restoration bonuses to aim for.
        horn_detail: ``(item, value)`` rows of a Hunting Horn's melodies, from ``horn_rows``.
        show_score: Whether each heading adds the set's score.
        titles: One heading per set in place of the numbered one, for recorded
            sets. Without titles a lone set is headed by its defense and free
            slots alone, and several sets are numbered.

    Returns:
        Markdown: per set a part table, the weapon crafting table and the horn
        melody table when given, the activated skills, then the set bonuses.
    """
    ui, effects = data.ui, data.tables.effects
    floor = {data.tables.resist_skills[e] for e in prob.min_resist}
    out = []
    for n, s in enumerate(sets, 1):
        out.append("## " + set_head(ui, s, n, len(sets), titles, show_score) + "\n")
        out.append(ui["resist_line"].format(values=ui["sep"].join(f"{k} {v}" for k, v in s["resist"].items())) + "\n")
        out.append(ui["table"])
        out.append("|---|---|---|---|---|---|")
        for r in s["rows"]:
            out.append(part_row(ui, r, ui["parts"][r["part"]], weapon_note))
        if weapon_detail:
            out.append(f"\n**{ui['crafting']}**\n")
            out.append(f"| {ui['item']} | {ui['value']} |")
            out.append("|---|---|")
            out.extend(f"| {k} | {v} |" for k, v in weapon_detail)
        if horn_detail:
            out.append(f"\n**{ui['horn']}**\n")
            out.append(f"| {ui['item']} | {ui['value']} |")
            out.append("|---|---|")
            out.extend(f"| {k} | {v} |" for k, v in horn_detail)
        out.append(f"\n**{ui['skills']}**\n")
        out.append(f"| {ui['skill']} | {ui['level']} | {ui['effect']} |")
        out.append("|---|---|---|")
        for k, v in s["skills"].items():
            eff = effects["skills"].get(k, {}).get(str(v), ui["no_effect"])
            mark = ui["filled"] if k in s["filled_skills"] else (
                "" if k in prob.skills or k in prob.weapon_skills else (ui["floor"] if k in floor else ui["extra"]))
            out.append(f"| {k}{mark} | Lv{v} | {eff} |")
        out.append(f"\n**{ui['bonuses']}**\n")
        out.append(f"| {ui['skill']} | {ui['source']} | {ui['pieces']} | {ui['effect']} |")
        out.append("|---|---|---|---|")
        for b in s["set_bonuses"]:
            eff = effects["bonuses"].get(b["name"], ui["no_effect"])
            out.append(f"| {b['name']} | {b['set']} | {b['count']}/{b['pieces']} | {eff} |")
        if s.get("missing"):
            out.append(f"\n**{ui['missing']}**\n")
            for m in s["missing"]:
                items = ui["sep"].join(ui["missing_item"].format(name=i["name"], num=i["num"]) for i in m["materials"])
                out.append("- " + ui["missing_row"].format(part=ui["parts"][m["part"]], name=m["name"], items=items))
        out.append("")
    return "\n".join(out)


def pairs(rows: list[dict]) -> list[tuple[str, str]]:
    """Turn the ``{"item", "value"}`` objects of the JSON output into tuples.

    Args:
        rows: Objects with ``item`` and ``value`` keys.

    Returns:
        The ``(item, value)`` tuples, in order.
    """
    return [(r["item"], r["value"]) for r in rows]


def render_multi(sets: list[dict], data: Data, prob: Problem, weapon_detail: list[tuple[str, str]] | None = None,
                 weapon_note: str = "", horn_detail: list[tuple[str, str]] | None = None,
                 titles: list[str] | None = None, extras: list[list[str]] | None = None,
                 set_lines: list[str] | None = None, show_score: bool = False) -> str:
    """Render sets whose ``weapons`` list holds later weapons beside the first one, as one set each.

    The layout is ``render``'s, with every weapon in the one part table (主武器 first, 副武器 after), a
    crafting table under it for each weapon that has one, one melody table with a column per horn, skills
    and set bonuses printed once when every weapon has the same row and per weapon (named in parentheses)
    otherwise, the missing materials of the armor once and of each weapon on its own line, and a warning
    line for each later weapon that misses a target.

    Args:
        sets: Sets from ``describe``, each with ``weapons`` (``describe_extra`` results with ``horn``,
            ``weapon_detail`` and, on Steam, ``missing`` added; the last two as ``{"item", "value"}`` lists).
        data: Loaded data, for the UI strings and effect texts.
        prob: The request.
        weapon_detail: ``(item, value)`` crafting rows of the first weapon.
        weapon_note: Text added to the first weapon row's skill cell.
        show_score: Whether each heading adds the set's score.
        horn_detail: ``(item, value)`` melody rows of the first weapon, empty when it is no horn.
        titles: One heading per set in place of the numbered one, for recorded sets.
        extras: For recorded sets: per weapon in order (the first, then ``weapons``), the Markdown lines (its
            note and warnings) printed under the weapon's name before the resistance line.
        set_lines: For recorded sets: Markdown lines that belong to the whole set (the warnings every weapon
            shares), printed under the heading before the weapons' own lines.

    Returns:
        Markdown: per set one heading, the part table, then crafting, melody, skill, set bonus and missing
        material blocks.
    """
    ui, effects = data.ui, data.tables.effects
    floor = {data.tables.resist_skills[e] for e in prob.min_resist}
    out = []
    for n, s in enumerate(sets, 1):
        later = s["weapons"]
        # One entry per weapon: name, set-shaped fields, crafting and melody rows, note.
        ws = [{"name": s["rows"][0]["name"], "row": s["rows"][0], "skills": s["skills"],
               "bonuses": s["set_bonuses"], "filled": s["filled_skills"], "note": weapon_note,
               "detail": weapon_detail or [], "horn": horn_detail or [],
               "missing": [m for m in s.get("missing", []) if m["part"] == "weapon"]}]
        ws += [{"name": w["name"], "row": w["rows"][0], "skills": w["skills"], "bonuses": w["set_bonuses"],
                "filled": w["filled_skills"], "note": w.get("note", ""), "detail": pairs(w.get("weapon_detail", [])),
                "horn": pairs(w.get("horn", [])), "missing": w.get("missing", [])} for w in later]
        out.append("## " + set_head(ui, s, n, len(sets), titles, show_score) + "\n")
        if set_lines:
            out.extend(set_lines)
        for w, lines in zip(ws, extras or []):
            if lines:
                out.append(f"**{w['name']}**\n")
                out.extend(lines)
        out.append(ui["resist_line"].format(values=ui["sep"].join(f"{k} {v}" for k, v in s["resist"].items())) + "\n")
        out.append(ui["table"])
        out.append("|---|---|---|---|---|---|")
        for k, w in enumerate(ws):
            out.append(part_row(ui, w["row"], ui["weapon_main" if k == 0 else "weapon_sub"], w["note"]))
        out.extend(part_row(ui, r, ui["parts"][r["part"]]) for r in s["rows"][1:])
        for w in ws:
            if w["detail"]:
                out.append(f"\n**{ui['paren'].format(ui['crafting'], w['name'])}**\n")
                out.append(f"| {ui['item']} | {ui['value']} |")
                out.append("|---|---|")
                out.extend(f"| {k} | {v} |" for k, v in w["detail"])
        horns = [w for w in ws if w["horn"]]
        if horns:
            out.append(f"\n**{ui['horn']}**\n")
            out.append("| " + " | ".join([ui["item"]] + [w["name"] for w in horns]) + " |")
            out.append("|---" * (len(horns) + 1) + "|")
            items = list(dict.fromkeys(k for w in horns for k, _ in w["horn"]))
            for item in items:
                cells = [dict(w["horn"]).get(item, "—") for w in horns]
                out.append("| " + " | ".join([item] + cells) + " |")
        out.append(f"\n**{ui['skills']}**\n")
        out.append(f"| {ui['skill']} | {ui['level']} | {ui['effect']} |")
        out.append("|---|---|---|")

        def mark(k: str, w: dict) -> str:
            if k in w["filled"]:
                return ui["filled"]
            return "" if k in prob.skills or k in w["row"]["skills"] else (ui["floor"] if k in floor else ui["extra"])

        names = list(dict.fromkeys(k for w in ws for k in w["skills"]))
        for k in names:
            have = [(w, w["skills"][k]) for w in ws if k in w["skills"]]
            same = len(have) == len(ws) and len({(v, mark(k, w)) for w, v in have}) == 1
            for w, v in (have[:1] if same else have):
                eff = effects["skills"].get(k, {}).get(str(v), ui["no_effect"])
                label = k if same else ui["paren"].format(k, w["name"])
                out.append(f"| {label}{mark(k, w)} | Lv{v} | {eff} |")
        out.append(f"\n**{ui['bonuses']}**\n")
        out.append(f"| {ui['skill']} | {ui['source']} | {ui['pieces']} | {ui['effect']} |")
        out.append("|---|---|---|---|")
        keys = list(dict.fromkeys((b["name"], b["set"], b["count"], b["pieces"]) for w in ws for b in w["bonuses"]))
        for key in keys:
            have = [w for w in ws if any((b["name"], b["set"], b["count"], b["pieces"]) == key for b in w["bonuses"])]
            same = len(have) == len(ws)
            for w in (have[:1] if same else have):
                name, group, count, pieces = key
                label = name if same else ui["paren"].format(name, w["name"])
                out.append(f"| {label} | {group} | {count}/{pieces} | {effects['bonuses'].get(name, ui['no_effect'])} |")
        for w in later:
            if w["unmet"]:
                items = ui["sep"].join(ui["unmet_item"].format(skill=k, have=h, want=v)
                                       for k, (h, v) in w["unmet"].items())
                out.append("\n" + ui["unmet"].format(weapon=w["name"], items=items))
        lines = []
        for k, w in enumerate(ws):
            label = ui["weapon_main" if k == 0 else "weapon_sub"]
            lines += [ui["missing_row"].format(part=label, name=m["name"], items=ui["sep"].join(
                ui["missing_item"].format(name=i["name"], num=i["num"]) for i in m["materials"]))
                for m in w["missing"]]
        lines += [ui["missing_row"].format(part=ui["parts"][m["part"]], name=m["name"], items=ui["sep"].join(
            ui["missing_item"].format(name=i["name"], num=i["num"]) for i in m["materials"]))
            for m in s.get("missing", []) if m["part"] != "weapon"]
        if lines:
            out.append(f"\n**{ui['missing']}**\n")
            out.extend("- " + line for line in lines)
        out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    """Solve and print. Returns 0, 1 on bad input or missing data, 3 when nothing fits."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skills", required=True, help="'name:level,...' in any shipped language; set bonuses by name")
    ap.add_argument("--lang", choices=gamedata.LANGS, help="output language; default local/settings.json, else zh-Hant")
    ap.add_argument("--weapon", action="append", default=[],
                    help="weapon name; a game weapon also gives its slots and skills. Repeat it for several game "
                         "weapons on one armor set: the first drives the search, the others only re-place their own decorations")
    ap.add_argument("--weapon-slots", default="", help="e.g. 3-3-3; overrides the game weapon's slots")
    ap.add_argument("--artian", default="",
                    help="Artian parts in the weapon type's part order, '火:攻擊,攻擊,會心' or '火:攻擊,火:攻擊,龍:會心'")
    ap.add_argument("--restore", default="", help="復原加成 to aim for, e.g. '屬性強化EX×2、屬性強化Ⅱ×2、銳利度強化EX'")
    ap.add_argument("--surge", default="", help="巨戟 激化 type, e.g. 屬性激化 or 攻擊激化")
    ap.add_argument("--weapon-skills", default="",
                    help="the weapon's series and/or group skill, any order, e.g. '黑蝕龍之力,霸主之魂'")
    ap.add_argument("--charm", action="append", default=[], help="appraised talisman import line; repeatable")
    ap.add_argument("--owned", help="JSON of the decorations and talismans the player owns; the decorations are limited to the "
                    "owned kinds, the talismans are the owned ones plus the fixed talismans "
                    "(an owned talisman wins a tie)")
    ap.add_argument("--fill", default="",
                    help="fill free slots with these skills, priority order, 'name:cap,...' (cap defaults to max); "
                         "a series or group bonus name only adds to the score")
    ap.add_argument("--exclude", action="append", default=[],
                    help="regex of armor/fixed-talisman names (any language) to leave out, e.g. 'γ$' or '\\+$'; repeatable")
    ap.add_argument("--min-resist", default="",
                    help="resistance floors from armor plus resistance skills, e.g. '火:20' or 'fire:20'")
    ap.add_argument("--reach", choices=tuple(REACH_GROUPS),
                    help="Steam only: keep armor and fixed talismans the save's progress lets you craft now (now) "
                         "or craft now or farm the materials for (farm)")
    ap.add_argument("--top", type=int, default=1, help=f"sets to print, 1 to {MAX_TOP} (default 1)")
    ap.add_argument("--distinct", type=int, default=2, help="parts each printed set must differ in")
    ap.add_argument("--time-limit", type=float, default=60.0, help="search seconds")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--save", metavar="KEY[:N]",
                    help="record printed set N (default 1) in local/sets.json under KEY "
                         "(later weapons under KEY-2, KEY-3, ...)")
    ap.add_argument("--root")
    args = ap.parse_args(argv)
    if not 1 <= args.top <= MAX_TOP:
        print(f"error: --top takes 1 to {MAX_TOP} sets, not {args.top}", file=sys.stderr)
        return 1

    root = root_dir(args.root)
    try:
        data = load(root, gamedata.resolve_lang(args.lang))
    except FileNotFoundError as exc:
        print(f"error: {exc.filename} missing; run the update skill to get data/ and i18n/", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    t = data.tables
    weapon_args, args.weapon = args.weapon, (args.weapon[0] if args.weapon else "")
    later_weapons: list[tuple[str, dict]] = []
    try:
        skills, sets, _ = parse_request(args.skills, data)
        if len(weapon_args) > 1:
            for opt, given in (("--weapon-slots", args.weapon_slots), ("--weapon-skills", args.weapon_skills),
                               ("--artian", args.artian), ("--restore", args.restore), ("--surge", args.surge)):
                if given:
                    raise ValueError(f"{opt} describes one weapon and cannot be used with several --weapon")
            for name in weapon_args[1:]:
                name = t.name(name)
                row = t.weapons[t.surge_variants[name]["attack"]] if name in t.surge_variants else t.weapons.get(name)
                if row is None:
                    raise ValueError(f"{name!r} is not a game weapon; several --weapon take game weapons only")
                later_weapons.append((name, row))
        weapon_name = t.name(args.weapon) if args.weapon else data.ui["weapon"]
        surge = t.surges.get(args.surge.strip()) if args.surge else None
        if args.surge and surge is None:
            raise ValueError(f"unknown 激化 type {args.surge!r}; use one of: {', '.join(t.surge_names.values())}")
        if weapon_name in t.surge_variants:
            # A 巨戟 weapon named without its 激化 type: --surge picks the row; the rows share slots and skills.
            pick = t.surge_variants[weapon_name]
            weapon_name = pick[surge] if surge else weapon_name
            weapon = t.weapons[pick[surge or "attack"]]
        else:
            weapon = t.weapons.get(weapon_name)
        if weapon and weapon.get("surge"):
            if surge and surge != weapon["surge"]:
                raise ValueError(f"{weapon_name!r} is not {args.surge!r}")
            surge = weapon["surge"]
        args.surge = t.surge_names[surge] if surge else ""
        if later_weapons and weapon is None:
            raise ValueError(f"{args.weapon!r} is not a game weapon; several --weapon take game weapons only")
        if args.weapon and weapon is None and not args.weapon_slots:
            raise ValueError(f"{args.weapon!r} is not a game weapon; pass --weapon-slots for a custom name")
        slot_text = args.weapon_slots or ("-".join(str(x) for x in weapon["slots"] if x) if weapon else "")
        if slot_text and not re.fullmatch(r"[1-3](-[1-3]){0,2}", slot_text):
            raise ValueError(f"--weapon-slots must look like 3-3-3, got {slot_text!r}")
        series = group = None
        for name in filter(None, (t.name(s) for s in args.weapon_skills.split(","))):
            kind = t.set_kind.get(name)
            if kind is None:
                raise ValueError(f"--weapon-skills: {name!r} is not a series or group skill")
            if (series if kind == "series" else group):
                raise ValueError(f"--weapon-skills: two {kind} skills")
            series, group = (name, group) if kind == "series" else (series, name)
        save_key, _, save_pick = (args.save or "").partition(":")
        if save_pick and not save_pick.isdigit():
            raise ValueError(f"--save must look like KEY or KEY:2, got {args.save!r}")
        save_pick = int(save_pick or 1)
        labels = {lab: i for ui in gamedata.UI.values() for i, lab in enumerate(ui["resist"])}
        labels.update({k.lower(): i for k, i in labels.items()})
        min_resist: dict[int, int] = {}
        for item in filter(None, (s.strip() for s in args.min_resist.split(","))):
            name, sep, value = item.partition(":")
            key = name.strip() if name.strip() in labels else name.strip().lower()
            if not sep or key not in labels or not re.fullmatch(r"-?\d+", value.strip()):
                raise ValueError(f"--min-resist must look like '火:20', got {item!r}")
            min_resist[labels[key]] = int(value)
        weapon_detail: list[tuple[str, str]] = []
        picks: list[tuple[str, str]] = []
        if args.artian:
            wtype = (weapon or {}).get("type", "")
            picks = parse_artian(args.artian, wtype, t)
            weapon_detail += artian_rows(picks, wtype, args.restore, args.surge, series, group, t)
        bad = [c for c in args.charm if not CHARM_LINE.match(c)]
        if bad:
            raise ValueError("bad talisman line(s): " + "; ".join(bad))
        charms = [parse_charm(c, data) for c in args.charm]
        owned_keys: set[str] = set()
        if args.owned:
            owned_pieces, owned_keys = read_owned(Path(args.owned), data)
            charms += owned_pieces
        fill: list[tuple[str, int]] = []
        fill_bonus: dict[str, tuple[str, int]] = {}
        for item in filter(None, (s.strip() for s in args.fill.split(","))):
            name, sep, cap = item.rpartition(":")
            name = t.name(name if sep else item)
            if name in data.bonus:
                fill_bonus[name] = data.bonus[name]
                continue
            if name not in data.max_level:
                raise ValueError(f"unknown --fill skill {name!r}")
            fill.append((name, int(cap) if sep and cap.isdigit() else data.max_level[name]))
        exclude = [re.compile(x) for x in args.exclude]
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except re.error as exc:
        print(f"error: bad --exclude pattern: {exc}", file=sys.stderr)
        return 1

    try:
        save = open_save(data.ui["reach_ignored"] if args.reach else "")
    except reach.AccountError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    snap, read_tried, only = None, False, None
    if save is not None and args.reach:
        snap, read_tried = read_or_warn(root, save, data.ui["reach_ignored"]), True
        if snap is not None:
            only = reach.pieces_in(reach.compute(root, snap), REACH_GROUPS[args.reach])
    wslots = tuple(sorted((int(x) for x in slot_text.split("-") if x), reverse=True))
    prob = Problem(skills, sets, wslots, {n: 1 for n in (series, group) if n}, min_resist,
                   dict(weapon["skills"]) if weapon else {})
    solver = Solver(data, prob, charms, owned_keys, exclude, only)
    t0 = time.monotonic()
    raw = solver.solve(limit=5000, time_limit=args.time_limit)
    scored = []
    for r in raw[:CANDIDATES]:
        s = describe(data, prob, r, weapon_name, fill)
        s["score"] = score_set(s, prob, fill, fill_bonus)
        scored.append((r, s))
    scored.sort(key=lambda rs: (-rs[1]["score"], -rs[1]["free_after_fill"], -rs[1]["defense"],
                                (rs[1]["rows"][-1]["id"] or rs[1]["rows"][-1]["name"]) not in owned_keys))
    described = {id(r): s for r, s in scored}
    sets_out = [described[id(r)] for r in pick_distinct([r for r, _ in scored], args.top, args.distinct)]
    if save is not None and not read_tried:
        snap = read_or_warn(root, save)
    for s in sets_out:
        if later_weapons:
            s["weapons"] = [describe_extra(data, prob, s, w, name, fill) for name, w in later_weapons]
            for entry, (_, w) in zip(s["weapons"], later_weapons):
                entry["weapon_detail"] = []
                entry["horn"] = [{"item": k, "value": v} for k, v in horn_rows(w, t)]
    if snap is not None:
        attach_missing(sets_out, weapon["id"] if weapon else None, data, root, snap,
                       [w["id"] for _, w in later_weapons])
    meta = {"lang": data.tables.lang, "found": len(raw), "seconds": round(time.monotonic() - t0, 2),
            "timed_out": solver.timed_out, "candidates": {PARTS[i]: len(solver.cands[i]) for i in range(6)}}
    horn_detail = horn_rows(weapon, t) if weapon else []
    if args.json:
        print(json.dumps({"meta": meta, "weapon_detail": [{"item": k, "value": v} for k, v in weapon_detail],
                          "horn": [{"item": k, "value": v} for k, v in horn_detail],
                          "sets": sets_out}, ensure_ascii=False, indent=1, default=str))
    else:
        ui = data.ui
        print(ui["found"].format(found=meta["found"], seconds=meta["seconds"],
                                 timeout=ui["timeout"] if meta["timed_out"] else "", shown=len(sets_out)) + "\n")
        colon = ": " if t.lang == "en" else "："
        note = ui["sep"].join(x for x in (f"{ui['series']}{colon}{series}" if series else "",
                                    f"{ui['group']}{colon}{group}" if group else "",
                                    f"{ui['restore']}{colon}{args.restore}" if args.restore else "") if x)
        print((render_multi if later_weapons else render)(sets_out, data, prob, weapon_detail, note, horn_detail,
                                                                  show_score=bool(fill or fill_bonus)))
    if save_key and sets_out:
        import sets as recorded  # local import: sets imports this module
        if not 1 <= save_pick <= len(sets_out):
            print(f"error: --save {save_key}:N needs N in 1..{len(sets_out)}", file=sys.stderr)
            return 1
        try:
            book = recorded.Book(root, t.lang)
            recorded.save_solved(book, save_key, sets_out[save_pick - 1], weapon, picks, series, group,
                                 charms, time.strftime("%Y-%m-%d"), [w for _, w in later_weapons])
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"saved set {save_pick} as {save_key!r} in {book.path}", file=sys.stderr)
    return 0 if sets_out else 3


if __name__ == "__main__":
    sys.exit(main())
