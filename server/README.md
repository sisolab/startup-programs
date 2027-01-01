# 공고를 직접 수집하기 (개발자용)

공고 파일을 이용만 할 때는 필요 없습니다. 먼저 [공공데이터포털의 K-Startup API](https://www.data.go.kr/data/15125364/openapi.do)에서 활용 신청을 하고 인증키(Decoding)를 받습니다.

- **내 컴퓨터에서 한 번**: 저장소 폴더의 `.env.local`에 `KSTARTUP_API_KEY=인증키`를 적고(Git에 올라가지 않습니다) [uv](https://docs.astral.sh/uv/)로 `uv run python scripts/generate.py`를 실행합니다.
- **GitHub에서 매일**: 저장소를 Fork하고 `Settings → Secrets and variables → Actions`에 `KSTARTUP_API_KEY`를 등록한 뒤 `Actions` 탭에서 `Refresh grants`를 켭니다. 해외 서버라 공공데이터포털 접속이 가끔 막히며, 실패하면 최대 5번까지 다시 시도합니다.
- **내 서버에서 매일**: 아래를 따릅니다. 매일 KST 02:00에 수집하고, GitHub Actions는 서버가 그날 갱신하지 못했을 때만 대신 수집합니다.

| 파일 (`scripts/`) | 하는 일 |
| --- | --- |
| `generate.py` | 전체 순서. 이것을 실행합니다 |
| `kstartup_api.py` | 모집 중인 공고 목록 받기 |
| `detail.py` | 상세 페이지의 본문과 첨부파일 받기 |
| `render.py` | `grants.json`, `grants.md` 만들기 |
| `runlog.py` | 기록 남기기, 인증키 가리기 |

README 이미지는 `docs/src/`의 HTML을 고친 뒤 `bash docs/src/build.sh`로 다시 만듭니다.

## 내 서버에 필요한 것

- Ubuntu 24.04 (다른 systemd 배포판은 확인하지 않았습니다)와 `git`, `jq`, `python3-requests`
- 사용자 이름이 `ubuntu`가 아니면 `grants.service`의 사용자와 경로를 고칩니다.

## 서버에 설치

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

K-Startup이 점검 중이면 기록에 `K-Startup 점검 중`과 안내된 기간이 남습니다. 서버는 점검이 곧 끝날 때를 대비해 위 표대로 다시 시도하고, GitHub Actions는 실패로 치지 않고 건너뜁니다. 일주일 넘게 갱신이 없으면 점검 중이어도 실패로 알립니다.

기록은 `~/startup-programs/logs/`에 실행마다 하나씩 남습니다. 파일 이름 끝의 `ok`, `fail`, `killed`(도중에 끊김)로 결과를 알 수 있습니다. 성공 기록은 30일, 나머지는 180일 보관하고, 인증키는 `***`로 가립니다.
