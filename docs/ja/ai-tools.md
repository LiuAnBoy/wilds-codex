# 対応する AI ツール

[繁體中文](../ai-tools.md) | [English](../en/ai-tools.md) | 日本語
繁體中文版（[ai-tools.md](../ai-tools.md)）が正本です。このページはその翻訳です。

3 つの公開スキル（`mhwilds-build`、`mhwilds-sync`、`update`）はコピーが 1 つだけで、`.agents/skills/` にあります。各ツールは次の場所から読み込むので、ツールごとにコピーを用意する必要はありません。`install.py` でインストールすると、選んだツールの場所にこれらのリンクを作ります。説明は [`install.md`](install.md) を参照してください。

## 各ツールが読み込む場所

| ツール | グローバルのスキル（`install.py` がリンクを作成） | プロジェクトのスキル | プロジェクトルール |
|---|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/`：スキルごとに `.agents/skills/<名前>` を指す相対シンボリックリンクが 1 つ | `CLAUDE.md`。`AGENTS.md` を取り込む 1 行 `@AGENTS.md` だけです |
| Codex | `~/.agents/skills/` | `.agents/skills/` | `AGENTS.md` |
| Antigravity（App、IDE、`agy` CLI） | `~/.gemini/config/skills/` | `.agents/skills/` | `AGENTS.md` |

Antigravity の 3 つのインターフェースはどれも `~/.gemini/config/skills/` を読むので、1 回のインストールで App、IDE、CLI をまとめてカバーします。`agy` CLI は Gemini CLI の後継です。Gemini CLI は 2026 年 6 月 18 日に個人アカウントへの提供を終了したため、`install.py` はそのリンクを作らなくなり、`--tools gemini` は `antigravity` としてインストールします。

グローバルの場所のリンクは `~/.wilds-codex/.agents/skills/<名前>` を指し、プロジェクトインストールのリンクはプロジェクトの `.wilds-codex/` にある同名のフォルダーを指します。Linux と macOS ではシンボリックリンク、Windows ではディレクトリジャンクションです。

各スキルの内容とトリガーの言葉は [`mhwilds-build/SKILL.md`](../../.agents/skills/mhwilds-build/SKILL.md)、[`mhwilds-sync/SKILL.md`](../../.agents/skills/mhwilds-sync/SKILL.md)、[`update/SKILL.md`](../../.agents/skills/update/SKILL.md) を、プロジェクトルールは [`AGENTS.md`](../../AGENTS.md) を参照してください。

## ツールがスキルを読み込んでいるかの確認

このリポジトリのルート（またはインストールしたプロジェクト）でツールを開き、利用できるスキルを一覧するよう頼みます。一覧に `mhwilds-build`、`mhwilds-sync`、`update` があるはずです。インストールや再インストールの後は、ツールを開き直すと読み込まれます。

## Windows

Claude Code はシンボリックリンクを通してスキルを読み込むため、clone する前に git がシンボリックリンクに対応するようにします：Windows の開発者モードをオンにし、`git config --global core.symlinks true` を実行します。設定せずに clone すると、`.claude/skills/` のリンクは通常のテキストファイルになり、Claude Code は公開スキルを 1 つも認識できません。Codex と Antigravity は `.agents/skills/` を直接読むので影響を受けません。`install.py` でインストールする場合はこの制限を受けません。Windows ではディレクトリジャンクションを作り、管理者権限は不要です。
