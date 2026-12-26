#!/usr/bin/env bash
# 서버에서 하루 한 번 수집해 GitHub에 올린다. grants.service가 부른다.
# 실행마다 기록 파일 하나: logs/날짜_시각_{ok,fail,killed}.log
set -uo pipefail

BASE=${GRANTS_BASE:-$HOME/startup-programs}
export GIT_SSH_COMMAND="ssh -i $BASE/keys/deploy -o IdentitiesOnly=yes -o UserKnownHostsFile=$BASE/keys/known_hosts -o StrictHostKeyChecking=yes -o ConnectTimeout=20"
export GIT_TERMINAL_PROMPT=0 PYTHONPATH="$BASE/app/lib" PYTHONDONTWRITEBYTECODE=1
KEEP_OK_DAYS=30
KEEP_FAIL_DAYS=180

say() { echo "$(TZ=Asia/Seoul date +%T) [run] $*"; }

# retry 이름 명령… : 10초, 30초, 90초 간격으로 최대 4번
retry() {
  local name=$1 wait rc
  shift
  for wait in 10 30 90 end; do
    timeout 180 "$@"
    rc=$?
    (( rc == 0 )) && return 0
    say "$name 실패 (종료 코드 $rc)"
    [[ $wait == end ]] && return 1
    say "${wait}초 뒤 재시도"
    sleep "$wait"
  done
}

sync_repo() { git fetch -q --depth 1 origin main && git reset -q --hard origin/main; }

# 그 사이 main이 바뀌었어도 되도록, 최신 main 위에 결과 파일만 얹어 올린다
publish() {
  sync_repo || return 1
  cp "$BASE/out/grants.md" "$BASE/out/grants.json" . || return 1
  git add grants.md grants.json
  if git diff --cached --quiet; then
    echo '변경 없음'
    return 0
  fi
  git commit -q -m "chore: refresh grants ($(date -u '+%Y-%m-%d %H:%MZ'), server)" || return 1
  git push -q origin HEAD:main
}
export -f sync_repo publish
export BASE

work() {
  local rc
  say "시작 — 코드 $(cat "$BASE/app/VERSION" 2>/dev/null || echo '?')"
  cd "$BASE/repo" || return 1
  retry 'GitHub에서 받기' bash -c sync_repo || return 75
  python3 -X utf8 "$BASE/app/scripts/generate.py"
  rc=$?
  if (( rc != 0 )); then
    say "수집 실패 (종료 코드 $rc)"
    return "$rc"
  fi
  mkdir -p "$BASE/out" && cp grants.md grants.json "$BASE/out/" || return 1
  retry 'GitHub에 올리기' bash -c publish || return 75
  say "끝 — $(jq -r '"공고 \(.total)건, 상세 실패 \(.detail_fetch_failed_count)건"' grants.json)"
}

main() {
  local log rc result f
  mkdir -p "$BASE/logs"
  exec 9>"$BASE/.lock"
  flock -n 9 || { echo '이미 실행 중'; exit 0; }
  # 지난 실행이 중간에 끊겼으면(시간 초과, 재부팅) 그 기록에 표시를 남긴다
  for f in "$BASE"/logs/*.running; do
    [[ -e $f ]] && mv "$f" "${f%.running}_killed.log"
  done
  log="$BASE/logs/$(TZ=Asia/Seoul date +%F_%H%M%S)"
  work 2>&1 | tee "$log.running"
  rc=${PIPESTATUS[0]}
  if (( rc == 0 )); then result=ok; else result=fail; fi
  mv "$log.running" "${log}_$result.log"
  find "$BASE/logs" -name '*_ok.log' -mtime +"$KEEP_OK_DAYS" -delete
  find "$BASE/logs" \( -name '*_fail.log' -o -name '*_killed.log' \) -mtime +"$KEEP_FAIL_DAYS" -delete
  exit "$rc"
}
main "$@"
