# K-Startup 창업지원 공고 모음 + AI 큐레이션 프롬프트

[K-Startup](https://www.k-startup.go.kr)에서 **지금 모집 중인 창업지원 공고 전체**를 매일 자동으로 모아 파일 하나로 제공합니다. 이 파일과 프롬프트를 ChatGPT나 Claude 같은 AI에 첨부하면, 내 사업에 맞는 공고만 골라 등급별로 정리해 줍니다.

설치할 것도, 회원가입이나 인증키도 필요 없습니다. **파일 2개만 내려받으면 됩니다.**

## 사용 방법

![K-Startup 큐레이션 사용 방법](./docs/how-to-use.svg)

### Step 1. 파일 2개 다운로드

<p align="left">
  <img src="./docs/github-download-button.svg" alt="GitHub 다운로드 버튼 위치" width="700">
</p>

아래 두 링크를 각각 클릭하면 GitHub의 파일 페이지가 열립니다.

- **[grants.json 다운로드](./grants.json)** — 매일 새벽 자동 갱신되는 K-Startup 모집중 공고 전체 데이터
- **[kstartup-curation-prompt.md 다운로드](./kstartup-curation-prompt.md)** — AI에게 큐레이션 방법을 알려주는 프롬프트

파일 페이지가 열리면, 우측 상단의 **다운로드 버튼**(↓)을 클릭해 컴퓨터에 저장합니다.

### Step 2. AI 채팅창에 두 파일 첨부

<p align="left">
  <img src="./docs/ai-chat-attach.svg" alt="AI 채팅창에 파일 첨부" width="700">
</p>

AI 채팅창을 새로 열고, 다운로드한 `grants.json`과 `kstartup-curation-prompt.md`를 **둘 다 첨부한 후 실행**합니다.

> ℹ️ **AI 채팅창에 꼭 파일을 첨부해 주세요.** 파일 URL을 제시할 경우 전체 데이터를 다 읽어오지 못하고 일부 데이터로만 분석을 시작합니다.

### Step 3. 아래 문장을 복사해서 입력

본인이 원하는 공고를 찾기 위한 상세 조건을 입력합니다. 본인의 상황과 선호 조건, 피하고 싶은 조건들을 입력합니다. **상세하게 입력할수록** 원하는 공고가 매칭됩니다.

```
첨부한 kstartup-curation-prompt.md의 지시에 따라,
첨부한 grants.json을 기준으로 창업지원사업을 큐레이션해줘.

사용자 프로필:
* 사업자 등록 상태:
* 사업자 형태:
* 사업장 소재지:
* 사업 분야:
* 창업자 경력:
* 연령:
* 선호 조건 및 비선호 조건:
```

**프로필 입력 예시** — 아래는 예시이며, **실제 정보로 교체해서 입력**하세요.

```
* 사업자 등록 상태: 법인사업자 (2025-10-01 설립)
* 사업자 형태: 법인 / 기술기반 스타트업
* 사업장 소재지: 서울 (자체 사무실)
* 사업 분야: B2B SaaS / 결제 정산·검증 자동화 플랫폼
* 창업자 경력: 백엔드 엔지니어 10년 (핀테크 시니어급)
* 연령: 만 35세
* 선호 조건 및 비선호 조건:
  * 투자 유치 단계 (시드~프리A) 진행 중 — 지분형 펀딩 검토 가능
  * PoC·고객검증 지원이 가장 중요 (PoC 자금, 레퍼런스 고객 매칭)
  * 입주 시설 불필요 (자체 사무실 보유)
  * AI 경진대회·해커톤 형식 제외
  * 매출 일부 있음 (B2B 파일럿 진행 중)
  * 직원 3명 (대표 + 백엔드 2)
```

---

**📋 결과 예시**

<p align="left">
  <img src="./docs/curation-example.jpeg" alt="큐레이션 결과 예시" width="700">
</p>

---

## 주의사항

- 데이터는 **매일 새벽 2시 (KST)** 자동 갱신됩니다(사정에 따라 몇 시간 늦어질 수 있습니다). **새로운 데이터로 검색을 하려면 `grants.json`을 다시 다운로드해 주세요.**
- 언제 갱신된 파일인지는 `grants.json` 맨 위의 `fetched_at_kst`에 적혀 있습니다.
- 마감일이 정해진 모집 중 공고만 담습니다. 마감일이 없는 상시 모집 공고는 빠져 있습니다.
- 첨부한 `grants.json` 전체를 분석하므로 한 번 큐레이션에 AI 사용량이 많이 소비됩니다.
- AI 모델별로 결과가 다릅니다. ChatGPT, Claude에서 테스트했으며 **Claude Opus 4.7**이 가장 좋은 결과를 보였습니다.
- 중요 내용은 반드시 **공식 공고에서 다시 확인**하세요.

## 활용 예시

한 번 큐레이션을 받은 뒤 같은 채팅창에서 다양한 조건으로 재탐색할 수 있습니다.

- "내 프로필 정보 업데이트 하고 싶어"
- "글로벌 진출 지원 사업 중심으로 나와 매치되는 공고만 다시 찾아줘"
- "내 정보와 관계없이 사업화자금 지원이 큰 순서대로 10개만 출력해줘"
- "추천해 준 공고들의 자금 규모와 자격 조건을 한눈에 비교할 수 있게 표로 정리해줘"
- "부적합으로 분류한 공고 중에서도 자격 조건만 살짝 맞으면 가능한 것들 다시 검토해줘"

## 파일 안내

| 파일 | 내용 |
| --- | --- |
| [`grants.json`](./grants.json) | 모집 중 공고 전체. AI에 첨부하는 파일 |
| [`grants.md`](./grants.md) | 같은 내용을 사람이 읽기 좋게 정리한 문서 |
| [`kstartup-curation-prompt.md`](./kstartup-curation-prompt.md) | AI에게 주는 큐레이션 지시문. `grants.json`의 항목 설명도 들어 있습니다 |
| `scripts/` | 공고를 모으는 프로그램 (Python) |
| `.github/workflows/` | GitHub에서 자동으로 수집하는 설정 |
| `server/` | 개인 서버에서 매일 수집하는 설정 (선택) |

## 직접 수집하고 싶다면 (개발자용)

공고를 **이용만** 할 때는 필요 없는 단계입니다.

1. [공공데이터포털의 K-Startup API](https://www.data.go.kr/data/15125364/openapi.do)에서 활용 신청을 하고 인증키(Decoding)를 받습니다.
2. 저장소 폴더에 `.env.local` 파일을 만들고 `KSTARTUP_API_KEY=인증키`를 적습니다. 이 파일은 Git에 올라가지 않습니다.
3. [uv](https://docs.astral.sh/uv/)를 설치하고 실행합니다.

```
uv run python scripts/generate.py
```

매일 자동으로 돌리려면 저장소를 Fork한 뒤 `Settings → Secrets and variables → Actions`에 `KSTARTUP_API_KEY`를 등록하고, `Actions` 탭에서 `Refresh grants`를 켜세요. GitHub의 해외 서버는 공공데이터포털 접속이 가끔 막혀서, 실패하면 새 서버에서 최대 5번까지 다시 시도합니다. 국내 서버가 있다면 [`server/`](./server)를 참고하세요.

## 라이선스

[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) — 출처 표시 시 자유롭게 변경·배포할 수 있지만, **상업적 이용은 금지**합니다 (유료 서비스, 유료 제품 등).
