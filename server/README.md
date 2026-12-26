# 서버에서 매일 수집하기 (선택)

GitHub Actions 대신 개인 리눅스 서버에서 매일 KST 02:00에 수집해 이 저장소에 올리는 설정입니다. 공고 파일을 이용만 할 때는 필요 없습니다.

GitHub의 해외 서버에서는 공공데이터포털 접속이 가끔 막혀서 만들었습니다. GitHub Actions는 서버가 그날 갱신하지 못했을 때만 대신 수집합니다.

## 필요한 것

- Ubuntu 24.04 (다른 systemd 배포판은 확인하지 않았습니다)와 `git`, `jq`, `python3-requests`
- 사용자 이름이 `ubuntu`가 아니면 `grants.service`의 사용자와 경로를 고칩니다.

## 설치

1. 내 컴퓨터의 저장소 맨 위 폴더에서 코드를 올립니다. `uv`가 필요합니다.
   ```
   GRANTS_HOST=사용자@서버주소 GRANTS_SSH_KEY=SSH열쇠경로 bash server/deploy.sh
   ```
2. 서버의 `~/startup-programs/keys/`에 이 저장소 전용 배포 열쇠(`deploy`, 쓰기 권한)와 GitHub의 `known_hosts`를 둡니다.
3. 서버의 `~/startup-programs/repo`에 저장소를 SSH 주소로 clone하고 `git config`로 커밋 이름과 메일을 정합니다.
4. 서버에서 예약을 켭니다: `sudo systemctl enable --now grants.timer`
5. 서버에서 인증키를 넣습니다. 확인되면 첫 수집이 바로 시작됩니다: `~/startup-programs/app/server/set-key.sh`

코드를 고치면 1번을 다시 실행해야 서버에 반영됩니다.

## 실패하면

| 단계 | 재시도 |
| --- | --- |
| API 한 페이지 | 10초, 30초, 60초, 120초 간격으로 최대 5번 |
| 상세 페이지 | 실패한 것만 모아 15초, 60초 뒤 다시 |
| GitHub에서 받기 · 올리기 | 10초, 30초, 90초 간격으로 최대 4번 |
| 실행 전체 | 20분 간격으로 최대 4번. 인증키 문제면 바로 멈춤 |

기록은 `~/startup-programs/logs/`에 실행마다 하나씩 남습니다. 파일 이름 끝의 `ok`, `fail`, `killed`(도중에 끊김)로 결과를 알 수 있습니다. 성공 기록은 30일, 나머지는 180일 보관하고, 인증키는 `***`로 가립니다.
