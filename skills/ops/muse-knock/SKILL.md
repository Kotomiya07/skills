---
name: muse-knock
description: MuseKnock（Custom Webhook）を通じて、作業の開始・完了・失敗・節目を Muse（司令塔）へ通知する送り手の手順と運用ルールを定義する。通知のタイミング、event 種別（started / completed / failed / milestone）、同梱の scripts/knock.py による送信コマンド、宛先チャットの指定（--route）と中継ルール、認証情報（~/.config/museknock/env）の扱い、および既存配置ライブラリからの予備経路を含む。長時間の作業・学習・実験・ビルドを開始・完了・失敗したとき、ユーザーの判断待ちで作業が止まったとき、またはスクリプトへ Muse への通知を組み込むときに使用する。
---

# muse-knock — MuseKnock による作業通知（送り手）

長時間の作業の開始・完了・失敗や判断待ちの停止を、MuseKnock Worker（`/v1/hooks/custom`）経由で Muse（司令塔）へ通知する送り手スキル。`Kotomiya07/skills` の `skills/ops/muse-knock/` で管理し、各マシンの共有プール `~/.agents/skills/muse-knock/` へ配って使う。

プッシュ通知は速報用であり、通知の失敗で本作業を止めないことを最優先とする。定期監視（5分間隔の検知器など）が動いている学習ジョブでは、プッシュ通知だけで監視を置き換えず二重化のまま併用する。

## 通知するタイミングと event の種類

数秒〜数十秒で終わる通常の対話作業や単発の確認では送らず、次の場面で送る。

- 長時間の作業（学習・実験・ビルド・バッチ処理など）を開始・完了・失敗したとき
- 作業の節目に達したとき、またはユーザーの判断待ちで止まったとき

`event` は次の4種類を使う。**`failed` では必ず失敗原因の要点を `message` に入れる。**

| `event` | 送る場面 | `message` に書く内容 |
|---|---|---|
| `started` | 長時間の作業を開始したとき | 作業名、実行マシン、主な条件 |
| `completed` | 作業が正常に完了したとき | 作業名と結果・主要数値の要約 |
| `failed` | 作業が失敗・異常終了したとき | 作業名と原因の要点（例外の型・エラー文・止まった箇所） |
| `milestone` | 途中の節目、またはユーザーの判断待ちで止まったとき | 途中経過の要点、または判断を仰ぎたい事項 |

## 送り方（同梱の scripts/knock.py）

このスキルフォルダに同梱された `scripts/knock.py` を主経路として使う。

```bash
python3 <SKILL_DIR>/scripts/knock.py <event> "<message>" [--run-id <識別子>] [--route <chat_id>] [--route-name "<表示名>"]
```

- `<SKILL_DIR>` はこの `SKILL.md` が置かれているフォルダを基準に解決する。エージェントは読み込んだ `SKILL.md` の親ディレクトリを当てはめる。共有プール配置なら `~/.agents/skills/muse-knock`、リポジトリ内なら `skills/ops/muse-knock` になる。
- 接続先 URL（例: `MUSEKNOCK_URL=https://<your-museknock-worker>`）とトークン（`MUSEKNOCK_HOOK_TOKEN`）の実際の値は、環境変数ファイル `~/.config/museknock/env` で設定する。`~/.config/museknock/env` は `scripts/knock.py` 自身が読み込むため、呼び出し側で `source` する必要はない。環境変数 `MUSEKNOCK_URL`・`MUSEKNOCK_HOOK_TOKEN` がすでに設定されている場合はそちらを優先する。
- `--run-id` はペイロードの `run_id` と HTTP ヘッダの冪等キー `<run_id>:<event>`（省略時は `norun:<event>`）に使われる。Worker が冪等キーの文字種と長さを検証するため、英数字・ハイフン・アンダースコアの ASCII 文字列にする。一連の作業では開始から完了・失敗まで同じ ID を付け、途中で `milestone` を複数回送るときだけ `run1-step1` のように枝番を分ける。
- 標準出力に送信結果（`True` または `False`）を1行出し、終了コードは成否にかかわらず常に `0` を返す。

## 宛先の指定と中継ルール

MuseKnock の届け先は Muse のウォッチ担当チャットに一本化されている。他のサブチャット宛の通知も同じ受け口へ送り、受けた側が転送する。

- 無指定（既定）: `--route` を付けない通知は、ウォッチ担当チャット自身の作業として処理される。
- 宛先指定: `--route <chat_id>` を付けると `detail.route` に宛先チャット ID が入る。任意で `--route-name "<表示名>"` を添えると `detail.route_name` に表示名も入る。受け取ったウォッチ担当チャットの Muse が該当チャットへ「MuseKnock 経由の通知」として内容を転送する。転送のたびにユーザーへは報告せず、転送できなかった場合だけ報告する。

## 失敗時の扱いとトークン管理

- 通知の失敗で本作業を止めない: `scripts/knock.py` は通信失敗・設定未完了・引数不備を含め常に `exit 0` で終える。`muse_knock.knock()` も例外を投げず `False` を返す（通信タイムアウト既定2秒）。出力が `False` でも学習・実験・ビルドを中断したり失敗扱いにしたりしない。URL とトークンがある状態で送信に失敗した通知は `~/.muse-knock-spool.jsonl` に積まれ、次回送信が成功したときに自動で再送される。
- トークンをコード・プロンプト・ログに書かない: `MUSEKNOCK_HOOK_TOKEN` は各マシンの `~/.config/museknock/env`（権限600）の中にだけ置く。トークンの値を読んだり表示したりせず、コード・プロンプト・コマンド引数・ログ・レポートにも一切書かない。設定の有無を確かめるときは `test -f ~/.config/museknock/env` による存在確認にとどめる。

## 予備経路（既存配置ライブラリからの import）

スキルの `scripts/knock.py` が使えない環境では、`muse_knock.py` を Python から直接 `import` する方法を使う（同梱の `scripts/` または任意の配置先ディレクトリ、例: `~/agentic-project/muse-knock/` を `sys.path` に追加する）。

`muse_knock.py` 単体は `~/.config/museknock/env` を自動では読み込まないため、実行前にシェルで環境変数へ読み込む。systemd サービスで動かす場合はユニットに `EnvironmentFile=%h/.config/museknock/env` を足す。宛先チャットを指定するときは `knock()` にキーワード引数 `detail={"route": "<chat_id>"}` を渡す。

```bash
set -a; . ~/.config/museknock/env; set +a
python3 -c 'import os, sys; sys.path.insert(0, os.path.expanduser("~/agentic-project/muse-knock")); import muse_knock; print(muse_knock.knock("completed", "<作業名と結果の要約>", run_id="<識別子>"))'
```

Python の学習コードへ直接組み込む場合は、`muse_knock.install_excepthook(run_id)` と `with muse_knock.watch_run(run_id, name="..."):` も使える。`watch_run` は開始時に `started`、正常終了時に `completed`、例外発生時に例外の型とメッセージを入れた `failed` を送り、本体の例外はそのまま投げ直す。`install_excepthook` は `KeyboardInterrupt` 以外の未捕捉例外で `failed` を送る。
