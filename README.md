# 소개글 가위질

**내 소개글에서 빈말은 빼고, 손님이 찾는 정보는 채우세요.**
AI 답변 768편에 ‘가격’은 43.4%, ‘친절’은 2.1% — 입력한 사실만 지킵니다.

- 공개 주소: https://56yg27fpg8-alt.github.io/ai-local-prescription/
- 데이터 출처: **GenRank.com API v2** (측정 주 2026-12-20 · 방법론 v7.2 · 활성 질문 128개 × AI 6개 = 답변 원문 768편)
- 2차 데이터 페이지: https://56yg27fpg8-alt.github.io/ai-local-prescription/evidence.html

![데스크톱 첫 화면](docs/screens/v9-02-home-1280.png)
![모바일 첫 화면](docs/screens/v9-01-home-390.png)

---

## 무엇을 하는 서비스인가요

동네 가게 소개글(네이버 플레이스·인스타그램)을 붙여 넣으면 **① 보존 ② 삭제 ③ 보완** 세 가지로 처방합니다.

| 단계 | 규칙 | 예 |
| --- | --- | --- |
| **보존** | 숫자·업력·경력·자격·가격·시간·주차·인원·운영 제도와 부정·조건문은 절대 지우지 않습니다 | `40년 전통`, `20년 경력`, `전문의 2명`, `8,000원`, `오전 7시~오후 8시`, `주차 2대`, `1:1 맞춤`, `예약제`, `무료 상담`, `소수정예`, `최신 장비는 없지만` |
| **삭제** | 근거 없는 최상급·과장 수식어만 조사·어미째 한 덩어리로 지웁니다 | `최고의`, `최상의`, `프리미엄`, `무조건`, `완벽한`, `압도적`, `최선을 다하는`, `정성을 다하는` |
| **보완** | 입력글에 **없는** 5칸(동네/위치 · 대표 가격 · 영업시간/휴무 · 예약 방법 · 주차)만 빈칸으로 보여 주고, 사장님이 직접 적은 값만 소개글 끝에 `라벨: 값` 줄로 더합니다 | `위치: 전주 경원동 · 예약: 전화 예약` |

- 문장이 깨질 위험이 있으면(문장 끝, 조사·서술어와 붙은 말, 단어 일부, 부정·조건 문맥) **삭제하지 않고 원문 그대로 두고 “근거 확인 권장” 배지로만 표시**합니다.
- **지어낸 정보 0건**: 입력에 없는 단어는 완성 소개글·영수증·명함 어디에도 넣지 않습니다. 동네 기본값이나 날씨 문구를 자동으로 끼워 넣지 않습니다.
- 가장 큰 빨간 버튼은 **`다듬은 소개글 복사`**(토스트 `완성 소개글 복사됨 ✓`)이고, 보조 버튼은 **`영수증 PNG 저장`**(900×1200) · **`명함 뒷면 PNG 저장`**(1440×810)입니다. 인쇄물에는 `QR 자리` 점선이나 `가위질 %` 표기를 넣지 않습니다.

## AI 답변 768편 실측 — 숫자를 그대로 보여 드립니다

GenRank.com API v2로 받은 **활성 질문 128개 × AI 6개 = 768편 답변 원문 전수 계측**입니다(`data/answers_snapshot.json`, 2026-12-23 05:51 KST 수집 · 측정 주 2026-12-20 · 방법론 v7.2).

- **되묻기 159편(20.7%)은 2곳에서만**: 네이버 AI 탭 **64.8%(83/128)** · GPT-6 Luna **59.4%(76/128)**. 나머지 4개 AI(Claude Haiku 5.5 · Gemini 3.5 Flash-Lite · Google AI Overviews · Naver AI Briefing)는 **0편**입니다. 질문 128개 중 동네를 적은 질문은 0개 — 되묻기가 나온 배경에는 질문 조건도 있습니다. 이 도구는 “소개글에 동네·가격·시간·예약·주차를 적으면 AI가 지역을 되묻지 않고 답할 재료가 생긴다”는 가설로 처방하며, **실제 추천 순위 상승을 약속하지 않습니다.**
- **AI 답변에 나온 말**: ‘가격·비용·요금’ **333편(43.4%)** · ‘예약’ **201편(26.2%)** vs ‘친절’ **16편(2.1%)** · ‘주차’ 49편(6.4%) · ‘영업시간’ 58편(7.6%).
- **가게 기본 정보 누락**: 영업시간·휴무 / 주차 / 전화 / 주소 중 하나라도 말한 답변은 129편(16.8%)뿐, **639편(83.2%)** 은 한 마디도 없었습니다.
- 질문 등장률은 “손님이 묻는 말”의 지표일 뿐, 소개글에서 빼야 한다는 증거가 아닙니다. 그래서 `친절` 같은 말은 자동 삭제하지 않고 “근거 확인 권장”으로만 표시합니다.

### 수정 전/후 비교 — 입력 정보 기반 충족도 대조

식당·미술학원·미용실 3업종 대표 문장에 같은 GenRank 질문을 두고 대조했습니다(실제 업체 정보 아님 · 실제 AI 추천 순위 변화를 측정한 값이 아니라 소개글이 질문의 핵심 5항목을 얼마나 담았는지 보여 주는 값).

| 업종 | 질문 답변 충족 항목 수 | 근거 없는 과장 | 지어낸 정보 |
| --- | --- | --- | --- |
| 식당 · 미술학원 · 미용실 | 1/5 → **5/5** | 3개 → **0개** | **0건** |

## 데이터 파이프라인 (모두 GET · 키는 환경변수에만)

```
GET /runs?language=ko&weeks=2
  → scripts/fetch_answers.py      # GET /questions/results?slugs=…&language=ko → data/answers_snapshot.json (768편)
  → scripts/analyze_answers.py    # 되묻기·단어 빈도·기본 정보 → data/answer_analysis.json
  → scripts/build_index.py        # v9 index.html · data/v9_cases.json 30건 대조
```

| 경로 | 쓰임 |
| --- | --- |
| `GET /runs?language=ko&weeks=2` | 최신 완료 측정 주 확인 · 새 측정 주 감지 (`scripts/check_new_week.py`, Flask `/api/runs`, Actions 템플릿 `scripts/weekly_refresh.workflow.yml`) |
| `GET /questions/results?slugs=…&language=ko` | AI 답변 원문 768편 (128 질문 × 6 AI) |
| `GET /categories/{key}/questions?language=ko&limit=200` · `GET /categories/{key}/rankings?language=ko&limit=10` | 활성 질문 128개 · 상위 10곳 150슬롯 스냅샷 (`data/genrank_snapshot.json`) |
| `GET https://www.genrank.com/api/v2/docs.md` | GenRank.com API v2 문서 |

## 안정성 · 상태 처리

- **저장본 스냅샷 폴백**: 실시간 호출이 실패하거나 새 측정 주를 확인하지 못하면 저장본(`data/answers_snapshot.json` · `data/genrank_snapshot.json`)으로 자동 전환해 화면이 멈추지 않습니다. 오프라인 상태도 안내 배너로 알립니다.
- **상태 3종**: 로딩(스피너·대기 안내) · 오류(스냅샷 폴백 배너) · 빈 결과(입력 비움 안내 + `기본 문장 넣기`)를 각각 처리합니다. 주소에 `?demoState=loading` · `?demoState=error` · `?demoState=empty` 로 확인할 수 있습니다.
- 측정 주 배지(측정 주 · 다음 측정 D-day)와 `GET /runs?language=ko&weeks=2` 새 주 감지 안내를 표시합니다.

## 검증

- **30개 실제 업종 소개글 자동 검증** — `python scripts/test_v9_engine.py --js <JS 결과 JSON>`: Python 엔진과 브라우저 JS 엔진이 같은 문장 30건에서 **완성 문장 100% 동일**, **깨진 조사 0건 · 사실 삭제 0건 · 허위 문구 추가 0건 · 숫자 삭제 0건** (`docs/v9_engine_test_report.json`).
- **Playwright UI 검증** — 로컬·라이브 46/46 PASS: 제목·부제, 기본 상태(삭제 1 · 보존 5 · 채운 정보 3 · 충족 3/5), 국밥집 문장 사실 보존, 빈칸 입력 → `예약: 전화 예약` 합침, 복사(토스트 `완성 소개글 복사됨 ✓`), 영수증 900×1200 · 명함 1440×810 PNG 다운로드, 치과(삭제 0건·5/5), 미술학원(`소수정예` 보존), 가로 넘침 0px, 최소 글씨 13px, 콘솔 오류 0건, 상태 3종.
- 금지 빈말 `빨간펜` · `한눈 비교` · `예시` · `겨울 한정` · `QR 자리` = HTML 원문 0건. 결과·근거 카드의 GenRank.com 원문 링크 32개(업종 15곳 포함).

## 저장소 구조

```
index.html                 v9 첫 화면 (빌드 산출물)
evidence.html              데이터 근거 2차 페이지
c/{key}/ (15) · q/{slug}/ (128) · sitemap.xml   업종·질문별 정적 데이터 페이지
src/part1_head.html        v9 head + CSS
src/part2_body.html        v9 본문
src/part3a_data.js         V9_DATA + 3단 처방 엔진 (JS)
src/part3c_app.js          UI 로직 (복사·PNG·상태 처리)
scripts/v9_engine.py       3단 처방 엔진 (Python, 첫 HTML 사전 렌더·테스트)
scripts/test_v9_engine.py  30문장 자동 검증
scripts/build_index.py     index.html 빌드
scripts/fetch_answers.py · analyze_answers.py · analyze_bio.py · analyze_slots.py · build_category_pages.py · build_evidence.py
data/v9_cases.json         실제 업종 소개글 30건
data/answers_snapshot.json · answer_analysis.json · genrank_snapshot.json · scissors_data.json
docs/screens/v9-*.png      v9 Playwright 실측 스크린샷
docs/v9_engine_test_report.json
tests: scratch 외부 (v9_verify.py)
```

## 로컬 실행 · 재현

```bash
python scripts/fetch_answers.py        # GENRANK_API_KEY 환경변수 필요 (커밋 금지) → data/answers_snapshot.json
python scripts/analyze_answers.py      # → data/answer_analysis.json
python scripts/build_index.py          # → index.html
python scripts/test_v9_engine.py       # 30문장 검증
python -m http.server 8765             # http://127.0.0.1:8765/
```

선택: `app.py`(Flask)로 서버 배포 시 `GET /api/runs` 가 GenRank.com `GET /runs?language=ko&weeks=2` 를 대신 호출하고, `window.GENRANK_CONFIG.apiBase` 가 설정됩니다.

## 데이터 출처 · 주의

- 모든 수치는 GenRank.com API v2 응답을 저장한 스냅샷에서 `scripts/analyze_answers.py` · `scripts/analyze_bio.py` 가 다시 센 값입니다. 지어낸 수치 0건.
- 이 서비스는 소개글을 **입력한 사실 안에서** 다듬고 빠진 항목을 채워 주는 도구이며, AI 검색 추천 순위나 매출 상승을 보장하지 않습니다.
- API 키는 환경변수로만 사용하며 저장소에 커밋하지 않습니다.
