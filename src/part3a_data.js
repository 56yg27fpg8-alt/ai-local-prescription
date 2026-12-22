<script>
/* =====================================================================
   「소개글 가위질」 — data
   SCISSORS : scripts/analyze_bio.py 가 data/genrank_snapshot.json
              (GenRank.com API v2 한국어 스냅샷 · 측정 주 2026-12-20 · 방법론 v7.2)에서
              활성 질문 128개 · 상위 10곳 150슬롯을 세어 만든 가위질 사전 + 업종별 보존 단어
   모두 POST가 아닌 GET 응답으로 받아 저장한 스냅샷이며, 지어낸 수치는 없습니다.
   ===================================================================== */
const SCISSORS = __SCISSORS_DATA__;

/* v6 — 오늘의 조건어: 동네 좌표 · 한국 요일·방학·공휴일 달력 · Open-Meteo 날씨 스냅샷(폴백용) */
const REGION_COORDS = __REGION_COORDS__;
const KR_CALENDAR = __KR_CALENDAR__;
const WEATHER_SNAPSHOT = __WEATHER_SNAPSHOT__;
const BUILD_META = __BUILD_META__;

const SHORT = {
  'places-cafes': '카페·베이커리',
  'places-dining': '식당',
  'places-study-cafes': '스터디카페·독서실',
  'services-education-art': '미술학원',
  'services-education-english': '영어학원',
  'services-beauty-hair': '미용실',
  'services-beauty-nails': '네일샵',
  'services-beauty-skincare': '에스테틱·피부관리샵',
  'services-fitness-gyms': '헬스장',
  'services-fitness-yoga': '요가·필라테스',
  'services-pets-vets': '동물병원',
  'services-pets-grooming': '반려동물 미용',
  'services-home-cleaning': '청소업체',
  'services-home-remodeling': '인테리어·리모델링',
  'services-events-photography': '사진 스튜디오'
};
const CAT_KEYS = Object.keys(SHORT);
