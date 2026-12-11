"""What a hunter can reach and what a set still lacks, from the game tables and one save snapshot.

``compute`` turns a snapshot (``savefile.snapshot``, or ``EMPTY`` for a new hunter) into the open quests, the
rank, the huntable monsters, the obtainable materials and a group for every armor piece, fixed talisman and
weapon:

- ``now``: unlocked, and owned or with every material in the item box;
- ``farm``: unlocked, and every material still missing is obtainable;
- ``locked``: with the first unmet condition (``Reach.blocks``).

``shortfall`` lists the materials the item box lacks for the rows of one set. Both read ``data/`` by game id
and print nothing; the scripts that show the result name everything through ``gamedata``. Standard library only.
"""
from __future__ import annotations

import json
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SYNC_SCRIPTS = Path(__file__).resolve().parents[2] / "mhwilds-sync" / "scripts"
KINDS = ("armor", "talismans", "weapons")
# The star from which a quest is high rank (Assumption 6 of the progress plan: the user's decision).
HIGH_RANK_STAR = 5
# The HR at which the smithy offers limit breaking (Game8, as references/progression.md records).
LIMIT_BREAK_HR = 100
EMPTY = {"hunter": 0, "items": {}, "armor": [], "weapons": [], "talismans": [], "missions": [], "monsters": {},
         "points": 0, "hr": 1, "hr_save": 1, "hr_overridden": False}


class ReachError(Exception):
    """A game table the reachable scope needs is missing, or the save cannot be read."""


class AccountError(ReachError):
    """The settings name a save folder of one account and another account, or are unreadable."""


@dataclass
class Reach:
    """The reachable scope of one hunter.

    Attributes:
        hr: The hunter rank (the snapshot's).
        hr_save: The rank the save's hunter points reach.
        hr_overridden: True when the cleared quests put the rank above ``hr_save``.
        points: The hunter points.
        to_next: Points to the next rank, or None when the rank was overridden or is the last.
        rank: ``low`` or ``high``.
        story: The last cleared ``main`` mission (the story step), or None.
        quests: Ids of the open quests (cleared ones included), non-online with a star.
        cleared: Ids of the cleared quests among them.
        monsters: Ids of the huntable monsters.
        items: Ids of the obtainable items (open quest rewards and the drops of huntable monsters).
        gear: ``{armor|talismans|weapons: {id: now|farm|locked}}``, and ``armor_plus``, the same for the
            limit-broken ``+`` row of every armor piece that has one: the base piece's group, but ``locked`` while
            the HR is below ``LIMIT_BREAK_HR``.
        blocks: ``{kind: {id: blocker}}`` for every locked entry; a blocker is
            ``{need: hr|mission|enemy|item|material|norecipe, id, quest, step}`` where ``quest`` is the quest that
            meets the step (None when the data holds none) and ``step`` the weapon of the chain that is blocked
            (None for the piece itself).
    """

    hr: int
    hr_save: int
    hr_overridden: bool
    points: int
    to_next: int | None
    rank: str
    story: str | None
    quests: list[str]
    cleared: list[str]
    monsters: list[str]
    items: set[str]
    gear: dict[str, dict[str, str]] = field(default_factory=dict)
    blocks: dict[str, dict[str, dict]] = field(default_factory=dict)


def _read(root: Path, name: str):
    return json.loads((root / "data" / name).read_text(encoding="utf-8"))


def load_ranks(root: Path = ROOT) -> list[dict]:
    """The hunter rank table.

    Args:
        root: Repository root.

    Returns:
        The contents of ``data/hunter_rank.json``.

    Raises:
        ReachError: When the file is missing or empty (the data is older than the scripts).
    """
    try:
        ranks = _read(root, "hunter_rank.json")
    except (OSError, ValueError) as exc:
        raise ReachError("data/hunter_rank.json is missing or unreadable; run the update skill") from exc
    if not isinstance(ranks, list) or not ranks:
        raise ReachError("data/hunter_rank.json is empty; run the update skill")
    return ranks


def _met(monsters: dict, eid: str) -> bool:
    m = monsters.get(eid)
    return bool(m and (m["met"] or m["slain"] or m["captured"]))


def _slain(monsters: dict, eid: str) -> bool:
    m = monsters.get(eid)
    return bool(m and (m["slain"] or m["captured"]))


def _order(q: dict, mid: str) -> tuple:
    return q[mid].get("star", 99), q[mid].get("hr", 0), q[mid].get("no", ""), mid


class _World:
    """The game tables and one snapshot, with the questions both results ask."""

    def __init__(self, root: Path, snap: dict) -> None:
        self.snap = snap
        self.quests = _read(root, "quests.json")
        self.unlocks = _read(root, "unlocks.json")
        self.recipes = _read(root, "recipes.json")
        self.drops = _read(root, "drops.json")
        self.owned = {k: set(snap[k]) for k in KINDS}
        self.items = snap["items"]
        self.monsters = snap["monsters"]
        self.cleared_missions = set(snap["missions"])
        self.open: set[str] = set()
        self.rank = "low"
        self.huntable: set[str] = set()
        self.obtainable: set[str] = set()

    def scope(self) -> None:
        """Fill the open quests, rank, huntable monsters and obtainable items."""
        q, hr = self.quests, self.snap["hr"]
        for mid, quest in q.items():
            if quest["category"] == "online" or "star" not in quest:
                continue
            ready = all(a in self.cleared_missions for a in quest.get("after", [])) \
                and ("after_enemy" not in quest or _met(self.monsters, quest["after_enemy"])) and quest["hr"] <= hr
            if ready or mid in self.cleared_missions:
                self.open.add(mid)
        if any(q[m]["star"] >= HIGH_RANK_STAR for m in self.open):
            self.rank = "high"
        self.huntable = {t["enemy"].split(":")[0] for m in self.open for t in q[m].get("targets", [])}
        self.huntable |= {e for e in self.monsters if _met(self.monsters, e)}
        for m in self.open:
            for table in q[m].get("rewards", []):
                self.obtainable |= {i["item"] for i in table["items"]}
        for eid in self.huntable:
            for entry in self.drops.get(eid, []):
                if entry["rank"] == "low" or self.rank == "high":
                    self.obtainable |= {i["item"] for draw in entry["draws"] for i in draw}

    def enemy_quest(self, eid: str) -> str | None:
        """The quest that gets the monster met or slain: an open one first, then the lowest star."""
        hits = [m for m, quest in self.quests.items() if quest["category"] != "online"
                and any(t["enemy"].split(":")[0] == eid for t in quest.get("targets", []))]
        return min(hits, key=lambda m: (m not in self.open, *_order(self.quests, m)), default=None)

    def item_quest(self, item: str) -> str | None:
        """The non-online quest that rewards the item: an open one first, then the lowest star."""
        hits = [m for m, quest in self.quests.items() if quest["category"] != "online"
                and any(i["item"] == item for t in quest.get("rewards", []) for i in t["items"])]
        return min(hits, key=lambda m: (m not in self.open, *_order(self.quests, m)), default=None)

    def condition(self, kind: str, gid: str) -> dict | None:
        """The first unmet crafting condition of a piece, or None when it is unlocked."""
        c = self.unlocks[kind].get(gid, {})
        if "hr" in c and c["hr"] > self.snap["hr"]:
            return {"need": "hr", "id": c["hr"], "quest": None}
        if "mission" in c and c["mission"] not in self.cleared_missions:
            return {"need": "mission", "id": c["mission"], "quest": c["mission"]}
        if "enemy" in c and not _slain(self.monsters, c["enemy"]):
            return {"need": "enemy", "id": c["enemy"], "quest": self.enemy_quest(c["enemy"])}
        if "item" in c and self.items.get(c["item"], 0) < 1:
            return {"need": "item", "id": c["item"], "quest": self.item_quest(c["item"])}
        return None

    def steps(self, kind: str, gid: str) -> list[str]:
        """The pieces to craft for one row, crafting order: a weapon's chain back to its first owned weapon."""
        if gid in self.owned[kind]:
            return []
        if kind != "weapons":
            return [gid]
        chain, seen, w = [], set(), gid
        while w is not None and w not in self.owned["weapons"] and w not in seen:
            seen.add(w)
            chain.append(w)
            w = self.recipes["weapons"].get(w, {}).get("from")
        return chain[::-1]

    def materials(self, kind: str, steps: list[str]) -> dict[str, int]:
        """The materials of the steps, summed by item in recipe order."""
        need: dict[str, int] = {}
        for s in steps:
            for m in self.recipes[kind].get(s, {}).get("materials", []):
                need[m["item"]] = need.get(m["item"], 0) + m["num"]
        return need

    def group(self, kind: str, gid: str) -> tuple[str, dict | None]:
        """``(group, blocker)`` of one piece."""
        steps = self.steps(kind, gid)
        if not steps:
            return "now", None
        if gid not in self.recipes[kind]:
            return "locked", {"need": "norecipe", "id": gid, "quest": None, "step": None}
        for s in steps:
            if s != gid and s not in self.recipes[kind]:
                continue  # a tree root with no recipe is the free start of its chain
            block = self.condition(kind, s)
            if block:
                return "locked", {**block, "step": None if s == gid else s}
        short = [i for i, n in self.materials(kind, steps).items() if self.items.get(i, 0) < n]
        if not short:
            return "now", None
        lacking = [i for i in short if i not in self.obtainable]
        if lacking:
            return "locked", {"need": "material", "id": lacking[0], "quest": None, "step": None}
        return "farm", None


def compute(root: Path, snapshot: dict) -> Reach:
    """The reachable scope of one hunter.

    Args:
        root: Repository root.
        snapshot: ``savefile.snapshot`` of the save, or ``EMPTY``.

    Returns:
        The scope: HR, rank, story step, open quests, huntable monsters, obtainable items and the group of
        every armor piece, fixed talisman and weapon.

    Raises:
        ReachError: When ``data/hunter_rank.json`` is missing.
    """
    root = Path(root)
    ranks = load_ranks(root)
    w = _World(root, snapshot)
    w.scope()
    ids = {"armor": [a["id"] for a in _read(root, "armor.json")],
           "talismans": [t["id"] for t in _read(root, "talismans.json")],
           "weapons": [x["id"] for x in _read(root, "weapons.json")]}
    gear, blocks = {}, {}
    for kind in KINDS:
        gear[kind], blocks[kind] = {}, {}
        for gid in dict.fromkeys(ids[kind] + list(w.unlocks[kind]) + list(w.recipes[kind])):
            gear[kind][gid], block = w.group(kind, gid)
            if block:
                blocks[kind][gid] = block
    gear["armor_plus"], blocks["armor_plus"] = {}, {}
    for a in _read(root, "armor.json"):
        if a["defense"]["transcend"] <= a["defense"]["max"]:
            continue  # no limit-broken row, as gamedata decides it
        gid = a["id"]
        if snapshot["hr"] < LIMIT_BREAK_HR:
            gear["armor_plus"][gid] = "locked"
            blocks["armor_plus"][gid] = {"need": "hr", "id": LIMIT_BREAK_HR, "quest": None, "step": None}
        else:
            gear["armor_plus"][gid] = gear["armor"][gid]
            if gid in blocks["armor"]:
                blocks["armor_plus"][gid] = blocks["armor"][gid]
    main = [m for m in w.cleared_missions if w.quests.get(m, {}).get("category") == "main"]
    points = snapshot["points"]
    upcoming = min((r["point"] for r in ranks if r["point"] > points), default=None)
    return Reach(
        hr=snapshot["hr"], hr_save=snapshot["hr_save"], hr_overridden=snapshot["hr_overridden"], points=points,
        to_next=None if snapshot["hr_overridden"] or upcoming is None else upcoming - points,
        rank=w.rank, story=max(main, key=lambda m: (w.quests[m]["no"], m), default=None),
        quests=sorted(w.open, key=lambda m: _order(w.quests, m)),
        cleared=sorted((m for m in w.open if m in w.cleared_missions), key=lambda m: _order(w.quests, m)),
        monsters=sorted(w.huntable), items=w.obtainable, gear=gear, blocks=blocks)


def shortfall(root: Path, snapshot: dict, rows: list[tuple[str, str] | None]) -> list[dict]:
    """The materials the item box lacks for the rows of one set.

    The box is drawn down row by row, so a material two rows share counts once. An owned piece needs nothing;
    a weapon also needs the steps of its chain back to the first owned weapon; a piece with no recipe adds
    nothing.

    Args:
        root: Repository root.
        snapshot: ``savefile.snapshot`` of the save.
        rows: ``(kind, id)`` in the printed order (weapon, head to legs, talisman), ``kind`` one of ``armor``,
            ``talismans`` and ``weapons``; None for a row that holds no piece.

    Returns:
        One dict per row, in the same order: ``{kind, id, missing}`` with ``missing`` a list of
        ``{item, num}`` (empty when nothing is lacking, and for a None row).
    """
    w = _World(Path(root), snapshot)
    box = dict(snapshot["items"])
    out = []
    for row in rows:
        missing: list[dict] = []
        if row is not None:
            kind, gid = row
            for item, num in w.materials(kind, w.steps(kind, gid)).items():
                take = min(box.get(item, 0), num)
                box[item] = box.get(item, 0) - take
                if num > take:
                    missing.append({"item": item, "num": num - take})
        out.append({"kind": row[0] if row else None, "id": row[1] if row else None, "missing": missing})
    return out


def _savefile():
    """Import the sibling sync skill's ``savefile`` module.

    Raises:
        ReachError: When the mhwilds-sync skill is not next to this one.
    """
    if str(SYNC_SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SYNC_SCRIPTS))
    try:
        import savefile
    except ImportError as exc:
        raise ReachError("the mhwilds-sync skill is missing next to this skill; reinstall") from exc
    return savefile


def configured_save() -> tuple[Path, int, int | None] | None:
    """The Steam save the settings choose, after the account check.

    Returns:
        ``(save folder, steamid64, hunter slot or None)``; None for another platform, an unset platform
        or settings without a save.

    Raises:
        AccountError: When the save folder and the account of ``local/settings.json`` disagree, or the
            file cannot be read; every reader stops on this before it touches the save.
        ReachError: When the mhwilds-sync skill is missing.
    """
    sf = _savefile()
    try:
        settings = sf.load_settings()
        found = sf.configured(settings)
    except sf.SaveError as exc:
        raise AccountError(str(exc)) from exc
    return None if found is None else (found[0], found[1], settings.get("hunter"))


def read_snapshot(root: Path, save: tuple[Path, int, int | None]) -> dict:
    """Read the save once, from a fresh copy, into a snapshot.

    Args:
        root: Repository root.
        save: The result of ``configured_save``.

    Returns:
        The ``savefile.snapshot`` of the configured hunter.

    Raises:
        ReachError: On any read failure; the message never holds a path or the save's content.
    """
    sf = _savefile()
    folder, steamid64, hunter = save
    root = Path(root)
    try:
        ranks = load_ranks(root)
        ids = _read(root, "save_ids.json")
        raw, _ = sf.copy_save(folder)
        return sf.snapshot(sf.decrypt(raw, steamid64), ids, ranks, hunter)
    except sf.SaveError as exc:
        raise ReachError(str(exc)) from exc
    except OSError as exc:
        raise ReachError(f"cannot read the save ({exc.strerror or type(exc).__name__})") from exc
    except (ValueError, struct.error, KeyError) as exc:
        raise ReachError(f"cannot read the save ({type(exc).__name__})") from exc


def pieces_in(scope: Reach, groups: tuple[str, ...]) -> set[tuple[str, bool]]:
    """The armor pieces and fixed talismans whose group is one of ``groups``.

    Args:
        scope: The result of ``compute``.
        groups: Group names, such as ``("now",)`` or ``("now", "farm")``.

    Returns:
        ``(game id, limit_break)`` pairs: an armor piece's own row is ``False`` and its ``+`` row ``True``
        (judged by ``Reach.gear["armor_plus"]``); a fixed talisman is ``False``.
    """
    keep = {(gid, False) for kind in ("armor", "talismans") for gid, g in scope.gear[kind].items() if g in groups}
    keep |= {(gid, True) for gid, g in scope.gear["armor_plus"].items() if g in groups}
    return keep
