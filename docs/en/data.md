# Data

[繁體中文](../data.md) | English | [日本語](../ja/data.md)
The Traditional Chinese version ([data.md](../data.md)) is authoritative; this page is a translation of it.

For the files and fields of `data/` and `i18n/` see [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md), and for how to update them see [`update/SKILL.md`](../../.agents/skills/update/SKILL.md).

## Limits of the data

The data holds only what is in the game files. Event quests and challenge quests are distributed online, and the game files keep only their reward tables, with no names. The monster drop tables (`data/drops.json`) keep only what the game files hold: a drop method is the game's reward type code (`RW000` to `RW016`), and the game files have no table that links a code to text, so the code is kept and not named; only the tables that carry a `part` are tied to a monster's parts. [`progression.md`](../../.agents/skills/mhwilds-build/references/progression.md) fills these gaps with outside data.

The monster hitzone and field guide table (`data/monsters.json`) covers only the Large Monsters of the monster field guide. It holds one hitzone table for each monster id, and variants such as Tempered monsters reuse the base monster's values; Guardian Arkveld has no hitzones in the game files, so it holds only the field guide's content. The game files have no star ratings, so the table stores only the hitzone values and the grades worked out from the field guide's thresholds. For the details see [`monsters.md`](monsters.md).

## Data sources

| Source | Used for |
|---|---|
| Game files | In `data/`: armor, reinforcement rules, decorations, talismans, the Appraised Talisman draw tables, skills, weapon stats and Hunting Horn melodies, Artian weapon rules, crafting materials, monster drop tables, monster hitzones and the field guide (weak points, the blights a monster inflicts, recommended elements), quests and gear unlock conditions, the hunter points each hunter rank (HR) needs, the save id mapping. In `i18n/`: names, effect texts and UI terms |
| [ree-save-editor](https://github.com/kvasszn/ree-save-editor) | Reference for the save format (encryption, compression, field layout) and the save ids; this repository's save reader is written independently |
| [Bahamut: Talisman draw mechanics and skill combinations explained](https://forum.gamer.com.tw/C.php?bsn=5786&snA=177107) | An explanation of the Appraised Talisman draw mechanics and the naming of the skill pools |
| [Game8](https://game8.jp/mhwilds/) | How to use Artian weapons and advice on them, build templates, the color names of Hunting Horn notes, the slot rules of limit breaking, the stat differences between the focus types of Gogmazios weapons, the names and conditions of online quests (Arch-tempered monsters, events) |
| [chasgamers](https://chasgamers.com/mhws-chargeaxe-equipment/) | Charge Blade build reference |

The game content and text are copyright CAPCOM.
