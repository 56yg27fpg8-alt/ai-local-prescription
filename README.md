# 동네 사장님 AI 입소문 처방전 🩺

**GenRank.com 개발 트랙 출품작 (참가번호 0396)** — 동네 가게 사장님이 업종·동네·강점 두 개만 고르면, GenRank.com이 6대 AI에 실제로 던진 질문 데이터로 **바로 복사해서 쓸 수 있는 홍보 처방전**을 만들어 주는 웹앱입니다.

> 데이터 출처: **GenRank.com** (API v2, 방법론 v7.2, 한국 지수 · 최신 측정 주 2026-12-20)

---

## 1. 무엇을 만들어 주나요?

가게 이름을 넣고 "AI 언급률·순위 리포트"를 보여 주는 화면이 **아닙니다.** 대신 업종·동네·주 고객·강점 2개를 고르면:

1. **AI가 이 업종을 추천할 때 실제로 묻는 질문** — GenRank.com API에서 가져온 실제 질문 4개(원문 링크·질문 유형·영향력 점수)와, 이번 주 상위 10곳 구성을 해석한 "약사의 한마디"·핵심 포인트.
2. **복붙해서 바로 쓰는 홍보 처방 3종** (각 카드에 `복사` 버튼 + 토스트)
   - 네이버 플레이스 / 지도 소개글 (동네+키워드 첫 문장, 강점, 이용 안내 블록)
   - 인스타그램 · 스레드 게시물 초안 + 지역·업종 해시태그
   - AI가 좋아할 **자주 묻는 질문(FAQ) 3쌍** — 실제 GenRank 질문 주제를 동네 가게의 답변 틀로 바꾼 것
3. **오늘부터 1주일 실행 체크리스트** — 항목별 체크 상태가 `localStorage`에 저장되어 재방문·재처방 시에도 유지
4. **처방전 이미지 저장** — 1080×1350 PNG를 `<canvas>`로 그려 저장(모바일에서는 공유 시트)
5. **왜 이런 처방인지** 안내 모달 — 사용한 API 경로·산식·측정 주 표기

### 기존에 흔한 "AI 언급률 점검 리포트"와 다른 점

| 흔한 화면 (심사 감점 대상) | 이 앱 |
|---|---|
| 가게 이름 → 언급률·순위·인용 출처 대시보드 | **출력은 홍보 문구** — 사장님이 오늘 바로 붙여넣는 처방전 |
| 순위를 표·차트로 다시 보여 줌 | 순위 표 없음. 상위 10곳 정보는 "프랜차이즈 비중" 해석 한 줄에만 사용 |
| AI 서비스별 추천 비교 | 비교 없음. **질문 데이터**를 새 목적(홍보 카피 생성)으로 씀 |

---

## 2. 데이터와 출처

- **원본**: [GenRank.com](https://www.genrank.com) API v2 — `https://www.genrank.com/api/v2` (공개 문서: <https://www.genrank.com/api/v2/docs.md>)
- **언어·주기**: `language=ko` 한국 지수, 매주 일요일 00:00(KST) 시작 주에 측정. 이 저장소의 스냅샷은 **2026-12-20 측정(방법론 v7.2)**.
- **6대 AI 표면**: ChatGPT, 네이버 AI 브리핑, 네이버 AI탭, Claude, Gemini, 구글 AI 개요.
- **표기**: 화면 곳곳과 처방전 이미지에 **`출처: GenRank.com`** 표기가 들어가며, 각 카테고리·질문은 GenRank.com 원문 페이지로 링크합니다.
  - 카테고리: `https://www.genrank.com/ko-kr/c/{key}`
  - 질문: `https://www.genrank.com/ko-kr/q/{slug}`
- GenRank.com은 특정 가게를 보증하지 않으며, 이 앱이 만드는 문구는 사장님이 `[ ]` 칸을 직접 채워 쓰는 안내용 예시입니다.

### 쓰인 API 경로 (모두 GET)

| 경로 | 쓰임 |
|---|---|
| `GET /runs?language=ko&weeks=2` | 최신 완료 측정 주 확인 (`week_start`) |
| `GET /categories/{key}/questions?language=ko&limit=200` | 업종별 실제 질문 원문·유형·영향력(`rank.score`)·상태 |
| `GET /categories/{key}/rankings?language=ko&limit=10` | 상위 10곳이 전국 브랜드/프랜차이즈인지 판단(“약사의 한마디” 해석용, 순위 표시 없음) |
| `GET /categories?language=ko&limit=1000` | `/api/live-categories` — 15개 업종의 현재 질문 수 갱신 |

### 수집한 업종 15개 (한국어 지수에 실제 존재하는 카테고리 키)

| # | 카테고리 키 | 이름 | 활성 질문 |
|---|---|---|---|
| 1 | `places-cafes` | 카페 및 베이커리 | 8 |
| 2 | `places-dining` | 식당 | 20 |
| 3 | `places-study-cafes` | 스터디카페 및 독서실 | 5 |
| 4 | `services-education-art` | 미술학원 | 8 |
| 5 | `services-education-english` | 영어학원 | 8 |
| 6 | `services-beauty-hair` | 미용실 | 8 |
| 7 | `services-beauty-nails` | 네일샵 | 8 |
| 8 | `services-beauty-skincare` | 에스테틱 및 피부관리샵 | 8 |
| 9 | `services-fitness-gyms` | 헬스장 | 8 |
| 10 | `services-fitness-yoga` | 요가 및 필라테스 스튜디오 | 8 |
| 11 | `services-pets-vets` | 동물병원 | 8 |
| 12 | `services-pets-grooming` | 반려동물 미용 | 7 |
| 13 | `services-home-cleaning` | 청소업체 | 8 |
| 14 | `services-home-remodeling` | 인테리어 및 리모델링 업체 | 8 |
| 15 | `services-events-photography` | 사진 스튜디오 | 8 |
| | | **합계** | **128개 활성 질문** (수집 원문 173개) |

스냅샷에는 활성 질문과 함께 은퇴(`retired`) 질문도 보존되어 있으며, 화면에는 활성 질문만 씁니다. 자세한 원문은 [`data/prescriptions.json`](data/prescriptions.json).

---

## 3. 처방 산식 (투명 공개)

1. **질문 선별**
   - 후보: 해당 업종의 활성 질문. `프랜차이즈·체인·순위` 를 묻는 질문은 전국 브랜드용이라 후보에서 먼저 제외하고(4개 미만이면 다시 포함), 동네 가게에 의미 있는 질문을 고릅니다.
   - 점수 = GenRank **질문 영향력 `rank.score`** + (고른 **주 고객·강점 키워드**가 질문 문장에 들어 있으면 키워드마다 +30) + 추천형(`intent=best`) +2.
   - 상위 4개를 처방전에 표시하며, 내 조건과 맞은 질문에는 배지를 붙입니다.
2. **문구 생성**
   - 업종별로 준비한 문장 틀에 고른 값(동네·한 줄 특징·주 고객·강점 2개)과 해당 업종 질문 주제를 채워 넣습니다. 지어낸 순위·점수는 없습니다.
   - 한 줄 특징을 비우면 업종별 기본값을 씁니다. `[ ]`는 사장님이 직접 채울 자리(영업시간·주차·가격 등)입니다.
3. **약사의 한마디**
   - 그 주 상위 10곳 구성을 사람이 검토해 적은 해석 문장(예: "상위 10곳 중 9곳이 전국 프랜차이즈 — 동네 카페는 지역명+로스팅·수제로 좁혀야"). 순위를 나열하지 않습니다.
4. **갱신**
   - 배포 서버는 `/api/live-questions/{key}`로 최신 주를 다시 불러오고(30분 TTL + ETag/If-None-Match), 키가 없거나 API가 실패하면 스냅샷으로 폴백합니다. 스냅샷은 `scripts/export_snapshot.py`로 새 주에 맞춰 다시 만들 수 있습니다.

---

## 4. 구조

```
.
├── app.py                     Flask 서버 (페이지 + API 프록시 + SSR 카테고리/질문 페이지 + sitemap)
├── index.html                 처방전 앱 (스냅샷 데이터 인라인 내장 → 즉시 로드, /api/live-* 가 있으면 갱신)
├── data/
│   └── prescriptions.json     GenRank.com API v2 응답 스냅샷 (15개 업종, 질문 173개, 상위 10곳, 메타)
├── scripts/
│   └── export_snapshot.py     스냅샷 재생성 (30 calls, 2.2초 간격)
├── static/
│   └── og.png                 공유 카드 이미지 (1200×630)
├── requirements.txt
├── render.yaml                Render 배포 설정 (env GENRANK_API_KEY sync:false)
├── Procfile
├── .env.example
└── .gitignore
```

### 서버 경로

| 경로 | 설명 |
|---|---|
| `GET /` | 처방전 앱 (모바일 390px 최적화 + 와이드 레이아웃, `data-wide`) |
| `GET /api/live-categories` | 15개 업종의 현재 질문 수 (GenRank `/categories` 프록시, 30분 캐시) |
| `GET /api/live-questions/{key}` | 업종 하나의 질문 + 상위 10곳 실시간 갱신 (ETag 캐시, 실패 시 `served_as:"snapshot"`) |
| `GET /api/meta` | 측정 주·방법론·키 설정 여부 등 상태 |
| `GET /c/{key}` | 업종별 SSR 페이지 — 첫 HTML에 실제 질문 목록 포함, title/description/og:image |
| `GET /q/{slug}` | 질문별 SSR 페이지 — 질문 원문·유형·영향력·GenRank 원문 링크 |
| `GET /sitemap.xml`, `/robots.txt` | 15개 업종 + 활성 질문 128개 URL |

### 안정성 처리

- **브라우저는 GenRank API를 직접 부르지 않습니다** (API에 CORS 헤더가 없음). 키는 서버 환경변수 `GENRANK_API_KEY`로만 읽습니다.
- 모든 업스트림 호출에 **ETag + If-None-Match → 304** 캐시, 429에는 `Retry-After`를 존중하는 대신 캐시/스냅샷을 제공합니다.
- 빈 결과·키 없음·API 오류 시에도 **화면은 항상 열립니다** — 인라인 스냅샷으로 동작하고, 응답의 `served_as`(`live` / `stale` / `snapshot`)로 구분합니다.
- 미니앱(Pickle) 버전은 백엔드 없이 `index.html` 하나로 동작하며, `api/live-*` 호출이 실패하면 조용히 스냅샷을 유지합니다.

---

## 5. 로컬 실행

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 선택: 실시간 갱신을 켜려면 키를 환경변수로 (커밋 금지)
export GENRANK_API_KEY=실제_키

python app.py            # http://127.0.0.1:5000
# 또는
gunicorn app:app --bind 0.0.0.0:5000 --workers 1 --threads 8
```

키가 없어도 스냅샷으로 모든 기능이 동작합니다(`/api/live-questions/...`가 `served_as: "snapshot"` 반환).

스냅샷 갱신(주 1회, 30 calls):

```bash
GENRANK_API_KEY=... python scripts/export_snapshot.py
git add data/prescriptions.json && git commit -m "data: refresh snapshot (week YYYY-MM-DD)"
```

## 6. 배포 (Render)

1. GitHub에 이 저장소를 공개로 올립니다. (`git push`)
2. Render → **New → Blueprint** → `render.yaml` 선택.
3. 환경변수 `GENRANK_API_KEY`를 Render 대시보드에서 입력(저장소에 저장되지 않음).
4. 배포 후 `/api/meta`에서 `key_configured: true` 확인.

## 7. 보안

- API 키는 저장소·커밋·`index.html`·`data/` 어디에도 없습니다. `.env*`는 `.gitignore`에 포함(`.env.example`만 추적).
- 키는 서버 환경변수에서만 읽고, 로그·응답에 값을 남기지 않습니다.
- 커밋 전 확인: 저장소 전체에서 실제 API 키 문자열이 검색되지 않는지 확인합니다(이 저장소에는 키·토큰 값이 0건).
- 요청 한도(대회 키 기준 분당 30 / 하루 1,000 / 한 달 10,000회, 일요일 100회)를 지키도록 라이브 조회는 30분 TTL 캐시를 둡니다.

## 8. 공모전 제출물 체크

- [ ] 공개 배포 주소 (Render URL)
- [ ] GitHub 공개 저장소의 커밋 주소
- [ ] 시연 영상 주소 (YouTube 등 공개)
- [ ] 작품 이름·설명: "동네 사장님 AI 입소문 처방전 — 업종·동네·강점만 고르면 GenRank의 실제 질문 데이터로 홍보 문구를 처방"
- [x] GenRank.com API 사용 (질문·순위·카테고리 3개 경로)
- [x] 화면·이미지·푸터에 `출처: GenRank.com` 표기 + 원문 페이지 링크 + 측정 주 표기
- [x] API 키 저장소·화면 비노출
- [x] SSR 카테고리·질문 페이지, sitemap, og:image

---

*GenRank.com Data License(Terms §3): 조회·분석·자사 서비스 및 고객 보고서 사용 가능, 출처 표기 필수. 이 저장소는 GenRank.com의 보증을 암시하지 않습니다.*
