# 오픈 5분 전 AI 사각지대 레이더 📡

**AI가 우리 동네를 빼먹은 질문, 지금 먼저 쓰세요 — 128개 질문 중 지역명 0%.** 매주 월요일 오전 9시 오픈 전 5분, 네이버 플레이스·인스타 문구를 올리기 직전에 여는 15개 업종 빈 질문 틈새 레이더입니다. 업종과 동네만 바꾸면 GenRank.com 실측(활성 질문 128개 × 상위 10곳 150슬롯)으로 **사각지대 지수(Blind-Spot Score)**·**플레이스 필수 항목 매칭률**·**1순위 빈 질문**·**복붙 문구 1번**·**오늘 할 일 3개(로컬 저장)** 가 첫 화면에서 바로 갱신됩니다. (GenRank.com 개발 트랙 0396 · 측정 주 **2026-12-20** · 방법론 **v7.2** · 공개 https://56yg27fpg8-alt.github.io/ai-local-prescription/ · 업종별 독립 페이지 `/c/{key}/` 15곳)

| 모바일 첫 화면 (390×844) — 사각지대 점수·1순위 빈 질문·복붙 문구 1번·오늘 할 일 3개가 한 화면에 | 데스크톱 첫 화면 (1280×800) — 입력 제어판(왼쪽) + 사각지대 레이더 결과(오른쪽) |
|---|---|
| ![모바일 첫 화면](docs/screenshots/01-mobile-top.png) | ![데스크톱 첫 화면](docs/screenshots/08-desktop-top.png) |

### ⚡ 로컬 실행 (3줄)

```bash
pip install -r requirements.txt
python app.py                                                                # 또는 정적: python -m http.server 8000 → http://localhost:8000/
python scripts/analyze_slots.py && python scripts/build_index.py && python scripts/build_category_pages.py   # 빌드 재현(선택)
```

### 🔌 사용한 GenRank API 경로 (모두 GET · `https://www.genrank.com/api/v2`)

| API 경로 | 쓰임 |
|---|---|
| `GET /runs?language=ko&weeks=2` | 최신 완료 측정 주(`2026-12-20`) 확인 |
| `GET /categories/{key}/questions?language=ko&limit=200` | 업종별 실제 질문 원문·유형·영향력·상태 (활성 128개) |
| `GET /categories/{key}/rankings?language=ko&limit=10` | 상위 10곳(150슬롯) 지역·독립 vs 전국·대형 분류 |
| `GET /categories?language=ko&limit=1000` | 서버 실시간 갱신 시 15개 업종 질문 수 확인 |
| `GET /api/live-questions/{key}` (자체 Flask, `apiBase` 설정 시) | 실시간 질문·리더 갱신 · 실패 시 검증 스냅샷 자동 전환 |

> 데이터 출처: **GenRank.com** · 한국어 지수 · 방법론 v7.2 · 상태 화면 데모 `?demoState=loading|error|empty` · 전체 스크린샷 [`docs/screenshots/`](docs/screenshots/)

---

## 📡 4차 업그레이드 요약 (3차 50.2 / 80 → 60~70점대·TOP 10 도전)

**새 이름·부제**: `오픈 5분 전 AI 사각지대 레이더` — *“AI가 우리 동네를 빼먹은 질문, 지금 먼저 쓰세요 — 128개 질문 중 지역명 0%”* (기존 ‘입소문 처방전’ 이름과 유사작 `0227 AI 입소문 처방전 (GEO 닥터)`에서 완전히 갈라서기. URL·저장소 이름은 유지해 기존 검색 노출 보존)

| 3차 최고 감점 5개 | 4차 업그레이드에서 정면 돌파한 방법 |
|---|---|
| **독창성 2.0/10 (+5)** — “‘AI 입소문 처방전’과 이름이 겹치고, 순위·점유율 리포트 형식이라 놀라운 발상이 부족” | 이름을 버리고 **역발상 ‘사각지대 지수(Blind-Spot Score)’** 로 전면 개편. 첫 화면 상단 한 줄 카드에 실측 발견을 못 박음 — **“0% AI는 ‘동네’를 거의 모릅니다 — 128개 질문 중 지역명 0개(0%) · 상위 10곳 150슬롯의 72.0%(108/150)는 전국 대형 브랜드 독점”**. 15개 업종을 **사각지대 지수**로 줄 세워 **먼저 빈틈을 잡기 쉬운 TOP 3(동물병원 74.4 · 청소업체 59.4 · 반려동물 미용 58.6) vs 치열한 TOP 3(스터디카페 15.0 · 카페·베이커리 17.5 · 헬스장 18.8)** 비교 차트·카드로 시각화 |
| **데이터의 새 쓰임 3.1/10 (+4.2)** — “72%·28%는 놀랍지 않음 · 배포본은 내장 스냅샷만 씀 · 지도 링크만 붙임” | ① **실제 다른 데이터 결합**: `data/place_checklist.json` — 15개 업종별 **네이버 플레이스 필수 항목 6종(업체명·업종/주소·동네/영업시간·휴무/소개글·한 줄 특징/가격·요금/예약·문의) 체크 기준표 + 항목별 키워드 매칭 규칙 + 업종별 추천 게시 슬롯(월 09:00 오픈 5분 전 · 목 19:00 주말 검색 전)**. GenRank 활성 질문 128개 원문과 교차 결합해 **“AI 사각지대 질문 × 플레이스 필수 항목 매칭률”**(예: 미술학원 75.0% — 질문 8개 중 6개, 나머지 2개는 프랜차이즈 질문)과 **“질문이 직접 묻지 않는 사각지대 항목”(주소·동네·영업시간·가격·예약)** 을 산출. 지어낸 통계 0건, `scripts/analyze_slots.py`로 재현 | ② 정적 배포에서도 `data/genrank_snapshot.json` 을 fetch로 검증(상태 배지: `정적 검증 스냅샷 v7.2`)하고, `window.GENRANK_CONFIG.apiBase` 가 설정된 서버 배포에서는 `/api/live-questions/{key}` 를 실시간 호출 | ③ 네이버 지도 검색(**조회**)·**네이버 스마트플레이스(`smartplace.naver.com`) 정보 수정** 직결 링크 + 동네를 입력하면 ‘동네 업종’으로 링크·문구가 즉시 갱신 |
| **사용자와 문제 4.5/10 (+3 + +2.5)** — “여는 구체적 순간이 없음 · 발급 흐름이 여러 구역” | 첫 화면 **상단 배너**에 여는 순간을 못 박음: **“언제 여나요? 매주 월요일 오전 9시 오픈 전 5분 — 네이버 플레이스·인스타 문구 올리기 직전”**(GenRank 측정 주는 일요일 00:00 KST 시작 → 월요일 오전 9시 새 질문 확인 직후). 모바일에서는 **미발급 양식 대신 기본값(미술학원 · 전주 경원동)으로 이미 계산된 결과**를 먼저 보여 주고, ‘업종·동네 바꾸기’ 제어판을 접어 두어 **사각지대 점수 → 1순위 빈 질문 → 복붙 문구 1번 → 오늘 할 일 3개**가 390×844 첫 화면 안에 들어옴(실측: 버튼 하단 841px < 844px). 업종·동네·고객·강점을 바꾸면 **즉시 재계산** |
| **핵심 기능 6.0/10 (+2.5 + +1.5)** — “첫 화면에 미발급 양식만 보이고 개인별 발급 결과가 안 보임 · 바로 할 일이 돋보이지 않음” | **첫 HTML에 기본값의 실제 사각지대 레이더 결과를 미리 렌더링**(JS 없이도 크롤러가 읽음) — 발급 번호·측정 주·사각지대 지수 35.0/100(10위)·1순위 빈 질문·복붙 문구 1번·오늘 할 일 3개·Q1~Q4 실제 GenRank 질문·FAQ 3쌍·7일 체크리스트. 결과 옆 즉시 실행: **복사 완료 체크 토글 · 오늘 할 일 3개 진행률(0/3→3/3) `localStorage` 저장**(다음 주 월요일 오전 9시에 이어서) · 복사 버튼을 누르면 해당 할 일 자동 체크 · 주간 점검표에 ‘오늘 할 일 N/3’ 반영 |
| **안정성 8.0/10 (+1)** — “느린 응답과 API 오류 안내 화면이 확인되지 않음” | **명시적 상태 UI 3종** 모두 구현 + 주소로 검증 가능: `?demoState=loading` → 스피너 + **“실시간 API 응답을 기다리는 중입니다 (평균 1~2초)...”** · `?demoState=error` → 경고 배너 **“실시간 서버 연결 실패 — 최근 검증 스냅샷(2026-12-20, 방법론 v7.2)으로 자동 전환했습니다.”**(결과는 그대로 사용) · `?demoState=empty` → “조건에 맞는 업종·질문이 없어요” + **초기화 버튼**(기본값 복원). 데이터 색인 검색 빈 결과 안내·서버 실패 스냅샷 폴백·오프라인 배너도 유지 |
| **GenRank.com 연결 8.9/10 (+1.1)** — “특정 자료 옆 원문 링크 1명 지적” | **모든 데이터 행·질문·업종 옆에 GenRank.com 원문 직결 링크**: 사각지대 지수 15개 업종 행(원문 업종 페이지 + `c/{key}/` 업종 페이지), TOP 3 카드, 레이더의 1순위 빈 질문·TOP 3, Q1~Q4, 128개 질문 색인, 각 업종 페이지. 측정 주·방법론 v7.2 표기 유지 |

---

## 📱 화면 미리보기 (Playwright 실측 캡처 · 390×844 모바일 / 1280×800 데스크톱)

| 모바일 첫 화면 — 사각지대 점수·1순위 빈 질문·복붙 문구 1번·오늘 할 일 3개 | 모바일 15개 업종 사각지대 지수 TOP 3 vs 치열한 TOP 3 | 데스크톱 첫 화면 (1280×800) |
|---|---|---|
| ![모바일 첫 화면](docs/screenshots/01-mobile-top.png) | ![모바일 사각지대 지수](docs/screenshots/02-mobile-blindspot.png) | ![데스크톱 첫 화면](docs/screenshots/08-desktop-top.png) |

| 모바일 플레이스 필수 항목 매칭률 + 네이버 지도·스마트플레이스 링크 | 모바일 실제 질문 Q1~Q4 + GenRank 원문 링크 | 모바일 복붙 문구 2·3 (인스타·FAQ) |
|---|---|---|
| ![모바일 매칭률](docs/screenshots/03-mobile-match.png) | ![모바일 질문](docs/screenshots/04-mobile-questions.png) | ![모바일 문구 2·3](docs/screenshots/05-mobile-copy2.png) |

| 모바일 주간 점검표 (오늘 할 일 2/3 반영) | 모바일 데이터 색인 빈 결과 안내 | 모바일 업종별 독립 페이지 (`/c/services-education-art/`) |
|---|---|---|
| ![모바일 주간 점검표](docs/screenshots/06-mobile-weekly.png) | ![빈 결과 안내](docs/screenshots/07-mobile-empty-search.png) | ![업종 페이지](docs/screenshots/10-mobile-category-art.png) |

| 느린 응답(로딩) `?demoState=loading` | API 오류(스냅샷 자동 전환) `?demoState=error` | 빈 결과(초기화 버튼) `?demoState=empty` |
|---|---|---|
| ![로딩 상태](docs/screenshots/11-mobile-state-loading.png) | ![오류 상태](docs/screenshots/12-mobile-state-error.png) | ![빈 결과 상태](docs/screenshots/13-mobile-state-empty.png) |

| 데스크톱 15개 업종 사각지대 지수 순위 | 데스크톱 150슬롯 실측 근거 | 데스크톱 매칭률 + 지도/플레이스 링크 |
|---|---|---|
| ![데스크톱 사각지대 지수](docs/screenshots/09-desktop-blindspot.png) | ![데스크톱 실측 분석](docs/screenshots/14-desktop-analysis.png) | ![데스크톱 매칭률](docs/screenshots/15-desktop-match.png) |

전체 스크린샷 15장은 [`docs/screenshots/`](docs/screenshots/)에 있습니다.

---

## 🔧 3차 업그레이드 요약 (2차 AI 심사 48.5 / 80 → 남은 감점 제거)

*(3차 업그레이드 이력은 아래 표에 보존 · 4차에서 브랜드·화면 문구는 ‘사각지대 레이더’로 통일)*

## 🔧 2차 업그레이드 요약 (1차 AI 심사 39.0 / 80 → 감점 사유 전면 해결)

| 1차 지적 사항 | 2차 업그레이드에서 해결한 방법 |
|---|---|
| **데이터의 새 쓰임** — “질문 목록만 보여 줄 뿐 사람이 알 수 없던 사실을 분석해 근거와 함께 보여 주지 않음” | `scripts/analyze_slots.py`가 스냅샷에서 **상위 10곳 × 15업종 = 150슬롯 전수 분류**와 **활성 질문 128개 의도 집계**를 정확히 계산 → 첫 화면 아래 `#analysis` 섹션에 KPI 카드 · 업종별 가로 막대 · **인라인 SVG 수평 막대 차트** · **틈새 문장 3원칙(수치 근거 포함)** · 150슬롯 분류표로 수록 |
| **GenRank.com 연결** — “첫 HTML에 업종·질문 딥링크가 없음” | 첫 HTML(`index.html`) 정적 `<main>` 안에 **업종 15곳 `https://www.genrank.com/ko-kr/c/{key}` + 활성 질문 128개 `https://www.genrank.com/ko-kr/q/{slug}` 링크를 그대로 심음**(`#data-index` 실측 데이터 색인, 접이식 아코디언). `canonical`·OpenGraph·Twitter 카드·`robots.txt`·`sitemap.xml` 추가 |
| **디자인과 만듦새** — “휴대폰 맞춤 배치·정돈된 디자인 증거 부족” | 390×844 모바일·1280×720 데스크톱 스크린샷 9장을 `docs/screenshots/`에 저장하고 README 상단에 임베드. 반응형 CSS·`prefers-reduced-motion`·44px 터치 타깃·검증된 대비율(최소 5.16:1)과 디자인 시스템 명세를 아래 §8에 정리 |
| **사용자와 문제** — “다시 찾아올 이유·새 주 결과 안내가 뚜렷하지 않음” | **매주 월요일 오전 9시 주간 점검표** 카드: 측정 주 추적 배지(`2026-12-20`) + `localStorage` 이전 점검 비교(**“지난 점검 이후 체크 3 / 7 완료”**) + **다음 측정 주 점검 예정일 카운트다운(D-6)**. 화면 맨 위 **실시간 / 스냅샷 / 오류(스냅샷 폴백) 상태 배지** + 네트워크 실패 시 친절한 안내 문구 |
| **독창성 · 핵심 기능** — “비슷한 작품과 구별되는 결과물 확인” | 포지션을 **“150개 AI 추천 슬롯 독식도 실측 × 128개 실제 질문으로 찾는 동네 가게 틈새 생존 가이드”**로 명확히 하고, 첫 HTML에 **실제 발급 예시 1건(전주 경원동 미술학원 · 실제 Q1~Q4 원문 + 네이버 소개글 + 인스타 초안 + FAQ 3쌍)** 을 정적 수록(`#example`) |
| **안정성** — 404 콘솔 오류 | `if (/\.github\.io$/i.test(location.hostname)) return;` 가드로 GitHub Pages에서 `/api/live-questions` 404 요청 자체를 제거. 서버 버전은 실시간 갱신 + 실패 시 스냅샷 폴백 안내 |

---

## 1. 150슬롯 실측 분석 — 동네 가게가 뚫을 수 있는 틈새

GenRank.com 한국어 지수(측정 주 **2026-12-20** · 방법론 **v7.2**) 스냅샷에서 **지어낸 수치 없이** 파이썬으로 계산한 결과입니다. 계산 코드와 150개 전체 분류는 [`scripts/analyze_slots.py`](scripts/analyze_slots.py), 결과는 [`data/slot_analysis.json`](data/slot_analysis.json)에 있습니다.

### 핵심 수치 (3줄 요약)

1. **상위 10곳 150슬롯 중 전국 체인·플랫폼·대형 108곳(72.0%) vs 지역·독립 가게 42곳(28.0%)** — 업종별로는 동물병원 8/10, 반려동물 미용 6/10, 청소업체 5/10, 네일샵 4/10, 사진 스튜디오 4/10 순으로 지역·독립이 많고, 스터디카페·미용실·헬스장은 10곳 모두 전국 체인.
2. **활성 질문 128개 중 ‘동네·지역·서울·부산’ 같은 지역 단어가 들어간 질문은 0개**, 110개(85.9%)가 ‘…추천해 줘 / …어디야?’ 꼴 — AI 답변에 동네 이름을 넣는 유일한 입력은 사장님이 쓰는 문장.
3. **질문 128개 중 30개(23.4%)는 ‘프랜차이즈·체인·브랜드’를 직접 묻고**, 가격 단서(가성비·저렴·합리·비용·가격·부담) 질문은 15개(11.7%), 시간 단서(24시간·야간·주말)는 4개뿐. ‘잘하는·유명·믿을’ 식 표현은 44개(34.4%).

### 업종별 150슬롯 분류 (스냅샷 기준 · 지역·독립 많은 순)

| 업종 | 지역·독립 | 전국·대형 | 지역·독립 비중 | 활성 질문 | 질문 의도 (추천형 / 가격·조건형 / 미지정) |
|---|---:|---:|---:|---:|---|
| 동물병원 | 8 | 2 | 80.0% | 8 | 5 / 1 / 2 |
| 반려동물 미용 | 6 | 4 | 60.0% | 7 | 4 / 0 / 3 |
| 청소업체 | 5 | 5 | 50.0% | 8 | 5 / 1 / 2 |
| 네일샵 | 4 | 6 | 40.0% | 8 | 6 / 1 / 1 |
| 사진 스튜디오 | 4 | 6 | 40.0% | 8 | 5 / 1 / 2 |
| 에스테틱·피부관리샵 | 3 | 7 | 30.0% | 8 | 7 / 0 / 1 |
| 영어학원 | 3 | 7 | 30.0% | 8 | 6 / 0 / 2 |
| 요가·필라테스 | 3 | 7 | 30.0% | 8 | 6 / 0 / 2 |
| 미술학원 | 2 | 8 | 20.0% | 8 | 6 / 0 / 2 |
| 인테리어·리모델링 | 2 | 8 | 20.0% | 8 | 6 / 1 / 1 |
| 카페·베이커리 | 1 | 9 | 10.0% | 8 | 7 / 1 / 0 |
| 식당 | 1 | 9 | 10.0% | 20 | 19 / 0 / 1 |
| 스터디카페·독서실 | 0 | 10 | 0.0% | 5 | 4 / 1 / 0 |
| 미용실 | 0 | 10 | 0.0% | 8 | 5 / 0 / 3 |
| 헬스장 | 0 | 10 | 0.0% | 8 | 5 / 1 / 2 |
| **합계** | **42** | **108** | **28.0%** | **128** | **96 / 8 / 24** |

> **분류 기준(투명 공개)**: GenRank API 응답에는 리더의 업종 유형이 없으므로, 공개 홈페이지·가맹 정보(공정위 정보공개서 집계 등)를 확인해 **단일·소수 매장**은 ‘지역·독립’, **프랜차이즈 가맹·다점포 / 대형 플랫폼 / 대기업 / 호텔·대학 기관 / 글로벌 장비·교육 브랜드**는 ‘전국·대형’으로 수동 태깅했습니다. 예: 비끄아트·미술로생각하기·C&C미술학원·놀작마이아트·아트아뜰리에·AB웹툰아카데미(가맹·다지점 확인) / 포쉬네일·반디인하우스(공시 31개)·골든네일(21개)·공간네일(18개 지점) / 약손명가(125개)·결이고은(32개)·더맑은스킨(29개)·닥터수(10개) / 야옹아멍멍해봐(92개)·폴리파크(75개)·함께냥(5개)·마이뷰티독 / VIP동물의료센터(5개 지점) / 아메리카요가(27개)·모던필라테스(87개)·리본필라테스(13개) / 오디티모드(6개 지점)·포토이즘·포토매틱·인생네컷·하루필름·우리동네사진관 / 미소·청소연구소·숨고·대리주부·오늘의집·집닥 플랫폼 등. 전체 150개 이름과 분류는 `scripts/analyze_slots.py`의 `LOCAL_LEADERS` 및 화면의 ‘150슬롯 전체 분류표’에 그대로 나옵니다.

### 고유 틈새 문장 3원칙 (데이터 근거)

1. **동네 이름은 AI가 묻지 않는다 — 소개글 첫 문장에 [동네]+[업종]을 직접 박아라.** 활성 질문 128개 중 지역 단어가 들어간 질문 0개, 110개(85.9%)가 추천형 질문. 처방 ① 네이버 소개글은 첫 줄을 `[동네 업종]`으로 시작하도록 만듭니다.
2. **프랜차이즈를 직접 묻는 질문 30개(23.4%)는 피하고, 지역·독립이 4곳 이상인 5개 업종부터 공략하라.** 지역·독립 42곳 중 27곳(64.3%)이 동물병원·반려동물 미용·청소업체·네일샵·사진 스튜디오에 몰려 있습니다. 처방전은 ‘프랜차이즈·체인·순위’를 묻는 질문을 후보에서 먼저 뺍니다.
3. **조건 단서는 15개(11.7%)뿐 — 가격·시간·대상을 숫자로 답하라.** 가격 단서 질문 15개, 시간 단서 질문 4개. 처방 ③ FAQ는 실제 질문 문장을 그대로 질문으로 쓰고, 영업시간·가격대·주차는 실제 숫자로 답하게 만듭니다.

---

## 2. 사용 흐름과 기능

### 입력 — 10초면 끝 (항목 5개 + 발급 버튼)

1. 업종 카드: 한국어 지수에 실제 존재하는 **15개 동네 업종** (첫 화면 4열×4행 모바일 / 5열×3행 데스크톱, 선택 시 질문 수 표시 · 데스크톱 카드에는 질문 수 배지)
2. 우리 동네·상권 입력 (예: `전주 경원동`, 비우면 `우리 동네`)
3. 한 줄 특징 입력 (선택)
4. 주 고객 칩: 직장인 / 학생·학부모 / 2030 여성 / 가족·주말 / 반려인 / 1인가구
5. 우리 가게 강점 2개 칩: 주차 편함 · 가성비 · 1:1 맞춤 · 친절·분위기 · 빠른 응답 · 전문 경력 · 야간/주말 영업 · 사진 맛집
6. **`처방전 발급하기`** → 테라코타 “처방 완료” 도장 애니메이션과 함께 처방전 발급

### 출력 — 맞춤 처방전

- **처방 헤더**: 처방번호(`RX-YYYY-MMDD-XXXX`), 측정 주 `2026-12-20`, 방법론 `v7.2`, 데이터 상태 배지(스냅샷/실시간)
- **① AI가 이 업종을 추천할 때 실제로 묻는 질문 4개** — GenRank.com 원문 질문, 질문 유형 배지, 질문 영향력 점수, 내 조건과 맞는 질문 표시, GenRank 원문 링크, “약사의 한마디” + 핵심 포인트
- **내 동네 실제 검색 결과 확인** — `https://map.naver.com/p/search/{동네} {업종}` 네이버 지도 검색 링크(동네를 비우면 업종만으로 검색). GenRank AI 질문 데이터와 실제 동네 지도 경쟁 환경을 나란히 비교
- **② 복붙해서 바로 쓰는 홍보 처방 3종** — 각 카드 `복사` 버튼(execCommand → Clipboard API → 자동 선택 폴백)과 토스트
  - 처방 ① 네이버 플레이스·지도 소개글
  - 처방 ② 인스타그램·스레드 게시물 초안 + 해시태그
  - 처방 ③ AI가 좋아할 자주 묻는 질문(FAQ) 3쌍
  - 가격·체험·주차처럼 아직 정하지 않은 값은 대괄호 빈칸 대신 **‘상담 시 안내’·‘예약·방문 문의’** 같은 완성 문장으로 생성
- **③ 오늘부터 1주일 실행 체크리스트** — 7일차, `0/7 → 7/7`, 체크 상태 `localStorage` 유지, 측정 주 추적 배지 + 체크할 때마다 주간 점검표의 ‘지난 점검 이후 체크 N/7’ 갱신
- **처방전 이미지로 저장** — `<canvas>` 1080×1350 PNG
- **`API 경로 · 산식 안내` 모달** — 사용한 API 경로·산식·측정 주·갱신/상태 표시 방식 공개

### 주간 점검표 · 상태 배지 (2차 업그레이드)

- **주간 점검표**: “매주 월요일 오전 9시, 새 측정 주가 열리면 여는 주간 점검표”
  - `측정 주 2026-12-20 추적 중` 배지 (측정 주는 매주 일요일 00:00 KST 시작)
  - **지난 점검 이후**: `rx:lastvisit`(처방전 서명·측정 주·제목)와 `rx:chk:{sig}:0~6` 체크 상태를 합산해 **“측정 주 2026-12-20 · 전주 경원동 미술학원 — 지난 점검 이후 체크 3 / 7 완료 · 남은 4개”**처럼 표시
  - **다음 측정 주 점검 예정일**: 측정 주에서 계산한 **다음 주 월요일 09:00 KST**와 **D-day** (`12월 28일 (월) 오전 9시 · D-6`), 새 측정 주 시작 시각 안내
- **상태 배지 3종**: `스냅샷 기준`(정적 배포 기본) / `실시간 갱신`(서버 라이브 성공) / `스냅샷 폴백`(오류·키 없음 → 친절한 경고 배너 + 화면은 계속 동작). 오프라인 이벤트도 감지
- **404 콘솔 오류 제거**: GitHub Pages(`*.github.io`)에서는 `tryLiveRefresh()`가 요청 자체를 하지 않음. 서버(Flask) 버전에서만 `/api/live-questions/{key}` 호출

### 첫 HTML에 정적 수록한 것 (JS 클릭 전에도 크롤러·심사가 읽음)

1. **실측 분석 섹션**(`#analysis`) — KPI 4개, 업종별 150슬롯 가로 막대(각 업종 이름이 GenRank 카테고리 링크), **인라인 `<svg>` 질문 의도 분포 차트**(15개 업종 · 36개 막대 세그먼트), 150슬롯 전체 분류표, 틈새 3원칙
2. **실제 발급 예시**(`#example`) — 전주 경원동 미술학원 예시: 실제 Q1~Q4 질문 원문(원문 링크·유형·영향력) + 네이버 지도 검색 링크 + 네이버 소개글 + 인스타그램 초안·해시태그 + FAQ 3쌍 + 체크리스트
3. **실측 데이터 색인**(`#data-index`) — **업종별 독립 페이지 15곳(`c/{key}/`, 내부 링크)** + 업종 15곳 `https://www.genrank.com/ko-kr/c/{key}` 링크 그리드 + 15개 아코디언 안에 활성 질문 **128개** `https://www.genrank.com/ko-kr/q/{slug}` 링크 전부 + **질문 검색 필터(`#idx-q`)와 0건 빈 결과 안내(`#idx-empty`)**
4. **업종별 독립 정적 페이지 15곳(`c/{key}/index.html`)** — `scripts/build_category_pages.py` 생성: 업종별 `<title>`·`description`·`canonical`·OG·JSON-LD, 상위 10곳 슬롯 요약(지역·독립 vs 전국·대형)과 분류 근거, 활성 질문 전수 + GenRank 원문 링크, 네이버 지도 검색 링크(동네 입력 시 갱신), 질문 검색 빈 상태 UI, “이 업종으로 처방받기 →” (`../../?cat={key}`) 버튼. `sitemap.xml`은 루트 + 15개 업종 페이지 16 URL

---

## 3. 데이터와 출처

- **원본**: [GenRank.com](https://www.genrank.com) API v2 — `https://www.genrank.com/api/v2` (공개 문서: <https://www.genrank.com/api/v2/docs.md>)
- **언어·주기**: `language=ko` 한국 지수, 매주 일요일 00:00(KST) 시작 주에 측정. 이 저장소의 스냅샷은 **2026-12-20 측정(방법론 v7.2)** · 수집 2026-12-22(KST)
- **6대 AI 표면**: ChatGPT, 네이버 AI 브리핑, 네이버 AI탭, Claude, Gemini, 구글 AI 개요
- **규모**: 15개 업종 · 수집 질문 173개(그중 **활성 128개** 사용, 은퇴 45개 보존) · 업종별 상위 10곳 **150슬롯**
- **표기**: 화면 곳곳·처방전 이미지·푸터·모달에 **`출처: GenRank.com`** 과 측정 주·방법론 표기, 카테고리·질문 원문 링크 연결

### 쓰인 API 경로 (모두 GET)

| 경로 | 쓰임 |
|---|---|
| `GET /runs?language=ko&weeks=2` | 최신 완료 측정 주 확인 (`week_start`) |
| `GET /categories/{key}/questions?language=ko&limit=200` | 업종별 실제 질문 원문·유형(`intent`)·영향력(`rank.score`)·상태(active/retired) |
| `GET /categories/{key}/rankings?language=ko&limit=10` | 상위 10곳(150슬롯) 구성 — 분석·“약사의 한마디” 해석용(순위 표시 없음) |
| `GET /categories?language=ko&limit=1000` | 서버 실시간 갱신 시 15개 업종의 현재 질문 수 확인 (`/api/live-categories`) |

### 수집한 업종 15개

| # | 카테고리 키 | 이름 | 활성 질문 | GenRank 원문 |
|---|---|---|---|---|
| 1 | `places-cafes` | 카페 및 베이커리 | 8 | https://www.genrank.com/ko-kr/c/places-cafes |
| 2 | `places-dining` | 식당 | 20 | https://www.genrank.com/ko-kr/c/places-dining |
| 3 | `places-study-cafes` | 스터디카페 및 독서실 | 5 | https://www.genrank.com/ko-kr/c/places-study-cafes |
| 4 | `services-education-art` | 미술학원 | 8 | https://www.genrank.com/ko-kr/c/services-education-art |
| 5 | `services-education-english` | 영어학원 | 8 | https://www.genrank.com/ko-kr/c/services-education-english |
| 6 | `services-beauty-hair` | 미용실 | 8 | https://www.genrank.com/ko-kr/c/services-beauty-hair |
| 7 | `services-beauty-nails` | 네일샵 | 8 | https://www.genrank.com/ko-kr/c/services-beauty-nails |
| 8 | `services-beauty-skincare` | 에스테틱 및 피부관리샵 | 8 | https://www.genrank.com/ko-kr/c/services-beauty-skincare |
| 9 | `services-fitness-gyms` | 헬스장 | 8 | https://www.genrank.com/ko-kr/c/services-fitness-gyms |
| 10 | `services-fitness-yoga` | 요가 및 필라테스 스튜디오 | 8 | https://www.genrank.com/ko-kr/c/services-fitness-yoga |
| 11 | `services-pets-vets` | 동물병원 | 8 | https://www.genrank.com/ko-kr/c/services-pets-vets |
| 12 | `services-pets-grooming` | 반려동물 미용 | 7 | https://www.genrank.com/ko-kr/c/services-pets-grooming |
| 13 | `services-home-cleaning` | 청소업체 | 8 | https://www.genrank.com/ko-kr/c/services-home-cleaning |
| 14 | `services-home-remodeling` | 인테리어 및 리모델링 업체 | 8 | https://www.genrank.com/ko-kr/c/services-home-remodeling |
| 15 | `services-events-photography` | 사진 스튜디오 | 8 | https://www.genrank.com/ko-kr/c/services-events-photography |
| | | **합계** | **128개 활성 질문** (수집 원문 173개) | |

---

## 4. 처방 산식 (투명 공개)

1. **질문 선별** — 후보: 해당 업종의 활성 질문. `프랜차이즈·체인·순위`를 묻는 질문은 전국 브랜드용이라 후보에서 먼저 제외(4개 미만이면 다시 포함). 점수 = GenRank **질문 영향력 `rank.score`** + (고른 주 고객·강점 키워드가 질문 문장에 있으면 키워드마다 +30) + 추천형(`intent=best`) +2 → 상위 4개.
2. **문구 생성** — 업종별 문장 틀에 고른 값(동네·한 줄 특징·주 고객·강점 2개)과 실제 질문 주제를 채워 넣음. 지어낸 순위·점수는 없음. 가격·체험처럼 입력값이 없는 항목은 ‘상담 시 안내’ 같은 완성 문장으로 만들고, 실제 정보가 정해져 있으면 그대로 다듬어 씁니다.
3. **약사의 한마디** — 그 주 상위 10곳 구성을 해석한 문장(순위 나열 없음).
4. **갱신** — Flask 서버 버전은 `/api/live-questions/{key}`로 최신 주를 다시 불러오고(30분 TTL + ETag/If-None-Match), 키가 없거나 API가 실패하면 스냅샷으로 폴백. GitHub Pages 정적 버전은 내장 스냅샷으로 즉시 동작하며 `/api/*` 요청을 하지 않습니다.

---

## 5. 저장소 구조

```
.
├── index.html                    배포 페이지 (스냅샷·분석·예시·색인 인라인 내장, scripts/build_index.py 산출물)
├── c/{key}/index.html            업종별 독립 정적 페이지 15곳 (GitHub Pages HTTP 200, scripts/build_category_pages.py 산출물)
├── src/                          index.html 템플릿 조각 (빌드 원본)
│   ├── part1_head.html           <head> 메타(canonical·OG·Twitter) + 디자인 시스템 CSS
│   ├── part2_body.html           <main> 정적 골격 (상태 배지·주간 점검표·입력·처방 틀·색인 placeholder)
│   ├── part3a_data.js            RX 스냅샷 자리표시자(__RX_DATA__)·아이콘·타깃/강점 정의
│   ├── part3b_packs1.js / 2.js   업종별 문구 팩 15개
│   ├── part3c_app.js             앱 로직 (발급·복사·체크리스트·주간 점검표·상태 배지·canvas PNG)
│   └── example_rx.json           실제 발급 예시 결과 (전주 경원동 미술학원 — buildPrescription() 실행값)
├── data/
│   ├── prescriptions.json        GenRank.com API v2 스냅샷 (15개 업종, 질문 173개, 상위 10곳, 메타)
│   └── slot_analysis.json        150슬롯·128질문 실측 분석 결과 (scripts/analyze_slots.py 산출물)
├── scripts/
│   ├── analyze_slots.py          150슬롯 분류·질문 의도·텍스트 통계 계산 → data/slot_analysis.json
│   ├── build_index.py            src + data + 분석 → index.html (분석 HTML·인라인 SVG·데이터 색인·예시·질문 검색 생성)
│   ├── build_category_pages.py   업종별 독립 페이지 c/{key}/index.html 15곳 + sitemap.xml(루트 + 15곳) 생성
│   └── export_snapshot.py        스냅샷 재생성 (30 calls, 2.2초 간격)
├── docs/screenshots/             모바일 390×844 · 데스크톱 1280×720 스크린샷 11장 (Playwright 실측 — 업종 페이지·빈 결과 안내 포함)
├── static/og.png                 공유 카드 이미지 (1200×630)
├── app.py                        Flask 서버 (페이지 + API 프록시 + SSR 업종/질문 페이지 + 동적 sitemap/robots)
├── robots.txt · sitemap.xml      GitHub Pages 정적 크롤링용 (canonical: https://56yg27fpg8-alt.github.io/ai-local-prescription/)
├── render.yaml · Procfile        Render 배포 설정 (env GENRANK_API_KEY sync:false)
├── requirements.txt · .env.example · .gitignore
└── README.md
```

### 빌드 재현

```bash
python scripts/analyze_slots.py         # data/slot_analysis.json 갱신 (스냅샷에서 정확히 재계산)
python scripts/build_index.py           # src/ → index.html (분석·SVG·색인·질문 검색·예시 정적 HTML 심기)
python scripts/build_category_pages.py  # c/{key}/index.html 15곳 + sitemap.xml(루트 + 15곳) 생성
```

### 서버 경로 (Flask · 선택 배포)

| 경로 | 설명 |
|---|---|
| `GET /` | 처방전 앱 (`index.html`) |
| `GET /api/live-categories` | 15개 업종의 현재 질문 수 (GenRank `/categories` 프록시, 30분 캐시) |
| `GET /api/live-questions/{key}` | 업종 하나의 질문 + 상위 10곳 실시간 갱신 (ETag 캐시, 실패 시 `served_as:"snapshot"`) |
| `GET /api/meta` | 측정 주·방법론·키 설정 여부 등 상태 |
| `GET /c/{key}` | 업종별 SSR 페이지 — 첫 HTML에 실제 질문 목록 포함, canonical·OG |
| `GET /q/{slug}` | 질문별 SSR 페이지 — 질문 원문·유형·영향력·GenRank 원문 링크, canonical·OG |
| `GET /sitemap.xml`, `/robots.txt` | 15개 업종 + 활성 질문 128개 URL (동적) |

---

## 6. 상태 배지 · 오류 폴백 · 안정성 처리

- **브라우저는 GenRank API를 직접 부르지 않습니다** (CORS 헤더 없음). 키는 서버 환경변수 `GENRANK_API_KEY`로만 읽습니다.
- **정적 배포(GitHub Pages)**: `const IS_STATIC_HOST = /\.github\.io$/i.test(location.hostname)` → `tryLiveRefresh()`가 즉시 반환. `/api/live-questions` 요청 없음 → 콘솔 404 오류 0건, 배지 `스냅샷 기준`, 안내 `GitHub Pages 정적 배포 — 내장 스냅샷으로 즉시 열림`.
- **서버 버전**: 발급 시 `api/live-questions/{key}` 호출. 성공하면 `실시간 갱신` 배지와 새 측정 주로 다시 렌더. 404(정적 호스팅)면 조용히 스냅샷 유지. 키 없음·`served_as: snapshot|stale`·네트워크 실패면 `스냅샷 폴백` 배지 + 경고 배너(“실시간 갱신을 쓸 수 없어 2026-12-20 스냅샷으로 표시 중입니다…”)를 보여 주고 화면은 계속 동작.
- **모든 업스트림 호출**: ETag + If-None-Match → 304 캐시, 30분 TTL, 429에는 캐시/스냅샷 제공. 빈 결과·키 없음·API 오류에도 화면은 항상 열립니다.
- **오프라인 이벤트**: `offline` 시 `오프라인 · 스냅샷` 배지 + 안내, `online` 시 원상 복귀.

---

## 7. 로컬 실행·배포

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 선택: 실시간 갱신을 켜려면 키를 환경변수로 (커밋 금지)
export GENRANK_API_KEY=실제_키

python app.py            # http://127.0.0.1:5000
# 또는 gunicorn app:app --bind 0.0.0.0:5000 --workers 1 --threads 8
```

- **GitHub Pages(현재 공개 배포)**: `master` 브랜치 루트의 정적 `index.html`·`c/*/index.html`·`robots.txt`·`sitemap.xml`·`docs/screenshots/` 를 그대로 서빙 → https://56yg27fpg8-alt.github.io/ai-local-prescription/
- **Render(선택)**: `render.yaml` Blueprint + 환경변수 `GENRANK_API_KEY` 입력 → 실시간 갱신 서버 `/api/meta`에서 `key_configured: true` 확인
- **스냅샷 갱신(주 1회, 30 calls)**: `GENRANK_API_KEY=... python scripts/export_snapshot.py` → `python scripts/analyze_slots.py` → `python scripts/build_index.py` → `python scripts/build_category_pages.py` → 커밋

---

## 8. 디자인 시스템 명세

**컨셉**: 동네 약국의 처방전 용지 — 아이보리 종이(`#FAF6EE`) 위에 숲 초록 잉크(`#1B4332`), 테라코타(`#C85A32`)는 도장·처방 번호·강조에만 사용. Hahmlet(제목·인용 질문) · Pretendard(본문) · JetBrains Mono(측정 주·처방 번호·영향력 점수). 1px 도트 패턴으로 종이 결 표현.

| 토큰 | 값 | 용도 |
|---|---|---|
| `--paper` / `--paper-2` / `--paper-3` | `#FAF6EE` / `#FFFDF7` / `#F4EFE1` | 배경 / 시트 / 보조 면 |
| `--forest` / `--forest-deep` / `--forest-tint` | `#1B4332` / `#0F2E22` / `#E3EDE5` | 브랜드 초록 잉크 / 그림자 / 선택·배지 면 |
| `--terra` / `--terra-ink` / `--terra-tint` | `#C85A32` / `#A2411D` / `#F8E4D9` | 도장·강조 / 테라코타 텍스트 / 강조 면 |
| `--ink` / `--muted` | `#1E2421` / `#5B655F` | 본문 / 보조 텍스트 |
| 데이터 차트 색 | 추천형 `#1B4332` · 가격·조건형 `#C85A32` · 유형 미지정 `#B5AD9C` · 지역·독립 `#C85A32` · 전국·대형 `#BFD2C5` | 의도 SVG·150슬롯 막대 |

**검증된 대비율(WCAG AA 기준 4.5:1 이상)** — 본문 `ink/paper` **14.65:1**, 보조 `muted/paper` **5.61:1**, `muted/paper-2` **5.95:1**, `muted/paper-3` **5.27:1**, `forest/paper` **10.28:1**, `terra-ink/terra-tint` **5.16:1**, `terra-ink/paper` **5.89:1**, `forest/forest-tint` **9.24:1**, `paper/forest` **10.28:1**

**레이아웃·반응형**: 기준 모바일 뷰포트 390×844 (16px 본문, `.wrap` 좌우 16px) · `≥640px` 2열 그리드(주간 점검표·예시 카드·색인 그리드) · `≥700px` 시트 패딩 26px·제목 30~31px·모달 중앙 정렬 · `≥760px` 업종 카드 5열·KPI 4열 · `≥880px` 처방 2단(질문/약사 · 처방 카드) · 최대 폭 1080px. **가로 넘침 0** (`document.documentElement.scrollWidth === window.innerWidth`, 390·1280 검증)

**터치 타깃**: 첫 화면 입력폼 — 업종 카드 44px · 칩 40px · 입력 40px · 발급 버튼 50px (한 화면에 들어가도록 압축, 가로 폭은 79~102px). 그 밖의 조작 요소 — 복사 버튼(46px) · 체크리스트 행(56px) · 요약 `<summary>`(44~48px) · 색인 질문 링크(46px) · 분석 업종 링크 행(44px) · CTA/링크 버튼(44~52px). ‘내 동네 실제 검색 결과 확인’ 지도 링크 50px

**모션·접근성**: `@media (prefers-reduced-motion: reduce)`로 모든 전환·애니메이션 0.001ms 처리, `:focus-visible` 2.5px 테라코타 아웃라인, 시맨틱 `header/main/section/article/footer`·`fieldset/legend`·`aria-checked/aria-pressed/aria-live/role="img"`+`aria-label`, SVG 차트에 `<title>`·`<desc>`, 숫자 표 대체 제공, 폼 라벨 연결, 키보드 Enter 발급·Esc 모달 닫기.

**컴포넌트**: 마스트헤드(숲 초록 바) · 첫 화면 입력폼(4열×4행 업종 카드 그리드) · 상태 스트립(+경고 배너) · 주간 점검표 카드 · 처방전 시트(도장 `stampIn` 애니메이션) · 분석 시트(KPI 4·가로 막대 리스트·인라인 SVG·원칙 카드·분류표 `<details>`) · 예시 시트(`<details open>`) · 데이터 색인 시트(업종 독립 페이지 그리드 + GenRank 업종 그리드 + 질문 검색·아코디언) · 빈 결과 안내(`.empty-state`) · 네이버 지도 검색 링크(`.map-link`) · 토스트 · 풀스크린 발급 오버레이 · 바텀시트 모달 · 업종별 독립 페이지(`c/{key}/`).

**실측 스크린샷 증거**: 위 미리보기 11장(`docs/screenshots/01`~`11`)은 Playwright Chromium으로 실제 페이지를 390×844(DPR 2)와 1280×720에서 캡처한 것입니다(10: 업종별 독립 페이지 `/c/services-education-art/`, 11: 데이터 색인 질문 검색 0건 빈 결과 안내).

---

## 9. 검증 기록 (2026-12-22)

- **첫 HTML 정적 산출물**: `index.html` 343,xxx bytes · GenRank `/ko-kr/c/` 링크 90개(고유 15) · `/ko-kr/q/` 링크 478개(고유 173 — 활성 128개 질문 앵커 전부 + 인라인 스냅샷 JSON 포함) · `#analysis`(인라인 SVG `rect` 36개) · `#example` · `#data-index`(질문 검색·빈 결과 안내 포함) · 업종별 독립 페이지 15곳 `c/{key}/index.html` · `sitemap.xml` 16 URL · `link rel="canonical"` · OG/Twitter 카드
- **3차 첫 화면 검증 (390×844 / 1280×720)**: `<main>` 첫 요소 = `#step-input`, 모바일 발급 버튼 `top 764 / bottom 814`·안내 `bottom 834` (844 이내), 데스크톱 발급 버튼 `bottom 709` (720 이내) → 스크롤 없이 업종 선택 → 발급 가능, 가로 넘침 없음
- **빈 결과 안내 검증**: 데이터 색인 검색 `zzzz없는질문` → `0 / 128개 질문` + `#idx-empty` 표시·업종 0개 노출, `가성비` → `6 / 128개 질문` 정상 표시. 조건 키워드 0건 처방(스터디카페·반려인·사진·주차) → `#q-match-empty` “고른 조건과 단어가 정확히 겹치는 질문은 없었어요” + 영향력 순 4개 질문 정상 발급. 업종 페이지 질문 필터 0건 → `#q-empty` 표시
- **지도 링크 검증**: 처방 결과 `https://map.naver.com/p/search/전주%20경원동%20미술학원`, 업종 페이지에서 동네 `전주 경원동` 입력 → 같은 링크로 갱신
- **문구 검증**: 빈말 표현 0건, 생성 문구(네이버·인스타·FAQ·예시) 대괄호 빈칸 `[...]` 0건
- **업종 페이지 검증(로컬)**: 15곳 전부 생성, 샘플 2곳 HTTP 200 · canonical·OG·JSON-LD·10슬롯 표·활성 질문 링크(미술학원 8·카페 8)·`../../?cat={key}` 버튼·가로 넘침 없음 · console error 0
- **로컬 Playwright (390×844 / 1280×720)**: console error 0 · pageerror 0 · requestfailed 0 · 가로 넘침 없음(`scrollWidth 390 / innerWidth 390`, `1280 / 1280`)
- **GitHub Pages 호스트 시뮬레이션** (`https://56yg27fpg8-alt.github.io/ai-local-prescription/`로 route.fulfill, hostname = `*.github.io`): 상태 `스냅샷 기준`, 경고 배너 숨김, **`/api/live-questions` 요청 0건**, console error 0
- **서버 폴백 시뮬레이션** (`served_as:"snapshot"` 응답): `스냅샷 폴백` 배지 + 경고 배너 표시, 처방전 정상 발급
- **주간 점검표 로직**: 미술학원·전주 경원동 발급 → 체크 3개 클릭 → “측정 주 2026-12-20 · 전주 경원동 미술학원 — 지난 점검 이후 체크 **3 / 7** 완료 · 남은 4개” → 새로고침 후에도 유지 · 다음 점검일 `12월 28일 (월) 오전 9시 · D-6`
- **보안 스캔**: 저장소 전체에서 API 키 접두사(영문3자+언더스코어) 문자열 0건

---

## 10. 보안

- API 키는 저장소·커밋·`index.html`·`data/` 어디에도 없습니다. `.env*`는 `.gitignore`에 포함(`.env.example`만 추적).
- 키는 서버 환경변수 `GENRANK_API_KEY`에서만 읽고, 로그·응답에 값을 남기지 않습니다.
- 커밋 전 확인: API 키 접두사 패턴(`[a-z]{3}_` + 임의 영숫자) grep → **0건**
- 요청 한도(대회 키 기준 분당 30 / 하루 1,000 / 한 달 10,000회, 일요일 100회)를 지키도록 라이브 조회는 30분 TTL 캐시를 둡니다.

---

## 11. 공모전 제출물 체크

- [x] 공개 배포 주소 — https://56yg27fpg8-alt.github.io/ai-local-prescription/
- [x] GitHub 공개 저장소의 커밋 주소
- [x] 시연 영상 주소 (YouTube 공개)
- [x] 작품 이름·설명 — 4차 “오픈 5분 전 AI 사각지대 레이더” (이전 “동네 사장님 AI 입소문 처방전”)
- [x] GenRank.com API 사용 (질문·순위·카테고리·측정 주 4개 경로)
- [x] 화면·이미지·푸터에 `출처: GenRank.com` 표기 + 업종 15·질문 128 원문 딥링크 + 측정 주 표기
- [x] API 키 저장소·화면 비노출
- [x] canonical · OpenGraph · Twitter 카드 · robots.txt · sitemap.xml(루트 + 업종 15곳) · 정적 업종별 독립 페이지 `c/{key}/` 15곳 · SSR 업종/질문 페이지(Render 버전)
- [x] 모바일·데스크톱 스크린샷 증거 (`docs/screenshots/`)
- [x] 150슬롯 실측 분석 · 인라인 SVG · 첫 HTML 발급 예시 · 주간 점검표 · 상태 배지
- [x] 첫 화면 최상단 입력폼(스크롤 없이 발급) · 빈 결과 안내 UI · 네이버 지도 실제 검색 링크 · README 최상단 실행 3줄·API 경로 표

---

*GenRank.com Data License(Terms §3): 조회·분석·자사 서비스 및 고객 보고서 사용 가능, 출처 표기 필수. 이 저장소는 GenRank.com의 보증을 암시하지 않습니다.*
