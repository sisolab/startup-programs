#!/usr/bin/env bash
# 이 저장소의 코드를 서버에 올린다. 저장소 맨 위 폴더에서 실행한다.
#   GRANTS_HOST=사용자@주소 GRANTS_SSH_KEY=열쇠경로 bash server/deploy.sh
#
# 서버는 GitHub의 코드를 스스로 받아 실행하지 않는다(저장소가 바뀌어도 서버에서
# 모르는 코드가 돌지 않게). 그래서 코드를 고치면 이것을 다시 돌려야 한다.
set -euo pipefail
[[ -f server/deploy.sh ]] || { echo '저장소 맨 위 폴더에서 실행하세요.' >&2; exit 1; }
SSH=(ssh -i "$GRANTS_SSH_KEY" -o IdentitiesOnly=yes -o ConnectTimeout=20 "$GRANTS_HOST")

tmp=.deploy-tmp
rm -rf "$tmp"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/app"
cp -r scripts server "$tmp/app/"
git describe --always --dirty > "$tmp/app/VERSION"

# requests는 우분투 기본 파이썬에 이미 있다. 없는 것만 uv.lock 판 그대로 담는다
uv export -q --frozen --no-emit-project --no-hashes \
  | tr -d '\r' | grep -oE '^(beautifulsoup4|soupsieve|typing-extensions)==[^ ;]+' > "$tmp/req.txt"
uv pip install -q --no-deps --python-version 3.12 --target "$tmp/app/lib" -r "$tmp/req.txt"
find "$tmp/app" -name __pycache__ -prune -exec rm -rf {} +

tar -C "$tmp" -czf - app | "${SSH[@]}" '
  set -e
  base=~/startup-programs
  mkdir -p $base/logs $base/keys
  chmod 700 $base/keys
  rm -rf $base/app.new
  mkdir $base/app.new
  tar -xzf - --strip-components=1 -C $base/app.new
  chmod +x $base/app.new/server/*.sh
  rm -rf $base/app.old
  [ ! -d $base/app ] || mv $base/app $base/app.old
  mv $base/app.new $base/app
  sudo install -m 644 $base/app/server/grants.service $base/app/server/grants.timer /etc/systemd/system/
  sudo systemctl daemon-reload
  echo "올림: $(cat $base/app/VERSION), $(du -sh $base/app | cut -f1)"'
