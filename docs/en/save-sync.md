# Building from only the talismans and decorations you own

[繁體中文](../save-sync.md) | English | [日本語](../ja/save-sync.md)
The Traditional Chinese version ([save-sync.md](../save-sync.md)) is authoritative; this page is a translation of it.

## Owned list

By default the solver uses every decoration and fixed talisman in the game, plus Appraised Talismans ranked by the draw rules. `--owned <owned list>` uses only the decoration kinds and talismans (fixed and appraised) in the list, and the fixed talisman table and the Appraised Talisman ranking are no longer used. Decorations can be crafted repeatedly, so only the kind is limited, not the count. The format of the owned list is in [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md); you can write it by hand or generate it from a save.

## Save sync

The save sync (`mhwilds-sync`) supports the Steam version only, and reads the save only when you allow it. For its flow and commands see [`mhwilds-sync/SKILL.md`](../../.agents/skills/mhwilds-sync/SKILL.md):

- Whether the save is read is decided by two settings in `.agents/skills/mhwilds-build/local/settings.json`: `platform` (`steam`, `ps5` or `other`) and `read_save` (whether you allowed reading the save), which the installer asks for and records; the fields are described in [`install.md`](install.md). The save is read only when `platform` is `steam` and `read_save` is `true`; a missing `read_save` means not allowed.
- On PS5 or another platform the sync prints one line saying this platform has no save data and ends normally. On Steam with reading not allowed the sync reads nothing, prints one line saying that reading the save is off and how to turn it on, and ends normally. In both cases builds and lookups do not read a save either, so they run as usual.
- To allow (or withdraw) reading the save, run the installer again, run `install.py --read-save yes|no`, or ask the AI tool to allow reading the save; to change platform, run the installer again, run `install.py --platform steam|ps5|other`, or ask the AI tool to update `platform`.
- When the settings file records a save folder and an account ID, that save is read as it is; when reading is allowed and it does not, the sync finds Steam's save folder automatically (Windows, WSL, Linux) and, once it has read it and settled on one save, records the platform, the save folder and the account ID in the settings file, clearing the recorded hunter when the account is a new one. When the save folder and the account ID disagree, the sync stops with an error asking you to set the save again.
- It first copies the whole save folder to a temporary folder, working on that read-only copy; the original save is only copied, never opened for change or written to.
- The first read of each day (the sync, a build or a lookup, whichever comes first) also keeps a copy in `.agents/skills/mhwilds-build/local/save-backup/<date>/`.
- The talismans and decorations it reads are written to `.agents/skills/mhwilds-build/local/owned.json`: gear is stored as game ids only, together with the hunter name, the sync time and the save time. Every Appraised Talisman is checked against the draw rules first and is not written if it does not match.
- A save and its backups hold your Steam ID and the whole save content, `settings.json` holds the account ID and the save path, and `owned.json` holds your hunter name and gear. All of it stays in `local/`, which is not in git.
- Add `--account <account ID>` when one computer has several Steam accounts, and `--hunter <0-2>` when one save has several hunters; both are recorded in the settings file. `--save-dir <folder> --account <account ID>` reads a copied save and records nothing; reading must be allowed for it too.
- On Steam with reading allowed, the build solver, `sets.py show` and `progress.py --reach` each copy and read the save afresh on every run in the same way, read the item box and the progress, and list the materials still missing and the gear your progress lets you make; see [`solver.md`](solver.md).

## Save format references

The save format (encryption, compression, field layout) and the save ids were studied from [ree-save-editor](https://github.com/kvasszn/ree-save-editor); this repository's save reader is written independently. Other data sources are in [`data.md`](data.md).
