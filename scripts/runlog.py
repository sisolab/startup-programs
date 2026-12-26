"""실행 기록: 시각 붙이기, 인증키 가리기, 실패했을 때 주변 상태 남기기."""

from __future__ import annotations

import os
import shutil
import socket
import sys
import time
import traceback
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, quote_plus

KST = timezone(timedelta(hours=9))
PROBE_HOSTS = ("apis.data.go.kr", "www.k-startup.go.kr", "github.com")

# 종료 코드 — 서버 예약(server/grants.service)이 이 값으로 재시도 여부를 정한다
EXIT_RETRY = 75  # 잠시 뒤 다시 하면 될 수 있음
EXIT_CONFIG = 78  # 인증키 문제 등, 다시 해도 같음


class CollectError(Exception):
    """원인을 알고 멈추는 실패. exit_code로 재시도 여부를 알린다."""

    def __init__(self, message: str, exit_code: int = EXIT_RETRY):
        super().__init__(message)
        self.exit_code = exit_code


def redact(text: str) -> str:
    key = os.environ.get("KSTARTUP_API_KEY")
    if key:
        for form in {key, quote(key, safe=""), quote_plus(key), quote(key)}:
            text = text.replace(form, "***")
    return text


class _LogStream:
    """줄 단위로 시각을 붙이고 인증키를 가려서 내보낸다."""

    def __init__(self, raw):
        self.raw = raw
        self.buffer_text = ""

    def write(self, text: str) -> int:
        self.buffer_text += text
        while "\n" in self.buffer_text:
            line, self.buffer_text = self.buffer_text.split("\n", 1)
            self._emit(line)
        return len(text)

    def _emit(self, line: str) -> None:
        now = datetime.now(KST).strftime("%H:%M:%S")
        self.raw.write(f"{now} {redact(line)}\n")
        self.raw.flush()

    def flush(self) -> None:
        self.raw.flush()

    def close_line(self) -> None:
        if self.buffer_text:
            self._emit(self.buffer_text)
            self.buffer_text = ""


def describe_response(resp) -> str:
    """오류 응답의 상태, 헤더 일부, 본문 앞부분."""
    headers = {
        k: v
        for k, v in resp.headers.items()
        if k.lower() in ("content-type", "content-length", "server", "date", "retry-after")
    }
    body = " ".join(resp.text[:1500].split())
    return f"HTTP {resp.status_code} headers={headers} body={body!r}"


def diagnose() -> None:
    """우리 쪽 문제인지 상대 서버 문제인지 가릴 단서를 남긴다."""
    print("[diag] ── 실패 당시 상태 ──", file=sys.stderr)
    for host in PROBE_HOSTS:
        started = time.monotonic()
        try:
            ip = socket.getaddrinfo(host, 443, socket.AF_INET)[0][4][0]
        except OSError as e:
            print(f"[diag] {host}: 주소 찾기(DNS) 실패 {e!r}", file=sys.stderr)
            continue
        try:
            with socket.create_connection((ip, 443), timeout=5):
                took = time.monotonic() - started
            print(f"[diag] {host} ({ip}): 연결됨 {took:.2f}초", file=sys.stderr)
        except OSError as e:
            print(f"[diag] {host} ({ip}): 연결 실패 {e!r}", file=sys.stderr)
    disk = shutil.disk_usage(".")
    print(f"[diag] 디스크 여유 {disk.free // 2**20}MB", file=sys.stderr)
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            info = dict(line.split(":", 1) for line in f)
        print(f"[diag] 메모리 여유 {info['MemAvailable'].strip()}", file=sys.stderr)
    except (OSError, KeyError):
        pass


def run(main) -> None:
    """main()을 돌리고, 실패하면 원인과 상태를 기록한 뒤 종료 코드를 정한다."""
    sys.stdout = out = _LogStream(sys.stdout)
    sys.stderr = err = _LogStream(sys.stderr)
    code = 0
    try:
        main()
    except CollectError as e:
        print(f"[main] 실패: {e}", file=sys.stderr)
        code = e.exit_code
    except Exception:
        print(f"[main] 예상 못 한 오류\n{traceback.format_exc()}", file=sys.stderr)
        code = 1
    if code:
        diagnose()
    out.close_line()
    err.close_line()
    raise SystemExit(code)
