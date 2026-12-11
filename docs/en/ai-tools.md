# Supported AI tools

[繁體中文](../ai-tools.md) | English | [日本語](../ja/ai-tools.md)
The Traditional Chinese version ([ai-tools.md](../ai-tools.md)) is authoritative; this page is a translation of it.

The three public skills (`mhwilds-build`, `mhwilds-sync`, `update`) exist in one copy only, in `.agents/skills/`. Each tool reads them from the locations below, and no tool needs its own copy. When you install with `install.py`, it creates these links in the locations of the tools you chose; see [`install.md`](install.md).

## Where each tool reads

| Tool | Global skills (links made by `install.py`) | Project skills | Project rules |
|---|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/`: one relative symlink per skill, pointing to `.agents/skills/<name>` | `CLAUDE.md`, a single line `@AGENTS.md` that imports `AGENTS.md` |
| Codex | `~/.agents/skills/` | `.agents/skills/` | `AGENTS.md` |
| Gemini CLI | `~/.gemini/skills/` | `.agents/skills/` (an alias of `.gemini/skills/`); skills are switched with `/skills enable` and `/skills disable` | `GEMINI.md`, a single line `@AGENTS.md` that imports `AGENTS.md` |
| Antigravity | `~/.gemini/config/skills/` | `.agents/skills/` | `AGENTS.md` |

The links in the global locations point to `~/.wilds-codex/.agents/skills/<name>`, and the links of a project install point to the folder of the same name in the project's `.wilds-codex/`. They are symlinks on Linux and macOS and directory junctions on Windows.

For what each skill does and its trigger phrases see [`mhwilds-build/SKILL.md`](../../.agents/skills/mhwilds-build/SKILL.md), [`mhwilds-sync/SKILL.md`](../../.agents/skills/mhwilds-sync/SKILL.md) and [`update/SKILL.md`](../../.agents/skills/update/SKILL.md), and for the project rules see [`AGENTS.md`](../../AGENTS.md).

## Checking that a tool reads the skills

Open the tool at the root of this repository (or of a project where you installed) and ask it to list the available skills; the list should include `mhwilds-build`, `mhwilds-sync` and `update`. Gemini CLI can also manage skills with `/skills`: a disabled skill must first be turned on with `/skills enable`.

## Windows

Claude Code reads the skills through symlinks, so git must support symlinks before you clone: turn on Developer Mode in Windows and run `git config --global core.symlinks true`. If you clone without this setting, the links in `.claude/skills/` become plain text files and Claude Code sees no public skill. The other three tools read `.agents/skills/` directly and are not affected. Installing with `install.py` has no such limit: on Windows it creates directory junctions, which need no administrator rights.
