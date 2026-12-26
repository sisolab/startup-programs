"""set-key.sh가 부른다. 인증키를 API에 한 번 써 보고, 되면 파일에 저장한다."""

import os
import re
import sys
from urllib.parse import unquote

import kstartup_api
import requests
import runlog

key = os.environ["KSTARTUP_API_KEY"].strip()
if "%" in key:  # 포털의 'Encoding' 키를 붙여도 되도록 원래 꼴로 되돌린다
    key = unquote(key)
os.environ["KSTARTUP_API_KEY"] = key

if not re.fullmatch(r"[A-Za-z0-9+/=_-]{20,}", key):
    sys.exit("인증키 모양이 아닙니다. 저장하지 않았습니다.")
try:
    kstartup_api.request_page(requests.Session(), key, page=1, per_page=1)
except (runlog.CollectError, requests.RequestException) as e:
    sys.exit(runlog.redact(f"확인 실패 — 저장하지 않았습니다: {e}"))

with open(sys.argv[1], "w", encoding="ascii") as f:
    f.write(f"KSTARTUP_API_KEY={key}\n")
print("인증키가 정상입니다. 저장했습니다.")
