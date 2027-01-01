"""K-Startup에서 모집 중인 공고를 모아 grants.json과 grants.md를 만든다.

환경변수 (.env.local에 적어도 된다):
  KSTARTUP_API_KEY   (필수) 공공데이터포털 인증키
  SAMPLE_LIMIT       (선택) 처음 N건만 받기 — 시험용
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from detail import fetch_details, open_site
from kstartup_api import fetch_active
from render import build_item, build_markdown
from runlog import KST, run

# 본문이 제대로 뽑혔는지 보는 낱말. 대부분의 공고에 두 가지 이상 들어 있다
BODY_KEYWORDS = (
    "신청방법",
    "제출서류",
    "선정절차",
    "평가방법",
    "지원내용",
    "교육안내",
    "사업내용",
)


def load_env_local() -> None:
    path = Path(".env.local")
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip()[:1] not in ("", "#"):
            os.environ.setdefault(key.strip(), value.strip())


def warn_if_poor(items: list[dict]) -> None:
    """K-Startup 페이지 모양이 바뀌면 알아챌 수 있게, 본문이 빈약한 공고를 센다."""
    poor = [g for g in items if sum(k in g["detail_raw"] for k in BODY_KEYWORDS) < 2]
    print(f"[main] 본문이 빈약한 공고 {len(poor)}/{len(items)}건")
    if len(poor) > len(items) * 0.1:
        print("[main] 경고: 10%를 넘음. 상세 페이지 모양이 바뀌었는지 확인 필요")
        for g in poor[:10]:
            print(f"  {g['pbanc_sn']} {len(g['detail_raw'])}자 | {g['title'][:50]}")


def main() -> None:
    load_env_local()
    now = datetime.now(KST)
    open_site()  # 점검 중이면 목록을 받기 전에 여기서 멈춘다
    notices = fetch_active(now.strftime("%Y%m%d"))
    if limit := os.environ.get("SAMPLE_LIMIT"):
        notices = notices[: int(limit)]
    print(f"[main] 모집중 {len(notices)}건")

    details = fetch_details([n["pbanc_sn"] for n in notices])
    items = [build_item(n, details[n["pbanc_sn"]], now.date()) for n in notices]
    failed = sum("error" in d for d in details.values())
    data = {
        "fetched_at": now.astimezone(UTC).isoformat(),
        "fetched_at_kst": now.strftime("%Y-%m-%d %H:%M KST"),
        "source": "K-Startup 공공데이터 API + detail page",
        "total": len(items),
        "detail_fetch_success_count": len(items) - failed,
        "detail_fetch_failed_count": failed,
        "items": items,
    }
    Path("grants.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    Path("grants.md").write_text(build_markdown(data), encoding="utf-8")
    print(f"[main] 저장 완료 — 상세 성공 {len(items) - failed}건, 실패 {failed}건")
    warn_if_poor(items)


if __name__ == "__main__":
    run(main)
