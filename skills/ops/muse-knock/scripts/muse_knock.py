"""MuseKnock custom webhook へ通知を送る薄いクライアント。

標準ライブラリのみ使用（CA バンドル未検出時の再試行でのみ、導入済みなら certifi も候補にする）。
通知の失敗で呼び出し側の処理を落とさないことが最優先で、
knock() はいかなる場合も例外を投げず False を返す。
"""

import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path

_ENV_URL = "MUSEKNOCK_URL"
_ENV_TOKEN = "MUSEKNOCK_HOOK_TOKEN"
_ENV_SPOOL = "MUSEKNOCK_SPOOL"
_DEFAULT_SPOOL = "~/.muse-knock-spool.jsonl"
_HOOK_PATH = "/v1/hooks/custom"
_SUCCESS_STATUSES = (200, 202)


def _spool_path() -> Path:
    raw = os.environ.get(_ENV_SPOOL) or _DEFAULT_SPOOL
    return Path(raw).expanduser()


def _is_cert_verify_error(exc: BaseException) -> bool:
    seen: list[BaseException] = [exc]
    if isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, BaseException):
        seen.append(exc.reason)
    if exc.__cause__ is not None:
        seen.append(exc.__cause__)
    if exc.__context__ is not None:
        seen.append(exc.__context__)
    for item in seen:
        if isinstance(item, ssl.SSLCertVerificationError):
            return True
        if isinstance(item, ssl.SSLError) and (
            getattr(item, "reason", None) == "CERTIFICATE_VERIFY_FAILED"
            or "CERTIFICATE_VERIFY_FAILED" in str(item)
        ):
            return True
    if isinstance(exc, urllib.error.URLError) and "CERTIFICATE_VERIFY_FAILED" in str(exc.reason):
        return True
    return False


def _find_ca_bundle() -> str | None:
    fixed_candidates: list[str] = []
    env_cert = os.environ.get("SSL_CERT_FILE")
    if env_cert:
        fixed_candidates.append(env_cert)
    fixed_candidates.extend((
        "/etc/ssl/cert.pem",
        "/etc/pki/tls/certs/ca-bundle.crt",
    ))
    for raw in fixed_candidates:
        try:
            path = Path(raw).expanduser()
            if path.is_file():
                return str(path)
        except Exception:
            continue
    try:
        import certifi  # type: ignore[import-not-found]
        certifi_path = certifi.where()
        if certifi_path:
            path = Path(certifi_path).expanduser()
            if path.is_file():
                return str(path)
    except Exception:
        pass
    return None


def _post(url: str, token: str, event: str, message: str,
          run_id: str | None, detail: dict, timeout: float) -> bool:
    body = json.dumps({
        "message": message,
        "event": event,
        "run_id": run_id,
        "detail": detail,
    }, ensure_ascii=False).encode("utf-8")
    idem = f"{run_id or 'norun'}:{event}"
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-Event-Type": event,
            "Idempotency-Key": idem,
            "User-Agent": "muse-knock/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status in _SUCCESS_STATUSES
    except urllib.error.HTTPError as e:
        return e.code in _SUCCESS_STATUSES
    except Exception as e:
        if not (url.lower().startswith("https://") and _is_cert_verify_error(e)):
            return False
        cafile = _find_ca_bundle()
        if not cafile:
            return False
        try:
            ctx = ssl.create_default_context(cafile=cafile)
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return resp.status in _SUCCESS_STATUSES
        except urllib.error.HTTPError as retry_http_err:
            return retry_http_err.code in _SUCCESS_STATUSES
        except Exception:
            return False


def _spool_append(event: str, message: str, run_id: str | None, detail: dict) -> None:
    try:
        path = _spool_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        entry = {"event": event, "message": message,
                 "run_id": run_id, "detail": detail}
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _spool_flush(url: str, token: str, timeout: float) -> None:
    """スプールの各エントリを再送し、送れた分を消す。失敗しても例外は投げない。"""
    path = _spool_path()
    try:
        if not path.exists():
            return
        lines = path.read_text(encoding="utf-8").splitlines()
    except Exception:
        return
    remaining: list[str] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
            ok = _post(url, token, entry["event"], entry["message"],
                       entry.get("run_id"), entry.get("detail") or {}, timeout)
        except Exception:
            ok = False
        if not ok:
            remaining.append(line)
    try:
        if remaining:
            tmp = path.with_suffix(path.suffix + ".tmp")
            tmp.write_text("\n".join(remaining) + "\n", encoding="utf-8")
            os.replace(tmp, path)
        else:
            path.unlink(missing_ok=True)
    except Exception:
        pass


def knock(event: str, message: str, *, run_id: str | None = None,
          detail: dict | None = None, timeout: float = 2.0) -> bool:
    """MuseKnock へイベントを送る。成功で True、それ以外は False。例外は投げない。"""
    base = os.environ.get(_ENV_URL)
    token = os.environ.get(_ENV_TOKEN)
    if not base or not token:
        return False
    url = base.rstrip("/") + _HOOK_PATH
    detail = detail or {}
    ok = _post(url, token, event, message, run_id, detail, timeout)
    if ok:
        _spool_flush(url, token, timeout)
    else:
        _spool_append(event, message, run_id, detail)
    return ok


@contextmanager
def watch_run(run_id: str, *, name: str = ""):
    """run の開始・正常終了・失敗を knock で通知するコンテキストマネージャ。

    通知の失敗は握りつぶす。with 本体の例外はそのまま投げ直す。
    """
    label = name or run_id
    detail = {"name": name} if name else {}
    knock("started", label, run_id=run_id, detail=detail)
    try:
        yield
    except Exception as e:
        knock("failed", f"{type(e).__name__}: {e}",
              run_id=run_id, detail=detail)
        raise
    else:
        knock("completed", label, run_id=run_id, detail=detail)


def install_excepthook(run_id: str):
    """sys.excepthook を差し替え、未捕捉例外で failed を送ってから元のフックを呼ぶ。

    KeyboardInterrupt では送らない。元の excepthook を返す。
    """
    original = sys.excepthook

    def hook(exc_type, exc_value, exc_tb):
        if exc_type is not KeyboardInterrupt:
            try:
                knock("failed", f"{exc_type.__name__}: {exc_value}",
                      run_id=run_id)
            except Exception:
                pass
        original(exc_type, exc_value, exc_tb)

    sys.excepthook = hook
    return original
