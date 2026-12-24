# 소개글 가위질 — 한 줄의 차이

**사장님이 고치는 곳(플레이스)과 AI가 출처로 다는 곳(블로그)은 다릅니다.**

연휴·주말 앞 “그날 문 여나요?” 전화를 받은 동네 사장님이 딱 1분 만에 오늘 먼저 채울 한 줄과 게시할 곳을 정할 때 쓰는 도구입니다. GenRank.com API v2로 받은 활성 질문 128개 × AI 6개 = 답변 768편(측정 주 2026-12-20 · 방법론 v7.2)을 근거로, 내 소개글에서 부족한 정보 항목을 골라 **“이 한 줄을 넣으면 새로 충족되는 실제 AI 질문 수(+N개)”**가 가장 많은 한 줄을 계산합니다. 동시에 768편의 `citations[]`를 전수 재계산해 **네이버 블로그 227/768편(29.6%) vs 네이버 플레이스·지도 20/768편(2.6%, 모두 네이버 AI 탭)**이라는 출처 격차로 어디에 게시할지 처방하고, 다가오는 공휴일 3일 전 **`.ics` 캘린더 알림**과 기기 저장 기록 비교로 다시 찾아올 이유를 만듭니다.

- 공개 주소: https://56yg27fpg8-alt.github.io/ai-local-prescription/
- 데이터 출처: **GenRank.com API v2** (측정 주 2026-12-20 · 방법론 v7.2 · 활성 질문 128개 × AI 6개 = 답변 원문 768편)
- 데이터 근거 페이지: https://56yg27fpg8-alt.github.io/ai-local-prescription/evidence.html

![데스크톱 첫 화면](docs/screens/v10-02-home-1280.png)
![모바일 첫 화면](docs/screens/v10-01-home-390.png)

---

## 1. 여는 순간 — 언제 쓰나요

> **연휴·주말 앞 “그날 문 여나요?” 전화를 받은 동네 사장님이 딱 1분 만에 오늘 먼저 채울 한 줄과 게시할 곳을 정할 때.**
> 첫 화면의 ‘다음 공휴일 D-Day 배너’가 오늘 점검할 공휴일을 알려 주고, `.ics`로 3일 전 09:00(KST) 점검 알림을 받을 수 있습니다.

첫 화면 한 줄: **“사장님이 고치는 곳(플레이스)과 AI가 출처로 다는 곳(블로그)은 다릅니다.”**
부제: “내 소개글과 GenRank.com 질문·AI 답변을 비교해, 넣으면 새로 충족되는 질문이 가장 많은 딱 한 줄을 계산합니다.”

## 2. 핵심 결과 ‘한 줄의 차이’ — GenRank 질문·AI 응답에서 직접 계산

1. 업종을 고르면(`15개 업종` · 질문 5~20개) 그 업종의 **실제 GenRank 질문**과 **실제 AI 답변 6편**을 불러옵니다.
2. 질문마다 **필요 항목**을 정합니다 — 그 질문에 대한 AI 답변 6편 중 하나라도 언급한 항목(동네/위치 · 영업시간·휴무 · 가격대 · 대표 메뉴·프로그램 · 예약 방법 · 주차).
3. 내 소개글(과 직접 채운 칸)이 필요한 항목을 모두 담으면 그 질문을 **‘충족’**으로 셉니다.
4. 빈 항목마다 **“이 한 줄을 넣었을 때 처음으로 충족으로 바뀌는 질문 수(+N)”**를 계산해 가장 큰 항목을 **우선순위 1~3**으로 추천합니다.
5. 우선순위 1 카드에는 **실제 GenRank 질문 링크 + 해당 AI 답변 원문 인용(모델명·6편 중 몇 편 언급)**을 그대로 붙입니다. 예: 기본 국밥집 문장은 `예약: [확인 후 입력]` 한 줄로 **+15개 질문**, 현재 충족 5/20 → 20/20.

- 계산 결과는 `data/v10_data.json`에 들어 있는 `questions[].need` · `questions[].ev`로 브라우저에서 계산합니다. 이 데이터는 `scripts/build_v10_data.py`가 `data/answers_snapshot.json`(GenRank API v2 응답 768편)에서 다시 계산한 것이며, UI 코드에 질문별 점수를 손으로 적어 둔 값은 없습니다. 업종·소개글·채운 칸을 바꾸면 추천과 +N이 즉시 다시 계산됩니다.
- 화면의 모든 추천 문장은 입력에 없는 사실을 지어내지 않습니다. 빈 항목은 `[확인 후 입력]`으로 표시하고, 사장님이 직접 적은 값만 `라벨: 값` 줄로 완성 소개글에 더합니다.

## 3. 어디에 올릴까 — 출처 처방 (실측 재계산)

`data/answers_snapshot.json`의 768편 답변마다 `citations[]`에 그 도메인이 하나라도 있으면 1편으로 셌습니다(2026-12-24 재계산).

| 답변 768편 중 출처로 단 곳 | 편수 | 비율 |
| --- | ---: | ---: |
| 네이버 블로그 (`blog.naver.com` ∪ `m.blog.naver.com`) | **227편** | **29.6%** |
| 네이버 플레이스·지도 (`map.naver.com` ∪ `m.place.naver.com`) | **20편** | **2.6%** |

- 플레이스·지도 20편은 **전부 네이버 AI 탭**에서 나왔습니다. 출처가 붙은 답변은 576/768편(75.0%)입니다.
- 업종을 바꾸면 선택 업종의 수치로 바뀝니다(예: 식당 33/120편 27.5% vs 2/120편 1.7%, 미술학원 19/48편 39.6% vs 3/48편 6.2%).
- 한계도 화면에 적습니다: 질문 128개 중 동네명을 적은 질문은 0개였고, 출처에 없다고 AI가 그 정보를 안 읽었다는 뜻은 아닙니다. 이 도구는 추천 순위 상승을 약속하지 않습니다.

## 4. 외부 데이터 결합 — 공휴일 D-Day + `.ics`

- 공개 API `https://date.nager.at/api/v3/PublicHolidays/{year}/KR`를 브라우저에서 호출합니다(CORS 확인 완료). 응답이 오면 검증 저장본과 대조해 병합하고, 실패하면 저장본으로 자동 폴백합니다(화면에 `Nager.Date 실시간 응답 확인 ✓` 또는 `저장본 폴백` 표시).
- 저장본은 2026~2027 대한민국 관공서 공휴일·대체공휴일 40여 건(우주항공청 월력요항·한국천문연구원 특일 정보·「관공서의 공휴일에 관한 규정」 2026 개정 반영, `data/v10_data.json`의 `holidays_fallback`).
- 첫 화면 D-Day 배너: 오늘(2026-12-24) 기준 **12/25(금) 성탄절 D-1**, 다음 **2027-01-01 신정 D-8**.
- **`.ics` 다운로드**: 다가오는 공휴일의 **3일 전 09:00 KST**에 “연휴 영업시간·휴무 점검 — {공휴일} D-3” 일정을 만듭니다(2027-01-01 신정 → 2026-12-29 09:00 KST). `Asia/Seoul` 시간대·알람 포함, UTF-8.
- 배너의 `영업시간·휴무 점검` 버튼은 영업시간 칸이 비어 있으면 그 칸으로 이동·포커스하고, 이미 있으면 “공휴일 당일 영업 여부만 확인하세요”라고 안내합니다.

## 5. 다시 찾아올 이유 — 저장·비교

- **`오늘 점검 저장`**: 업종·소개글·채운 항목·추천 한 줄·출처 수치를 이 기기 `localStorage`(`v10:checks`, 최근 10개)에 저장합니다. 서버로 보내지 않습니다.
- 다시 열거나 소개글·칸을 고치면 **지난 저장본과 달라진 항목만** 보여 줍니다(새로 채운 항목 / 비어진 항목 / 추천 한 줄 변경 / 업종 변경 / 문장 변경). 같은 날 여러 번 저장해 비교할 수 있습니다.
- **`한 줄만 복사`**: 지금 우선순위 1 한 줄(`예약: [확인 후 입력]` 등)을 클립보드로 복사합니다.

## 6. 3단 처방 엔진 — v9의 깨진 문장 버그 수정

| 단계 | 규칙 |
| --- | --- |
| **보존** | 숫자·업력·경력·가격·시간·주차·인원·자격·운영 제도와 부정·조건문은 절대 지우지 않습니다(`40년 전통`, `8,000원`, `오전 7시~오후 8시`, `주차 2대`, `1:1 맞춤`, `예약제`, `소수정예`, `최신 장비는 없지만`). |
| **자동 삭제** | 문장에서 독립적으로 빠져도 안전한 부사(`무조건`)만 자동 삭제합니다. |
| **직접 다듬기 권장** | `최고의`·`프리미엄`·`완벽한`·`최선을 다하는`·`정성을 다하는` 같은 관형 수식어는 빼면 “케어로 마음을 담았습니다”처럼 문장이 어색해질 수 있어 **삭제하지 않고 원문을 그대로 둔 뒤 “직접 다듬기 권장”으로 표시**합니다. |
| **보완 6칸** | 입력글에 없는 칸(동네/위치 · 영업시간·휴무 · 가격대 · 대표 메뉴·프로그램 · 예약 방법 · 주차)만 비어 있고, 사장님이 직접 적은 값만 완성 소개글 끝에 `라벨: 값` 줄로 더합니다. |

- v9의 `친절한 직원과 최고의 맛.` → `친절한 직원과 맛.`처럼 결과가 깨지던 문제, `케어로 마음을 담았습니다`·`미용사가 미용을 합니다`·`청소를 약속드립니다` 같은 어색한 삭제를 없앴습니다. 30개 실제 업종 문장 자동 검증(`docs/v10_engine_test_report.json`)에서 깨진 조사 0 · 사실 삭제 0 · 허위 문구 추가 0 · 숫자 삭제 0 · Python↔JS 완성 문장 불일치 0을 통과했습니다.
- 가장 큰 빨간 버튼은 **`다듬은 소개글 복사`**(토스트 `완성 소개글 복사됨 ✓`)이고, 보조 버튼은 **`영수증 PNG 저장`**(900×1200) · **`명함 뒷면 PNG 저장`**(1440×810)입니다. 인쇄물은 입력한 사실과 사장님이 직접 채운 값만 담습니다.
- 수정 전/후 비교 카드는 **수정 전에 없던 사실을 수정 후에 넣지 않습니다**(입력에 없던 사실 추가 0건을 코드가 토큰 단위로 검사). 없는 항목은 `[확인 후 입력]`으로 표시했습니다.

## 7. AI 답변 768편 실측 — 숫자를 그대로 보여 드립니다

- **되묻기 159편(20.7%)은 2곳에서만**: 네이버 AI 탭 64.8%(83/128) · GPT-6 Luna 59.4%(76/128). 나머지 4개 AI는 0편. 질문 128개 중 동네를 적은 질문은 0개.
- **AI 답변에 나온 말**: ‘가격·비용·요금’ 333편(43.4%) · ‘예약’ 201편(26.2%) vs ‘친절’ 16편(2.1%) · ‘주차’ 49편(6.4%) · ‘영업시간’ 58편(7.6%).
- **가게 기본 정보 누락**: 영업시간·휴무(65편·8.5%) / 주차(49편·6.4%) / 전화(36편·4.7%) / 주소(10편·1.3%) 중 하나라도 말한 답변은 129편(16.8%)뿐, 639편(83.2%)은 한 마디도 없었습니다.

## 8. 코드 위치 — 핵심 계산·상태 처리

| 기능 | 위치 |
| --- | --- |
| 한 줄의 차이 계산 | `src/part3c_app.js` — `computeRec()` · `recHeroHTML()` · `evListHTML()` |
| 출처 처방 계산 | `scripts/build_v10_data.py` — `source_stats()` → `data/v10_data.json` `sources` / `src/part3c_app.js` — `sourceCardHTML()` |
| 공휴일 실시간·폴백 | `src/part3c_app.js` — `loadHolidayLive()` · `fetchHolidayYear()` · `mergeLiveHolidays()` · `renderHolidays()` |
| `.ics` 생성 | `src/part3c_app.js` — `buildICS()` · `downloadICS()` |
| 기기 저장·비교 | `src/part3c_app.js` — `saveCheck()` · `renderHistory()` · `loadHistory()` |
| 로딩 스켈레톤 | `src/part3c_app.js` — `showDemoState('loading')` (`.skeleton-wrap` + `.spinner`) |
| API 오류 배너·재시도 | `src/part3c_app.js` — `showErrorBanner()` · `retryFromError()` · `checkSnapshot()` |
| 빈 결과 안내 | `src/part3c_app.js` — `showDemoState('empty')` · `resetDemoState()` |
| 3단 엔진 (Python/JS 동일 규칙) | `scripts/v9_engine.py` · `src/part3a_data.js` — `V10.analyze()` |

상태 화면은 `?demoState=loading` · `?demoState=error` · `?demoState=empty`로 바로 확인할 수 있습니다.

## 9. 데이터 파이프라인 (모두 GET · 키는 환경변수에만)

```
GET /runs?language=ko&weeks=2
  → scripts/fetch_answers.py      # GET /questions/results?slugs=…&language=ko → data/answers_snapshot.json (768편)
  → scripts/analyze_answers.py    # 되묻기·단어 빈도·기본 정보 → data/answer_analysis.json
  → scripts/build_v10_data.py     # 질문별 필요 항목·근거 인용·출처 집계·공휴일 저장본 → data/v10_data.json
  → scripts/build_index.py        # v10 index.html (첫 HTML에 기본 결과 사전 렌더)
```

| 경로 | 쓰임 |
| --- | --- |
| `GET /runs?language=ko&weeks=2` | 최신 완료 측정 주 확인 · 새 측정 주 감지 (`scripts/check_new_week.py`, Flask `/api/runs`, Actions 템플릿 `scripts/weekly_refresh.workflow.yml`) |
| `GET /questions/results?slugs=…&language=ko` | AI 답변 원문 768편 (128 질문 × 6 AI) |
| `GET /categories/{key}/questions?language=ko&limit=200` · `GET /categories/{key}/rankings?language=ko&limit=10` | 활성 질문 128개 · 상위 10곳 150슬롯 스냅샷 (`data/genrank_snapshot.json`) |
| `GET https://date.nager.at/api/v3/PublicHolidays/2027/KR` | 공휴일 외부 데이터(브라우저 실시간 확인, 실패 시 검증 저장본 폴백) |
| `GET https://www.genrank.com/api/v2/docs.md` | GenRank.com API v2 문서 |

## 10. 검증

- **30문장 자동 검증** — `python scripts/test_v10_engine.py --js v10_js_results.json`: 30/30 통과 · 깨진 조사 0 · 사실 삭제 0 · 허위 문구 추가 0 · 숫자 삭제 0 · Python↔JS 불일치 0 (`docs/v10_engine_test_report.json`).
- **Playwright UI 검증** — 로컬·라이브 62/62 PASS (`v10_report_local.json` · `v10_report_live.json`): 기본 한 줄(+15·근거 질문·인용) · 6칸 · 빈칸 채움 → 6/6칸·완성 소개글 반영 · 저장/비교(바뀐 항목만) · 새로고침 후 기록 유지 · 완성 소개글 복사·한 줄만 복사 · 영수증 900×1200·명함 1440×810 PNG · `.ics` 다운로드(2026-12-29 09:00 신정 D-3) · 업종/샘플 5종 재계산 · 공휴일 실시간 API · 가로 넘침 0(360·390·1280) · 최소 글씨 13px · 콘솔 오류 0 · 상태 3종(스켈레톤·오류 재시도·빈 결과).
- 금지 빈말 `빨간펜` · `한눈 비교` · `예시` · `겨울 한정` · `QR 자리` = HTML 원문 0건.
- **디자인 실측 증거**: `docs/screens/v10-*.png` (데스크톱·모바일·한 줄 카드·출처·공휴일·상태 3종).

## 11. 저장소 구조

```
index.html                 v10 첫 화면 (빌드 산출물)
evidence.html              데이터 근거 2차 페이지
c/{key}/ (15) · q/{slug}/ (128) · sitemap.xml   업종·질문별 정적 데이터 페이지
src/part1_head.html        v10 head + CSS
src/part2_body.html        v10 본문
src/part3a_data.js         V10_DATA + 3단 처방 엔진 (JS)
src/part3c_app.js          한 줄의 차이·출처·공휴일·.ics·저장·상태 처리
scripts/v9_engine.py       3단 처방 엔진 (Python, 첫 HTML 사전 렌더·테스트)
scripts/test_v10_engine.py 30문장 자동 검증
scripts/build_v10_data.py  질문별 필요 항목·근거 인용·출처 집계·공휴일 저장본
scripts/build_index.py     index.html 빌드
data/answers_snapshot.json · answer_analysis.json · genrank_snapshot.json · v10_data.json
data/v10_cases.json        자동 검증용 실제 업종 소개글 30건
docs/v10_engine_test_report.json
docs/screens/v10-*.png     v10 Playwright 실측 스크린샷
```

## 12. 로컬 실행 · 재현

```bash
python scripts/fetch_answers.py        # GENRANK_API_KEY 환경변수 필요 (커밋 금지) → data/answers_snapshot.json
python scripts/analyze_answers.py      # → data/answer_analysis.json
python scripts/build_v10_data.py        # → data/v10_data.json
python scripts/build_index.py           # → index.html
python scripts/test_v10_engine.py       # 30문장 검증
python -m http.server 8765              # http://127.0.0.1:8765/
```

선택: `app.py`(Flask)로 서버 배포 시 `GET /api/runs` 가 GenRank.com `GET /runs?language=ko&weeks=2` 를 대신 호출하고, `window.GENRANK_CONFIG.apiBase` 가 설정됩니다. 정적 GitHub Pages에서는 내장 스냅샷과 `data/v10_data.json`을 사용하며, 실시간 호출이 실패하면 오류 배너와 `다시 시도` 버튼을 띄우고 저장본으로 계속 동작합니다.

## 데이터 출처 · 주의

- 모든 수치는 GenRank.com API v2 응답을 저장한 스냅샷에서 `scripts/analyze_answers.py` · `scripts/build_v10_data.py`가 다시 센 값입니다. 지어낸 수치 0건.
- 이 서비스는 소개글을 입력한 사실 안에서 다듬고, 빠진 항목을 채우도록 안내하며, 출처 게시처와 연휴 점검 시점을 제안하는 도구입니다. AI 검색 추천 순위나 매출 상승을 보장하지 않습니다.
- API 키는 환경변수로만 사용하며 저장소에 커밋하지 않습니다.
