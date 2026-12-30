"""K-Startup 공공데이터 API에서 모집 중인 공고 목록 받기 (재시도 포함)."""

from __future__ import annotations

import os
import time

import requests
from runlog import EXIT_CONFIG, CollectError, describe_response

API_URL = (
    "https://apis.data.go.kr/B552735/kisedKstartupService01/"
    "getAnnouncementInformation01"
)
PER_PAGE = 1000
MAX_PAGES = 10
TIMEOUT = (10, 60)  # (연결, 응답) 초

RETRY_WAITS = (10, 30, 60, 120)  # 재시도 사이 대기(초). 총 5번 시도
# 접속 자체가 막힌 서버(GitHub 해외 서버에서 가끔)는 기다려도 풀리지 않았음
# (2026-12 실패 6회 모두 첫 페이지에서 4번 연속 timeout). 일찍 끝내고
# 바깥(새 GitHub 서버 / 서버 예약의 20분 뒤 재시도)에 맡긴다.
CONNECT_TIMEOUT_ATTEMPTS = 2


def get_api_key() -> str:
    key = os.environ.get("KSTARTUP_API_KEY")
    if not key:
        raise CollectError(
            "KSTARTUP_API_KEY 환경변수가 설정되지 않았습니다.", EXIT_CONFIG
        )
    return key


def request_page(session, key: str, page: int, per_page: int) -> dict:
    params = {
        "serviceKey": key,
        "page": page,
        "perPage": per_page,
        "returnType": "json",
    }
    resp = session.get(API_URL, params=params, timeout=TIMEOUT)
    if resp.status_code in (401, 403):
        raise CollectError(f"인증키가 거절됨: {describe_response(resp)}", EXIT_CONFIG)
    if resp.status_code != 200:
        raise CollectError(describe_response(resp))
    # 포털은 오류도 200으로 보낼 때가 있어 내용까지 확인한다
    try:
        data = resp.json()
    except ValueError:
        raise CollectError(f"JSON이 아님: {describe_response(resp)}") from None
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise CollectError(f"목록이 없는 응답: {describe_response(resp)}")
    return data


def fetch_page(session, key: str, page: int) -> list[dict]:
    attempts = len(RETRY_WAITS) + 1
    connect_timeouts = 0
    for attempt in range(1, attempts + 1):
        try:
            return request_page(session, key, page, PER_PAGE)["data"]
        except CollectError as e:
            if e.exit_code == EXIT_CONFIG:
                raise
            error = e
        except requests.RequestException as e:
            error = e
            if isinstance(e, requests.ConnectTimeout):
                connect_timeouts += 1
        print(
            f"[api] page {page} 시도 {attempt}/{attempts} 실패: "
            f"{type(error).__name__}: {error}"
        )
        if attempt == attempts or connect_timeouts >= CONNECT_TIMEOUT_ATTEMPTS:
            break
        wait = RETRY_WAITS[attempt - 1]
        print(f"[api] {wait}초 뒤 재시도")
        time.sleep(wait)
    raise CollectError(f"API page {page}를 받지 못함 ({attempt}번 시도)")


def fetch_active(today: str) -> list[dict]:
    """모집 중이고 마감 전인 공고 전체. 중복을 없애고 마감이 가까운 순으로 돌려준다."""
    key = get_api_key()
    session = requests.Session()
    found: dict = {}
    empty_pages = 0
    for page in range(1, MAX_PAGES + 1):
        items = fetch_page(session, key, page)
        active = [
            it
            for it in items
            if it.get("rcrt_prgs_yn") == "Y"
            and str(it.get("pbanc_rcpt_end_dt") or "") >= today
        ]
        print(f"[api] page {page}: {len(items)}건 중 모집중 {len(active)}건")
        found.update((it["pbanc_sn"], it) for it in active)
        # 최신 공고부터 오므로, 두 페이지 연속 모집중이 없으면 뒤에도 없다고 본다
        empty_pages = 0 if active else empty_pages + 1
        if empty_pages == 2 or len(items) < PER_PAGE:
            break
    else:
        print(f"[api] 경고: {MAX_PAGES}페이지까지만 받음. 빠진 공고가 있을 수 있음")

    if not found:
        raise CollectError("모집중 공고가 0건 — API 이상으로 보고 기존 결과를 유지")
    return sorted(found.values(), key=lambda it: str(it["pbanc_rcpt_end_dt"]))
