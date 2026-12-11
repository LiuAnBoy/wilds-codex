# Monster lookup

[繁體中文](../monsters.md) | English | [日本語](../ja/monsters.md)
The Traditional Chinese version ([monsters.md](../monsters.md)) is authoritative; this page is a translation of it.

The monster lookup reads the game files' hitzone tables and the monster field guide, and lists which elements a Large Monster is weak to, which parts are soft and which are hard, and which blights it inflicts. It all runs locally and connects to no website. When you build a set against a given monster, the build does this lookup before solving. For the command, see [`commands.md`](commands.md).

## What the lookup lists

A name can be given in Traditional Chinese, Japanese or English; the name of a variant such as a Tempered monster counts as its base monster. For each monster it lists, in order:

- **Field guide recommended element**: the weapon element the monster field guide recommends for this monster.
- **Element ranking**: the five elements ranked by the highest hitzone value over all parts in the normal state, then by the mean over the parts; each row has the highest value, the part it is on, and a mark on the element the field guide recommends.
- **Hitzones**: one row for each part and each state, with nine values: Slash, Blunt, Shot, the five elements and Stun. The game names only two states, Normal and Broken; any other state is printed with a number such as "State 1".
- **Soft and hard parts**: for each of Slash, Blunt and Shot, the parts that are soft (value 60 or more) and hard (value below 40) in the normal state.
- **Weak points**: the hitzones the game marks as weak points, each with its part (one with no linked part is printed as "not tied to a part") and its Slash, Blunt and Shot values.
- **Blights and special attacks it inflicts**: roars, wind pressure, the elemental blights, Frostblight and so on, each with the counter skills and counter items the field guide lists.

Below is an invented output that only shows the format:

```text
### Element ranking

| Rank | Element | Best | Part | Mean | Guide |
| --- | --- | --- | --- | --- | --- |
| 1 | Fire | 30 | Head | 10.0 | recommended |
| 2 | Thunder | 15 | Head | 6.0 |  |

### Soft parts (grade 4 or more, normal state)

- Slash: Head
- Blunt: Head
- Shot: none

### Hard parts (grade 2 or less, normal state)

- Slash: Torso
- Blunt: Torso
- Shot: Torso
```

## How a build uses it

When you build a set against a given monster, the requirements come from this lookup, and all of it is looked up locally:

- **Element**: pick the top-ranked element; when the field guide's recommended element matches the ranking you can be surer, and when it does not, both are explained.
- **Counter skills and resistances**: the counter skills of the blights and special attacks the monster inflicts become target skills; an element resistance becomes a resistance floor, so that the whole set reaches the threshold for that element.
- **Mind's Eye**: when the parts the weapon hits most are mostly hard parts, Mind's Eye becomes a target skill.

For example, ask "build a Fire-element Charge Blade against a given monster" (「配一套打某隻魔物的火屬性充能斧」), and the AI looks up that monster first, then settles the element, skills and resistances from the result, and solves last.

## Sources and limits

The data comes from the game files: each monster's hitzone table, and the monster field guide's recommended elements and the blights it inflicts; the names come from the game's own text. For the fields see [`data-format.md`](../../.agents/skills/mhwilds-build/references/data-format.md), and for the limits of the data tables as a whole see [`data.md`](data.md). Keep in mind:

- **Only the field guide's Large Monsters**: Small Monsters and monsters outside the field guide cannot be looked up.
- **Variants share the base monster's hitzones**: the game files hold one hitzone table for each monster id, and Tempered, Arch-tempered, Frenzied and special forms all reuse the base monster's values, so the differences between variants cannot be told.
- **No star ratings**: the game files hold no rule for how the field guide draws its stars, so the lookup prints hitzone values and the recommended mark, not stars.
- **"Hard" is not the threshold of Mind's Eye**: hard parts follow the field guide's grades (a value below 40), and soft parts are a value of 60 or more. The skill text of Mind's Eye says only "hard parts" with no number, so the lookup's split is not what Mind's Eye actually judges.
- **Weak points are read from field names**: the game text does not state them directly, so the weak points and "not tied to a part" are read from the names of the data fields.
- **Guardian Arkveld has no hitzone table**: the game files hold no hitzones for it, so only the field guide's recommended element and the blights it inflicts are listed, with a note that the hitzones are missing.
- **Roars, tremors and wind pressure are listed beside the blights**: they are in the monster field guide's special attack table, and are listed with their counter skills (Earplugs, Tremor Resistance, Windproof). The few attack types the field guide does not name are not listed.
- **Not included**: part durability and break counts, wounds, and the monster's health.
