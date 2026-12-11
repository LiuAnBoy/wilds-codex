#!/usr/bin/env python3
"""Download the latest data/ and i18n/ tables from this repository's GitHub copy.

The repository owner refreshes ``data/`` and ``i18n/`` after a game patch and
pushes them; everyone else runs this to get the new tables without cloning again.
Every file is downloaded and checked first, and the local files are replaced
only when all of them pass, so a failed run leaves the old tables in place.

The source is ``https://raw.githubusercontent.com/<owner>/<repo>/<branch>/``.
``owner/repo`` comes from ``--repo``, the ``install.json`` an install wrote, or
the ``origin`` remote; the branch from ``--branch``, ``install.json``,
``origin/HEAD`` or the current branch, in that order.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

LANGS = ["zh-Hant", "ja", "en"]
FILES = ([f"data/{n}.json" for n in ("armor", "decorations", "skills", "talismans", "weapons", "upgrade",
                                     "charm_rules", "artian", "recipes", "drops", "monsters", "quests", "unlocks",
                                     "save_ids", "hunter_rank")]
         + [f"i18n/{lang}/{n}.json" for lang in LANGS for n in ("names", "effects")])
# Every name kind of i18n/<lang>/names.json (references/data-format.md); the scripts index them directly.
NAME_KINDS = {"skills", "bonuses", "series", "armor", "decorations", "talismans", "weapons", "weapon_types", "elements",
              "surges", "items", "artian_parts", "artian_performances", "artian_bonuses", "quests", "quest_categories",
              "enemies", "melodies", "horn_echoes", "horn_waves", "terms", "enemy_parts", "special_attacks",
              "weapon_attributes"}
GITHUB = re.compile(r"github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")


def git(root: Path, *args: str) -> str:
    """Run git in ``root`` and return its stripped output, or "" on failure.

    Args:
        root: Repository root.
        *args: git arguments.

    Returns:
        The command's standard output without surrounding whitespace.
    """
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def source(root: Path, repo: str | None, branch: str | None) -> tuple[str, str]:
    """Resolve ``owner/repo`` and the branch to download from.

    An install made by ``install.py`` records its source in ``<root>/install.json``,
    which wins over git, because the install home may sit inside another
    project's git checkout. A clone has no such file and uses its git remote.

    Args:
        root: Repository root, or the install home.
        repo: ``owner/repo`` given on the command line, if any.
        branch: Branch given on the command line, if any.

    Returns:
        ``(owner/repo, branch)``.

    Raises:
        ValueError: When the repository or the branch cannot be found.
    """
    manifest = root / "install.json"
    if manifest.is_file():
        try:
            recorded = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError(f"cannot read {manifest}: {exc}") from exc
        if not isinstance(recorded, dict) or not all(
                isinstance(recorded.get(k, ""), str) for k in ("repo", "branch")):
            raise ValueError(f"{manifest} is not an install record")
        repo = repo or recorded.get("repo")
        branch = branch or recorded.get("branch")
    if not repo:
        m = GITHUB.search(git(root, "remote", "get-url", "origin"))
        if not m:
            raise ValueError("no GitHub 'origin' remote; pass --repo owner/name")
        repo = f"{m.group(1)}/{m.group(2)}"
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError(f"--repo must look like owner/name, got {repo!r}")
    if not branch:
        head = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
        branch = head.split("/", 1)[1] if "/" in head else git(root, "branch", "--show-current")
    if not branch:
        raise ValueError("cannot tell the branch; pass --branch")
    if not re.fullmatch(r"[\w.-]+(?:/[\w.-]+)*", branch) or ".." in branch:
        raise ValueError(f"--branch must be a branch name, got {branch!r}")
    return repo, branch


HITZONE_KEYS = ("slash", "blunt", "shot", "fire", "water", "thunder", "ice", "dragon", "stun")
GRADE_KEYS = HITZONE_KEYS[:-1]
STATES = {"normal", "break", "custom1", "custom2", "custom3", "custom4", "custom5"}


def numbers(value: object, keys: tuple[str, ...]) -> bool:
    """Tell whether a value is a dict of whole numbers with exactly the given keys.

    Args:
        value: Parsed JSON.
        keys: The keys the dict must have, no more and no fewer.

    Returns:
        True for a dict with exactly ``keys`` whose values are ints.
    """
    return isinstance(value, dict) and value.keys() == set(keys) and all(type(v) is int for v in value.values())


def monster_ok(m: object) -> bool:
    """Tell whether one ``monsters.json`` entry has the shape the monster lookup reads.

    Args:
        m: One entry of the table.

    Returns:
        True when every part, state, weak point, inflicted attack and recommended element has its keys and types.
    """
    if not isinstance(m, dict):
        return False
    parts, weak, inflicts, reco = (m.get(k) for k in ("parts", "weak_points", "inflicts", "recommended"))
    return (isinstance(parts, list) and all(
                isinstance(p, dict) and isinstance(p.get("part"), str) and isinstance(p.get("states"), dict)
                and p["states"].keys() <= STATES
                and all(isinstance(s, dict) and numbers(s.get("values"), HITZONE_KEYS)
                        and numbers(s.get("grades"), GRADE_KEYS) for s in p["states"].values()) for p in parts)
            and (not parts or any("normal" in p["states"] for p in parts))
            and isinstance(weak, list) and all(
                isinstance(w, dict) and numbers(w.get("values"), HITZONE_KEYS) and isinstance(w.get("part", ""), str)
                for w in weak)
            and isinstance(inflicts, list) and all(
                isinstance(a, dict) and isinstance(a.get("attack"), str)
                and all(isinstance(a.get(k), list) and all(isinstance(x, str) for x in a[k])
                        for k in ("skills", "items")) for a in inflicts)
            and isinstance(reco, list) and all(isinstance(r, str) for r in reco))


def check(path: str, value: object) -> None:
    """Reject a downloaded table whose shape is not what the scripts read.

    Args:
        path: Repository path, such as ``data/armor.json``.
        value: Parsed JSON.

    Raises:
        ValueError: When the shape is wrong.
    """
    name = path.rsplit("/", 1)[1]
    if path.startswith("i18n/"):
        keys = {"names.json": NAME_KINDS, "effects.json": {"skills", "bonuses"}}[name]
        ok = isinstance(value, dict) and keys <= value.keys()
    elif name == "artian.json":
        ok = isinstance(value, dict) and {"weapon_types", "performances", "bonuses"} <= value.keys()
    elif name == "quests.json":
        ok = isinstance(value, dict) and len(value) > 0 and all(isinstance(q, dict) and "category" in q
                                                               for q in value.values())
    elif name == "unlocks.json":
        ok = isinstance(value, dict) and {"armor", "talismans", "weapons"} <= value.keys()
    elif name == "recipes.json":
        ok = isinstance(value, dict) and {"armor", "talismans", "weapons"} <= value.keys()
    elif name == "drops.json":
        ok = isinstance(value, dict) and len(value) > 0 and all(
            isinstance(entries, list) and all(isinstance(e, dict) and {"method", "rank", "draws"} <= e.keys()
                                              and isinstance(e["method"], str)
                                              and re.fullmatch(r"RW[0-9]{3}", e["method"])
                                              for e in entries) for entries in value.values())
    elif name == "monsters.json":
        ok = isinstance(value, dict) and len(value) > 0 and all(monster_ok(m) for m in value.values())
    elif name == "charm_rules.json":
        ok = isinstance(value, dict) and {"items", "default_item", "pools", "templates"} <= value.keys()
    elif name == "upgrade.json":
        ok = isinstance(value, dict) and len(value) > 0
    elif name == "save_ids.json":
        ok = isinstance(value, dict) and {"decorations", "talismans", "appraised", "skills", "armor_series",
                                          "weapons", "missions"} <= value.keys()
    elif name == "hunter_rank.json":
        ok = isinstance(value, list) and len(value) > 0 and all(
            isinstance(r, dict) and isinstance(r.get("hr"), int) and isinstance(r.get("point"), int) for r in value
        ) and all(a["point"] <= b["point"] for a, b in zip(value, value[1:]))
    else:
        ok = isinstance(value, list) and len(value) > 0 and all(isinstance(r, dict) and "id" in r for r in value)
    if not ok:
        raise ValueError("unexpected content")


def download(url: str) -> bytes:
    """Fetch one URL over HTTPS.

    Args:
        url: The file URL.

    Returns:
        The response body.

    Raises:
        urllib.error.URLError: On a network or HTTP error.
    """
    req = urllib.request.Request(url, headers={"User-Agent": "mhwilds-data-update"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def main(argv: list[str] | None = None) -> int:
    """Download, check and install the tables.

    Returns:
        0 done, 1 bad arguments or no source, 2 download or check failed.
    """
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", help="GitHub owner/name; default: install.json, else the origin remote")
    ap.add_argument("--branch", help="branch; default: install.json, else origin/HEAD, else the current branch")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[4]), help="repository root")
    args = ap.parse_args(argv)

    root = Path(args.root)
    try:
        repo, branch = source(root, args.repo, args.branch)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    base = f"https://raw.githubusercontent.com/{repo}/{branch}/"
    print(f"source: {base}")

    fetched: dict[str, bytes] = {}
    for path in FILES:
        try:
            body = download(base + path)
            check(path, json.loads(body.decode("utf-8")))
        except (urllib.error.URLError, OSError) as exc:
            print(f"error: {path}: download failed: {exc}; nothing replaced", file=sys.stderr)
            return 2
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            print(f"error: {path}: {exc}; nothing replaced", file=sys.stderr)
            return 2
        fetched[path] = body

    staged: list[tuple[str, Path, str, bool]] = []
    try:
        for path, body in fetched.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            old = hashlib.sha256(target.read_bytes()).hexdigest() if target.exists() else None
            if old == hashlib.sha256(body).hexdigest():
                print(f"{path}: same")
                continue
            fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
            staged.append((path, target, tmp, old is not None))
            with os.fdopen(fd, "wb") as fh:
                fh.write(body)
        for path, target, tmp, existed in staged:
            os.replace(tmp, target)
            print(f"{path}: {'updated' if existed else 'added'}")
    except OSError as exc:
        for _, _, tmp, _ in staged:
            Path(tmp).unlink(missing_ok=True)
        print(f"error: {exc}; temporary files removed", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
