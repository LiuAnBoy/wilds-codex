#!/usr/bin/env python3
"""Install the wilds-codex skills for Claude Code, Codex and Antigravity (App, IDE and agy CLI).

Usage:
    python3 install.py
    python3 install.py --tools claude,codex,antigravity --scope global
    python3 install.py --tools codex --scope project --dir PATH
    python3 install.py --platform steam [--read-save yes|no] [--save-dir PATH]
    python3 install.py --read-save yes|no
    python3 install.py uninstall [--scope global|project] [--dir PATH] [--purge [--yes]]

Without ``--tools`` and ``--scope`` it asks: first which AI tools (arrow keys
move, space toggles, enter confirms), then the scope (global by default). With a
terminal and no ``--platform`` it then asks the platform the game is played on
(Steam, PS5 or other), starting on the current choice; ``--platform steam|ps5|other``
answers it without a terminal, and without a terminal or ``--platform`` the platform
settings stay as they are.

Reading the save is a separate consent. When Steam is chosen with a terminal, the installer first prints
what reading the save gives (builds from owned talismans and decorations, builds within the save's progress,
the missing materials) and a warning (the save holds the Steam ID and what is read stays in ``local/``; only
a copy is read and the original is never changed), then asks ``Allow reading your save? [y/N]``. Yes records
``read_save: true`` and goes on to the save search; no records ``platform: steam`` and ``read_save: false``
and drops ``save_dir``, ``account`` and ``hunter``, with no search. ``--read-save yes|no`` answers it without
a terminal; alone, it changes only that answer on the current install. Without a terminal, Steam with
neither ``--read-save`` nor ``--save-dir`` records ``read_save: false``; ``--save-dir`` implies yes;
``--read-save`` with PS5 or other is a usage error. ``--read-save yes|no`` alone (no ``--tools``,
``--platform``, ``--save-dir`` or ``--source``) changes only that answer in the settings of an existing install,
with no terminal needed and nothing copied or downloaded: the home is the folder this ``install.py`` sits in
when it holds ``install.json``, else the one ``--scope`` (and ``--dir``) names, else the repository it sits in;
a home that does not record the steam platform is a usage error. Nothing reads the save unless ``platform`` is
``steam`` and ``read_save`` is true.

The platform is kept in ``local/settings.json`` of the home (the one user settings
file) through the installed ``savefile.py``. On Steam the installer looks for the
save in Steam's known folders: one save found is recorded, several are listed to
choose from, and none asks for a path, which must lie in a Steam ``userdata`` tree
and hold ``data001Slot.bin`` and is confirmed before it is recorded (an empty
answer records the platform alone). ``--save-dir DIR`` gives that path without a
terminal. The settings keep the platform, ``read_save``, the save folder and the account id the
folder carries; PS5 and other platforms have no save to read.

The skills, ``data/`` and ``i18n/`` go into one home folder that keeps the
repository layout: ``~/.wilds-codex/`` for the global scope, or
``<project>/.wilds-codex/`` for a project. Each chosen tool gets one link per
skill in its own skills folder. Run from a clone of the repository, it copies
from the clone; run alone, it downloads the published repository. A rerun
updates the skills and the data and never touches ``local/``, the user's own
builds, inventory and save copies. ``gemini`` and ``agy`` in ``--tools`` mean
``antigravity``: Gemini CLI was replaced by the Antigravity CLI, and a global
rerun over an install that recorded ``gemini`` removes its links in
``~/.gemini/skills/`` (only those leading into the home) and links Antigravity
instead. ``uninstall`` removes only the links it made
and the files it copied. It keeps ``local/``, and beside it the home's
``install.py`` and ``install.json`` so that ``uninstall --purge`` can still run
later; ``--purge`` deletes the whole home.

Exit codes: 0 done, 1 bad arguments or nothing chosen, 2 download, archive or
file error.
"""

from __future__ import annotations

import argparse
import http.client
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from pathlib import Path, PurePosixPath

REPO = "LiuAnBoy/wilds-codex"
BRANCH = "master"
ARCHIVE = f"https://codeload.github.com/{REPO}/zip/refs/heads/{BRANCH}"
HOME_NAME = ".wilds-codex"
SKILLS = ("mhwilds-build", "mhwilds-sync", "update")
SKILL_ROOT = PurePosixPath(".agents/skills")
COPIED = ("data", "i18n")
MANIFEST = "install.json"
LOCAL = SKILL_ROOT / "mhwilds-build" / "local"
SKIPPED = ("local", "__pycache__", "*.pyc")
PLATFORMS = ("steam", "ps5", "other")
PLATFORM_LABELS = ["Steam（PC）", "PS5", "其他 other"]
WINDOWS = os.name == "nt"

# key: (label, global skills folder under the user's home, project skills folder)
TOOLS = {
    "claude": ("Claude Code", ".claude/skills", ".claude/skills"),
    "codex": ("Codex", ".agents/skills", ".agents/skills"),
    "antigravity": ("Antigravity (App, IDE, agy CLI)", ".gemini/config/skills", ".agents/skills"),
}
# Other names --tools accepts for a tool key. Gemini CLI was replaced by the Antigravity CLI (agy).
TOOL_ALIASES = {"gemini": "antigravity", "agy": "antigravity"}
# The global skills folder of the retired Gemini CLI tool key, cleared on a rerun.
LEGACY_GLOBAL_FOLDER = ".gemini/skills"


class InstallError(Exception):
    """A download, archive or file problem (exit code 2)."""


class UsageError(Exception):
    """Bad arguments or nothing chosen (exit code 1)."""


class Parser(argparse.ArgumentParser):
    """An argument parser that reports bad arguments as a UsageError."""

    def error(self, message: str) -> None:
        """Raise instead of printing the usage and exiting with code 2.

        Args:
            message: argparse's description of the problem.

        Raises:
            UsageError: Always.
        """
        raise UsageError(message)


def check_home(home: Path) -> None:
    """Refuse a home folder that is itself a link.

    Install and uninstall delete and write inside the home, so a home that
    leads somewhere else would reach files this tool never made.

    Args:
        home: The install home.

    Raises:
        InstallError: When the home is a symlink or junction.
    """
    if is_link(home):
        raise InstallError(f"{home} is a link; move it away and run again")


# ---------------------------------------------------------------- prompts


def _read_key() -> str:
    """Read one key press from the terminal.

    Returns:
        ``up``, ``down``, ``space``, ``enter``, ``quit`` or ``""`` for any other key.
    """
    if WINDOWS:
        import msvcrt

        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            return {"H": "up", "P": "down"}.get(msvcrt.getwch(), "")
    else:
        import termios
        import tty

        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                seq = sys.stdin.read(2)
                return {"[A": "up", "[B": "down"}.get(seq, "")
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return {" ": "space", "\r": "enter", "\n": "enter", "q": "quit", "\x03": "quit", "k": "up", "j": "down"}.get(ch, "")


def pick(title: str, labels: list[str], multi: bool, default: int = 0) -> list[int]:
    """Show a list in the terminal and let the user pick from it.

    Args:
        title: The question, printed above the list.
        labels: One line per choice.
        multi: True for a check list (space toggles), False for one choice.
        default: The choice the cursor starts on (and the answer of a one-choice list).

    Returns:
        The indexes chosen, in list order.

    Raises:
        UsageError: When the user quits, or confirms a check list with nothing checked.
    """
    if WINDOWS:
        os.system("")  # turns on ANSI cursor movement in the Windows console
    cursor, chosen = default, set()
    hint = "↑/↓ 移動 move · 空白鍵 space 勾選 toggle · Enter 確認 confirm" if multi else "↑/↓ 移動 move · Enter 確認 confirm"
    print(f"{title}\n  ({hint})")

    def draw(first: bool) -> None:
        if not first:
            sys.stdout.write(f"\x1b[{len(labels)}A")
        for i, label in enumerate(labels):
            mark = ("[x]" if i in chosen else "[ ]") if multi else ("(•)" if i == cursor else "( )")
            arrow = ">" if i == cursor else " "
            sys.stdout.write(f"\x1b[2K {arrow} {mark} {label}\n")
        sys.stdout.flush()

    draw(True)
    while True:
        key = _read_key()
        if key == "up":
            cursor = (cursor - 1) % len(labels)
        elif key == "down":
            cursor = (cursor + 1) % len(labels)
        elif key == "space" and multi:
            chosen ^= {cursor}
        elif key == "enter":
            if not multi:
                return [cursor]
            if chosen:
                return sorted(chosen)
            print("  請至少勾選一個 / choose at least one (space)")
            draw(True)
            continue
        elif key == "quit":
            raise UsageError("cancelled")
        draw(False)


# ---------------------------------------------------------------- links


def is_link(path: Path) -> bool:
    """Tell whether a path is a symlink or a Windows junction.

    Args:
        path: The path to test.

    Returns:
        True for a link, whether or not its target exists.
    """
    try:
        os.readlink(path)
        return True
    except (OSError, ValueError):
        return False


def points_into(path: Path, home: Path) -> bool:
    """Tell whether a link leads into the home folder.

    Args:
        path: A link.
        home: The install home.

    Returns:
        True when the link's resolved target lies inside ``home``.
    """
    target = Path(os.path.realpath(path))
    real_home = Path(os.path.realpath(home))
    return target == real_home or real_home in target.parents


def make_link(path: Path, target: Path, relative: bool) -> None:
    """Create a folder link: a symlink, or a junction on Windows.

    Args:
        path: Where the link goes.
        target: The folder it points to.
        relative: Write a relative symlink (ignored for a junction).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    if WINDOWS:
        import _winapi

        _winapi.CreateJunction(str(target), str(path))
    else:
        dest = os.path.relpath(target, path.parent) if relative else str(target)
        os.symlink(dest, path, target_is_directory=True)


def remove_link(path: Path) -> None:
    """Remove a folder link without touching its target.

    Args:
        path: A symlink or junction.
    """
    if WINDOWS:
        os.rmdir(path)
    else:
        os.unlink(path)


# ---------------------------------------------------------------- source


def is_repo(root: Path) -> bool:
    """Tell whether a folder holds this repository's layout.

    Args:
        root: The folder to test.

    Returns:
        True when the three skills, ``data/`` and ``i18n/`` are there.
    """
    return all((root / SKILL_ROOT / s / "SKILL.md").is_file() for s in SKILLS) and all(
        (root / d).is_dir() for d in COPIED)


def download(dest: Path) -> Path:
    """Download the published repository and extract the parts that are installed.

    Args:
        dest: An empty folder to extract into.

    Returns:
        ``dest``, now holding the repository layout.

    Raises:
        InstallError: When the download fails or the archive is bad.
    """
    print(f"下載 downloading {ARCHIVE}")
    wanted = [SKILL_ROOT / s for s in SKILLS] + [PurePosixPath(d) for d in COPIED] + [PurePosixPath("install.py")]
    real_dest = dest.resolve()
    try:
        with urllib.request.urlopen(ARCHIVE, timeout=120) as resp:
            body = resp.read()
        archive = zipfile.ZipFile(io.BytesIO(body))
        for info in archive.infolist():
            parts = PurePosixPath(info.filename).parts[1:]  # drop the "<repo>-<branch>/" folder
            if not parts or info.is_dir():
                continue
            rel = PurePosixPath(*parts)
            if info.filename.startswith("/") or ".." in parts or "\\" in info.filename:
                raise InstallError(f"unsafe path in the archive: {info.filename}")
            if not any(rel == w or w in rel.parents for w in wanted):
                continue
            if any(p in ("local", "__pycache__") for p in parts) or (info.external_attr >> 16) & 0o170000 == 0o120000:
                continue
            out = (dest / rel).resolve()
            if real_dest not in out.parents:
                raise InstallError(f"unsafe path in the archive: {info.filename}")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(archive.read(info))
    except (urllib.error.URLError, http.client.HTTPException, zipfile.BadZipFile, zlib.error, OSError) as exc:
        raise InstallError(f"cannot download or unpack {ARCHIVE}: {exc}") from exc
    if not is_repo(dest):
        raise InstallError("the downloaded archive does not hold the skills and the data")
    return dest


# ---------------------------------------------------------------- install


def home_for(scope: str, project: Path) -> Path:
    """Return the install home of a scope.

    Args:
        scope: ``global`` or ``project``.
        project: The project folder (used for ``project``).

    Returns:
        The home folder path.
    """
    return (Path.home() if scope == "global" else project) / HOME_NAME


def link_paths(scope: str, project: Path, tools: list[str]) -> list[Path]:
    """List the link paths the chosen tools need, without duplicates.

    Args:
        scope: ``global`` or ``project``.
        project: The project folder.
        tools: Tool keys.

    Returns:
        One path per skill and distinct skills folder.
    """
    base = Path.home() if scope == "global" else project
    folders: list[str] = []
    for tool in tools:
        folder = TOOLS[tool][1 if scope == "global" else 2]
        if folder not in folders:
            folders.append(folder)
    return [base / f / s for f in folders for s in SKILLS]


def copy_files(source: Path, home: Path) -> None:
    """Copy the skills, the data and ``install.py`` into the home, keeping ``local/``.

    Args:
        source: A folder with the repository layout.
        home: The install home.

    Raises:
        OSError: When a file cannot be copied.
    """
    ignore = shutil.ignore_patterns(*SKIPPED)
    for skill in SKILLS:
        src, dst = source / SKILL_ROOT / skill, home / SKILL_ROOT / skill
        dst.mkdir(parents=True, exist_ok=True)
        for child in dst.iterdir():
            if child.name == "local":
                continue
            if child.is_dir() and not is_link(child):
                shutil.rmtree(child)
            else:
                child.unlink()
        for child in src.iterdir():
            if child.name in ("local", "__pycache__"):
                continue
            if child.is_dir():
                shutil.copytree(child, dst / child.name, ignore=ignore)
            else:
                shutil.copy2(child, dst / child.name)
    for folder in COPIED:
        if (home / folder).exists():
            shutil.rmtree(home / folder)
        shutil.copytree(source / folder, home / folder, ignore=ignore)
    me = source / "install.py"
    shutil.copy2(me if me.is_file() else Path(__file__).resolve(), home / "install.py")
    local = home / LOCAL
    local.mkdir(parents=True, exist_ok=True)
    if not (local / ".gitignore").exists():
        (local / ".gitignore").write_text("*\n", encoding="utf-8")


def read_manifest(home: Path) -> dict:
    """Read the home's ``install.json``.

    Args:
        home: The install home.

    Returns:
        The manifest, or an empty dict when there is none.

    Raises:
        InstallError: When the file exists but cannot be read.
    """
    path = home / MANIFEST
    if not path.exists():
        return {}
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InstallError(f"cannot read {path}: {exc}") from exc
    if isinstance(manifest, dict):
        links, tools = manifest.get("links", []), manifest.get("tools", [])
    else:
        links = tools = None
    if not (isinstance(links, list) and isinstance(tools, list) and all(isinstance(x, str) for x in links + tools)):
        raise InstallError(f"{path} is not an install record; move it away and run again")
    return manifest


def write_manifest(home: Path, manifest: dict) -> None:
    """Write ``install.json`` atomically.

    Args:
        home: The install home.
        manifest: The content.

    Raises:
        OSError: When the file cannot be written.
    """
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=home, delete=False, suffix=".tmp") as tmp:
        json.dump(manifest, tmp, ensure_ascii=False, indent=2)
        tmp.write("\n")
    os.replace(tmp.name, home / MANIFEST)


def install(tools: list[str], scope: str, project: Path, source: Path | None, platform: str | None = None,
            save_dir: str | None = None, interactive: bool = False, read_save: bool | None = None) -> None:
    """Install the skills for the chosen tools.

    Args:
        tools: Tool keys.
        scope: ``global`` or ``project``.
        project: The project folder.
        source: A clone to copy from, or None to use this file's clone or download.
        platform: ``steam``, ``ps5`` or ``other`` to record in the settings, or None to leave them as they are.
        save_dir: With Steam, a save folder or Steam folder to take the save from instead of searching.
        interactive: Whether a terminal is there to ask in.
        read_save: The ``--read-save`` answer for a Steam platform, or None when it was not given.

    Raises:
        InstallError: When a download, archive or file step fails.
        UsageError: When the source is the home itself, or ``save_dir`` holds no usable save.
    """
    home = home_for(scope, project)
    check_home(home)
    here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        if source is None:
            source = here if is_repo(here) and here.resolve() != home.resolve() else download(Path(tmp))
        elif not is_repo(source):
            raise UsageError(f"{source} does not hold the skills and the data")
        if source.resolve() == home.resolve():
            raise UsageError(f"the source {source} is the install home itself")
        print(f"安裝到 installing into {home}")
        try:
            home.mkdir(parents=True, exist_ok=True)
            copy_files(source, home)
        except OSError as exc:
            raise InstallError(f"cannot copy into {home}: {exc}") from exc

    old = read_manifest(home)
    retired = []
    if "gemini" in old.get("tools", []):
        # The install was made for the retired Gemini CLI: keep the skills reachable through Antigravity,
        # and drop the old global links, which the agy CLI would otherwise list a second time.
        if "antigravity" not in tools:
            tools = [*tools, "antigravity"]
        legacy_folder = Path.home() / LEGACY_GLOBAL_FOLDER
        for raw in old.get("links", []):
            path = Path(raw)
            if scope == "global" and path.parent == legacy_folder and is_link(path) and points_into(path, home):
                try:
                    remove_link(path)
                except OSError as exc:
                    raise InstallError(f"cannot remove {path}: {exc}") from exc
                retired.append(path)
    links = [p for p in old.get("links", []) if is_link(Path(p)) and points_into(Path(p), home)]
    made, skipped = [], []
    for path in link_paths(scope, project, tools):
        target = home / SKILL_ROOT / path.name
        try:
            if is_link(path):
                if not points_into(path, home):
                    skipped.append(path)
                    continue
                remove_link(path)
            elif path.exists():
                skipped.append(path)
                continue
            make_link(path, target, relative=scope == "project")
        except OSError as exc:
            raise InstallError(f"cannot link {path}: {exc}") from exc
        made.append(path)
        if str(path) not in links:
            links.append(str(path))

    manifest = {
        "repo": REPO,
        "branch": BRANCH,
        "scope": scope,
        "tools": sorted((set(old.get("tools", [])) - set(TOOL_ALIASES)) | set(tools)),
        "links": links,
        "installed": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    try:
        write_manifest(home, manifest)
    except OSError as exc:
        raise InstallError(f"cannot write {home / MANIFEST}: {exc}") from exc

    if platform:
        configure_platform(home, platform, save_dir, interactive, read_save)
    for path in retired:
        print(f"  移除 removed {path} (Gemini CLI 已由 Antigravity CLI 取代 / Gemini CLI was replaced by the Antigravity CLI)")
    for path in made:
        print(f"  連結 linked  {path}")
    for path in skipped:
        print(f"  略過 skipped {path} (已存在且不是本工具建立的 / exists and is not ours)")
    print(f"完成 done: {', '.join(TOOLS[t][0] for t in tools)}。請重新開啟 AI 工具 / restart the AI tools.")


# ---------------------------------------------------------------- platform


def load_savefile(home: Path):
    """Load the ``savefile.py`` the install just copied, by file path.

    Args:
        home: The install home.

    Returns:
        The module, whose settings file is the home's ``local/settings.json``.
    """
    path = home / SKILL_ROOT / "mhwilds-sync" / "scripts" / "savefile.py"
    spec = importlib.util.spec_from_file_location("savefile", path)
    module = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = keep
    return module


def settings_home(scope: str | None, project: Path) -> Path:
    """Find the folder whose ``local/settings.json`` a bare ``--read-save`` changes.

    The order is: the folder this ``install.py`` sits in when it holds ``install.json`` (an install home),
    else the home of ``--scope`` and ``--dir``, else the repository this file sits in.

    Args:
        scope: ``global`` or ``project`` when given, else None.
        project: The project folder (used for ``project``).

    Returns:
        A folder that holds the skills and, under them, ``local/``.

    Raises:
        UsageError: When no such folder is found.
    """
    here = Path(__file__).resolve().parent
    home = here if (here / MANIFEST).is_file() else home_for(scope, project) if scope else None
    if home is None and is_repo(here):
        home = here
    if home is None or not (home / SKILL_ROOT / "mhwilds-sync" / "scripts" / "savefile.py").is_file():
        raise UsageError("no install found; run this from an install home, or pass --scope [--dir]")
    return home


def current_platform(home: Path) -> str | None:
    """Read the platform an earlier install recorded.

    Args:
        home: The install home.

    Returns:
        ``steam``, ``ps5`` or ``other``, or None when none is recorded or the file cannot be read.
    """
    try:
        value = json.loads((home / LOCAL / "settings.json").read_text(encoding="utf-8")).get("platform")
    except (OSError, ValueError, AttributeError):
        return None
    return value if value in PLATFORMS else None


READ_SAVE_WARNING = """\
讀取存檔 / Reading your save
  好處 / What you get:
  - 用你持有的護石與裝飾品配裝。
    Build from the talismans and decorations you own.
  - 依你的進度，只用做得出來或刷得到的裝備配裝。
    Build with only the gear your progress lets you make or farm.
  - 配裝後列出每套還缺的素材。
    List the materials each set still lacks.
  警告 / Warning:
  - 存檔裡有你的 Steam ID；讀到的內容只留在這台電腦的 local/，不會上傳或提交。
    The save holds your Steam ID; what is read stays only in local/ on this machine, never uploaded or committed.
  - 只讀存檔的複本，Steam 資料夾裡的原始存檔不會被更動。
    Only a copy is read; the original save in the Steam folder is never changed."""
READ_SAVE_LATER = """\
之後想改：重新執行安裝程式、執行 python3 {install} --read-save yes|no，或請 AI 允許讀取存檔。
You can change this later: rerun the installer, run python3 {install} --read-save yes|no, or ask the AI to allow reading the save."""


def _ask_read_save() -> bool:
    """Print what reading the save means and ask whether to allow it.

    Returns:
        True only for an explicit yes.
    """
    print(READ_SAVE_WARNING)
    return input("允許讀取存檔？ / Allow reading your save? [y/N] ").strip().lower() in ("y", "yes")


def _choose_save(sf, found: list, interactive: bool):
    """Pick one save of several accounts, or None when there is no terminal to ask in."""
    if len(found) == 1:
        return found[0]
    if not interactive:
        return None
    labels = [f"帳號 account {steamid64 - sf.STEAM64_BASE}  {folder}" for folder, steamid64 in found]
    return found[pick("有多個 Steam 帳號有存檔，選一個 / Several accounts have a save, pick one", labels,
                      multi=False)[0]]


def _ask_save(sf):
    """Ask for a save folder until one holds a save and is confirmed.

    Args:
        sf: The loaded ``savefile`` module.

    Returns:
        (folder, steamid64), or None when the answer is empty.
    """
    while True:
        typed = input("找不到 Steam 存檔。請輸入存檔資料夾路徑（留空略過） / Save folder not found; enter its path "
                      "(empty to skip): ").strip().strip("\"'")
        if not typed:
            return None
        found = sf.find_in(typed)
        if not found:
            print("  這裡沒有存檔（要在 Steam 的 userdata 底下，且有 data001Slot.bin） / "
                  "no save here (it must lie in Steam's userdata and hold data001Slot.bin)")
            continue
        chosen = _choose_save(sf, found, True)
        print(f"  存檔 save: {chosen[0]}（帳號 account {chosen[1] - sf.STEAM64_BASE}）")
        if input("  確認？ confirm [Y/n] ").strip().lower() in ("", "y", "yes"):
            return chosen


def configure_platform(home: Path, platform: str, save_dir: str | None, interactive: bool,
                       read_save: bool | None = None) -> None:
    """Record the platform and, for Steam, the consent, the save folder and account in ``local/settings.json``.

    For Steam the consent is ``read_save`` when given, else yes when ``save_dir`` is given, else asked
    in a terminal, else no. No records ``read_save: false``, drops ``save_dir``, ``account`` and ``hunter``
    and searches nothing. Yes records ``read_save: true`` and finds the save; a bare ``--read-save yes``
    on an install that already records a save keeps it.

    Args:
        home: The install home, which already holds ``savefile.py``.
        platform: ``steam``, ``ps5`` or ``other``.
        save_dir: A path to a save folder or a Steam folder, or None to search.
        interactive: Whether a terminal is there to ask in.
        read_save: The ``--read-save`` answer, or None when it was not given.

    Raises:
        UsageError: When ``save_dir`` holds no save, or several and there is no terminal to choose in.
        InstallError: When the settings cannot be written.
    """
    sf = load_savefile(home)
    changes: dict = {"platform": platform}
    try:
        if platform == "steam":
            asked = read_save is None and not save_dir and interactive
            allowed = _ask_read_save() if asked else (read_save if read_save is not None else bool(save_dir))
            changes["read_save"] = allowed
            if not allowed:
                changes.update(save_dir=None, account=None, hunter=None)
                sf.save_settings(changes)
                print(f"平台 platform: {platform}；不讀取存檔 save reading: off")
                print(READ_SAVE_LATER.format(install=home / "install.py"))
                return
            if read_save is not None and not save_dir and not asked:
                kept = sf.load_settings()
                if kept.get("platform") == "steam" and kept.get("save_dir") and kept.get("account"):
                    sf.save_settings(changes)
                    print(f"平台 platform: {platform}；允許讀取存檔 save reading: on")
                    print(READ_SAVE_LATER.format(install=home / "install.py"))
                    return
            found = sf.find_in(save_dir) if save_dir else sf.find_saves(None, None)
            if save_dir and not found:
                raise UsageError("no MH Wilds save under the given folder; give a Steam userdata folder or a win64_save folder")
            chosen = _choose_save(sf, found, interactive) if found else (_ask_save(sf) if interactive else None)
            if chosen:
                folder, steamid64 = chosen
                account = str(steamid64 - sf.STEAM64_BASE)
                if not interactive or len(found) == 1:
                    print(f"存檔 save: {folder}（帳號 account {account}）")
                if sf.load_settings().get("account") not in (None, account):
                    changes["hunter"] = None
                changes.update(save_dir=str(folder), account=account)
            elif save_dir:
                raise UsageError("several accounts have a save there; pass the win64_save folder of one")
            else:
                print("沒有記錄存檔位置；之後執行 sync.py 會再找 / no save recorded; sync.py searches again later")
        sf.save_settings(changes)
    except sf.SaveError as exc:
        raise InstallError(str(exc)) from exc
    print(f"平台 platform: {platform}" + ("；允許讀取存檔 save reading: on" if platform == "steam" else ""))
    if platform == "steam":
        print(READ_SAVE_LATER.format(install=home / "install.py"))


# ---------------------------------------------------------------- uninstall


def uninstall(scope: str, project: Path, purge: bool, yes: bool) -> None:
    """Remove the links and files an install made.

    Args:
        scope: ``global`` or ``project``.
        project: The project folder.
        purge: Also delete ``local/`` (builds, inventory, save copies).
        yes: Skip the purge confirmation.

    Raises:
        UsageError: When nothing is installed there, or a purge is not confirmed.
        InstallError: When a file cannot be removed.
    """
    home = home_for(scope, project)
    check_home(home)
    manifest = read_manifest(home)
    if not manifest:
        raise UsageError(f"nothing installed at {home}")
    local = home / LOCAL
    has_local = local.exists() and any(p.name != ".gitignore" for p in local.iterdir())
    if purge and has_local and not yes:
        if not sys.stdin.isatty():
            raise UsageError("--purge deletes local/; confirm in a terminal or add --yes")
        answer = input(f"刪除 {local}（配裝記錄、持有清單、存檔備份）? 輸入 yes 確認 / type yes to delete: ")
        if answer.strip().lower() != "yes":
            raise UsageError("purge not confirmed; nothing removed")
    try:
        for raw in manifest.get("links", []):
            path = Path(raw)
            if is_link(path) and points_into(path, home):
                remove_link(path)
                print(f"  移除 removed {path}")
            elif path.exists() or is_link(path):
                print(f"  略過 skipped {path} (不是指向 {home} 的連結 / not a link into {home})")
        if purge or not has_local:
            shutil.rmtree(home)
            print(f"移除 removed {home}")
            return
        # install.py and a manifest with no links stay beside the kept local/,
        # so a later `<home>/install.py uninstall --purge` can still run and delete it.
        write_manifest(home, {"repo": manifest.get("repo", REPO), "branch": manifest.get("branch", BRANCH),
                              "scope": scope, "tools": [], "links": [],
                              "installed": manifest.get("installed", "")})
        for folder in COPIED:
            if (home / folder).exists():
                shutil.rmtree(home / folder)
        for skill in SKILLS:
            skill_dir = home / SKILL_ROOT / skill
            if not skill_dir.exists():
                continue
            for child in skill_dir.iterdir():
                if skill == "mhwilds-build" and child.name == "local":
                    continue
                if child.is_dir() and not is_link(child):
                    shutil.rmtree(child)
                else:
                    child.unlink()
            if skill != "mhwilds-build":
                skill_dir.rmdir()
    except OSError as exc:
        raise InstallError(f"cannot remove from {home}: {exc}") from exc
    print(f"保留個人資料 kept your data: {local}（要一併刪除請加 --purge / add --purge to delete it）")


# ---------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments, ask what is missing, and install or uninstall.

    Args:
        argv: Command-line arguments without the program name.

    Returns:
        The exit code.
    """
    if sys.version_info < (3, 9):
        print("error: Python 3.9 or later is needed", file=sys.stderr)
        return 1
    ap = Parser(description=__doc__.splitlines()[0])
    ap.add_argument("action", nargs="?", choices=("install", "uninstall"), default="install")
    ap.add_argument("--tools", help="comma-separated: " + ",".join(TOOLS) + " (gemini and agy mean antigravity)")
    ap.add_argument("--scope", choices=("global", "project"), help="default: global")
    ap.add_argument("--dir", default=".", help="project folder for --scope project (default: current folder)")
    ap.add_argument("--source", help="a clone of the repository to copy from")
    ap.add_argument("--platform", choices=PLATFORMS, help="the platform the game is played on; asked when omitted")
    ap.add_argument("--save-dir", help="Steam only: a win64_save folder, or a Steam folder that holds userdata")
    ap.add_argument("--read-save", choices=("yes", "no"), help="Steam only: allow or refuse reading your save; "
                    "asked when Steam is chosen in a terminal")
    ap.add_argument("--purge", action="store_true", help="uninstall: also delete local/")
    ap.add_argument("--yes", action="store_true", help="uninstall --purge: do not ask")
    try:
        args = ap.parse_args(argv)
        project = Path(args.dir).resolve()
        interactive = sys.stdin.isatty() and sys.stdout.isatty()
        if args.action == "uninstall":
            if args.yes and not args.purge:
                raise UsageError("--yes only goes with --purge")
            uninstall(args.scope or "global", project, args.purge, args.yes)
            return 0
        if args.purge or args.yes:
            raise UsageError("--purge and --yes only go with uninstall")
        if args.read_save and not (args.tools or args.platform or args.save_dir or args.source):
            home = settings_home(args.scope, project)
            if current_platform(home) != "steam":
                raise UsageError("--read-save needs an install that records the steam platform; "
                                 "run the installer with --platform steam first")
            configure_platform(home, "steam", None, False, args.read_save == "yes")
            return 0
        if args.tools:
            named = [t.strip().lower() for t in args.tools.split(",") if t.strip()]
            tools = list(dict.fromkeys(TOOL_ALIASES.get(t, t) for t in named))
            unknown = [t for t in tools if t not in TOOLS]
            if unknown or not tools:
                raise UsageError(f"--tools takes {','.join(TOOLS)}, got {args.tools!r}")
        elif interactive:
            keys = list(TOOLS)
            tools = [keys[i] for i in pick("要安裝給哪些 AI 工具？ / Install for which AI tools?",
                                           [TOOLS[k][0] for k in keys], multi=True)]
        else:
            raise UsageError("no terminal to ask in; pass --tools and --scope")
        if args.scope:
            scope = args.scope
        elif interactive and not args.tools:
            scope = ("global", "project")[pick(
                "安裝範圍？ / Scope?",
                [f"全域 global（所有專案共用，{Path.home() / HOME_NAME}）",
                 f"專案 project（只有這個資料夾，{project / HOME_NAME}）"], multi=False)[0]]
        else:
            scope = "global"
        if args.read_save and args.platform in ("ps5", "other"):
            raise UsageError("--read-save only goes with --platform steam")
        if args.read_save and not args.platform and current_platform(home_for(scope, project)) in ("ps5", "other"):
            raise UsageError("--read-save only goes with the steam platform; this install records another one")
        platform = args.platform or ("steam" if args.save_dir or args.read_save else None)
        if args.save_dir and platform != "steam":
            raise UsageError("--save-dir only goes with --platform steam")
        if args.save_dir and args.read_save == "no":
            raise UsageError("--save-dir needs --read-save yes (or leave --read-save out)")
        read_save = None if args.read_save is None else args.read_save == "yes"
        if platform is None and interactive:
            current = current_platform(home_for(scope, project))
            platform = PLATFORMS[pick("玩的是哪個平台？ / Which platform do you play on?", PLATFORM_LABELS,
                                      multi=False, default=PLATFORMS.index(current) if current else 0)[0]]
        install(tools, scope, project, Path(args.source).resolve() if args.source else None, platform,
                args.save_dir, interactive, read_save)
    except UsageError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except InstallError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("error: cancelled", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
