<script>
/* =====================================================================
   「오픈 5분 전 AI 사각지대 레이더」 — data & copy packs
   RX : GenRank.com API v2 snapshot (see data/prescriptions.json)
   ANALYSIS : 150슬롯 실측 · 사각지대 지수(Blind-Spot Score) · 플레이스 항목 매칭률 (data/slot_analysis.json)
   PLACE : 15개 업종 플레이스 필수 항목 체크 기준표 (data/place_checklist.json)
   PACKS : hand-written copy frames per 업종; values come from the user's
           choices + the live/snapshot question texts. No invented ranks.
   ===================================================================== */
const RX = __RX_DATA__;
const ANALYSIS = __ANALYSIS_DATA__;
const PLACE = __PLACE_DATA__;

const ICONS = {
  cafe: '<path d="M4 9h12v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4z"/><path d="M16 10h2a2.5 2.5 0 0 1 0 5h-2"/><path d="M8 3v3M12 3v3"/>',
  dining: '<path d="M4 11h16a8 8 0 0 1-16 0z"/><path d="M3 20h18"/><path d="M9 4c0 2 1 2 1 4M14 4c0 2-1 2-1 4"/>',
  book: '<path d="M4 5a2 2 0 0 1 2-2h12v16H6a2 2 0 0 0-2 2z"/><path d="M8 7h6M8 11h6"/>',
  palette: '<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 2-2s-1-1.6-1-2.6c0-1 .8-1.8 2-1.8h2a4 4 0 0 0 4-4c0-4-4-7.6-9-7.6z"/><circle cx="8" cy="10" r="1"/><circle cx="12" cy="7.5" r="1"/><circle cx="16" cy="10" r="1"/>',
  chat: '<path d="M4 5h16v11H9l-5 4z"/><path d="M9.5 13l2.5-5 2.5 5M10.3 11.4h3.4"/>',
  scissors: '<circle cx="6" cy="6" r="2.5"/><circle cx="6" cy="18" r="2.5"/><path d="M8 8l12 10M8 16L20 6"/>',
  nail: '<path d="M10 3h4v4h-4z"/><path d="M8 9a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v9a3 3 0 0 1-3 3h-2a3 3 0 0 1-3-3z"/><path d="M10 12h4"/>',
  droplet: '<path d="M12 3c3 3 5 5.5 5 8.5a5 5 0 0 1-10 0C7 8.5 9 6 12 3z"/><path d="M19 4l.7 1.6L21 6.3l-1.3.7L19 8.6l-.7-1.6L17 6.3l1.3-.7z"/>',
  dumbbell: '<path d="M3 9v6M6 7v10M18 7v10M21 9v6M6 12h12"/>',
  lotus: '<circle cx="12" cy="5" r="2"/><path d="M12 8v5M8 10l4 1 4-1M6 17c2-2 4-3 6-3s4 1 6 3M4 20h16"/>',
  paw: '<circle cx="7" cy="8" r="1.8"/><circle cx="12" cy="6" r="1.8"/><circle cx="17" cy="8" r="1.8"/><path d="M12 11c-3 0-5.5 2.4-5.5 5 0 2 1.6 3 3.5 3 1 0 1.5-.5 2-.5s1 .5 2 .5c1.9 0 3.5-1 3.5-3 0-2.6-2.5-5-5.5-5z"/>',
  paws: '<path d="M4 8l4 4M8 8l-4 4"/><circle cx="4" cy="15" r="2"/><circle cx="8" cy="17" r="2"/><path d="M14 13l5 5M19 13l-5 5"/><circle cx="12" cy="6" r="1.6"/><circle cx="16.5" cy="5" r="1.6"/><circle cx="20" cy="8" r="1.5"/>',
  spray: '<path d="M9 8h6v12H9z"/><path d="M10 8V5h4v3"/><path d="M15 5l4-1M15 8h4M16 11h3"/>',
  roller: '<rect x="4" y="4" width="12" height="5" rx="1"/><path d="M16 6.5h3v5h-8v3"/><rect x="10" y="14.5" width="2.5" height="6" rx="1"/>',
  camera: '<path d="M4 8h3l1.5-2h7L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.2"/>'
};

const TARGETS = [
  { id: 'worker',  label: '직장인' },
  { id: 'student', label: '학생·학부모' },
  { id: 'women',   label: '2030 여성' },
  { id: 'family',  label: '가족·주말' },
  { id: 'pet',     label: '반려인' },
  { id: 'single',  label: '1인가구' }
];

const TARGET_LINES = {
  worker:  '직장인 손님이 점심시간과 퇴근 후에 많이 찾아요',
  student: '학생과 학부모님이 안심하고 찾는 곳이에요',
  women:   '2030 여성 손님이 가장 많이 찾아요',
  family:  '주말에 가족 단위 손님이 많이 찾아요',
  pet:     '반려인 손님이 많이 찾는 곳이에요',
  single:  '혼자 방문하는 1인 가구 손님이 편하게 이용해요'
};

/* keyword bonus used when picking the 4 real GenRank questions */
const TARGET_KEYWORDS = {
  worker:  ['직장인', '점심', '회식', '비즈니스', '가성비', '일상적'],
  student: ['학생', '학원', '입시', '초등', '중학생', '유아', '수험생', '내신', '예고', '아이', '아동', '성장앨범', '졸업'],
  women:   ['여성', '네일', '피부', '웨딩', '데이트', '소개팅', '분위기', '연예인', '미백', '리프팅', '바디프로필', '가위컷', '고양이'],
  family:  ['가족', '주말', '부모님', '아이', '아기', '돌', '아동', '유아', '가정', '모임'],
  pet:     ['강아지', '고양이', '반려', '동물', '애견', '펫', '대형견', '노견', '특수동물'],
  single:  ['1인', '혼자', '원룸', '간단', '가성비', '24시간', '정기']
};
const STRENGTH_KEYWORDS = {
  parking:     ['주차'],
  value:       ['가성비', '저렴', '합리', '가격', '비용', '부담'],
  custom:      ['1대1', '일대일', '소수', '개인', '맞춤', '취미', '초보', '부분'],
  mood:        ['분위기', '친절', '데이트', '소개팅', '편안'],
  fast:        ['24시간', '당일', '빠른', '응급', '야간'],
  expert:      ['전문', '잘하는', '유명', '오랜', '꼼꼼', '신뢰'],
  hours:       ['야간', '24시간', '주말', '저녁', '응급'],
  photo:       ['사진', '포토', '셀프', '인스타', '예쁜', '디자인']
};

/* default strength phrases (long = full sentence, short = chip-like label) */
const STRENGTHS = {
  parking: { id: 'parking', label: '주차 편함',     long: '가게 앞 주차가 편해 차로 오시기 좋아요', short: '주차 편함' },
  value:   { id: 'value',   label: '가성비',        long: '가격 대비 만족도가 높은 가성비 구성이에요', short: '가성비 좋음' },
  custom:  { id: 'custom',  label: '1:1 맞춤',      long: '원하는 부분을 1:1로 꼼꼼하게 맞춰 드려요', short: '1:1 맞춤' },
  mood:    { id: 'mood',    label: '친절·분위기',   long: '친절한 응대와 아늑한 분위기로 편하게 머물 수 있어요', short: '친절하고 분위기 좋음' },
  fast:    { id: 'fast',    label: '빠른 응답',     long: '문의에 빠르게 답하고 당일 예약도 잡아 드려요', short: '응답 빠름' },
  expert:  { id: 'expert',  label: '전문 경력',     long: '오랜 경력의 전문가가 직접 진행해요', short: '전문 경력' },
  hours:   { id: 'hours',   label: '야간/주말 영업', long: '저녁·주말에도 문을 열어 시간 맞추기 쉬워요', short: '야간·주말 영업' },
  photo:   { id: 'photo',   label: '사진 맛집',     long: '사진 찍기 좋은 포토 스팟이 있어 인스타에 올리기 좋아요', short: '사진 잘 나옴' }
};
const STRENGTH_ORDER = ['parking', 'value', 'custom', 'mood', 'fast', 'expert', 'hours', 'photo'];

const CHECK_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7"/></svg>';
