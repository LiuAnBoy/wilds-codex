# Build records

[繁體中文](../build-records.md) | English | [日本語](../ja/build-records.md)
The Traditional Chinese version ([build-records.md](../build-records.md)) is authoritative; this page is a translation of it.

The builds made for you are recorded in `.agents/skills/mhwilds-build/local/sets.json`, a folder that is not in git. The file stores game ids only: progress, weapons (including the parts, Reinforcement Bonus and series and group skills of Artian weapons), Appraised Talismans and the complete builds. For the file format see [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md), and for the recording and checking flow see [`mhwilds-build/SKILL.md`](../../.agents/skills/mhwilds-build/SKILL.md).

## Commands

- `sets.py show` recalculates defense, resistances, skills and set bonus skills from `data/` every time, and its output matches the solver's. A build that records several weapons is printed once, in the same layout the solver uses for several `--weapon`s: the main and sub weapons are listed inside the part table, above the armor rows, each weapon keeps the decorations recorded for it, and its note and warnings stand under its own name. A warning that is the same for every weapon (for example one about the armor or the talisman) is printed once, under the build's heading.
- `sets.py check` checks every build, plus the weapons and talismans that no build uses: whether the ids exist, whether the decorations fit, whether any skill exceeds its maximum, and whether the Reinforcement Bonus exceeds the game's limit. A format error lists which entry it is.
- `sets.py ids <kind> <name>` looks up the game id for a name, for use when writing a record.
