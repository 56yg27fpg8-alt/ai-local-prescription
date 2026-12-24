<script>
/* =====================================================================
   「소개글 가위질」 v10 — 데이터 + 3단 처방 엔진 (보존 · 삭제 보류 · 보완)
   · scripts/v9_engine.py 와 같은 규칙 (scripts/test_v9_engine.py 가 30개 문장으로 대조)
   · 입력에 없는 말은 절대 만들지 않습니다. 빈칸은 사장님이 적은 값만 합칩니다.
   ===================================================================== */
const V10_DATA = __V10_DATA__;

const V10 = (function () {
  const FLAG_NOTE = '근거 확인 권장 — 숫자·기간·자격 같은 구체적 사실로 바꾸면 더 좋아요';
  const CUT_REASON = '근거 없는 최상급·과장 수식어 — 빼도 정보 손실이 없습니다';

  // v10: 관형 수식어를 통째로 지우면 "케어로 마음을 담았습니다"처럼 문장이 깨지는 문제를 막기 위해
  // 자동 삭제는 독립 부사(무조건)만. 관형 수식어는 RISKY_FLAG_TERMS로 "직접 다듬기 권장" 표시.
  const AUTO_CUT = [
    { id: 'mujogeon', label: '무조건', pat: '무조건' }
  ];

  const REWRITE_NOTE = '직접 다듬기 권장 — 빼면 문장이 어색해질 수 있어 원문을 그대로 뒀어요';
  const RISKY_FLAG_TERMS = [
    ['최고의', '최고의'], ['최상의', '최상의'], ['최고급', '최고급'],
    ['프리미엄', '프리미엄(?:급)?'], ['완벽한', '완벽(?:한|하게)'],
    ['압도적', '압도적(?:인|으로)?'], ['최선의', '최선의'],
    ['최선을 다하는', '최선을\\s?다하는'], ['정성을 다하는', '정성을\\s?다하는'],
    ['최고로', '최고로']
  ];

  const FLAG_TERMS = [
    ['최고', '최고(?:급|로)?'],
    ['최상급', '최상급'], ['최강', '최강'], ['최대', '최대'],
    ['최신', '최신(?:식|의|시설)?'],
    ['유명', '유명(?:한|세|해진)?'],
    ['인기', '인기(?:\\s?(?:있는|많은|폭발|1위))?'],
    ['전문', '전문(?:가|적인|성|샵|의|으로)?'],
    ['전통', '전통(?:의|있는)?'],
    ['1위·1등', '1위|1등|넘버\\s?1|넘버원|No\\.?\\s?1'],
    ['베스트', '베스트(?:\\s?셀러|10)?|BEST(?:\\s?10)?'],
    ['핫플', '핫플(?:레이스)?'], ['맛집', '맛집'], ['가성비', '가성비'],
    ['친절', '친절(?:한|하게|하고|히|합니다|해요)?'],
    ['깨끗', '깨끗(?:한|하게)|청결(?:한|하게)?'],
    ['정성', '정성(?:을\\s?다해|을\\s?다합니다|껏|스러운|가득한|어린)?'],
    ['신뢰', '신뢰(?:받는|가|도|로운|하는)?|믿음직한|믿을\\s?만한'],
    ['보장', '보장(?:합니다|해요|된|드립니다)?'],
    ['환영', '환영(?:합니다|해요|드립니다)?'],
    ['체계적', '체계적(?:인|으로)?'],
    ['커리큘럼', '커리큘럼(?:으로|을|의|이|은|는)?'],
    ['강사진', '강사진|강사(?:님|들)?'],
    ['책임', '책임(?:집니다|지는|져요|지겠습니다|감)?'],
    ['탄탄', '탄탄(?:한|하게|히)?'],
    ['추천', '추천(?:해|드립니다|드려요|합니다|도)?|강추'],
    ['다양한', '다양한|다채로운'], ['새로운', '새로운|신선한'],
    ['쾌적', '쾌적(?:한|하게)?'], ['편리', '편리(?:한|하게)?'],
    ['신속', '신속(?:한|하게)?|빠른\\s?(?:응대|처리|답변)'],
    ['안전', '안전(?:한|하게)?'], ['품질', '품질(?:의|이|을)?'],
    ['고급', '고급(?:스러운|진|스럽게)?|명품|정품'],
    ['트렌디', '트렌디(?:한)?|세련(?:된|스러운|스럽게)?'],
    ['아늑', '아늑(?:한|하게)?|감성(?:적인|적)?'],
    ['예쁜', '예쁜|예쁘게|이쁜|이쁘게'],
    ['합리적', '합리적(?:인|으로)?'], ['꼼꼼', '꼼꼼(?:한|하게|히)?'],
    ['약속', '약속(?:드립니다|합니다)?'], ['차별화', '차별화(?:된|하는)?'],
    ['비법', '비법|특제\\s?소스'],
    ['최선', '최선(?:을\\s?다(?:하겠습니다|합니다|해요|해)|이)?'],
    ['완벽', '완벽(?:합니다|해요|히|해)?'], ['압도', '압도(?:적|합니다)?']
  ];

  const PRESERVE_PATTERNS = [
    ['업력·경력', '\\d+\\s?년\\s?(?:전통|경력|노하우|업력|운영|째)|\\d+\\s?대째'],
    ['가격', '\\d[\\d,]*(?:\\.\\d+)?\\s?(?:만\\s?원|천\\s?원|원)(?:\\s?부터)?'],
    ['시간', '(?:오전|오후|아침|저녁|새벽|밤)?\\s?\\d{1,2}\\s?(?:시|:\\d{2})(?:\\s?\\d{1,2}\\s?분)?(?:\\s*(?:부터|~|-|–|에서)\\s*(?:오전|오후)?\\s?\\d{1,2}\\s?(?:시|:\\d{2})(?:\\s?\\d{1,2}\\s?분)?\\s*까지?)?'],
    ['인원·수량', '(?:전문의|원장|강사|직원|의사|간호사|선생님|코치|미용사|디자이너|기사|셰프|작가)?\\s?\\d+\\s?(?:명|대|개|층|평|회|종|가지|마리)'],
    ['맞춤·운영', '1\\s?:\\s?1\\s?(?:맞춤|지도|수업|상담|관리|제작)|맞춤\\s?(?:지도|수업|상담|관리|제작)|소수\\s?정예|예약제|무료\\s?상담|상담(?:은|이|도)?\\s?무료|무료|연중\\s?무휴|휴무|포장\\s?가능|배달(?:\\s?가능)?|단체\\s?(?:가능|환영)|주차\\s?(?:가능|불가|\\d+\\s?대(?:\\s?가능)?)|와이파이|Wi-?Fi|반려동물\\s?동반|금연|예약\\s?(?:필수|가능|제)'],
    ['전문 분야', '[가-힣]{2,}\\s?(?:전문점|전문\\s?학원|전문\\s?업체|전문\\s?병원|전문\\s?클리닉|전문\\s?샵)|전문의\\s?\\d*\\s?명?']
  ];

  const NEG_CLAUSE_RE = /없|않|못|불가|힘들|어렵|부족|미흡|아니|아닌/;
  const CONCESSION_RE = /지만|으나|는데|며,|고,|;/;
  const CLAUSE_SPLIT_RE = /([.!?\n])/;

  const SLOT_ORDER = ['place', 'hours', 'price', 'menu', 'reservation', 'parking'];
  const SLOTS = {
    place: { label: '동네/위치', append: '위치', hint: '예: 전주 경원동', why: 'AI가 지역을 되물을 때 채워 줄 첫 정보' },
    hours: { label: '영업시간·휴무', append: '영업시간', hint: '예: 오전 7시~오후 8시, 일요일 휴무', why: 'AI 답변 768편 중 ‘영업시간·휴무’ 언급은 65편(8.5%) — 연휴 전화가 먼저 묻는 정보' },
    price: { label: '대표 가격', append: '가격', hint: '예: 콩나물국밥 8,000원', why: 'AI 답변 43.4%에 ‘가격·비용’이 나옵니다' },
    menu: { label: '대표 메뉴·프로그램', append: '대표', hint: '예: 콩나물국밥, 입시미술 수업', why: '손님이 ‘무엇으로 유명한지’ 묻는 질문에 답할 첫 재료' },
    reservation: { label: '예약 방법', append: '예약', hint: '예: 전화 예약, 네이버 예약', why: 'AI 답변 26.2%에 ‘예약’이 나옵니다' },
    parking: { label: '주차', append: '주차', hint: '예: 주차 2대 가능', why: 'AI 답변 6.4%가 ‘주차’를 말합니다' }
  };

  const PLACE_ALIASES = ['전주','경원동','전북','전라북도','덕진','완산','삼례','완주','익산','군산','정읍','남원','김제','서울','강남','홍대','마포','송파','잠실','부산','해운대','서면','대구','동성로','수성','광주','수완','상무','광산','대전','둔산','유성','인천','송도','부평','구월','수원','영통','인계','천안','불당','아산','배방','제주시','제주도','제주','연동','서귀포','울산','삼산','청주','세종','창원','마산','김해','포항','구미','성남','분당','판교','야탑','용인','수지','기흥','동백','고양','일산','화성','동탄','평택','춘천','원주','강릉','여수','순천','목포','진주','안양','부천','안산','시흥','파주','김포','광명','하남','구리','남양주','의정부'];
  const PLACE_PATTERNS = [
    '(?:[가-힣]{2,}(?:시|군))(?:\\s?[가-힣]{1,4}(?:구|동|읍))?',
    '[가-힣]{2,}(?:동|읍)',
    '[가-힣]{1,6}(?:로|길)\\s?\\d+(?:-\\d+)?(?:번길)?',
    '[가-힣]{2,}역(?:\\s?\\d+번\\s?출구)?',
    '출구|인근|근처|건너편|맞은편|위치\\s?[:：]|주소\\s?[:：]'
  ];
  const PLACE_STOP = ['택시','도시','실시','가시','전시','제시','무시','과시','감시','주시','투시','정시','매시','항시','한시','일시','수시','임시','야시','피시','회식','해군','공군','육군','장군','수군','홍군','미군','국군','아동','운동','노동','활동','이동','자동','행동','공동','협동','변동','진동','감동','출동','대동','소동','유동','부동','태동','가동','작동','합동','검동','초동','읍','동네'];
  const PRICE_RE = /\d[\d,]*\s?(?:만\s?원|천\s?원|원)|무료|가격\s?[:：]|요금\s?[:：]|단가|수강료|이용료|시술\s?가/;
  const HOURS_RE = /(?:오전|오후|아침|저녁|새벽|밤)?\s?\d{1,2}\s?(?:시|:\d{2})|영업\s?시간|운영\s?시간|휴무|연중\s?무휴|매일\s?(?:영업|오픈)|브레이크\s?타임|라스트\s?오더|오픈\s?\d|24시간/;
  const RESV_RE = /예약|카톡|온라인\s?예약|네이버\s?예약|전화\s?예약|문자\s?예약/;
  const PARK_RE = /주차/;
  const MENU_RE = /메뉴|대표|시그니처|커트|펌|염색|네일|젤|피부|관리|진료|검진|수술|치료|임플란트|수업|과정|프로그램|레슨|청소|인테리어|리모델링|촬영|사진|미용|목욕|국밥|파스타|스테이크|라멘|초밥|고기|빵|커피|아메리카노|라떼|미술|입시|드로잉|디자인|회화|기초|헬스|PT|요가|필라테스|스터디|독서실|증명사진|웨딩|프로필/;

  const TAIL_PARTICLES = '은는이가을를도만와과로서의에까터리랑나란';
  const BOUNDARY_BEFORE = " \t\n([{“\"'·-—/,:；;";
  const BOUNDARY_AFTER = " \t\n.,!?~…)]}”\"'·";
  const COPULA_RE = /^(?:입니다|이에요|예요|이다|이고|이며|이지만|이란|이라는|이라고|이라서|이므로|인데|인지|입니까|인가요|이죠|이네요)/;

  function escRe(s) { return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
  function isHangul(ch) { return ch >= '가' && ch <= '힣'; }
  function allMatches(pat, text) {
    const rx = new RegExp(pat, 'g'); const out = []; let m;
    while ((m = rx.exec(text)) !== null) {
      if (!m[0].length) { rx.lastIndex++; continue; }
      out.push({ start: m.index, end: m.index + m[0].length, text: m[0] });
    }
    return out;
  }
  function overlaps(a, list) { return list.some((s) => a.start < s.end && a.end > s.start); }
  function clauseBounds(text, start, end) {
    let a = start; while (a > 0 && '.!?\n'.indexOf(text[a - 1]) < 0) a--;
    let b = end; while (b < text.length && '.!?\n'.indexOf(text[b]) < 0) b++;
    return [a, b];
  }

  function segmentsOf(text, a, b) {
    const clause = text.slice(a, b); const out = []; let cur = 0; let m;
    const rx = new RegExp(CONCESSION_RE.source, 'g');
    while ((m = rx.exec(clause)) !== null) { out.push([a + cur, a + m.index + m[0].length]); cur = m.index + m[0].length; }
    out.push([a + cur, b]);
    return out;
  }
  function segmentFor(text, start, end) {
    const ab = clauseBounds(text, start, end);
    const segs = segmentsOf(text, ab[0], ab[1]);
    for (let i = 0; i < segs.length; i++) { if (start >= segs[i][0] && end <= segs[i][1]) return segs[i]; }
    return ab;
  }

  function findPreserved(text) {
    const spans = [];
    PRESERVE_PATTERNS.forEach(([label, pat]) => {
      allMatches(pat, text).forEach((m) => spans.push({ start: m.start, end: m.end, label: label, text: m.text }));
    });
    let pos = 0;
    const parts = text.split(CLAUSE_SPLIT_RE);
    parts.forEach((part) => {
      if (part === '.' || part === '!' || part === '?' || part === '\n' || !part.trim()) { pos += part.length; return; }
      const segs = []; let cur = 0; let m;
      const rx = new RegExp(CONCESSION_RE.source, 'g');
      while ((m = rx.exec(part)) !== null) { segs.push([cur, m.index + m[0].length]); cur = m.index + m[0].length; }
      segs.push([cur, part.length]);
      segs.forEach(([sa, sb]) => {
        const seg = part.slice(sa, sb);
        if (seg.trim() && NEG_CLAUSE_RE.test(seg)) {
          const lead = seg.length - seg.replace(/^\s+/, '').length;
          const s = pos + sa + lead;
          const e = pos + sb - (seg.length - seg.replace(/\s+$/, '').length);
          spans.push({ start: s, end: e, label: '부정·조건문', text: text.slice(s, e).trim() });
        }
      });
      pos += part.length;
    });
    spans.sort((x, y) => (x.start - y.start) || (y.end - x.end));
    const merged = [];
    spans.forEach((sp) => {
      if (merged.length && sp.start < merged[merged.length - 1].end) {
        const prev = merged[merged.length - 1];
        if (sp.end > prev.end) { prev.end = sp.end; prev.text = text.slice(prev.start, prev.end); }
        return;
      }
      merged.push({ start: sp.start, end: sp.end, label: sp.label, text: sp.text });
    });
    merged.forEach((sp) => { if (sp.label === '부정·조건문' && sp.text.length > 40) sp.text = sp.text.slice(0, 39).replace(/\s+$/, '') + '…'; });
    return merged;
  }

  function guardReason(text, s, e) {
    if (s > 0 && BOUNDARY_BEFORE.indexOf(text[s - 1]) < 0) return '단어의 일부일 수 있어 원문 보존';
    if (e < text.length && BOUNDARY_AFTER.indexOf(text[e]) < 0) {
      const ch = text[e];
      if (TAIL_PARTICLES.indexOf(ch) >= 0 || isHangul(ch)) return '뒤말과 붙어 있어 원문 보존';
    }
    const restNs = text.slice(e).replace(/^[ \t]+/, '');
    if (!restNs || '.,!?~…)]}”"\'·'.indexOf(restNs[0]) >= 0) return '문장 끝이라 빼면 어색해 원문 보존';
    if (COPULA_RE.test(restNs)) return '서술어와 붙어 있어 원문 보존';
    const seg = segmentFor(text, s, e);
    if (NEG_CLAUSE_RE.test(text.slice(seg[0], seg[1]))) return '부정·조건 문맥이라 원문 보존';
    const ab = clauseBounds(text, s, e);
    const clause = text.slice(ab[0], ab[1]);
    const remain = (clause.slice(0, s - ab[0]) + clause.slice(e - ab[0])).replace(/[\s.,!?~…·\-—:;'"()\[\]]+/g, '');
    if (remain.length < 2) return '빼면 문장이 남지 않아 원문 보존';
    return null;
  }

  function autoCuts(text, preserved) {
    const ok = [], held = [];
    AUTO_CUT.forEach((term) => {
      allMatches(term.pat, text).forEach((m) => {
        const span = { start: m.start, end: m.end, text: m.text, label: term.label };
        if (overlaps(span, preserved)) return;
        const why = guardReason(text, m.start, m.end);
        if (why) held.push(Object.assign({}, span, { note: why }));
        else ok.push(span);
      });
    });
    return { ok: ok, held: held };
  }

  function flagCandidates(text, preserved, autoOk, held) {
    const out = [], seen = [];
    const blocked = preserved.concat(autoOk);
    held.forEach((h) => seen.push(Object.assign({}, h)));
    const terms = RISKY_FLAG_TERMS.map(([l, p]) => [l, p, REWRITE_NOTE]).concat(FLAG_TERMS.map(([l, p]) => [l, p, FLAG_NOTE]));
    terms.forEach(([label, pat, note]) => {
      allMatches(pat, text).forEach((m) => {
        const span = { start: m.start, end: m.end, text: m.text, label: label, note: note };
        if (overlaps(span, blocked)) return;
        if (overlaps(span, out.concat(seen))) return;
        const seg = segmentFor(text, span.start, span.end);
        if (NEG_CLAUSE_RE.test(text.slice(seg[0], seg[1]))) return;
        seen.push(span);
      });
    });
    seen.forEach((x) => out.push(x));
    out.sort((a, b) => (a.start - b.start) || (a.end - b.end));
    out.forEach((x) => { x.display = x.text; });
    return out;
  }

  function spliceOut(text, cuts) {
    if (!cuts.length) return text.trim();
    let res = text;
    cuts.slice().sort((a, b) => a.start - b.start).reverse().forEach((c) => {
      const before = res.slice(0, c.start), after = res.slice(c.end);
      const pre = before.replace(/[ \t]+$/, ''), post = after.replace(/^[ \t]+/, '');
      if (pre.slice(-1) === '\n' || !pre) res = pre + post;
      else if (post) res = pre + ' ' + post;
      else res = pre;
    });
    const lines = res.split('\n').map((ln) => ln.replace(/[ \t]{2,}/g, ' ').trim());
    return lines.join('\n').trim();
  }

  function cleanPunct(s) {
    s = s.replace(/\s+([,.!?])/g, '$1');
    s = s.replace(/([,.!?])\1+/g, '$1');
    s = s.replace(/[,·]\s*(?=[.!?])/g, '');
    s = s.replace(/[ \t]{2,}/g, ' ');
    return s.trim();
  }

  function slotContext(text, ev) {
    if (!ev) return '';
    const i = text.indexOf(ev); if (i < 0) return ev;
    let sa = i; while (sa > 0 && '.!?\n'.indexOf(text[sa - 1]) < 0) sa--;
    let sb = i + ev.length; while (sb < text.length && '.!?\n'.indexOf(text[sb]) < 0) sb++;
    const a = Math.max(sa, i - 10), b = Math.min(sb, i + ev.length + 12);
    let frag = text.slice(a, b).replace(/\n/g, ' ').trim();
    if (frag.length > 36) frag = frag.slice(0, 35).replace(/\s+$/, '') + '…';
    return frag;
  }

  function slotPresence(text) {
    const slots = {};
    let ev = null;
    const aliases = PLACE_ALIASES.slice().sort((a, b) => b.length - a.length);
    for (let i = 0; i < aliases.length; i++) {
      const m = new RegExp('(?:[가-힣]{1,5}(?:시|군|구)\\s)?' + escRe(aliases[i])).exec(text);
      if (m) { ev = m[0].trim(); break; }
    }
    if (ev === null) {
      outer: for (let i = 0; i < PLACE_PATTERNS.length; i++) {
        const ms = allMatches(PLACE_PATTERNS[i], text);
        for (let j = 0; j < ms.length; j++) {
          const tok = ms[j].text.trim();
          const core = tok.replace(/^[0-9\s\-~()\[\]]+/, '').replace(/[0-9\s\-~()\[\]]+$/, '');
          if (PLACE_STOP.indexOf(core) >= 0 || PLACE_STOP.indexOf(tok) >= 0) continue;
          ev = tok; break outer;
        }
      }
    }
    slots.place = { present: ev !== null, evidence: ev || '' };
    [['hours', HOURS_RE], ['price', PRICE_RE], ['menu', MENU_RE], ['reservation', RESV_RE], ['parking', PARK_RE]].forEach(([k, rx]) => {
      const m = rx.exec(text);
      slots[k] = { present: !!m, evidence: m ? m[0].trim() : '' };
    });
    return slots;
  }

  function analyze(inputText) {
    let text = String(inputText || '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');
    const raw = text;
    text = text.trim();
    if (!text) {
      const emptySlots = {}; SLOT_ORDER.forEach((k) => { emptySlots[k] = { present: false, evidence: '', context: '' }; });
      return { input: raw, completed: '', pieces: [], deleted: [], flagged: [], preserved: [], slots: emptySlots, filled: 0, hypeCount: 0, factsCount: 0 };
    }
    const preserved = findPreserved(text);
    const ac = autoCuts(text, preserved);
    const flagged = flagCandidates(text, preserved, ac.ok, ac.held);
    const deleted = ac.ok.slice().sort((a, b) => a.start - b.start);

    const marks = [];
    deleted.forEach((c, i) => marks.push(Object.assign({}, c, { kind: 'cut', no: i + 1 })));
    flagged.forEach((f) => marks.push(Object.assign({}, f, { kind: 'flag' })));
    preserved.forEach((p) => marks.push(Object.assign({}, p, { kind: 'keep' })));
    marks.sort((x, y) => (x.start - y.start) || ((y.end - y.start) - (x.end - x.start)));
    const chosen = []; let last = 0;
    marks.forEach((m) => { if (m.start >= last) { chosen.push(m); last = m.end; } });
    const pieces = []; let cur = 0;
    chosen.forEach((m) => {
      if (m.start > cur) pieces.push({ kind: 'plain', text: text.slice(cur, m.start) });
      const pc = { kind: m.kind, text: text.slice(m.start, m.end), label: m.label || '' };
      if (m.kind === 'cut') pc.no = m.no;
      pieces.push(pc);
      cur = m.end;
    });
    if (cur < text.length) pieces.push({ kind: 'plain', text: text.slice(cur) });

    const completed = cleanPunct(spliceOut(text, deleted));
    const sp = slotPresence(text);
    const slots = {};
    SLOT_ORDER.forEach((k) => { slots[k] = { present: sp[k].present, evidence: sp[k].evidence, context: slotContext(text, sp[k].evidence) }; });
    const filled = SLOT_ORDER.filter((k) => slots[k].present).length;
    return {
      input: raw, completed: completed, pieces: pieces,
      deleted: deleted.map((d) => ({ label: d.label, text: d.text, reason: CUT_REASON })),
      flagged: flagged.map((f) => ({ label: f.label || f.text, text: f.text, note: f.note || FLAG_NOTE })),
      preserved: preserved.map((p) => ({ label: p.label, text: p.text })),
      slots: slots, filled: filled,
      hypeCount: deleted.length + flagged.length, factsCount: preserved.length
    };
  }

  function completedWithSlots(text, slotValues) {
    const res = analyze(text);
    let base = res.completed;
    const add = [];
    SLOT_ORDER.forEach((k) => {
      if (res.slots[k].present) return;
      const v = String((slotValues || {})[k] || '').trim();
      if (v) add.push(SLOTS[k].append + ': ' + v.replace(/\s+/g, ' '));
    });
    if (add.length) base = base.trim() ? (base.replace(/\s+$/, '') + '\n' + add.join(' · ')).trim() : add.join(' · ');
    return base;
  }

  return {
    analyze: analyze, completedWithSlots: completedWithSlots, SLOTS: SLOTS, SLOT_ORDER: SLOT_ORDER,
    FLAG_NOTE: FLAG_NOTE, REWRITE_NOTE: REWRITE_NOTE, CUT_REASON: CUT_REASON
  };
})();
window.V10 = V10;
