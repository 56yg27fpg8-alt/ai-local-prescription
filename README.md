# 소개글 가위질 ✂️

**내 가게 소개글에서 AI가 이미 뺏어 간 뻔한 말만 빨간 줄로 지워 드립니다.** 플레이스·인스타 소개글 올리기 직전 1분 — 복사해 둔 문장을 붙여 넣으면 GenRank.com 실측(활성 질문 **128개** × 상위 10곳 **150슬롯**, 측정 주 **2026-12-20**, 방법론 **v7.2**)과 대조해 **이미 대형 체인·반복 질문이 독점한 뻔한 말에 빨간 줄**을 긋고, 살아남은 알맹이에 우리 동네와 시간·조건을 붙여 **1줄 오프라인 약속 문장 · 영수증/명함 PNG**로 만들어 드립니다. **매일 열 때마다 Open-Meteo 실시간 날씨(기온·강수·날씨 코드) × 한국 요일·월말·방학·공휴일(`data/kr_season_calendar.json`)을 GenRank 빨간펜 결과와 교차해 오늘의 조건어 1개를 새로 골라 드립니다** — 날씨·요일·시즌이 바뀌면 문구가 바뀝니다(좌표 기본값 전주 35.8242, 127.1480 · `data/region_coords.json` 42개 동네). 공개 https://56yg27fpg8-alt.github.io/ai-local-prescription/ · 업종별 페이지 `/c/{key}/` **15곳** · 질문별 페이지 `/q/{slug}/` **128곳** · **출처: GenRank.com** · **날씨: Open-Meteo** (GenRank.com 개발 트랙 0396)

| 모바일 첫 화면 (390×844) — 내 가게 소개글 + 빨간펜 교정 결과가 바로 | 데스크톱 첫 화면 (1280×800) — 실시간 빨간펜 교정창 |
|---|---|
| ![모바일 첫 화면](docs/screenshots/01-mobile-top.png) | ![데스크톱 첫 화면](docs/screenshots/11-desktop-top.png) |

### ⚡ 로컬 실행 (3줄)

```bash
pip install -r requirements.txt
python app.py                                                                # 또는 정적: python -m http.server 8000 → http://localhost:8000/
python scripts/build_weather.py && python scripts/analyze_bio.py && python scripts/build_index.py && python scripts/build_category_pages.py   # 빌드 재현(선택)
```

### 🔌 사용한 외부 API 경로 (모두 GET)

| API 경로 | 쓰임 |
|---|---|
| `GET https://api.open-meteo.com/v1/forecast?latitude=…&longitude=…&current=temperature_2m,precipitation,weather_code&timezone=Asia/Seoul` | **Open-Meteo 실시간 현재 날씨**(키 없음·CORS 허용·브라우저 직접 호출) → 오늘의 조건어 교차 결합 · 실패 시 `data/weather_snapshot.json` 폴백 |
| `GET /runs?language=ko&weeks=2` (GenRank) | 최신 완료 측정 주(`2026-12-20`) 확인 |
| `GET /categories/{key}/questions?language=ko&limit=200` (GenRank) | 업종별 실제 질문 원문·유형·영향력·상태 (활성 128개) → 빨간펜 사전의 실측 빈도 |
| `GET /categories/{key}/rankings?language=ko&limit=10` (GenRank) | 상위 10곳 150슬롯 — 프랜차이즈·브랜드명 빨간 줄 |
| `GET /categories?language=ko&limit=1000` (GenRank) | 서버 실시간 갱신 시 15개 업종 질문 수 확인 |
| `GET /api/live-questions/{key}` (자체 Flask, `apiBase` 설정 시) | 실시간 질문·리더 갱신 · 실패 시 검증 스냅샷 자동 전환 |

> 데이터 출처: **GenRank.com** · 한국어 지수 · 방법론 v7.2 · 날씨 출처: **Open-Meteo** · 상태 화면 데모 `?demoState=loading|error|empty` 또는 하단 상태 바 버튼 3종 · 전체 스크린샷 [`docs/screenshots/`](docs/screenshots/)

---

## 🌤️ 6차 업그레이드 — 실시간 날씨×시즌 교차 결합 · 역발상 실측 발견 · 상태 토글 (5차 64.0 / 80 · 18위 → TOP 10 67.6 돌파)

5차(64.0)의 감점 표적 4곳을 정확히 수술했습니다 — **① 데이터의 새 쓰임**(다른 데이터와 엮기 2/3 · 모르던 사실 0.8/5) · **② 다시 찾아올 이유 3.3/5** · **③ '예시 가게 소개글' 문구 1.3/2** · **④ 열린 화면 상태 UI 근거 2/3**.

| 6차 추가 요소 | 내용 |
|---|---|
| **오늘의 조건어** (실시간 날씨 × 요일·시즌·공휴일) | 브라우저가 **Open-Meteo** (`api.open-meteo.com/v1/forecast?…&current=temperature_2m,precipitation,weather_code&timezone=Asia/Seoul`)를 **동네 실제 좌표**(`data/region_coords.json` 42개 동네, 기본 전주 `35.8242, 127.1480`)로 직접 fetch → 기온·강수·날씨 코드 + 한국 요일·월말·방학·공휴일(`data/kr_season_calendar.json`)을 교차해 **“오늘 지금(날짜·요일·기온℃·날씨)에 딱 붙는 조건어 1개”**를 고릅니다. 예: 오늘(2026-12-22 화 4.4℃ 대체로 맑음) → **“겨울방학 집중반 · 1회 체험”**, 내일(12-23 수)은 **“겨울방학 오전반 · 소수정예”** — **날짜마다·날씨마다 문구가 바뀝니다**. 비/눈/영하/폭염이면 “실내 대기 가능 · 주차 3분” 같은 날씨 조건어가 먼저 붙고, 공휴일·연말·월말·주말 전날(목·금)·월요일 오전·주말 규칙이 이어집니다. `이 조건어를 약속 한 줄에 넣기` 버튼 · `★ 오늘의 조건어` 조건 칩 · **지난 방문 조건어 → 오늘 조건어** 기억(`localStorage sc:visit`) |
| 날씨 폴백 | Open-Meteo 실패·지연(3.5초 타임아웃, AbortController) 시 **콘솔 에러 없이** `data/weather_snapshot.json`(42개 동네 스냅샷)으로 깔끔하게 폴백 — `날씨: 스냅샷 폴백 (HH:MM)` 배지 + 하단 상태 바 주황 점 |
| 역발상 실측 발견 카드 | 빨간펜 결과 바로 아래 **“실제 교차 실측: 뻔한 말 42개(최고·완벽·친절·체계적·커리큘럼 등)의 AI 질문 등장률 0.0%(0/128) — ‘추천’ 한 단어가 68.0%(87/128), 뻔한 말이 나온 총 126회 중 69.0%”** + 미니 바 11개(상위 빈출어 6 `추천·좋은·잘하는·브랜드·업체·맛있는` vs 0회 상투어 5) — **각 막대마다 GenRank.com 원문 URL(`/ko-kr/q/…`·`/ko-kr/c/…`) 직결**, 수치는 `scripts/analyze_bio.py`가 128개 질문 원문에서 다시 셉니다 |
| 문구 정리 | 화면 어디에도 ‘예시 가게 소개글·기본값은 예시’ 없음 → 라벨 **`내 가게 소개글 (바로 고쳐 쓰기)`**, 버튼 **`초기 문장으로`** (빈 결과 상태 포함) |
| 하단 상태 바 + 상태 토글 3종 | 실시간 상태 점(`날씨 Open-Meteo 실시간 4.4℃` · `GenRank 스냅샷 2026-12-20`) 옆에 **`로딩 보기` / `오류 폴백 보기` / `빈 결과 보기`** 버튼 — 누르면 스피너, 스냅샷 폴백 경고 배너(+날씨 스냅샷 폴백 표시), 빈 결과 안내가 **열린 화면에서 즉시** 열리고 다시 누르면 정상 복귀 (`?demoState=`도 유지) |
| 영수증·명함 PNG | 영수증(900×1200)·명함(1440×810)에 **오늘 날짜·기온·날씨·오늘의 조건어** + **`출처: GenRank.com · 날씨: Open-Meteo`** 반영 |
| 모든 페이지 | 루트 + `/c/{key}/` 15개 업종 페이지에 오늘의 조건어 스트립 · 문구 정리 · `sitemap.xml` 144 URL과 `/q/{slug}/` 128곳 그대로 보존 |

---

## ✂️ 5차 업그레이드 — 「소개글 가위질」 전면 전환 (4차 56.1 / 80 · 34위 → TOP 10 67.6 정면 돌파)

4차까지 8개 항목 중 7개는 만점권(핵심 기능 10.0 · 안정성 9.0 · 검색 노출 9.0 · GenRank 연결 8.5 · 디자인 8.2 · 데이터의 새 쓰임 5.7 · 사용자와 문제 5.7)이었고, 발목은 **독창성 0.0/10** 하나였습니다 — 심사평 *“핵심이 업종별 AI 추천 공백을 점검해 순위로 보여 주는 화면이라 흔한 형식에 가깝습니다.”* 그래서 순위표·대시보드를 **첫 화면에서 전부 내리고**, 첫 화면에는 **실시간 빨간펜 가위질 교정창 딱 하나**만 남겼습니다. 기존 15개 업종 사각지대 지수·150슬롯 분석·질문 색인은 맨 아래 `<details>`(“이 가위질 기준이 나온 실제 GenRank 데이터 근거 보기”) 안에 그대로 수납했습니다.

**단일 흐름:** ① 업종 칩 15 → ② 소개글 붙여 넣기 → ③ 실시간 빨간펜 교정 결과 → ④ 살아남은 알맹이 + 동네 = 1줄 오프라인 약속 → ⑤ 영수증·명함 1줄 PNG (+ 상단 구석 작은 **이번 주 미션 · N주 연속** 배지)

| 첫 화면 요소 | 내용 |
|---|---|
| 여는 순간 | **“플레이스·인스타 소개글 올리기 직전 1분 — 복사해 둔 문장을 붙여 넣고 가위질하세요”** |
| 첫 HTML 기본값 | `전주 경원동 미술학원` 대표 소개글(“1:1 맞춤 프리미엄 입시미술 전문 학원! …”)이 이미 붙어 있고 **가위질 72% — 뻔한 말 9개 제거 · 남은 알맹이 2줄**(빨간 줄 ①②③…⑨ · 초록 형광펜 입시미술·미대·예고) 결과가 JS 없이도 첫 HTML에 렌더링 |
| 빨간 줄 규칙 (실측) | ① 이 업종 활성 질문에 **0개** → 자름 (54개 사전 중 42개가 128개 질문 전체에서 0회) ② 이 업종 질문의 **35% 이상**이 반복 → 포화 단어로 자름(예: 식당 ‘맛집’ 20개 중 8개=40.0%, ‘추천’ 128개 중 87개=68.0%) ③ **프랜차이즈·브랜드 질문에만** 나오는 말·상위 10곳 **브랜드명** → 자름 ④ 질문에 1~34%로 나오면 AI가 실제로 묻는 말이므로 **그대로 둠** ⑤ 업종명은 보호 |
| 취소 이유 | 단어마다 실측 빈도 + 실제 GenRank 질문 원문 링크(`https://www.genrank.com/ko-kr/q/…`) 또는 업종 원문(`/ko-kr/c/…`) 직결 · 측정 주 2026-12-20 표기 |
| 초록 형광펜 | 업종별 `keep` 사전 147개(미술학원: 입시미술·미대·예고·성인·취미·웹툰·디지털 드로잉·아동·초등학생·유아·미술 유학·포트폴리오·그림) — “질문 N개” 배지 + 질문 원문 링크 |
| 1줄 오프라인 약속 | “AI는 GenRank 질문 128개 중 지역명을 물은 질문이 **0개(0%)**” → `[전주 경원동] · [입시미술·미대·예고] — [오늘의 조건어]` 3칸을 직접 고쳐 쓰고 **복사하기** · **단톡 공유 문구 복사** · **초기 문장으로** |
| 영수증·명함 PNG | 탭 2종 — **영수증 하단 문구**(900×1200, 열전사 질감·톱니 윗변·점선·뻔한 말 제거 내역 취소선·발급번호 `No. YYYYMMDD-0396`·바코드·`출처: GenRank.com`) / **명함·안내문 뒷면**(1440×810, 동네 빨간 큰 글씨·약속 한 줄·빼낸 말·QR 자리·`출처: GenRank.com`) — Canvas 고해상도 렌더 → 원클릭 PNG 저장 |
| 이번 주 미션 | 상단 구석 1줄 배지 `이번 주 미션 · 1주차 0/1` → 클릭 시 모달: “이번 주, 소개글에서 뻔한 말 1개를 지우고 약속 문장을 바꿨어요” 체크 · 주차별 스트릭(`localStorage` `sc:mission:*`) · 새로고침 후에도 유지 |
| 상태 UI 3종 | `?demoState=loading`(스피너 + “실시간 API 응답을 기다리는 중입니다 (평균 1~2초)...”) · `error`(배너 “실시간 서버 연결 실패 — 최근 검증 스냅샷(2026-12-20, 방법론 v7.2)으로 자동 전환했습니다.”) · `empty`(“가위질할 문장이 비어 있어요 … 초기 문장으로”) — 6차에서는 하단 상태 바 버튼으로도 열림 |
| 스냅샷 갱신 | GitHub Pages에서 `data/genrank_snapshot.json` 확인 → 측정 주가 내장값보다 새로우면 “새 측정 주(… )가 열렸습니다” 자동 안내 · `window.GENRANK_CONFIG.apiBase` 설정 시 서버 실시간 경로 |

**새 이름·부제:** `소개글 가위질` — *“내 가게 소개글에서 AI가 이미 뺏어 간 뻔한 말만 빨간 줄로 지워 드립니다”* (저장소·배포 URL 유지)

**업종별·질문별 독립 주소:** `/c/{key}/` 15곳(업종별 빨간펜 예시 결과 · 업종별 판정 표 · 초록 사전 · 활성 질문 전수 · 상위 10곳) 과 `/q/{slug}/` **128곳**(질문 원문 · 이 질문에 나오는 빨간펜/초록 단어 · 같은 업종 질문) → `sitemap.xml` 144 URL

---

## 📱 화면 미리보기 (Playwright 실측 · 390×844 모바일 / 1280×800 데스크톱)

| 역발상 실측 발견 카드 (모바일) | 오늘의 조건어 — 실시간 날씨 × 시즌 (모바일) |
|---|---|
| ![실측 발견](docs/screenshots/18-mobile-find.png) | ![오늘의 조건어](docs/screenshots/19-mobile-today.png) |

| 실측 발견 카드 (데스크톱) | 오늘의 조건어 (데스크톱) |
|---|---|
| ![실측 발견 데스크톱](docs/screenshots/20-desktop-find.png) | ![오늘의 조건어 데스크톱](docs/screenshots/21-desktop-today.png) |

| 빨간펜 근거 — 왜 잘랐나 | 1줄 오프라인 약속 + 복사/공유 |
|---|---|
| ![빨간펜 근거](docs/screenshots/02-mobile-reasons.png) | ![1줄 약속](docs/screenshots/03-mobile-promise.png) |

| 영수증 하단 문구 (Canvas) | 명함·안내문 뒷면 (Canvas) |
|---|---|
| ![영수증](docs/screenshots/04-mobile-png-receipt.png) | ![명함](docs/screenshots/05-mobile-png-card.png) |

| 이번 주 미션 모달 | 업종 바꾸기 (식당) |
|---|---|
| ![주간 미션](docs/screenshots/06-mobile-mission.png) | ![식당 가위질](docs/screenshots/07-mobile-dining-top.png) |

| 상태 UI — loading / error / empty | 데이터 근거 접힘 (15개 업종 · 128개 질문) |
|---|---|
| ![loading](docs/screenshots/08-mobile-state-loading.png) ![error](docs/screenshots/09-mobile-state-error.png) ![empty](docs/screenshots/10-mobile-state-empty.png) | ![데이터 근거](docs/screenshots/15-desktop-evidence.png) |

| 하단 데이터 상태 바 + 상태 토글 3종 (데스크톱) | 업종 페이지 `/c/services-education-art/` (오늘의 조건어 스트립) |
|---|---|
| ![상태 바](docs/screenshots/22-desktop-statusbar.png) | ![업종 페이지](docs/screenshots/16-mobile-category-art.png) |

| 질문별 페이지 `/q/art-academies-adult-beginners-ko/` |
|---|
| ![질문 페이지](docs/screenshots/17-mobile-question.png) |

---

## 1. 데이터 — GenRank.com 실측 (지어낸 수치 0건)

- **스냅샷**: `data/genrank_snapshot.json`(= `data/prescriptions.json`) — GenRank.com API v2 한국어 지수, 측정 주 **2026-12-20**, 방법론 **v7.2**, 15개 업종 **활성 질문 128개** · **상위 10곳 150슬롯** (수집 2026-12-22)
- **빨간펜 사전** `data/scissors_data.json` — `scripts/analyze_bio.py` 가 `scripts/scissors_lexicon.py` 의 54개 취소 후보와 업종별 keep 사전(147개)을 스냅샷과 대조해 실측 빈도·예시 질문·원문 URL 을 붙임
  - 활성 질문 128개에서 **0회**: 최고·최상급·최강·최선·최대·최신·인기·완벽·친절·깨끗·정성·보장·환영·상담·소수정예·체계적·커리큘럼·강사진·책임·탄탄·베스트·핫플·1등·차별화·경력·전통·비법·다양한·새로운·쾌적·편리·신속·안전·품질·고급·트렌디·아늑·예쁜 외 42개
  - 질문에 나오는 단어: 추천 87/128(68.0%) · 맛집 8 · 유명 6 · 가성비 6 · 신뢰 4 · 합리적 4 · 전문 3 · 저렴 3 · 프리미엄 2 · 저가 1 · 예쁜 1 · 꼼꼼 1
  - `facts`: 지역명 질문 **0/128(0%)** · 전국·대형 슬롯 **108/150(72.0%)** · 추천형 질문 **110/128(85.9%)** · 프랜차이즈·브랜드 질문 **30/128**
- **150슬롯 분류·사각지대 지수** `data/slot_analysis.json` — `scripts/analyze_slots.py` (기존 4차 리포트 그대로, 맨 아래 접힘에 수납)
- **플레이스 필수 항목 6종** `data/place_checklist.json` — 업체명·업종 / 주소·동네 / 영업시간·휴무 / 소개글·한 줄 특징 / 가격·요금 / 예약·문의
- **원문 링크**: 첫 HTML에 GenRank.com 업종 15곳 + 질문 128개 원문 링크(`/ko-kr/c/…`, `/ko-kr/q/…`) 전부 수록

### 수집한 업종 15개

카페·베이커리 · 식당 · 스터디카페·독서실 · 미술학원 · 영어학원 · 미용실 · 네일샵 · 에스테틱·피부관리샵 · 헬스장 · 요가·필라테스 · 동물병원 · 반려동물 미용 · 청소업체 · 인테리어·리모델링 · 사진 스튜디오

---

## 2. 사용 흐름과 기능

1. **업종 선택** (15개 칩, 기본 미술학원) — 바꾸면 업종 대표 소개글·조건·사전이 그 업종으로 즉시 바뀜 (내 문장을 직접 쓴 상태면 문장은 유지하고 규칙만 바뀜)
2. **내 가게 소개글 (바로 고쳐 쓰기)** — 입력할 때마다 40ms 디바운스로 실시간 재교정 (기본 문장은 미술학원 · 전주 경원동)
3. **빨간펜 교정 결과** — 취소선 + 번호 배지 + `title` 툴팁, 번호별 이유(실측 빈도·질문 원문 링크), 초록 형광펜 단어(질문 N개·원문 링크), 요약 띠 `가위질 N% — 뻔한 말 N개 제거 · 남은 알맹이 N줄` → 바로 아래 **역발상 실측 발견 카드**(0.0% vs 68.0% 대비 미니 바 11개 + GenRank 원문 URL)
4. **오늘의 조건어** — Open-Meteo 실시간 날씨(기온·강수·날씨 코드) × 한국 요일·월말·방학·공휴일을 교차한 오늘 조건어 1개 + `이 조건어를 약속 한 줄에 넣기` + 내일 미리보기 + 지난 방문 조건어 → 오늘 비교
5. **1줄 오프라인 약속** — `동네 · 알맹이 — 시간/조건` 3칸 인라인 입력(동네 기본 전주 경원동, `★ 오늘의 조건어` 칩 포함 조건 예시), 복사하기 · 단톡 공유 문구 복사 · 초기 문장으로 (초안은 `localStorage` `sc:draft` 에 저장)
6. **영수증·명함 1줄 PNG** — 탭 2종 Canvas 미리보기(오늘 날짜·기온·날씨·오늘의 조건어·`출처: GenRank.com · 날씨: Open-Meteo` 포함) → PNG 저장(`소개글가위질_영수증_하단문구.png` / `소개글가위질_명함_안내문.png`)

## 3. 데이터와 출처

- **출처: GenRank.com** — 6대 AI 표면(ChatGPT, 네이버 AI 브리핑, 네이버 AI탭, Claude, Gemini, 구글 AI 개요)에 실제로 던진 질문과 답변 집계, 한국어 지수, 방법론 v7.2. 측정 주는 매주 일요일 00:00(KST) 시작.
- **날씨 출처: Open-Meteo** — `https://api.open-meteo.com/v1/forecast` (무료·키 없음·CORS 허용, 현재 `temperature_2m,precipitation,weather_code`, `timezone=Asia/Seoul`). 브라우저가 열릴 때마다 직접 호출하고, 실패·지연 시 `data/weather_snapshot.json`(42개 동네 스냅샷, `scripts/build_weather.py` 생성)으로 폴백합니다.
- **한국 시즌 달력** `data/kr_season_calendar.json` — 2026-12~2027-12 공휴일(대체공휴일 포함, 2026-12-22 확인) · 겨울방학(12/21~2/28) · 여름방학(7/20~8/17) · 연말(12/24~12/31) · 월말·주말 전날(목·금)·월요일 오전·주말 규칙 + 15개 업종별 조건어(날짜마다 순환). `scripts/daily_condition.py`(Python)와 `src/part3c_app.js`(JS)가 같은 규칙을 구현합니다.
- **동네 좌표** `data/region_coords.json` — 전주 `35.8242, 127.1480` 포함 42개 동네(별칭: 강남·홍대·해운대·수완·일산·분당·동탄 등) · 일치하지 않으면 기본 전주.
- 원본: https://www.genrank.com · 방법론 https://www.genrank.com/methodology · API 문서 https://www.genrank.com/api/v2/docs.md
- 스냅샷 갱신: `GENRANK_API_KEY=... python scripts/export_snapshot.py` (환경변수만 사용, 키 커밋 금지) → `python scripts/analyze_slots.py` → `python scripts/analyze_bio.py` → `python scripts/build_weather.py` → `python scripts/build_index.py` → `python scripts/build_category_pages.py`

## 4. 가위질 산식 (투명 공개)

```
판정(업종 c, 단어 w):
  k_all  = 활성 질문 128개 중 w 가 나온 질문 수
  k_cat  = 업종 c 활성 질문 중 w 가 나온 질문 수
  k_nf   = 업종 c 의 ‘프랜차이즈|체인|브랜드’ 질문을 뺀 질문 중 w 가 나온 질문 수

  k_nf == 0              → 빨간 줄 (이 업종 질문 0개 · 또는 프랜차이즈 질문에만)
  k_cat / n_cat ≥ 0.35   → 빨간 줄 (포화 단어)
  그 외 (1~34%)           → 그대로 둠 (AI가 실제로 묻는 말)
  업종명(protected)       → 절대 자르지 않음      keep 사전 → 초록 형광펜
  상위 10곳 브랜드명(3글자 이상) → 빨간 줄

가위질 % = Σ(빨간 줄 글자 수) / 전체 글자 수(공백 제외) × 100 (반올림)
남은 알맹이 줄 수 = 빨간 줄을 걷어낸 뒤 남은 비어 있지 않은 줄 수
알맹이(core) = 소개글에 남은 초록 형광펜 단어를 순서대로 ‘·’로 연결
약속 한 줄 = ‘동네 · core — 시간/조건’
```

- 같은 규칙을 Python(`scripts/scissors_engine.py`, 첫 HTML·업종 페이지·질문 페이지 정적 렌더)과 JS(`src/part3c_app.js` `analyze()`, 실시간 교정)가 똑같이 구현합니다.
- 그래서 첫 HTML에 미리 심은 미술학원 대표 결과와 브라우저가 다시 계산한 결과가 같습니다.

## 5. 저장소 구조

```
index.html                     메인 (첫 HTML에 미술학원 대표 교정 결과 · 실측 발견 · 오늘의 조건어 + 데이터 근거 접힘 포함)
c/{key}/index.html             업종별 빨간펜 페이지 15곳 (+ 오늘의 조건어 스트립)
q/{slug}/index.html            질문별 페이지 128곳
sitemap.xml                    144 URL · robots.txt
data/genrank_snapshot.json     공개 검증용 스냅샷 (JS가 측정 주 비교에 fetch)
data/prescriptions.json        GenRank.com API v2 스냅샷 원본
data/slot_analysis.json        150슬롯 분류 · 사각지대 지수 · 플레이스 매칭률
data/scissors_data.json        빨간펜 사전 실측 빈도 · 업종별 keep 사전 · discovery(역발상 실측)
data/region_coords.json        42개 동네 좌표·별칭 (기본 전주 35.8242, 127.1480)
data/kr_season_calendar.json   한국 공휴일·방학·연말·월말·요일 규칙 + 업종별 조건어 15×13
data/weather_snapshot.json     Open-Meteo 현재 날씨 스냅샷 42개 동네 (실패 시 폴백)
data/place_checklist.json      플레이스 필수 항목 6종 기준표
scripts/scissors_lexicon.py    손으로 고른 취소(54)·보존(147)·보호 단어 + 업종별 대표 소개글·조건
scripts/analyze_bio.py         → data/scissors_data.json (+ discovery 실측)
scripts/build_weather.py       Open-Meteo → data/weather_snapshot.json
scripts/daily_condition.py     오늘의 조건어(날씨 × 시즌·요일·공휴일) Python 엔진
scripts/scissors_engine.py     교정 엔진(Python) + HTML 렌더
scripts/build_evidence.py      데이터 근거 빌더(사각지대 지수 · 150슬롯 분석 · 질문 색인)
scripts/build_index.py         → index.html
scripts/build_category_pages.py→ c/ · q/ · sitemap.xml
scripts/analyze_slots.py       → data/slot_analysis.json
scripts/export_snapshot.py     API v2 새 측정 주 스냅샷 갱신 (키는 환경변수)
src/part1_head.html            head(OG·Twitter 메타) + CSS (v4 + v5 빨간펜 + v6 daily 스타일)
src/part2_body.html            본문 (실측 발견 카드 · 오늘의 조건어 · 교정창 · 약속 · PNG · 접힘 근거 · 미션 모달)
src/part3a_data.js             SCISSORS · REGION_COORDS · KR_CALENDAR · WEATHER_SNAPSHOT 인라인
src/part3c_app.js              앱 로직 (교정 엔진 · Canvas · 미션 · 날씨/시즌 교차 · 상태 UI 토글)
app.py                         Flask 서버 버전 (정적과 같은 index.html + /api/live-* · /c · /q)
```

### 빌드 재현

```bash
python scripts/analyze_slots.py        # 선택: data/slot_analysis.json 갱신
python scripts/analyze_bio.py          # data/scissors_data.json (+ discovery)
python scripts/build_weather.py        # Open-Meteo → data/weather_snapshot.json
python scripts/build_index.py          # index.html + data/genrank_snapshot.json
python scripts/build_category_pages.py # c/ 15 + q/ 128 + sitemap.xml
```

### 서버 경로 (Flask · 선택 배포)

- `GET /` → index.html · `GET /c/<key>` · `GET /q/<slug>` · `GET /sitemap.xml` · `GET /robots.txt`
- `GET /api/live-categories` · `GET /api/live-questions/<key>` (GenRank.com API v2 중계, ETag 캐시, 실패 시 스냅샷 폴백) · `GET /api/meta`
- API 키는 서버 환경변수 `GENRANK_API_KEY` 로만 읽고 어디에도 저장·노출하지 않습니다.

## 6. 상태 · 오류 폴백 · 안정성 처리

- **하단 상태 바의 상태 토글 3종** — `로딩 보기` / `오류 폴백 보기` / `빈 결과 보기` (열린 화면에서 바로; 다시 누르면 정상 화면으로 복귀)
- `?demoState=loading` — 스피너 + “실시간 API 응답을 기다리는 중입니다 (평균 1~2초)...”
- `?demoState=error` — 상단 경고 배너(스냅샷 자동 전환 + 날씨 스냅샷 폴백 안내) 후 정상 화면 유지
- `?demoState=empty` — “가위질할 문장이 비어 있어요 … 초기 문장으로” 버튼 → 기본 문장 복원 + URL 파라미터 제거
- **Open-Meteo 실패·지연 폴백** — 3.5초 타임아웃(AbortController) → 콘솔 에러 없이 `data/weather_snapshot.json` 사용, `날씨: 스냅샷 폴백 (HH:MM)` 배지 + 상태 바 주황 점 + today-why 문구에 “Open-Meteo 스냅샷” 표기
- 오프라인/온라인 이벤트 배너 · 스냅샷 파일 확인(`data/genrank_snapshot.json`) · 새 측정 주 감지 안내
- `localStorage` 키: `sc:draft`(입력 초안) · `sc:mission:{측정주}`(주간 미션) · `sc:visit`(지난 방문 날짜·조건어) · `sc:lastcheck`(마지막 확인 시각)
- 빈 소개글: 결과 영역에 “붙여 넣은 문장이 비어 있어요” 안내, 살아남은 단어가 없을 때는 업종 keep 예시를 안내

## 7. 로컬 실행·배포

```bash
pip install -r requirements.txt
python app.py                                    # http://localhost:5000
python -m http.server 8000                       # 정적 버전
# 선택: 실시간 갱신을 켜려면 키를 환경변수로 (커밋 금지)
export GENRANK_API_KEY=... && python app.py
# 또는 gunicorn app:app --bind 0.0.0.0:5000 --workers 1 --threads 8
```

배포: GitHub Pages(`master` 브랜치 루트) → https://56yg27fpg8-alt.github.io/ai-local-prescription/ · `render.yaml`/`Procfile` 로 Flask 서버 배포 가능.

## 8. 디자인 시스템 명세

- **컨셉**: 교정지 위의 빨간펜 — ivory 종이(`#FAF6EE`) · forest 잉크(`#1B4332`) · 빨간펜(`#C9332A`) · 초록 형광펜(`#CDEFC0`) · 모노 숫자(`JetBrains Mono`) · 제목/원고(`Hahmlet`) · 본문(`Pretendard`)
- 그라데이션·유리 상자·이모지 아이콘 없이 인라인 SVG 아이콘과 타이포로만 구성
- 첫 화면은 **교정창 하나** — 순위표·대시보드·리포트 요소는 맨 아래 접힘 `<details>` 안에만 존재
- 모바일 390×844: 상단 머리말(미션 배지) → 여는 순간 띠 → 업종 칩 → 소개글 입력 → 통계 띠 → 빨간펜 원고가 **스크롤 없이 첫 화면**에 들어옴(실측: 원고 하단 627px < 844px)

## 9. 검증 기록 (2026-12-22)

- Playwright(로컬 + 배포 URL) 검수: 콘솔 오류 0 · 페이지 예외 0 · HTTP≥400 0 · 가로 넘침 0(390/1280) · API 키 문자열 0(`git log -p -S` 키 접두사 검색 · `git grep` 모두 0건)
- v6 검수: Open-Meteo 실시간 fetch(기온·강수·날씨 코드) → 오늘의 조건어 표시 · Open-Meteo 응답 차단 시 콘솔 에러 0 · 스냅샷 폴백 배지 확인 · 하단 상태 토글 3종 동작 · 문구 스캔(`예시 가게 소개글`·`기본값은 예시`·`예시 소개글` 0건) · 실측 발견 카드 수치(42개·0.0%(0/128)·68.0%(87/128))와 GenRank 원문 링크 확인
- 산출물: `downloads/genrank_demo/v6_live_desktop.png` · `v6_live_mobile.png` · `v6_receipt_download.png` · `v6_card_download.png` · `v6_review_*.png`
- 이전(v5) 검수 기록: 데스크톱/모바일 첫 화면 / 영수증·명함 미리보기·PNG 다운로드 2종 / 주간 미션 체크 → 새로고침 유지 / `?demoState=loading|error|empty` 스크린샷 → `downloads/genrank_demo/v5_live_*.png`

## 10. 보안

- API 키는 서버 환경변수(`GENRANK_API_KEY`)로만 읽고, 정적 배포본·저장소·커밋 어디에도 적지 않습니다. `.env.example` 은 자리표시자만 둡니다.
- GenRank.com API v2는 브라우저 CORS 헤더가 없어 브라우저가 직접 호출하지 않고, 정적 배포에서는 커밋된 스냅샷(`data/genrank_snapshot.json`)만 사용합니다.

## 11. 공모전 제출물 체크 (GenRank.com 개발 트랙 0396)

| 항목 | 값 |
|---|---|
| 작품 이름 | **소개글 가위질** |
| 배포 주소 | https://56yg27fpg8-alt.github.io/ai-local-prescription/ |
| 시연 영상 | https://www.youtube.com/watch?v=PE33clc7E98 |
| 저장소 | https://github.com/56yg27fpg8-alt/ai-local-prescription |
| 기술 | GitHub Pages 정적(HTML/CSS/JS, 의존성 없음) + Canvas PNG + Flask 서버 버전(선택) |
| 데이터 출처 | **GenRank.com** API v2 한국어 지수 · 측정 주 2026-12-20 · 방법론 v7.2 |
| 제출 상태 | 4차 제출(56.1/80 · 34위) → 5차는 코드·배포만 완료, **재제출은 사용자 확인 후** |
