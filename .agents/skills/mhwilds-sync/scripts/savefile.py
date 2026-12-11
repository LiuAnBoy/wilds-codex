"""The shared reader of the MH Wilds Steam (PC) save, and the settings that say which save to read.

Every script that reads the save goes through this module: the sync, the progress lookup, the
solver, ``sets.py`` and the installer. It holds the one copy of the rules around a save:

- ``copy_save`` copies the save folder (``shutil.copy2``, metadata kept) to a temporary folder and
  returns the bytes of the copy; the Steam folder is opened for nothing else and never written. The
  first copy of a day is also kept in ``mhwilds-build/local/save-backup/<date>/``.
- The copy is decrypted in memory:

      file   "DSSS", version 2, flags 0x18 (Mandarin | Deflate), data at 0x10,
             decrypted length (u64) at end-12, murmur3 of the file at end-4
      crypt  blocks of n*0x4000 bytes, each after 0x210 bytes of key metadata; a SplitMix64
             stream (each output fed back as the next state) seeded with a game constant and
             the steamid64 gives each block's AES-128-OFB key and iv
      body   raw deflate after a 24-byte header, then self-describing classes: field name
             hash (murmur3), type, value

- ``load_settings``, ``save_settings``, ``check_settings`` and ``configured`` handle
  ``mhwilds-build/local/settings.json``, the one settings file: ``lang``, ``platform``
  (``steam``, ``ps5`` or ``other``), ``read_save`` (true when the user allowed reading the save),
  ``save_dir``, ``account`` and ``hunter``.
- ``snapshot`` turns one hunter of a decrypted save into game ids through ``data/save_ids.json``.

Only the Steam version has a readable save. Standard library only.
"""
from __future__ import annotations

import datetime
import glob
import json
import os
import shutil
import struct
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LOCAL = HERE.parents[1] / "mhwilds-build" / "local"
SETTINGS = LOCAL / "settings.json"
APPID = "2246340"
STEAM64_BASE = 76561197960265728
SEED = 0x7A36955255266CED
MASK = (1 << 64) - 1
PLATFORMS = ("steam", "ps5", "other")
# Where Steam keeps userdata: native Windows, WSL, Linux and Proton.
STEAM_ROOTS = [os.path.expandvars(r"%ProgramFiles(x86)%\Steam\userdata"),
               "/mnt/c/Program Files (x86)/Steam/userdata", "~/.local/share/Steam/userdata", "~/.steam/steam/userdata"]
# Category_Gender of an equipment box row.
CAT_ARMOR = (0, 1)
CAT_WEAPON = 13
CAT_TALISMAN = 21
CAT_EMPTY = 141


class SaveError(Exception):
    """A save that cannot be found, read or understood, or settings that disagree."""


# --- AES-128 (encryption only: OFB decrypts with the forward cipher) ---------------------

def _sbox() -> list[int]:
    box, p, q = [0] * 256, 1, 1
    while True:
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        q ^= q << 1
        q ^= q << 2
        q ^= q << 4
        q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q ^ ((q << 1 | q >> 7) & 0xFF) ^ ((q << 2 | q >> 6) & 0xFF) ^ ((q << 3 | q >> 5) & 0xFF) \
            ^ ((q << 4 | q >> 4) & 0xFF)
        box[p] = x ^ 0x63
        if p == 1:
            break
    box[0] = 0x63
    return box


SBOX = _sbox()
XT = [((b << 1) ^ (0x1B if b & 0x80 else 0)) & 0xFF for b in range(256)]


def _expand(key: bytes) -> list[list[int]]:
    w = [list(key[i:i + 4]) for i in range(0, 16, 4)]
    rcon = 1
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = [SBOX[t[1]] ^ rcon, SBOX[t[2]], SBOX[t[3]], SBOX[t[0]]]
            rcon = XT[rcon]
        w.append([a ^ b for a, b in zip(w[i - 4], t)])
    return [sum(w[r * 4:r * 4 + 4], []) for r in range(11)]


def _encrypt_block(rk: list[list[int]], block: list[int]) -> list[int]:
    s = [b ^ k for b, k in zip(block, rk[0])]
    for r in range(1, 11):
        s = [SBOX[b] for b in s]
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]  # shift rows (column-major state)
        if r != 10:
            out = []
            for c in range(4):
                a = s[4 * c:4 * c + 4]
                t = a[0] ^ a[1] ^ a[2] ^ a[3]
                out += [a[i] ^ t ^ XT[a[i] ^ a[(i + 1) % 4]] for i in range(4)]
            s = out
        s = [b ^ k for b, k in zip(s, rk[r])]
    return s


def aes128_ofb(key: bytes, iv: bytes, data: bytes) -> bytes:
    """AES-128 in OFB mode; the same call encrypts and decrypts.

    Args:
        key: The 16-byte key.
        iv: The 16-byte initialisation vector.
        data: The bytes to transform.

    Returns:
        The transformed bytes, as long as ``data``.
    """
    rk, block, out = _expand(key), list(iv), bytearray()
    for i in range(0, len(data), 16):
        block = _encrypt_block(rk, block)
        out += bytes(a ^ b for a, b in zip(data[i:i + 16], block))
    return bytes(out)


# --- Save container -----------------------------------------------------------------------

def _next(state: int) -> int:
    """One SplitMix64 step; the game keeps the output as the next state."""
    z = (state + 0x9E3779B97F4A7C15) & MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def decrypt(raw: bytes, steamid64: int) -> bytes:
    """Decrypt and inflate a save file into its class stream.

    Args:
        raw: The bytes of ``data001Slot.bin``.
        steamid64: The 64-bit Steam id the save belongs to.

    Returns:
        The inflated class stream.

    Raises:
        SaveError: On a truncated file, a file that is not a version-2 Mandarin and Deflate save,
            or a wrong key.
    """
    try:
        return _decrypt(raw, steamid64)
    except struct.error as exc:
        raise SaveError("the save file is truncated or damaged") from exc


def _decrypt(raw: bytes, steamid64: int) -> bytes:
    """``decrypt`` without the ``struct.error`` wrapping; raises it on a short file."""
    magic, version, flags = struct.unpack_from("<4sII", raw)
    if magic != b"DSSS" or version != 2 or flags != 0x18:
        raise SaveError(f"not a PC MH Wilds save (magic {magic!r}, version {version}, flags {flags:#x})")
    out_len = struct.unpack_from("<Q", raw, len(raw) - 12)[0]
    enc = raw[16:]
    sizes, state = [], SEED
    for _ in range((1 if out_len & 0x3FFF else 0) + (out_len >> 14)):
        sizes.append((state & 7) + 1)
        state = _next(state)
    state = (state + (~steamid64 & MASK)) & MASK
    out, pos, left = bytearray(), 0, out_len
    for size in sizes:
        size *= 0x4000
        key, iv = bytearray(16), bytearray(16)
        for j in range(16):
            state = _next(state)
            key[j], iv[j] = state & 0xFF, (state >> 8) & 0xFF
        for _ in range(0x210):  # the block's key metadata, not needed to decrypt
            state = _next(state)
        out += aes128_ofb(bytes(key), bytes(iv), enc[pos + 0x210:pos + 0x210 + min(size, left)])
        pos += size + 0x210
        if left <= size:
            break
        left -= size
    _, _, csize, dsize = struct.unpack_from("<QIIQ", out, 0)
    try:
        body = zlib.decompress(bytes(out[24:24 + csize]), -15)
    except zlib.error as exc:
        raise SaveError(f"cannot inflate the save: wrong Steam account? ({exc})") from exc
    if len(body) != dsize:
        raise SaveError(f"inflated {len(body)} bytes, the header says {dsize}")
    return body


def murmur3(data: bytes, seed: int = 0xFFFFFFFF) -> int:
    """MurmurHash3 x86 32-bit: the save's field name hashes.

    Args:
        data: The bytes to hash.
        seed: The hash seed; the save uses 0xFFFFFFFF.

    Returns:
        The unsigned 32-bit hash.
    """
    c1, c2, h, n = 0xCC9E2D51, 0x1B873593, seed, len(data)
    rot = lambda x, r: ((x << r) | (x >> (32 - r))) & 0xFFFFFFFF  # noqa: E731
    for i in range(0, n - n % 4, 4):
        k = rot((int.from_bytes(data[i:i + 4], "little") * c1) & 0xFFFFFFFF, 15) * c2 & 0xFFFFFFFF
        h = (rot(h ^ k, 13) * 5 + 0xE6546B64) & 0xFFFFFFFF
    if n % 4:
        h ^= rot((int.from_bytes(data[n - n % 4:], "little") * c1) & 0xFFFFFFFF, 15) * c2 & 0xFFFFFFFF
    h ^= n
    h = ((h ^ (h >> 16)) * 0x85EBCA6B) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 0xC2B2AE35) & 0xFFFFFFFF
    return h ^ (h >> 16)


# Only these fields are needed; every other field is skipped by its encoded size.
WANTED = ["_Data", "CharName", "_BasicData", "HunterPoint", "_Equip", "_EquipBox", "_AccessoryBox",
          "Category_Gender", "FreeVal0", "FreeVal1", "GrindingNum", "BonusByCreating", "BowgunCustomizeId",
          "EquipmentAccessoryIdArray", "ID", "Num", "_Item", "_BoxItem", "ItemIdFixed", "_Mission",
          "_MissionClearFlag", "_Value", "_EnemyReport", "_Boss", "_Zako", "_Animal", "FixedId", "EnemyState",
          "SlayingNum", "CaptureNum"]
NAMES = {murmur3(n.encode()): n for n in WANTED}
SCALAR = {1: None, 2: "<?", 3: "<b", 4: "<B", 5: "<h", 6: "<H", 7: "<i", 8: "<I", 9: "<q", 10: "<Q", 11: "<f",
          12: "<d", 13: "<B", 14: "<H"}
ENUM = {1: "<b", 2: "<h", 4: "<i", 8: "<q"}


class Reader:
    """The class stream: a class is a field count, a type hash and its fields.

    A wanted field that the stream stores as an opaque struct (type 0x10) comes back as its raw
    bytes; every other unwanted field is skipped by its encoded size.
    """

    def __init__(self, body: bytes) -> None:
        self.b, self.p, self.keep = body, 0, False

    def _u32(self) -> int:
        v = struct.unpack_from("<I", self.b, self.p)[0]
        self.p += 4
        return v

    def _align(self, a: int) -> None:
        self.p = (self.p + a - 1) & ~(a - 1)

    def _sized(self, kind: int, size: int):
        if size != 1:
            self._align(size)
        if kind == -1:
            return self.array()
        if kind == 0x10:
            raw = self.b[self.p:self.p + size] if self.keep else None
            self.p += size
            return raw
        fmt = ENUM[size] if kind == 1 else SCALAR[kind]
        v = struct.unpack_from(fmt, self.b, self.p)[0]
        self.p += struct.calcsize(fmt)
        return v

    def _string(self) -> str:
        self._align(4)
        n = self._u32()
        v = self.b[self.p:self.p + 2 * n].decode("utf-16le", "replace")
        self.p += 2 * n
        return v

    def value(self, kind: int):
        if kind == -1:
            return self.array()
        if kind == 0x11:
            return self.cls()
        if kind == 0xF:
            return self._string()
        self._align(4)
        return self._sized(kind, self._u32())

    def array(self) -> list:
        self._align(4)
        member, size, n, of_classes = struct.unpack_from("<iIIi", self.b, self.p)
        self.p += 16
        if of_classes == 1:
            if self._u32() == 0xFFEEFFEE:
                self.p += 4 * n
            else:
                self.p -= 4
        out = [self.cls() if of_classes == 1 else (self._string() if member == 0xF else self._sized(member, size))
               for _ in range(n)]
        self._align(4)
        return out

    def cls(self) -> dict:
        count, _ = struct.unpack_from("<II", self.b, self.p)
        self.p += 8
        obj = {}
        for _ in range(count):
            name, kind = struct.unpack_from("<Ii", self.b, self.p)
            self.p += 8
            self.keep = name in NAMES
            v = self.value(kind)
            if name in NAMES:
                obj[NAMES[name]] = v
            self._align(4)
        return obj


# --- Settings -------------------------------------------------------------------------------

def load_settings() -> dict:
    """Read ``local/settings.json``.

    Returns:
        The settings; an empty dict when the file does not exist.

    Raises:
        SaveError: When the file exists but is not a JSON object.
    """
    if not SETTINGS.exists():
        return {}
    try:
        settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SaveError(f"cannot read {SETTINGS}: {exc}") from exc
    if not isinstance(settings, dict):
        raise SaveError(f"{SETTINGS} is not a JSON object")
    return settings


def save_settings(changes: dict) -> dict:
    """Merge changed keys into ``local/settings.json`` and write it.

    The file is written to a temporary file beside it with mode 0600 and moved into place, so a
    failed write leaves the old file as it was and writing one key never drops another.

    Args:
        changes: Keys to set; a value of None removes the key.

    Returns:
        The settings as written.

    Raises:
        SaveError: When the current file cannot be read or the new one cannot be written.
    """
    settings = load_settings()
    for key, value in changes.items():
        if value is None:
            settings.pop(key, None)
        else:
            settings[key] = value
    tmp_path = None
    try:
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=SETTINGS.parent, prefix=SETTINGS.name + ".", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(settings, ensure_ascii=False, indent=1) + "\n")
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, SETTINGS)
    except OSError as exc:
        if tmp_path:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise SaveError(f"cannot write {SETTINGS}: {exc}") from exc
    return settings


def account_from_dir(save_dir: str | Path) -> str | None:
    """The Steam account id a save folder path carries.

    Args:
        save_dir: A path of the shape ``.../userdata/<id>/2246340/remote/win64_save``.

    Returns:
        The id (digits), or None when the path does not have that shape.
    """
    parts = Path(save_dir).parts
    if len(parts) >= 5 and parts[-1] == "win64_save" and parts[-2] == "remote" and parts[-3] == APPID \
            and parts[-5] == "userdata" and parts[-4].isdigit():
        return parts[-4]
    return None


def check_settings(settings: dict | None = None) -> None:
    """Stop when the settings name a save folder of one account and another account.

    Args:
        settings: The settings; None reads ``local/settings.json``.

    Raises:
        SaveError: When ``save_dir`` has the Steam folder shape and its account differs from ``account``,
            or when ``account`` is not digits.
    """
    settings = load_settings() if settings is None else settings
    account = settings.get("account")
    if account is not None and not str(account).isdigit():
        raise SaveError("settings.json holds a bad account id; set the save again "
                        "(rerun install.py or sync.py --account)")
    found = account_from_dir(settings["save_dir"]) if settings.get("save_dir") else None
    if found is not None and account is not None and found != str(account):
        raise SaveError("the save folder in settings.json belongs to another account than its account field; "
                        "set the save again (rerun install.py or sync.py --account)")


def configured(settings: dict | None = None) -> tuple[Path, int] | None:
    """The save to read, when the settings choose a Steam save and the user allowed reading it.

    Args:
        settings: The settings; None reads ``local/settings.json``.

    Returns:
        (save folder, steamid64) for ``platform: steam`` with ``read_save`` true, ``save_dir`` and
        ``account``; None for any other platform, when reading is not allowed (an absent ``read_save``
        included) or when a key is missing.

    Raises:
        SaveError: When the account check of ``check_settings`` fails.
    """
    settings = load_settings() if settings is None else settings
    if settings.get("platform") != "steam" or settings.get("read_save") is not True \
            or not settings.get("save_dir") or not settings.get("account"):
        return None
    check_settings(settings)
    return Path(settings["save_dir"]).expanduser(), STEAM64_BASE + int(settings["account"])


# --- Finding and copying the save -------------------------------------------------------------

def find_saves(save_dir: str | None, account: str | None) -> list[tuple[Path, int]]:
    """(save folder, steamid64) for each Steam account that has an MH Wilds save.

    Folders that resolve to the same path (``~/.steam/steam`` is usually a symlink) count once.

    Args:
        save_dir: A win64_save folder or a copy of one; when given, Steam's folders are not searched.
        account: The Steam account's 32-bit id; limits the search to that account.

    Returns:
        One (folder, steamid64) pair per distinct save folder; empty when none is found.

    Raises:
        SaveError: When ``save_dir`` is given without ``account``, or ``account`` is not a number.
    """
    if account is not None and not account.isdigit():
        raise SaveError(f"--account must be the Steam account's 32-bit id (digits), got {account!r}")
    if save_dir:
        folder = Path(save_dir).expanduser()
        if not account:
            raise SaveError("--save-dir needs --account (the Steam account's 32-bit id)")
        return [(folder, STEAM64_BASE + int(account))]
    return _search(STEAM_ROOTS, account)


def _search(roots: list[str], account: str | None) -> list[tuple[Path, int]]:
    found, seen = [], set()
    for root in roots:
        pattern = str(Path(root).expanduser() / (account or "*") / APPID / "remote" / "win64_save")
        for folder in sorted(glob.glob(pattern)):
            acc = Path(folder).parents[2].name
            real = Path(folder).resolve()
            if acc.isdigit() and real not in seen and (Path(folder) / "data001Slot.bin").exists():
                seen.add(real)
                found.append((Path(folder), STEAM64_BASE + int(acc)))
    return found


def find_in(path: str | Path) -> list[tuple[Path, int]]:
    """The saves inside a folder the user typed, which must lie in a Steam ``userdata`` tree.

    Args:
        path: A ``win64_save`` folder, a ``userdata`` folder, or a Steam folder that holds ``userdata``.

    Returns:
        One (folder, steamid64) pair per account that has a save there; empty when there is none.
    """
    folder = Path(path).expanduser()
    if account_from_dir(folder) is not None:
        acc = account_from_dir(folder)
        return [(folder, STEAM64_BASE + int(acc))] if (folder / "data001Slot.bin").exists() else []
    found = _search([str(folder), str(folder / "userdata")], None)
    return [(f, steam) for f, steam in found if account_from_dir(f) is not None]


def copy_save(folder: Path, backup: bool = True) -> tuple[bytes, datetime.datetime]:
    """Copy the save folder, keep the daily backup, and read the copy.

    The Steam folder is opened for copying and nothing else. The first copy of a day is also kept in
    ``mhwilds-build/local/save-backup/<YYYYMMDD>/``.

    Args:
        folder: The ``win64_save`` folder.
        backup: Keep the daily backup copy.

    Returns:
        The bytes of ``data001Slot.bin`` in the copy, and its modification time.

    Raises:
        SaveError: When the folder cannot be copied or holds no ``data001Slot.bin``.
    """
    try:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)
            for f in folder.glob("*.bin"):
                shutil.copy2(f, copy / f.name)
            if not (copy / "data001Slot.bin").is_file():
                raise SaveError("the save folder holds no data001Slot.bin")
            if backup:
                day = LOCAL / "save-backup" / datetime.date.today().strftime("%Y%m%d")
                if not day.exists():
                    shutil.copytree(copy, day)
            slot = copy / "data001Slot.bin"
            return slot.read_bytes(), datetime.datetime.fromtimestamp(slot.stat().st_mtime)
    except OSError as exc:
        raise SaveError(f"cannot copy the save ({exc.strerror or type(exc).__name__})") from exc


# --- Reading one hunter -------------------------------------------------------------------------

def hunters_of(body: bytes) -> list[dict]:
    """The hunter slots of a decrypted save.

    Args:
        body: The inflated class stream.

    Returns:
        One dict per hunter slot, holding the wanted fields.

    Raises:
        SaveError: When the stream has no hunter list.
    """
    try:
        root = Reader(body)
        root._u32()
        return root.cls()["_Data"]
    except (KeyError, struct.error) as exc:
        raise SaveError(f"cannot read the hunters of the save: {exc!r}") from exc


def select_hunter(hunters: list[dict], hunter: int | None) -> int:
    """Pick the hunter slot to read.

    Args:
        hunters: The result of ``hunters_of``.
        hunter: The slot, or None to take the only slot that has gear.

    Returns:
        The slot number.

    Raises:
        SaveError: When ``hunter`` is not a slot of the save, or is None and the number of hunters
            with gear is not one.
    """
    used = [i for i, h in enumerate(hunters)
            if any(e.get("Category_Gender") != CAT_EMPTY for e in h["_Equip"]["_EquipBox"])]
    if hunter is None:
        if len(used) != 1:
            raise SaveError(f"the save has {len(used)} hunters with gear (slots {', '.join(map(str, used))}); "
                            "pick one with --hunter")
        return used[0]
    if not 0 <= hunter < len(hunters):
        raise SaveError(f"no hunter slot {hunter}; the save has slots 0-{len(hunters) - 1}, "
                        f"with gear in: {', '.join(map(str, used)) or 'none'}")
    return hunter


def hr_of(points: int, ranks: list[dict]) -> int:
    """The hunter rank a point total reaches.

    Args:
        points: The cumulative hunter points.
        ranks: The contents of ``data/hunter_rank.json``.

    Returns:
        The highest ``hr`` whose ``point`` is at most ``points`` (1 when the table is empty).
    """
    return max((r["hr"] for r in ranks if r["point"] <= points), default=1)


def _armor_index() -> dict[tuple[str, int], str]:
    armor = json.loads((ROOT / "data/armor.json").read_text(encoding="utf-8"))
    return {(a["series"], a["part"]): a["id"] for a in armor}


def _is_artian(row: dict) -> bool:
    """True for an Artian weapon row, which the save marks with its grinding and creation bonus fields."""
    return bool(row.get("GrindingNum") or row.get("BonusByCreating"))


def snapshot(body: bytes, ids: dict, ranks: list[dict], hunter: int | None = None) -> dict:
    """Everything the build needs from one hunter of the save, as game ids.

    Args:
        body: The inflated class stream of the save.
        ids: The contents of ``data/save_ids.json``.
        ranks: The contents of ``data/hunter_rank.json``.
        hunter: The hunter slot, or None to take the only slot that has gear.

    Returns:
        A dict with ``hunter`` (slot), ``items`` (item id to count in the item box), ``armor``, ``weapons``
        and ``talismans`` (sorted id lists; fixed talismans only), ``missions`` (sorted ids of the cleared
        missions, titled or not), ``monsters`` (enemy id to ``{met, slain, captured}``), ``points`` (the
        hunter points), ``hr_save`` (the rank those points reach), ``hr`` (``hr_save``, or the highest ``hr``
        among the cleared quests when that is higher) and ``hr_overridden`` (True when the quests won).
        Artian weapon rows are skipped.

    Raises:
        SaveError: On a bad hunter slot, a field the stream lacks, or a save number ``ids`` lacks.
    """
    hunters = hunters_of(body)
    slot = select_hunter(hunters, hunter)
    h = hunters[slot]
    unknown: list[str] = []
    try:
        armor_of, armor, weapons, talismans = _armor_index(), set(), set(), set()
        for e in h["_Equip"]["_EquipBox"]:
            cat = e["Category_Gender"]
            if cat in CAT_ARMOR:
                series = ids["armor_series"].get(str(e["FreeVal0"]))
                aid = armor_of.get((series, e["FreeVal1"])) if series else None
                if aid is None:
                    unknown.append(f"armor {e['FreeVal0']}:{e['FreeVal1']}")
                else:
                    armor.add(aid)
            elif cat == CAT_WEAPON and not _is_artian(e):
                wid = ids["weapons"].get(f"{e['FreeVal0']}:{e['FreeVal1']}")
                if wid is None:
                    unknown.append(f"weapon {e['FreeVal0']}:{e['FreeVal1']}")
                else:
                    weapons.add(wid)
            elif cat == CAT_TALISMAN and str(e["FreeVal0"]) not in ids["appraised"]:
                tid = ids["talismans"].get(f"{e['FreeVal0']}:{e['FreeVal1']}")
                if tid is None:
                    unknown.append(f"talisman {e['FreeVal0']}:{e['FreeVal1']}")
                else:
                    talismans.add(tid)
        items: dict[str, int] = {}
        for row in h["_Item"]["_BoxItem"]:
            if row["Num"] > 0:
                key = str(row["ItemIdFixed"])
                items[key] = items.get(key, 0) + row["Num"]
        missions = set()
        for w, word in enumerate(h["_Mission"]["_MissionClearFlag"]["_Value"]):
            for b in range(32):
                if word >> b & 1:
                    mid = ids["missions"].get(str(w * 32 + b))
                    if mid is None:
                        unknown.append(f"mission {w * 32 + b}")
                    else:
                        missions.add(mid)
        monsters: dict[str, dict] = {}
        report = h["_EnemyReport"]
        for kind in ("_Boss", "_Zako", "_Animal"):
            for r in report.get(kind, []):
                if r["FixedId"] == 0:  # an unused report row
                    continue
                m = monsters.setdefault(str(r["FixedId"]), {"met": False, "slain": 0, "captured": 0})
                m["met"] = m["met"] or r.get("EnemyState") == 2
                m["slain"] += r.get("SlayingNum", 0)
                m["captured"] += r.get("CaptureNum", 0)
        raw = h["_BasicData"]["HunterPoint"]
        value, scale = struct.unpack("<qq", raw[:16])
        points = value // scale if scale else 0
        quests = json.loads((ROOT / "data/quests.json").read_text(encoding="utf-8"))
        floor = max((quests[m].get("hr", 1) for m in missions if m in quests), default=1)
        hr_save = hr_of(points, ranks)
    except (KeyError, TypeError, struct.error) as exc:
        raise SaveError(f"the save lacks a field the build reads: {exc!r}") from exc
    if unknown:
        raise SaveError("save numbers missing from data/save_ids.json (update the data): "
                        + ", ".join(sorted(set(unknown))))
    return {"hunter": slot, "items": items, "armor": sorted(armor), "weapons": sorted(weapons),
            "talismans": sorted(talismans), "missions": sorted(missions), "monsters": monsters,
            "points": points, "hr": max(hr_save, floor), "hr_save": hr_save, "hr_overridden": floor > hr_save}
