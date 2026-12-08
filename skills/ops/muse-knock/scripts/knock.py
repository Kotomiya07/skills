#!/usr/bin/env python3
"""MuseKnock 送信 CLI ラッパー。

~/.config/museknock/env を読み込んで同じフォルダの muse_knock.knock() を呼び、
結果（True / False）を標準出力へ出して常に終了コード 0 で終える。
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

_DEFAULT_ENV_FILE = "~/.config/museknock/env"


def _load_env_file(path: Path | None = None) -> None:
    """KEY=VALUE 形式の env ファイルを読み込み、未設定の環境変数へ入れる。値は表示しない。"""
    target = path or Path(_DEFAULT_ENV_FILE).expanduser()
    try:
        if not target.is_file():
            return
        lines = target.read_text(encoding="utf-8").splitlines()
    except Exception:
        return

    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith(("export ", "export\t")):
            line = line[6:].lstrip()
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if not os.environ.get(key):
            os.environ[key] = value


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="MuseKnock へイベント通知を送る（常に終了コード 0）。",
    )
    parser.add_argument(
        "event",
        help="イベント種別（started / completed / failed / milestone）",
    )
    parser.add_argument(
        "message",
        help="通知本文（failed では原因の要点を入れる）",
    )
    parser.add_argument(
        "--run-id",
        default=None,
        help="作業や実験の識別子（冪等キーにも使われる）",
    )
    parser.add_argument(
        "--route",
        default=None,
        help="転送先チャットの chat_id（無指定ならウォッチ担当へ届く）",
    )
    parser.add_argument(
        "--route-name",
        default=None,
        help="転送先チャットの表示名（任意）",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code not in (0, None):
            print("False")
        return 0

    try:
        _load_env_file()
        script_dir = str(Path(__file__).resolve().parent)
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        import muse_knock

        detail: dict[str, str] = {}
        if args.route:
            detail["route"] = args.route
        if args.route_name:
            detail["route_name"] = args.route_name

        ok = muse_knock.knock(
            args.event,
            args.message,
            run_id=args.run_id,
            detail=detail or None,
        )
        print("True" if ok else "False")
    except Exception:
        print("False")
    return 0


if __name__ == "__main__":
    sys.exit(main())
