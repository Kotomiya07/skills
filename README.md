# skills

Kotomiya07 が管理する Claude Code plugin の配布リポジトリです。セッション復旧、日本語文章作成、意味と命名の整理、生成物の仕上げを支援するプラグインを収録しています。

## Plugins

| Plugin | Version | 概要 |
|---|---:|---|
| [`compact-plus`](./plugins/compact-plus/) | 1.1.0 | `/compact` 前後で構造化 checkpoint を保存・再注入し、同一 session の継続性を強化します。 |
| [`japanese-writing`](./plugins/japanese-writing/) | 1.0.0 | 自然な日本語、技術文の構成・論証、長文の認知リズムを改善します。 |
| [`semantic-generation`](./plugins/semantic-generation/) | 1.0.0 | 語を決める前に指示対象と役割を対応表へ固定し、曖昧な造語や命名を防ぎます。 |
| [`sanitize-artifacts`](./plugins/sanitize-artifacts/) | 1.0.0 | 生成物から制作過程の不要な痕跡を取り除き、対象読者向けの独立した成果物へ整えます。 |
| [`consulting-pptx`](./plugins/consulting-pptx/) | 1.0.0 | スライド設計規約と機械チェックで経営会議品質のデッキと A0／A1 ポスターを作ります。学会発表向けの作法も含みます。 |

## Skills

自作スキルは `skills/<ドメイン>/<名前>/` に置き、ここを管理元として各環境へ配布する。ドメインは research / writing / docs / dev / ops / web の6種。

| ドメイン | スキル |
|---|---|
| research | paper-revision, paper-details, survey, scientific-figure-making |
| writing | natural-japanese, documenting-with-sources, writing-for-agents, ja-text-communication, title-improvement, explain |
| docs | consulting-pptx-skill |
| dev | semantic-generation, defect-discovery, space_async_jobs |
| ops | t3-agent-ops, autonomous_work_checkpoints, nippo, muse-knock |
| web | parallel_web_search, rustxng_web_search |

## compact-plus の導入

### Claude Code marketplaceから導入

```bash
claude plugin marketplace add https://github.com/Kotomiya07/skills --scope user
claude plugin install compact-plus@kotomiya07-skills --scope user
```

導入後に Claude Code を再起動してください。以降は通常どおり `/compact` を使えます。manual compact と auto-compaction の両方で同じ checkpoint 経路が動作します。

### 更新

```bash
claude plugin marketplace update kotomiya07-skills
claude plugin update compact-plus@kotomiya07-skills --scope user
```

更新後も Claude Code の再起動が必要です。

### ローカルcloneから導入

```bash
git clone https://github.com/Kotomiya07/skills.git
claude plugin marketplace add /absolute/path/to/skills --scope user
claude plugin install compact-plus@kotomiya07-skills --scope user
```

既に同名marketplaceを登録している場合は、先に `claude plugin marketplace remove kotomiya07-skills` で削除してから登録し直してください。

## skills installerについて

`compact-plus`は`PreCompact`、`SessionStart`、`PostCompact`、`UserPromptSubmit` hookを含むClaude Code pluginです。`npx skills add`でskill部分だけを配置してもhookは導入されないため、完全な機能には上記marketplace手順を使用してください。

`gh skill`はGitHub CLIの標準コマンドではないため、このリポジトリの導入手順には使用しません。

## 詳細

- [consulting-pptx README](./plugins/consulting-pptx/README.md)
- [compact-plus README](./plugins/compact-plus/README.md)
- [compact-plus 日本語README](./plugins/compact-plus/README.ja.md)
- [Architecture](./plugins/compact-plus/docs/architecture.md)
- [アーキテクチャ](./plugins/compact-plus/docs/architecture.ja.md)
- [Security policy](./plugins/compact-plus/SECURITY.md)

## 由来とライセンス

`compact-plus`は[`u-ichi/compact-plus`](https://github.com/u-ichi/compact-plus)を元に、checkpoint保存・再注入・redaction・handoff復旧を強化した派生版です。

リポジトリ全体の新規部分は[`LICENSE`](./LICENSE)のMIT License（Copyright (c) 2026 Kotomiya07）で配布します。`compact-plus`の原著作者のcopyright noticeは[`plugins/compact-plus/LICENSE`](./plugins/compact-plus/LICENSE)に保持しています。

`consulting-pptx`は[`carnot-tech/jinba-consulting-pptx-skill`](https://github.com/carnot-tech/jinba-consulting-pptx-skill)の派生版で、スキル本体には上流のPolyForm Noncommercial 1.0.0が適用されます（上記MITの対象外）。ライセンス関係のファイルは[`plugins/consulting-pptx/skills/consulting-pptx-skill/`](./plugins/consulting-pptx/skills/consulting-pptx-skill/)内に保持しています。詳しくは[consulting-pptx README](./plugins/consulting-pptx/README.md)を見てください。
