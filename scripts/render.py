"""모은 공고를 grants.json과 grants.md 모양으로 바꾸기."""

from __future__ import annotations

import re
from datetime import date, datetime
from html import unescape

from detail import detail_url


def parse_date(value) -> date | None:
    try:
        return datetime.strptime(str(value).strip()[:8], "%Y%m%d").date()
    except ValueError:
        return None


def split_list(value) -> list[str]:
    return [x.strip() for x in str(value or "").split(",") if x.strip()]


def clean(value) -> str:
    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def truncate(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def build_item(api: dict, detail: dict, today: date) -> dict:
    """grants.json의 공고 하나. 항목 설명은 kstartup-curation-prompt.md 1.3에 있다."""
    # API가 "R&amp;D"처럼 바꿔 보내는 글자를 "R&D"로 되돌린다
    api = {k: unescape(v) if isinstance(v, str) else v for k, v in api.items()}
    start = parse_date(api.get("pbanc_rcpt_bgng_dt"))
    end = parse_date(api.get("pbanc_rcpt_end_dt"))
    days = (end - today).days if end else None
    return {
        "pbanc_sn": api["pbanc_sn"],
        "title": api.get("biz_pbanc_nm") or "(제목 없음)",
        "organization": api.get("pbanc_ntrp_nm") or api.get("sprv_inst") or "",
        "supervising_institution": api.get("sprv_inst"),
        "category": api.get("supt_biz_clsfc"),
        "region": api.get("supt_regin"),
        "application_period": {
            "start": str(start or ""),
            "end": str(end or ""),
            "d_day": "" if days is None else f"D-{days or 'day'}",
        },
        "target": split_list(api.get("aply_trgt")),
        "startup_period": split_list(api.get("biz_enyy")),
        "age": split_list(api.get("biz_trgt_age")),
        "contact": api.get("prch_cnpl_no"),
        "summary": clean(api.get("pbanc_ctnt")),
        "application_target_detail": clean(api.get("aply_trgt_ctnt")),
        "exclusion_target": clean(api.get("aply_excl_trgt_ctnt")),
        "preferential": clean(api.get("prfn_matr")),
        "detail_url": detail_url(api["pbanc_sn"]),
        "detail_fetch_status": "failed" if "error" in detail else "success",
        "detail_fetch_error": detail.get("error"),
        "detail_raw": detail.get("body", ""),
        "attachments": detail.get("attachments", []),
    }


def item_markdown(no: int, g: dict) -> str:
    title = re.sub(r"[\[\]]", "", g["title"]).strip()
    period = g["application_period"]
    meta = [
        f"{label} {g[key]}"
        for label, key in (
            ("주관", "supervising_institution"),
            ("분야", "category"),
            ("지역", "region"),
        )
        if g[key]
    ]
    bullets = [
        ("**기관**: ", g["organization"]),
        ("", " · ".join(meta)),
        (
            "**접수**: ",
            period["end"]
            and f"{period['start']} ~ {period['end']} ({period['d_day']})".lstrip(),
        ),
        ("**신청 대상**: ", ", ".join(g["target"])),
        ("**창업 기간**: ", ", ".join(g["startup_period"])),
        ("**대상 연령**: ", ", ".join(g["age"])),
        ("**문의**: ", g["contact"]),
    ]
    paragraphs = [
        ("", g["summary"], 1000),
        ("**신청 대상 상세**: ", g["application_target_detail"], 500),
        ("**우대 사항**: ", g["preferential"], 400),
        ("**제외 대상**: ", g["exclusion_target"], 300),
    ]
    body = g["detail_raw"] or (
        f"⚠️ 원문을 받지 못함 ({g['detail_fetch_error']}). "
        f"[공식 페이지]({g['detail_url']})에서 직접 확인하세요."
    )

    blocks = [
        f"## {no}. [{title}]({g['detail_url']})",
        "\n".join(f"- {label}{text}" for label, text in bullets if text),
        *(f"{label}{truncate(text, n)}" for label, text, n in paragraphs if text),
        "### 상세 페이지 본문 (K-Startup 원문)",
        body,
    ]
    if g["attachments"]:
        files = (f"- [{a['name']}]({a['url']})" for a in g["attachments"])
        blocks.append("\n".join(["**첨부파일**:", *files]))
    return "\n\n".join(blocks) + "\n"


def build_markdown(data: dict) -> str:
    ok, failed = data["detail_fetch_success_count"], data["detail_fetch_failed_count"]
    head = f"""\
---
title: K-Startup 모집중 공고
total: {data["total"]}
fetched_at: {data["fetched_at"]}
fetched_at_kst: "{data["fetched_at_kst"]}"
detail_fetch_success: {ok}
detail_fetch_failed: {failed}
source: https://www.data.go.kr/data/15125364/openapi.do
refresh: 매일 KST 02:00
---

# K-Startup 모집중 공고 ({data["total"]}건)

> 창업진흥원 K-Startup 공공데이터 API + 상세 페이지 파싱 결과. \
마감일 가까운 순. 매일 KST 02:00 갱신.

상세 페이지 파싱 성공 **{ok}건** / 실패 **{failed}건**. \
구조화 데이터는 [grants.json](./grants.json) 참고.

**AI 사용 가이드:** 이 문서를 컨텍스트에 넣고 본인 프로필\
(예비/창업기업, 업력, 연령, 지역, 분야)에 맞는 공고를 추천하도록 요청하세요.

---
"""
    return "\n".join(
        [head, *(item_markdown(i, g) for i, g in enumerate(data["items"], 1))]
    )
