#!/usr/bin/env bash
# 공공데이터포털 인증키를 화면에 보이지 않게 받아, 실제로 되는지 확인하고 저장한다.
set -euo pipefail
BASE=${GRANTS_BASE:-$HOME/startup-programs}
read -rsp '공공데이터포털 인증키를 붙여넣고 Enter (화면에 보이지 않습니다): ' key
echo
export KSTARTUP_API_KEY="$key" PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$BASE/app/lib:$BASE/app/scripts"
umask 077
python3 -X utf8 "$BASE/app/server/set_key.py" "$BASE/keys/api.env"
