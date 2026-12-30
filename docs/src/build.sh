#!/usr/bin/env bash
# README 이미지 만들기: bash docs/src/build.sh  (playwright는 uvx가 받아 쓰고, 화면은 PC의 Edge로 그린다)
set -euo pipefail
cd "$(dirname "$0")"
uvx --with playwright python -X utf8 - <<'PY'
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 960, "height": 600}, device_scale_factor=2)
    for name in ("result", "how-to", "download"):
        page.goto(Path(f"{name}.html").resolve().as_uri())
        page.locator(".stage").screenshot(path=f"../{name}.png")
PY
