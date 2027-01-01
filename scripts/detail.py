"""K-Startup 상세 페이지에서 본문과 첨부파일 뽑기 (재시도 포함)."""

from __future__ import annotations

import re
import time

import requests
from bs4 import BeautifulSoup
from runlog import EXIT_MAINTENANCE, CollectError

SITE = "https://www.k-startup.go.kr"
LIST_URL = f"{SITE}/web/contents/bizpbanc-ongoing.do"
BODY_SELECTOR = ".app_notice_details-wrap"

TIMEOUT = 20
DELAY = 0.5  # 상대 서버에 부담을 주지 않게 요청 사이에 쉬는 시간(초)
RETRY_WAITS = (15, 60)  # 실패한 페이지만 모아 다시 받기 전 대기(초)
MAX_FAILURE_RATE = 0.5  # 이보다 많이 실패하면 상대 서버 문제로 보고 멈춘다

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
    "Referer": LIST_URL,
}

# 점검 중에는 어느 주소로 가도 안내 페이지(…/sorryPage/…)로 넘어간다 (2027-01-01 확인)
MAINTENANCE_URL = "/sorrypage/"
MAINTENANCE_TITLE_RE = re.compile(r"시스템\s*(?:중단|점검)")
PERIOD_RE = re.compile(r"\d{4}\.\s*\d{1,2}\.\s*\d{1,2}\..*?~.*?\d{1,2}:\d{2}")

ATTACHMENT_HREF_RE = re.compile(r"/afile/fileDownload/")
ATTACHMENT_NAME_RE = re.compile(
    r"[^\n\r\t/\\<>|:*?\"]+?\."
    r"(?:hwpx?|pdf|docx?|xlsx?|pptx?|zip|jpe?g|png|gif|tiff?|bmp|txt|csv|tsv)",
    re.IGNORECASE,
)
BUTTON_TEXT_RE = re.compile(
    r"바로보기|다운로드|다운|preview|view|download", re.IGNORECASE
)


def detail_url(sn) -> str:
    return f"{LIST_URL}?schM=view&pbancSn={sn}"


def raise_if_maintenance(resp: requests.Response) -> None:
    """점검 안내 페이지면 멈춘다. 고장과 구분되도록 종료 코드를 따로 쓴다."""
    soup = BeautifulSoup(resp.content, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    if MAINTENANCE_URL not in resp.url.lower() and not MAINTENANCE_TITLE_RE.search(
        title
    ):
        return
    period = PERIOD_RE.search(" ".join(soup.get_text(" ", strip=True).split()))
    raise CollectError(
        f"K-Startup 점검 중 (안내된 기간: {period[0] if period else '알 수 없음'})"
        " — 기존 결과를 유지",
        EXIT_MAINTENANCE,
    )


def open_site() -> requests.Session:
    """목록 페이지에 들러 쿠키를 받고, 사이트가 점검 중인지 본다."""
    session = requests.Session()
    try:
        resp = session.get(LIST_URL, headers=HEADERS, timeout=TIMEOUT)
    except requests.RequestException as e:
        print(f"[detail] 첫 접속 실패 (계속 진행): {e}")
    else:
        raise_if_maintenance(resp)
    return session


def extract_body(soup: BeautifulSoup) -> str:
    """본문 글을 그대로 뽑는다. 항목을 나누는 일은 AI가 한다."""
    box = soup.select_one(BODY_SELECTOR)
    if box is None:
        return ""
    text = re.sub(r"[ \t]+", " ", box.get_text("\n", strip=True))
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def attachment_name(link) -> str:
    """링크 글자는 '다운로드'뿐이라, 링크를 감싼 칸에서 파일 이름을 찾는다."""
    for parent in link.find_parents(["li", "td", "tr"]):
        text = BUTTON_TEXT_RE.sub(" ", parent.get_text(" ", strip=True))
        if m := ATTACHMENT_NAME_RE.search(" ".join(text.split())):
            return m[0].strip(" .·-")
    return link.get_text(strip=True) or "첨부파일"


def extract_attachments(soup: BeautifulSoup) -> list[dict]:
    found: dict[str, str] = {}
    for link in soup.find_all("a", href=ATTACHMENT_HREF_RE):
        url = link["href"]
        if url.startswith("/"):
            url = SITE + url
        if url not in found:
            found[url] = attachment_name(link)
    return [{"name": name, "url": url} for url, name in found.items()]


def fetch_detail(session: requests.Session, sn) -> dict:
    """성공하면 body와 attachments, 실패하면 error를 담아 돌려준다."""
    try:
        resp = session.get(detail_url(sn), headers=HEADERS, timeout=TIMEOUT)
    except requests.RequestException as e:
        return {"error": str(e)}
    raise_if_maintenance(resp)  # 수집하는 도중에 점검이 시작될 수도 있다
    if resp.status_code != 200:
        return {"error": f"HTTP {resp.status_code}"}
    soup = BeautifulSoup(resp.text, "html.parser")
    body = extract_body(soup)
    if not body:
        return {"error": "본문을 찾지 못함"}
    return {"body": body, "attachments": extract_attachments(soup)}


def fetch_details(sns: list) -> dict:
    """상세 페이지를 모두 받고, 실패한 것만 모아 다시 받는다."""
    session = open_site()
    details: dict = {}
    pending = sns
    for wait in (0, *RETRY_WAITS):
        if wait:
            print(f"[detail] 실패 {len(pending)}건 — {wait}초 뒤 재시도")
            time.sleep(wait)
        for i, sn in enumerate(pending, 1):
            if i % 25 == 0 or i == len(pending):
                print(f"[detail] {i}/{len(pending)}")
            details[sn] = fetch_detail(session, sn)
            if error := details[sn].get("error"):
                print(f"[detail] {sn} 실패: {error}")
            time.sleep(DELAY)
        pending = [sn for sn in pending if "error" in details[sn]]
        if len(pending) > len(sns) * MAX_FAILURE_RATE:
            raise CollectError(
                f"상세 페이지 {len(pending)}/{len(sns)}건 실패 — 기존 결과를 유지"
            )
        if not pending:
            break
    return details
