#!/usr/bin/env python3
"""Sync the owned talismans and decorations from the MH Wilds Steam save into local/owned.json.

The save is read through ``savefile.py``: each run copies the save folder to a temporary folder and
reads only that copy; the Steam folder is opened for nothing else and never written. The first run of
a day also keeps the copy in ``mhwilds-build/local/save-backup/<date>/``.

Which save to read comes from ``mhwilds-build/local/settings.json`` (``platform``, ``read_save``,
``save_dir``, ``account``, ``hunter``). On ``ps5`` or ``other`` there is no save and the sync says so and
exits 0. Without ``read_save: true`` (an absent field included) the user has not allowed reading the save:
the sync reads nothing, says how to allow it and exits 0. With no save configured the sync searches Steam's folders as before and, once it settles on one
save, records ``platform: steam``, ``save_dir`` and ``account`` there (and ``hunter`` when ``--hunter``
is given). ``--save-dir`` copies record nothing.

Talismans and decorations are mapped to this repo's data ids through data/save_ids.json
(regenerated with the other game tables after a game update; the update skill downloads it).

Usage:
    python3 -I .agents/skills/mhwilds-sync/scripts/sync.py [--account STEAMID32] [--hunter N]
                                                          [--save-dir DIR] [--no-backup]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from savefile import (LOCAL, ROOT, STEAM64_BASE, SaveError, check_settings, configured,  # noqa: E402
                      copy_save, decrypt, find_saves, hunters_of, load_settings, save_settings, select_hunter)

IDS = ROOT / "data/save_ids.json"
OWNED = LOCAL / "owned.json"


def owned(body: bytes, ids: dict, hunter: int | None) -> dict:
    """The talismans and decorations of one hunter, in data ids.

    Args:
        body: The inflated class stream of the save.
        ids: The contents of data/save_ids.json.
        hunter: The hunter slot, or None to take the only slot that has gear.

    Returns:
        A dict with the hunter's name and slot, their decorations and their talismans.

    Raises:
        SaveError: When ``hunter`` is not a slot of the save, when ``hunter`` is None and the
            number of hunters with gear is not one, or when a save number is missing from ``ids``.
    """
    hunters = hunters_of(body)
    hunter = select_hunter(hunters, hunter)
    h = hunters[hunter]
    equip = h["_Equip"]
    deco: dict[str, dict[str, int]] = {}
    unknown: list[str] = []

    def add_deco(serial: int, n: int, where: str) -> None:
        did = ids["decorations"].get(str(serial))
        if did is None:
            unknown.append(f"decoration {serial}")
            return
        deco.setdefault(did, {"box": 0, "equipped": 0})[where] += n

    for a in equip["_AccessoryBox"]:
        if a["Num"] > 0:
            add_deco(a["ID"], a["Num"], "box")
    fixed: dict[str, int] = {}
    appraised = []
    for e in equip["_EquipBox"]:
        if e["Category_Gender"] == 141:  # empty box slot
            continue
        for serial in e["EquipmentAccessoryIdArray"]:
            if serial >= 0:
                add_deco(serial, 1, "equipped")
        if e["Category_Gender"] != 21:  # 21: talisman
            continue
        kind = str(e["FreeVal0"])
        if kind in ids["appraised"]:
            *skill_codes, slot_code = e["BowgunCustomizeId"]
            skills = {}
            for code in skill_codes:
                if code > 0:
                    sid = ids["skills"].get(str(code % 1000))
                    if sid is None:
                        unknown.append(f"skill {code % 1000}")
                    else:
                        skills[sid] = code // 1000
            levels = [slot_code // 1000, slot_code // 100 % 10, slot_code // 10 % 10]
            levels = [x for x in levels if x]
            weapon = levels[:1] if slot_code % 10 == 1 else []  # last digit 1: the first slot is a weapon slot
            appraised.append({"rarity": ids["appraised"][kind], "skills": skills,
                              "armor_slots": levels[len(weapon):], "weapon_slots": weapon})
        else:
            tid = ids["talismans"].get(f"{kind}:{e['FreeVal1']}")
            if tid is None:
                unknown.append(f"talisman {kind}:{e['FreeVal1']}")
            else:
                fixed[tid] = fixed.get(tid, 0) + 1
    if unknown:
        raise SaveError("save numbers missing from data/save_ids.json (update the data): "
                        + ", ".join(sorted(set(unknown))))
    return {"hunter": h["_BasicData"]["CharName"], "hunter_slot": hunter,
            "decorations": {k: {**v, "total": v["box"] + v["equipped"]} for k, v in sorted(deco.items())},
            "talismans": {"fixed": dict(sorted(fixed.items())), "appraised": appraised}}


def check_appraised(talismans: list[dict]) -> list[str]:
    """Appraised talismans that no rule in data/charm_rules.json can roll (a misread save).

    Args:
        talismans: The appraised talismans from ``owned``.

    Returns:
        One description line per talisman no rule allows; empty when all fit.
    """
    rules = json.loads((ROOT / "data/charm_rules.json").read_text(encoding="utf-8"))
    pools = {name: {(p["skill"], p["level"]) for p in pool} for name, pool in rules["pools"].items()}
    bad = []
    for i, c in enumerate(talismans):
        skills = set(c["skills"].items())
        fits = any(t["rarity"] == c["rarity"]
                   and any(sorted(s["armor"], reverse=True) == sorted(c["armor_slots"], reverse=True)
                           and s["weapon"] == c["weapon_slots"] for s in t["slots"])
                   and len(t["pools"]) == len(skills)
                   and _assign(list(skills), [pools[p] for p in t["pools"]])
                   for t in rules["templates"])
        if not fits:
            bad.append(f"#{i} R{c['rarity']} {c}")
    return bad


def _assign(skills: list, pools: list[set]) -> bool:
    """True when each skill can come from a different pool."""
    if not skills:
        return True
    return any(skills[0] in p and _assign(skills[1:], pools[:i] + pools[i + 1:]) for i, p in enumerate(pools))


def main(argv: list[str] | None = None) -> int:
    """Sync the save into local/owned.json.

    Args:
        argv: The command line arguments; None reads ``sys.argv``.

    Returns:
        0 on success, on a platform with no save or when reading the save is off, 1 on settings that disagree, a save that cannot be
        read or mapped or an owned.json that cannot be written, 2 when no Steam save is found.
    """
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--account", help="Steam account 32-bit id (the userdata folder name)")
    ap.add_argument("--hunter", type=int, help="hunter slot (0-2) when the save has several")
    ap.add_argument("--save-dir", help="a win64_save folder, or a copy of one")
    ap.add_argument("--no-backup", action="store_true", help="skip the backup copy")
    args = ap.parse_args(argv)
    record: dict | None = None
    try:
        settings = load_settings()
        if not args.account:  # an explicit --account sets the save again
            check_settings(settings)
        if settings.get("platform") in ("ps5", "other"):
            print(f"platform {settings['platform']}: this platform has no save data, nothing to sync")
            return 0
        if settings.get("read_save") is not True:
            print("reading the save is off: nothing synced; allow it with "
                  "`python3 -I <install home>/install.py --read-save yes` (or set \"read_save\": true in settings.json)")
            return 0
        conf = None if args.account or args.save_dir else configured(settings)
        if conf is not None:
            folder, steamid64 = conf
            hunter = args.hunter if args.hunter is not None else settings.get("hunter")
            record = {"hunter": args.hunter} if args.hunter is not None else None
        else:
            saves = find_saves(args.save_dir, args.account)
            if not saves:
                print("error: no MH Wilds Steam save found; only the Steam version is supported", file=sys.stderr)
                return 2
            if len(saves) > 1:
                raise SaveError("several Steam accounts have a save; pick one with --account: "
                                + ", ".join(str(s - STEAM64_BASE) for _, s in saves))
            folder, steamid64 = saves[0]
            hunter = args.hunter
            if not args.save_dir:
                record = {"platform": "steam", "save_dir": str(folder), "account": str(steamid64 - STEAM64_BASE)}
                if args.hunter is not None or settings.get("account") not in (None, record["account"]):
                    record["hunter"] = args.hunter  # None drops a slot recorded for another account
        raw, mtime = copy_save(folder, backup=not args.no_backup)
        ids = json.loads(IDS.read_text(encoding="utf-8"))
        result = owned(decrypt(raw, steamid64), ids, hunter)
        if record:
            save_settings(record)
    except (OSError, SaveError, KeyError, struct.error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    bad = check_appraised(result["talismans"]["appraised"])
    if bad:
        print("error: appraised talismans no rule allows (the save was misread):\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    result = {"synced": datetime.datetime.now().isoformat(timespec="seconds"),
              "save_time": mtime.isoformat(timespec="seconds"), **result}
    tmp_path = None
    try:
        LOCAL.mkdir(parents=True, exist_ok=True)
        # Write beside the target, then replace: a failed write leaves the old owned.json intact.
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=LOCAL, prefix=OWNED.name + ".",
                                         suffix=".tmp", delete=False) as fh:
            tmp_path = fh.name
            fh.write(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
        os.replace(tmp_path, OWNED)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        if tmp_path:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        return 1
    deco = result["decorations"]
    tal = result["talismans"]
    print(f"{OWNED}: hunter {result['hunter']}, {len(deco)} decoration kinds "
          f"({sum(v['total'] for v in deco.values())} in all), {sum(tal['fixed'].values())} fixed talismans, "
          f"{len(tal['appraised'])} appraised talismans; save written {result['save_time']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
