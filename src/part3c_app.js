
/* =====================================================================
   App logic
   ===================================================================== */
const $ = (id) => document.getElementById(id);
const RX_BY_KEY = Object.fromEntries(RX.categories.map(c => [c.key, c]));
const INTENT_KO = { best: '추천형', transactional: '가격·조건형', compare: '비교형', choose: '선택형' };
const INTENT_ICON = { best: '추천', transactional: '가격', compare: '비교', choose: '선택' };
const BS_BY_KEY = Object.fromEntries(ANALYSIS.categories.map(c => [c.key, c.blindspot]));
const PM_BY_KEY = Object.fromEntries(ANALYSIS.categories.map(c => [c.key, c.place_match]));
const PLACE_FIELD_LABEL = Object.fromEntries((PLACE.fields || []).map(f => [f.id, f.label]));
const TASKS = [
  { id: 'naver', label: '① 네이버 플레이스 소개글 첫 줄을 ‘복사’ 문구로 바꾸기', short: '① 소개글 바꾸기' },
  { id: 'insta', label: '② 인스타그램·스레드에 초안 올리기', short: '② 인스타 올리기' },
  { id: 'faq',   label: '③ FAQ 3쌍을 플레이스 FAQ 칸에 등록하기', short: '③ FAQ 등록' }
];
const DEFAULT_STATE = { cat: 'services-education-art', target: 'student', strengths: ['custom', 'expert'], dong: '전주 경원동', feature: '입시미술 1:1 소수정예' };
const STATIC_API_BASE = (window.GENRANK_CONFIG && window.GENRANK_CONFIG.apiBase) || '';
function catShort(key) { return CARD_LABEL[key] || (RX_BY_KEY[key] && RX_BY_KEY[key].name_ko) || key; }
function catUrl(key) { const c = RX_BY_KEY[key]; return (c && (c.category_url || c.url)) || ('https://www.genrank.com/ko-kr/c/' + key); }
function bandLabel(score) { return score >= 50 ? '빈틈 넓음 · 먼저 선점' : score >= 35 ? '중간 · 좁은 틈새부터' : '치열 · 세부 조건으로'; }
/* 첫 화면 업종 카드용 짧은 이름 — 모바일 4열 그리드에서 한 줄에 들어가는 길이로 다듬었다 */
const CARD_LABEL = {
  'places-cafes': '카페·베이커리',
  'places-dining': '식당',
  'places-study-cafes': '스터디카페',
  'services-education-art': '미술학원',
  'services-education-english': '영어학원',
  'services-beauty-hair': '미용실',
  'services-beauty-nails': '네일샵',
  'services-beauty-skincare': '에스테틱',
  'services-fitness-gyms': '헬스장',
  'services-fitness-yoga': '요가·필라',
  'services-pets-vets': '동물병원',
  'services-pets-grooming': '반려동물',
  'services-home-cleaning': '청소업체',
  'services-home-remodeling': '인테리어',
  'services-events-photography': '사진스튜디오'
};
const state = { cat: null, target: null, strengths: [], dong: '', feature: '' };
let currentRx = null;
let booted = false;
let debounceTimer = null;
function getDemoState() { const v = new URLSearchParams(location.search).get('demoState'); return (v === 'loading' || v === 'error' || v === 'empty') ? v : null; }

function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
function fill(str, ctx) {
  return String(str).replace(/\{(\w+)\}/g, (m, k) => (Object.prototype.hasOwnProperty.call(ctx, k) ? ctx[k] : m));
}
function hashStr(s) {
  let h = 5381;
  for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) >>> 0;
  return h.toString(36).toUpperCase().padStart(7, '0').slice(-6);
}

/* ---------- data-source status badge · weekly checkup ---------- */
const IS_STATIC_HOST = /\.github\.io$/i.test(location.hostname);
let dataSource = 'snapshot';
const WD_KO = ['일', '월', '화', '수', '목', '금', '토'];
function setStatus(kind, text) {
  const b = $('status-badge');
  if (!b) return;
  b.className = 'status-badge' + (kind === 'live' ? ' live' : kind === 'warn' ? ' warn' : '');
  b.textContent = text;
}
function showWarning(html) {
  const w = $('live-warning');
  if (!w) return;
  w.innerHTML = html; w.hidden = false;
}
function hideWarning() {
  const w = $('live-warning');
  if (w) { w.hidden = true; w.innerHTML = ''; }
}
function kstParts(ts) {
  const d = new Date(ts + 9 * 3600 * 1000);
  return { y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, d: d.getUTCDate(), wd: WD_KO[d.getUTCDay()], hh: d.getUTCHours(), mm: d.getUTCMinutes() };
}
function nextCheckupTs() {
  const base = Date.parse((RX.meta.week_start || '2026-12-20') + 'T00:00:00+09:00');
  // week_start(일) 00:00 KST → +7일 = 다음 측정 주 시작(일) → +1일 09:00 = 월요일 오전 9시 KST
  let weekStart = base + 7 * 86400000;
  const now = Date.now();
  while (weekStart + 86400000 + 9 * 3600000 < now) weekStart += 7 * 86400000;
  return weekStart + 86400000 + 9 * 3600000;
}
function updateWeeklyNext() {
  const t = nextCheckupTs();
  const p = kstParts(t);
  const ws = kstParts(t - 86400000 - 9 * 3600000);
  const dday = Math.ceil((t - Date.now()) / 86400000);
  const el = $('weekly-next');
  if (el) el.innerHTML = `${p.m}월 ${p.d}일 (${p.wd}) 오전 ${p.hh}시 <b id="weekly-dday">· ${dday <= 0 ? 'D-DAY' : 'D-' + dday}</b>`;
  const sub = $('weekly-next-sub');
  if (sub) sub.textContent = `새 측정 주 시작 ${ws.m}월 ${ws.d}일(${ws.wd}) 00:00 KST → 월요일 오전 점검`;
}
function chkDoneCount(sig) {
  let n = 0;
  for (let i = 0; i < 7; i++) if (lsGet(`rx:chk:${sig}:${i}`) === '1') n++;
  return n;
}
function updateWeeklyHistory() {
  const el = $('weekly-history');
  if (!el) return;
  let v = null;
  try { v = JSON.parse(lsGet('rx:lastvisit') || 'null'); } catch (e) { v = null; }
  if (!v || !v.sig) {
    el.innerHTML = '아직 점검 기록이 없어요 — 위 사각지대 레이더의 ‘오늘 할 일 3개’부터 체크해 보세요.';
    return;
  }
  const done = chkDoneCount(v.sig);
  const taskDone = TASKS.filter(t => lsGet(taskKey(v.sig, t.id)) === '1').length;
  const week = esc(v.week || RX.meta.week_start);
  const title = esc(v.title || '내 처방전');
  const tail = done >= 7
    ? '<span class="sub">7일 체크 완주! 새 측정 주가 열리면 새 질문으로 다시 점검해 보세요.</span>'
    : `<span class="sub">오늘 할 일 ${taskDone} / 3 · 남은 체크리스트 ${7 - done}개 — 이어서 지워 보세요.</span>`;
  el.innerHTML = `측정 주 <b>${week}</b> · ${title} — 지난 점검 이후 체크 <b>${done} / 7</b> 완료 · 오늘 할 일 <b>${taskDone} / 3</b>${tail}`;
}
function recordVisit(rx) {
  lsSet('rx:lastvisit', JSON.stringify({ sig: rx.sig, week: rx.week, title: `${rx.D} ${rx.short}`, at: new Date().toISOString() }));
}

let toastTimer = null;
function toast(msg) {
  const t = $('toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 2200);
}

/* ---------- build intake UI ---------- */
function renderCategoryCards() {
  const grid = $('cat-grid');
  grid.innerHTML = RX.categories.map(c => {
    const p = PACKS[c.key];
    if (!p) return '';
    return `<button type="button" class="cat-card" role="radio" aria-checked="false" data-cat="${esc(c.key)}">
      <span class="ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${ICONS[p.icon] || ''}</svg></span>
      <span class="cname">${esc(CARD_LABEL[c.key] || p.short)}</span>
      <span class="cmeta">질문 ${c.active_questions}</span>
    </button>`;
  }).join('');

  grid.addEventListener('click', (e) => {
    const btn = e.target.closest('.cat-card');
    if (!btn) return;
    selectCategory(btn.dataset.cat);
  });
}
function selectCategory(key) {
  if (!PACKS[key] || !RX_BY_KEY[key]) return;
  state.cat = key;
  document.querySelectorAll('.cat-card').forEach(b => b.setAttribute('aria-checked', b.dataset.cat === key ? 'true' : 'false'));
  const f = $('inp-feature');
  const p = PACKS[key];
  f.placeholder = '예: ' + p.defaultFeature;
  const ch = $('cat-hint');
  ch.textContent = `${p.short} · 활성 질문 ${RX_BY_KEY[key].active_questions}개`;
  ch.classList.add('on');
  persistDraft();
  updateIssueState();
  updateIntakeMoreState();
  liveUpdate();
}

function renderTargetChips() {
  const el = $('target-chips');
  el.innerHTML = TARGETS.map(t => `<button type="button" class="chip" role="radio" aria-checked="false" data-target="${t.id}">${esc(t.label)}</button>`).join('');
  el.addEventListener('click', (e) => {
    const btn = e.target.closest('.chip');
    if (!btn) return;
    state.target = btn.dataset.target;
    el.querySelectorAll('.chip').forEach(b => b.setAttribute('aria-checked', b.dataset.target === state.target ? 'true' : 'false'));
    persistDraft();
    updateIssueState();
    updateIntakeMoreState();
    liveUpdate();
  });
}

function renderStrengthChips() {
  const el = $('strength-chips');
  el.innerHTML = STRENGTH_ORDER.map(id => {
    const s = STRENGTHS[id];
    return `<button type="button" class="chip" aria-pressed="false" data-strength="${s.id}"><span class="tick" aria-hidden="true">✓</span>${esc(s.label)}</button>`;
  }).join('');
  el.addEventListener('click', (e) => {
    const btn = e.target.closest('.chip');
    if (!btn) return;
    const id = btn.dataset.strength;
    const i = state.strengths.indexOf(id);
    if (i >= 0) state.strengths.splice(i, 1);
    else if (state.strengths.length < 2) state.strengths.push(id);
    else { toast('강점은 2개까지만 고를 수 있어요. 하나를 먼저 해제해 주세요.'); return; }
    syncStrengthChips();
    persistDraft();
    updateIssueState();
    updateIntakeMoreState();
    liveUpdate();
  });
}
function updateIntakeMoreState() {
  const el = $('intake-more-state');
  if (el) {
    const t = TARGETS.find(x => x.id === state.target);
    const ss = state.strengths.map(id => STRENGTHS[id] && STRENGTHS[id].label).filter(Boolean);
    el.textContent = `${t ? t.label : '고객'} · ${ss.length ? ss.join(' + ') : '강점 미선택'}`;
  }
  const sl = $('intake-summary-label');
  if (sl && state.cat) sl.textContent = `${catShort(state.cat)} · ${($('inp-dong').value || '').trim() || '우리 동네'}`;
}
function syncIntakePanel() {
  const panel = $('intake-panel');
  if (!panel) return;
  const q = new URLSearchParams(location.search).get('cat');
  // 데스크톱(2단)에서는 늘 펼침 · 모바일에서는 결과를 먼저 보여 주려고 접어 둔다 (?cat= 로 들어오면 펼침)
  panel.open = window.innerWidth >= 1040 || !!q;
}
function syncStrengthChips() {
  document.querySelectorAll('#strength-chips .chip').forEach(b => {
    b.setAttribute('aria-pressed', state.strengths.includes(b.dataset.strength) ? 'true' : 'false');
  });
  const n = state.strengths.length;
  const c = $('strength-count');
  c.textContent = `${n} / 2 선택`;
  c.classList.toggle('full', n >= 2);
  c.classList.toggle('on', n > 0 && n < 2);
}

function updateIssueState() {
  const ready = !!(state.cat && state.target && state.strengths.length === 2);
  $('btn-issue').disabled = !ready;
  const h = $('issue-hint');
  h.classList.toggle('ready', ready);
  if (ready) {
    const p = PACKS[state.cat];
    h.textContent = `${p.short} · ${TARGETS.find(t => t.id === state.target).label} · 강점 2개 — 바꾼 조건으로 바로 계산했어요.`;
  } else {
    const miss = [];
    if (!state.cat) miss.push('업종');
    if (!state.target) miss.push('주 고객');
    if (state.strengths.length < 2) miss.push(`강점 ${2 - state.strengths.length}개`);
    h.textContent = `${miss.join(' · ')}를 고르면 강점까지 반영해 다시 계산해요.`;
  }
}

/* ---------- draft persistence ---------- */
const DRAFT_KEY = 'rx:draft';
function persistDraft() {
  lsSet(DRAFT_KEY, JSON.stringify({
    cat: state.cat, target: state.target, strengths: state.strengths.slice(0, 2),
    dong: $('inp-dong').value, feature: $('inp-feature').value
  }));
}
function restoreDraft() {
  let d = null;
  try { d = JSON.parse(lsGet(DRAFT_KEY) || 'null'); } catch (e) {}
  const q = new URLSearchParams(location.search).get('cat');
  if (q && PACKS[q]) state.cat = q;
  if (d && typeof d === 'object') {
    if (!state.cat && d.cat && PACKS[d.cat]) state.cat = d.cat;
    if (d.target && TARGETS.some(t => t.id === d.target)) state.target = d.target;
    if (Array.isArray(d.strengths)) state.strengths = d.strengths.filter((s, i, a) => STRENGTHS[s] && a.indexOf(s) === i).slice(0, 2);
    if (typeof d.dong === 'string' && d.dong) $('inp-dong').value = d.dong.slice(0, 18);
    if (typeof d.feature === 'string' && d.feature) $('inp-feature').value = d.feature.slice(0, 36);
  }
  // 첫 방문 기본값: 미술학원 · 전주 경원동 — 첫 HTML에 미리 렌더링된 사각지대 레이더와 같은 조건
  if (!state.cat) state.cat = DEFAULT_STATE.cat;
  if (!state.target) state.target = DEFAULT_STATE.target;
  if (!state.strengths.length) state.strengths = DEFAULT_STATE.strengths.slice();
  if (!$('inp-dong').value) $('inp-dong').value = DEFAULT_STATE.dong;
  if (!$('inp-feature').value) $('inp-feature').value = DEFAULT_STATE.feature;
  selectCategory(state.cat);
  document.querySelectorAll('#target-chips .chip').forEach(b => b.setAttribute('aria-checked', b.dataset.target === state.target ? 'true' : 'false'));
  syncStrengthChips();
  updateIssueState();
  updateIntakeMoreState();
}

/* ---------- question selection ---------- */
function pickQuestions(cat, targetId, strengthIds) {
  const kws = [];
  (TARGET_KEYWORDS[targetId] || []).forEach(k => kws.push({ k, kind: 'target' }));
  strengthIds.forEach(id => (STRENGTH_KEYWORDS[id] || []).forEach(k => kws.push({ k, kind: 'strength' })));
  const active = cat.questions.filter(q => q.status === 'active');
  // "프랜차이즈·체인·순위" questions are about national brands, less useful for a neighborhood shop;
  // only fall back to them when a category has fewer than 4 other questions.
  const local = active.filter(q => !/프랜차이즈|체인|순위/.test(q.text || ''));
  const pool = local.length >= 4 ? local : active;
  const scored = pool.map(q => {
    let bonus = 0, hits = 0, hitKinds = {};
    const text = q.text || '';
    kws.forEach(({ k, kind }) => {
      if (text.includes(k)) { bonus += 30; hits += 1; hitKinds[kind] = true; }
    });
    if (q.intent === 'best') bonus += 2;
    return { q, total: (q.score || 0) + bonus, hits, hitKinds };
  });
  scored.sort((a, b) => (b.total - a.total) || ((b.q.score || 0) - (a.q.score || 0)));
  const picked = scored.slice(0, 4).sort((a, b) => ((b.q.score || 0) + (b.hits ? 1 : 0)) - ((a.q.score || 0) + (a.hits ? 1 : 0)));
  return { picked, activeCount: active.length };
}

/* ---------- build the prescription ---------- */
function buildPrescription() {
  const cat = RX_BY_KEY[state.cat];
  const p = PACKS[state.cat];
  const rawDong = ($('inp-dong').value || '').trim();
  const D = rawDong || '우리 동네';
  const F = ($('inp-feature').value || '').trim() || p.defaultFeature;
  const T = TARGETS.find(t => t.id === state.target) || TARGETS[0];
  const S = state.strengths.slice(0, 2).map(id => {
    const base = STRENGTHS[id];
    const ov = p.str && p.str[id];
    return { id, label: base.label, long: ov ? ov[0] : base.long, short: ov ? ov[1] : base.short };
  });
  while (S.length < 2) S.push({ id: 'mood', label: STRENGTHS.mood.label, long: STRENGTHS.mood.long, short: STRENGTHS.mood.short });
  const TLine = (p.targets && p.targets[T.id]) || TARGET_LINES[T.id];

  const ctx = {
    D, F, T: T.label, TLine,
    S1: S[0].long, S2: S[1].long, S1s: S[0].short, S2s: S[1].short,
    sigHint: p.sigHint, sigLine: p.sigLine, sigShort: p.sigShort, sigLabel: p.sigLabel,
    infoLine: fill(p.infoLine, { D }), infoShort: fill(p.infoShort, { D }), noun: p.noun, short: p.short,
    selfPhrase: p.selfPhrase, cta: p.cta
  };

  const { picked, activeCount } = pickQuestions(cat, T.id, state.strengths);
  const questions = picked.map(x => ({
    slug: x.q.slug, text: x.q.text, intent: x.q.intent, score: x.q.score, url: x.q.url,
    matched: x.hits > 0, matchedTarget: !!x.hitKinds.target
  }));

  const naver = [
    `${D} ${p.short} — ‘${F}’, 이 한 줄로 기억되는 동네 ${p.noun}입니다.`,
    '',
    `· ${p.sigLabel}: ${p.sigHint} — ${p.sigLine}`,
    `· 편의·강점: ${TLine}. ${S[0].long}. ${S[1].long}.`,
    `· 이용 안내: ${ctx.infoLine}`,
    '',
    `‘${F}’ — ${D}에서 ${p.selfPhrase} 한 문장으로 소개하면 이렇습니다. ${p.cta}.`
  ].join('\n');

  const dcompact = D.replace(/\s+/g, '');
  const tags = ['#' + dcompact, '#' + dcompact + p.tagName].concat(p.tags).join(' ');
  const instaCtx = Object.assign({}, ctx, { infoShort: ctx.infoShort, infoLine: ctx.infoLine });
  const insta = fill(p.insta, instaCtx).trim() + '\n\n' + tags;

  const faq = p.faq.map(([q, a]) => ({ q: fill(q, ctx), a: fill(a, ctx) }));
  const faqText = faq.map((x, i) => `Q${i + 1}. ${x.q}\nA${i + 1}. ${x.a}`).join('\n\n');

  const checklist = [
    `네이버 플레이스 소개 첫 문단을 위 ‘네이버 소개글’로 바꾸고 ${fill(p.checkInfo, ctx)} 내용을 실제 정보로 확인하기`,
    `사진 5장 올리기 — ${fill(p.checkPhoto, ctx)}`,
    '인스타그램·스레드에 위 게시물 초안 올리고 해시태그 붙이기',
    '‘자주 묻는 질문’ 3개를 네이버 플레이스 FAQ 칸(없으면 블로그·홈페이지)에 등록하기',
    `단골 5명에게 ‘${F}’ 이야기가 들어간 리뷰 부탁하기`,
    fill(p.checkDay6, ctx),
    'GenRank에서 이번 주 질문 다시 확인하기 — 질문 원문 페이지 열어보기'
  ];

  const sig = hashStr([state.cat, D, F, T.id, S.map(s => s.id).slice().sort().join('+')].join('|'));
  const now = new Date();
  const yyyy = now.getFullYear();
  const mmdd = String(now.getMonth() + 1).padStart(2, '0') + String(now.getDate()).padStart(2, '0');
  const no = `RX-${yyyy}-${mmdd}-${sig.slice(-4)}`;

  const mapKw = rawDong ? rawDong + ' ' + p.short : p.short;
  const mapUrl = 'https://map.naver.com/p/search/' + encodeURIComponent(mapKw);

  const anCat = ANALYSIS.categories.find(c => c.key === state.cat) || {};
  const bs = anCat.blindspot || { score: 0, rank: 15, local_pct: 0, nonbest_pct: 0, nonbrand_pct: 0, nonbest_n: 0, nonbrand_n: 0, active_questions: activeCount };
  const pm = PM_BY_KEY[state.cat] || { match_rate: 0, matched_questions: 0, unmatched_questions: 0, field_hits: {}, field_hits_pct: {}, covered_fields: [], blind_fields: [], time_cues: 0, best_slot: 'mon0900' };
  const placeEx = (PLACE.categories || {})[state.cat] || {};

  return {
    no, sig, catKey: state.cat, D, F, short: p.short, full: cat.name_ko, noun: p.noun,
    targetLabel: T.label, sLabels: S.map(s => s.label), sLong: S.map(s => s.long), sShort: S.map(s => s.short),
    week: RX.meta.week_start, mv: RX.meta.methodology_version,
    activeCount, totalCount: cat.total_questions,
    questions, leaderNote: p.leaderNote, aiChecks: p.aiChecks.slice(),
    naver, insta, faq, faqText, checklist, catUrl: cat.url, mapKw, mapUrl,
    radar: bs, radarLocalN: anCat.local || 0, radarSlots: anCat.slots || 10,
    match: pm, placeEx, placeUrl: 'https://smartplace.naver.com/'
  };
}

/* ---------- render the prescription ---------- */
function radarHTML(rx) {
  const b = rx.radar || {};
  const t3e = (ANALYSIS.blindspot && ANALYSIS.blindspot.top3_easy) || [];
  const t3c = (ANALYSIS.blindspot && ANALYSIS.blindspot.top3_crowded) || [];
  const fnd = (ANALYSIS.blindspot && ANALYSIS.blindspot.findings) || { active_questions: 128, region_word_questions: 0 };
  const row = (x) => `<li class="${x.key === rx.catKey ? 'cur' : ''}"><a href="${esc(catUrl(x.key))}" target="_blank" rel="noopener">${esc(catShort(x.key))} ↗</a><span class="mono">${Number(x.score).toFixed(1)}</span></li>`;
  const br = (k, w, pct, v) => `<div class="rb-row"><span class="rb-k">${k} <em>×${w}</em></span><span class="rb-bar"><i style="width:${Math.max(0, Math.min(100, Number(pct) || 0))}%"></i></span><span class="rb-v mono">${v}</span></div>`;
  const sc = Number(b.score || 0);
  const anCat = ANALYSIS.categories.find(c => c.key === rx.catKey) || {};
  const bigPct = anCat.big_pct != null ? Number(anCat.big_pct) : Math.max(0, 100 - Number(b.local_pct || 0));
  const q1 = rx.questions && rx.questions[0];
  const q1Html = q1 ? `<p class="radar-q1"><span class="rq-t">1순위 빈 질문</span>“${esc(q1.text)}” <a href="${esc(q1.url)}" target="_blank" rel="noopener">GenRank 원문 ↗</a></p>` : '';
  return `<span class="radar-label">사각지대 지수 <em>Blind-Spot Score</em></span>
    <div class="radar-top">
      <span class="radar-score">${sc.toFixed(1)}<small>/ 100</small></span>
      <span class="radar-rank">15개 업종 중 <b>${b.rank || '—'}위</b> · ${esc(bandLabel(sc))}</span>
    </div>
    ${q1Html}
    <details class="radar-break-wrap" id="radar-break-wrap"${window.innerWidth < 700 ? '' : ' open'}><summary>지수 구성 요소 3가지 · 독점도 ${bigPct.toFixed(1)}% × 지역명 공백률 100%</summary>
    <div class="radar-break">
      ${br('지역·독립 점유율', '0.50', b.local_pct, `${rx.radarLocalN}/${rx.radarSlots} · ${Number(b.local_pct || 0).toFixed(1)}%`)}
      ${br('비추천형 질문', '0.25', b.nonbest_pct, `${b.nonbest_n || 0}/${b.active_questions || rx.activeCount} · ${Number(b.nonbest_pct || 0).toFixed(1)}%`)}
      ${br('비브랜드 질문', '0.25', b.nonbrand_pct, `${b.nonbrand_n || 0}/${b.active_questions || rx.activeCount} · ${Number(b.nonbrand_pct || 0).toFixed(1)}%`)}
    </div>
    <p class="radar-note">AI 추천 슬롯 독점도(전국·대형) <b>${bigPct.toFixed(1)}%</b> → 지역·독립 점유율 <b>${Number(b.local_pct || 0).toFixed(1)}%</b> × 지역명 공백률 <b>${fnd.region_word_questions === 0 ? '100' : (100 - fnd.region_word_questions * 100 / fnd.active_questions).toFixed(1)}%</b>(질문 ${fnd.active_questions}개 중 지역 단어 ${fnd.region_word_questions}개) = 선점 가능 <b>${sc.toFixed(1)}점</b></p></details>
    <details class="radar-more"><summary>먼저 빈틈을 잡기 쉬운 TOP 3 vs 치열한 TOP 3 · 계산식 보기</summary>
      <div class="radar-mini">
        <div class="rm-box easy"><span class="rm-t">먼저 빈틈을 잡기 쉬운 TOP 3</span><ul class="rm-list">${t3e.map(row).join('')}</ul></div>
        <div class="rm-box"><span class="rm-t">치열한 TOP 3</span><ul class="rm-list">${t3c.map(row).join('')}</ul></div>
      </div>
      <p class="radar-formula">계산식: 0.50 × 지역·독립 점유율 + 0.25 × 비추천형 질문 비율 + 0.25 × 비브랜드 질문 비율. 업종 이름을 누르면 GenRank.com 원문 페이지가 열리고, 15개 업종 전체 순위는 아래 ‘사각지대 지수’ 섹션에 있습니다.</p>
    </details>`;
}
function matchHTML(rx) {
  const pm = rx.match || {};
  const ex = rx.placeEx || {};
  const fields = (PLACE.fields || []).map(f => {
    const n = (pm.field_hits && pm.field_hits[f.id]) || 0;
    const p = (pm.field_hits_pct && pm.field_hits_pct[f.id]) || 0;
    return `<div class="mf-row${n ? '' : ' zero'}"><span class="mf-k">${esc(f.label)}</span><span class="mf-bar"><i style="width:${p}%"></i></span><span class="mono">${n}/${rx.activeCount}</span></div>`;
  }).join('');
  const blindLabels = (pm.blind_fields || []).map(id => `<b>${esc(PLACE_FIELD_LABEL[id] || id)}</b>`).join(' · ');
  const slots = PLACE.post_slots || [];
  const best = slots.find(x => x.id === pm.best_slot) || slots[0] || null;
  const bestTxt = best ? `<b>${esc(best.day)} ${esc(best.time)}</b> ${pm.time_cues > 0 ? `(‘주말·야간·24시간’ 시간 단서 질문 ${pm.time_cues}개 → 이 슬롯 먼저)` : '(시간 단서 질문 0개 → 월요일 슬롯 먼저)'}` : '';
  const unmatched = pm.unmatched_questions ? ` 나머지 ${pm.unmatched_questions}개는 프랜차이즈·체인·브랜드 질문이라 동네 가게가 답하기 어려워 뺐습니다.` : '';
  return `<p class="match-rate">AI 사각지대 질문 × 플레이스 필수 항목 매칭률 <b>${Number(pm.match_rate || 0).toFixed(1)}%</b> — 활성 질문 ${rx.activeCount}개 중 ${pm.matched_questions || 0}개가 플레이스 필수 항목으로 바로 답할 수 있는 질문입니다.${unmatched}</p>
    <div class="match-fields">${fields}</div>
    <p class="match-blind">AI 질문이 직접 묻지 않는 항목: ${blindLabels || '없음'} — 질문이 없어도 플레이스에 먼저 채워 두면 AI 답변의 ‘동네 이름’ 단서가 됩니다.</p>
    <p class="match-sub">작성 예시 — 소개글: “${esc(ex.intro_example || '')}” · 영업시간: ${esc(ex.hours_example || '')} · 예약: ${esc(ex.booking_example || '')}</p>
    <p class="match-slots">추천 게시 슬롯: <b>월 09:00</b> 오픈 5분 전 · <b>목 19:00</b> 주말 검색 전${bestTxt ? ` · 이 업종 먼저: ${bestTxt}` : ''}</p>`;
}
function taskKey(sig, id) { return `rx:task:${sig}:${id}`; }
function renderTasks(rx) {
  const el = $('task-list');
  if (!el) return;
  el.innerHTML = TASKS.map(t => {
    const on = lsGet(taskKey(rx.sig, t.id)) === '1';
    return `<button type="button" class="task-btn" data-task="${t.id}" aria-pressed="${on ? 'true' : 'false'}"><span class="task-box" aria-hidden="true">✓</span><span class="task-t"><span class="task-long">${esc(t.label)}</span><span class="task-short">${esc(t.short || t.label)}</span></span></button>`;
  }).join('');
  updateTaskProgress(rx);
}
function updateTaskProgress(rx) {
  let n = 0;
  TASKS.forEach(t => {
    const on = lsGet(taskKey(rx.sig, t.id)) === '1';
    if (on) n++;
    const b = document.querySelector(`#task-list .task-btn[data-task="${t.id}"]`);
    if (b) b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
  const p = $('task-progress');
  if (p) p.textContent = n === 3 ? '3 / 3 완료!' : `${n} / 3`;
}
function markTask(id, on) {
  if (!currentRx) return;
  lsSet(taskKey(currentRx.sig, id), on ? '1' : '0');
  updateTaskProgress(currentRx);
  updateWeeklyHistory();
  if (on && TASKS.every(t => lsGet(taskKey(currentRx.sig, t.id)) === '1')) toast('오늘 할 일 3개 완료! 다음 주 월요일 오전 9시에 새 질문으로 다시 확인해 보세요.');
}

function renderResult(rx, opts) {
  opts = opts || {};
  $('rx-no').textContent = rx.no;
  $('rx-week').textContent = rx.week;
  $('rx-mv').textContent = 'v' + rx.mv;
  $('rx-title').innerHTML = `<span class="rx-l1 rx-dong">${esc(rx.D)}</span><span class="rx-l2">${esc(rx.short)}</span><span class="rx-l3">AI 사각지대 레이더</span>`;
  $('rx-sub').innerHTML = `‘${esc(rx.F)}’ · 주 고객 <b>${esc(rx.targetLabel)}</b> · 강점 <b>${esc(rx.sLabels[0])}</b>, <b>${esc(rx.sLabels[1])}</b> ${opts.live ? '<span class="badge terra" style="margin-left:4px">실시간 갱신</span>' : ''}`;

  const radarEl = $('rx-radar'); if (radarEl) radarEl.innerHTML = radarHTML(rx);
  const matchEl = $('rx-match'); if (matchEl) matchEl.innerHTML = matchHTML(rx);
  renderTasks(rx);
  if ($('rx-place-edit')) $('rx-place-edit').href = rx.placeUrl;
  if ($('rx-place-search')) $('rx-place-search').href = rx.mapUrl;

  const cat = RX_BY_KEY[rx.catKey];
  $('sec1-desc').innerHTML = `GenRank.com이 측정 주 <b class="mono">${esc(rx.week)}</b>에 6대 AI에 실제로 던진 ‘${esc(rx.full)}’ 질문 ${rx.activeCount}개 중, 내 타깃·강점 키워드와 잘 맞는 4개를 골랐어요. <a href="${esc(rx.catUrl)}" target="_blank" rel="noopener" style="color:var(--forest-2);font-weight:600">GenRank.com ‘${esc(rx.full)}’ 페이지 ↗</a>`;

  $('q-list').innerHTML = rx.questions.map((q, i) => {
    const ik = q.intent && INTENT_KO[q.intent] ? INTENT_KO[q.intent] : '일반 질문';
    const cls = q.intent === 'transactional' ? 'badge terra' : 'badge';
    return `<li class="q-item">
      <div class="q-line"><span class="q-no">Q${i + 1}</span><p class="q-text">${esc(q.text)}</p></div>
      <div class="q-meta">
        <span class="${cls}">${esc(ik)}</span>
        <span class="badge plain">질문 영향력 ${q.score == null ? '—' : Number(q.score).toFixed(0)}</span>
        ${q.matched ? `<span class="badge">${q.matchedTarget ? '내 주 고객과 맞는 질문' : '내 강점과 맞는 질문'}</span>` : ''}
        <a class="q-link" href="${esc(q.url)}" target="_blank" rel="noopener">GenRank에서 질문 원문 보기 ↗</a>
      </div>
    </li>`;
  }).join('');

  /* 빈 결과 안내 상태: ① 활성 질문 자체가 0개일 때 ② 조건 키워드와 맞는 질문이 0개일 때 */
  const qEmpty = $('q-match-empty');
  const matchedN = rx.questions.filter(q => q.matched).length;
  if (rx.questions.length === 0) {
    $('q-list').innerHTML = `<li class="empty-state" role="status">
      <b>이 업종에는 지금 표시할 활성 질문이 없어요.</b>
      <p>GenRank.com ‘${esc(rx.full)}’ 업종 페이지에서 최신 질문을 직접 확인하거나, 다른 업종으로 다시 처방받아 보세요.</p>
      <div class="empty-actions">
        <a class="empty-btn" href="${esc(rx.catUrl)}" target="_blank" rel="noopener">GenRank.com ‘${esc(rx.full)}’ 질문 페이지 확인 ↗</a>
        <a class="empty-btn" href="#step-input">다른 업종으로 다시 처방받기</a>
      </div>
    </li>`;
    if (qEmpty) qEmpty.hidden = true;
  } else if (matchedN === 0) {
    if (qEmpty) {
      qEmpty.hidden = false;
      qEmpty.innerHTML = `<b>고른 조건과 단어가 정확히 겹치는 질문은 없었어요.</b><p>대신 ‘${esc(rx.full)}’ 업종의 활성 질문 ${rx.activeCount}개 중 질문 영향력이 큰 순서로 ${rx.questions.length}개를 골랐습니다. 아래 실제 질문을 기준으로 홍보 문구를 만들었어요.</p>`;
    }
  } else if (qEmpty) {
    qEmpty.hidden = true;
  }

  /* 내 동네 실제 검색 결과 확인 — GenRank AI 질문 데이터 ↔ 네이버 지도 실제 동네 경쟁 환경 */
  $('rx-map-link').href = rx.mapUrl;
  $('rx-map-label').textContent = `내 동네 실제 검색 결과 확인 — 네이버 지도에서 ‘${rx.mapKw}’ 검색 ↗`;
  let mapShown = rx.mapUrl;
  try { mapShown = decodeURIComponent(rx.mapUrl).replace('https://', ''); } catch (e) {}
  $('rx-map-url').textContent = mapShown;

  $('leader-note').textContent = rx.leaderNote;
  $('ai-checks').innerHTML = rx.aiChecks.map(h => `<li>${h}</li>`).join('');

  $('copy-naver').textContent = rx.naver;
  $('copy-insta').textContent = rx.insta;
  $('copy-faq').innerHTML = rx.faq.map((x, i) =>
    `<div class="qa"><span class="qq">Q${i + 1}. ${esc(x.q)}</span><span class="aa">A${i + 1}. ${esc(x.a)}</span></div>`).join('');

  // checklist
  const list = $('chk-list');
  list.innerHTML = rx.checklist.map((t, i) => {
    const on = lsGet(`rx:chk:${rx.sig}:${i}`) === '1';
    return `<li><button type="button" class="chk" aria-pressed="${on ? 'true' : 'false'}" data-idx="${i}">
      <span class="box" aria-hidden="true">${CHECK_ICON}</span>
      <span class="chk-text"><span class="chk-day">${i + 1}일차</span>${esc(t)}</span>
    </button></li>`;
  }).join('');
  updateChkProgress();

  $('chk-week').textContent = rx.week;
  $('weekly-week').textContent = rx.week;
  $('rx-source-badge').textContent = opts.live ? '실시간' : '스냅샷';
  recordVisit(rx);
  updateWeeklyHistory();

  $('foot-week').textContent = rx.week;
  $('foot-mv').textContent = 'v' + rx.mv;
  $('foot-qcount').textContent = RX.meta.active_question_count;
  $('about-week').textContent = rx.week;
  const q0 = rx.questions[0];
  $('foot-cat-links').innerHTML = `이번 레이더 원본: <a href="${esc(rx.catUrl)}" target="_blank" rel="noopener">GenRank.com ${esc(rx.full)}</a>` +
    (q0 ? ` · <a href="${esc(q0.url)}" target="_blank" rel="noopener">질문 ‘${esc(q0.text)}’</a>` : '');
}

/* ---------- 즉시 재계산 · 상태 UI 3종 ---------- */
function liveUpdate() {
  if (!booted) return;
  if (!state.cat || !PACKS[state.cat]) return;
  const demo = getDemoState();
  if (demo === 'loading' || demo === 'empty') return;
  if (demo !== 'error') hideWarning();
  const rx = buildPrescription();
  currentRx = rx;
  const res = $('step-result');
  if (res) res.hidden = false;
  renderResult(rx);
  if (demo === 'error') showDemoState('error');
}
function scheduleLiveUpdate() {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(liveUpdate, 180);
}
function showDemoState(kind) {
  const box = $('demo-state');
  const res = $('step-result');
  if (!box) return;
  if (kind === 'loading') {
    box.className = 'demo-state loading';
    box.hidden = false;
    box.innerHTML = `<div class="spinner" aria-hidden="true"></div>
      <span class="ds-title">실시간 API 응답을 기다리는 중입니다 (평균 1~2초)...</span>
      <span class="ds-sub">GenRank.com API v2에서 이번 주 질문과 상위 10곳을 불러오고 있어요. 잠시만 기다려 주세요.</span>`;
    if (res) res.hidden = true;
  } else if (kind === 'error') {
    box.hidden = true; box.innerHTML = '';
    if (res) res.hidden = false;
    setStatus('warn', '스냅샷 폴백');
    showWarning(`<b>실시간 서버 연결 실패 — 최근 검증 스냅샷(${esc(RX.meta.week_start)}, 방법론 v${esc(RX.meta.methodology_version)})으로 자동 전환했습니다.</b> 화면의 사각지대 지수와 복붙 문구는 그대로 사용할 수 있습니다.`);
    const note = $('status-note');
    if (note) note.textContent = '실시간 연결 실패 → 최근 검증 스냅샷 자동 전환';
  } else if (kind === 'empty') {
    box.className = 'demo-state empty';
    box.hidden = false;
    box.innerHTML = `<span class="ds-title">조건에 맞는 업종·질문이 없어요 — 표시할 질문이 0건입니다.</span>
      <span class="ds-sub">검색어나 업종을 찾지 못해 이번 사각지대 레이더를 비웠습니다. ‘초기화’를 누르면 기본값(미술학원 · 전주 경원동)으로 돌아가 바로 다시 계산됩니다.</span>
      <button type="button" class="ds-btn" id="ds-reset">기본값(미술학원 · 전주 경원동)으로 초기화</button>`;
    if (res) res.hidden = true;
    const rb = $('ds-reset');
    if (rb) rb.addEventListener('click', resetDemoState);
  }
}
function resetDemoState() {
  const box = $('demo-state');
  if (box) { box.hidden = true; box.innerHTML = ''; box.className = 'demo-state'; }
  try {
    const u = new URL(location.href);
    u.searchParams.delete('demoState');
    history.replaceState(null, '', u.pathname + u.search + u.hash);
  } catch (e) {}
  hideWarning();
  state.cat = DEFAULT_STATE.cat;
  state.target = DEFAULT_STATE.target;
  state.strengths = DEFAULT_STATE.strengths.slice();
  $('inp-dong').value = DEFAULT_STATE.dong;
  $('inp-feature').value = DEFAULT_STATE.feature;
  document.querySelectorAll('.cat-card').forEach(b => b.setAttribute('aria-checked', b.dataset.cat === state.cat ? 'true' : 'false'));
  document.querySelectorAll('#target-chips .chip').forEach(b => b.setAttribute('aria-checked', b.dataset.target === state.target ? 'true' : 'false'));
  syncStrengthChips();
  updateIssueState();
  updateIntakeMoreState();
  syncIntakePanel();
  const res = $('step-result'); if (res) res.hidden = false;
  const rx = buildPrescription();
  currentRx = rx;
  renderResult(rx);
  setStatus('snapshot', '정적 검증 스냅샷 v' + (RX.meta.methodology_version || '7.2'));
  $('status-note').textContent = '정적 검증 스냅샷 v' + (RX.meta.methodology_version || '7.2') + ' · 실시간 서버 연동 지원';
  toast('기본값(미술학원 · 전주 경원동)으로 초기화했어요');
}

function updateChkProgress() {
  const btns = document.querySelectorAll('#chk-list .chk');
  let n = 0;
  btns.forEach(b => { if (b.getAttribute('aria-pressed') === 'true') n++; });
  $('chk-progress').textContent = n === 7 ? '7 / 7 · 완주!' : `${n} / 7`;
}

/* ---------- issue flow ---------- */
function issue() {
  if (!(state.cat && state.target && state.strengths.length === 2)) return;
  persistDraft();
  const rx = buildPrescription();
  $('busy').hidden = false;
  setTimeout(() => {
    $('busy').hidden = true;
    currentRx = rx;
    renderResult(rx);
    const res = $('step-result');
    if (res) { res.hidden = false; res.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
    const stamp = $('rx-stamp');
    if (stamp) { stamp.classList.remove('stamp-in'); void stamp.offsetWidth; stamp.classList.add('stamp-in'); }
    tryLiveRefresh(rx);
  }, 900);
}

function backToInput() {
  const inp = $('step-input');
  if (inp) inp.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* ---------- 실시간 갱신 · 정적 검증 스냅샷 확인 ----------
   · window.GENRANK_CONFIG.apiBase 가 설정된 서버 배포(Flask app.py)에서만 /api/live-questions/{key} 를 호출한다.
     GitHub Pages 정적 배포에서는 apiBase 가 비어 있어 API 를 부르지 않고(콘솔 404 0건),
     같은 출처의 data/genrank_snapshot.json 을 불러와 최신 검증 스냅샷인지 확인한다.
   · 느린 응답(로딩) · API 오류(스냅샷 자동 전환 배너) · 빈 결과(초기화 버튼) 상태를 화면에 알린다. */
async function tryLiveRefresh(rx) {
  const demo = getDemoState();
  if (demo) return;
  if (STATIC_API_BASE) {
    const loading = $('demo-state');
    if (loading) {
      loading.className = 'demo-state loading';
      loading.hidden = false;
      loading.innerHTML = `<div class="spinner" aria-hidden="true"></div><span class="ds-title">실시간 API 응답을 기다리는 중입니다 (평균 1~2초)...</span><span class="ds-sub">${esc(STATIC_API_BASE)}/api/live-questions/${esc(rx.catKey)} 요청 중</span>`;
    }
    try {
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), 4000);
      let res;
      try {
        res = await fetch(STATIC_API_BASE.replace(/\/$/, '') + '/api/live-questions/' + encodeURIComponent(rx.catKey), { signal: ctrl.signal, cache: 'no-store' });
      } finally { clearTimeout(timer); }
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      if (loading) { loading.hidden = true; loading.innerHTML = ''; }
      if (!data || data.served_as === 'snapshot' || data.served_as === 'stale' || !Array.isArray(data.questions) || !data.questions.length) {
        dataSource = 'snapshot';
        setStatus('warn', '스냅샷 폴백');
        showWarning(`<b>실시간 API를 쓸 수 없어 최근 검증 스냅샷(${esc(RX.meta.week_start)}, 방법론 v${esc(RX.meta.methodology_version)})으로 자동 전환했습니다.</b> 서버에 GenRank API 키가 없거나 일시적으로 응답하지 않았어요. 화면은 그대로 사용할 수 있습니다.`);
        return;
      }
      const cat = RX_BY_KEY[rx.catKey];
      if (Array.isArray(data.questions) && data.questions.length) cat.questions = data.questions;
      if (Array.isArray(data.leaders) && data.leaders.length) cat.leaders = data.leaders;
      if (data.week_start) { cat.week_start = data.week_start; RX.meta.week_start = data.week_start; }
      if (data.methodology_version) RX.meta.methodology_version = data.methodology_version;
      dataSource = 'live';
      setStatus('live', '실시간 API');
      $('status-note').textContent = '서버가 GenRank.com API에서 방금 불러온 데이터입니다';
      hideWarning();
      const rx2 = buildPrescription();
      currentRx = rx2;
      renderResult(rx2, { live: true });
      updateWeeklyNext();
      toast(`실시간 API 데이터(${RX.meta.week_start})로 갱신했어요`);
    } catch (e) {
      if (loading) { loading.hidden = true; loading.innerHTML = ''; }
      dataSource = 'snapshot';
      setStatus('warn', '스냅샷 폴백');
      showWarning(`<b>실시간 서버 연결 실패 — 최근 검증 스냅샷(${esc(RX.meta.week_start)}, 방법론 v${esc(RX.meta.methodology_version)})으로 자동 전환했습니다.</b> 네트워크가 끊겼거나 서버가 응답하지 않았어요. 화면은 그대로 사용할 수 있습니다.`);
      $('status-note').textContent = '실시간 연결 실패 → 최근 검증 스냅샷 자동 전환';
      $('rx-source-badge').textContent = '스냅샷';
    }
    return;
  }
  // 정적 배포: 같은 출처의 스냅샷 파일 확인 (실패해도 내장 스냅샷으로 계속 동작)
  try {
    const res = await fetch('data/genrank_snapshot.json', { cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const snap = await res.json();
    const mv = (snap.meta && snap.meta.methodology_version) || RX.meta.methodology_version;
    const same = snap.meta && snap.meta.week_start === RX.meta.week_start;
    dataSource = 'snapshot';
    setStatus('snapshot', '정적 검증 스냅샷 v' + mv);
    $('status-note').textContent = same
      ? `data/genrank_snapshot.json 확인됨 · ${(snap.categories || []).length || 15}개 업종 · 실시간 서버 연동 지원(apiBase 설정 시)`
      : '내장 스냅샷과 파일 스냅샷의 측정 주가 달라 내장본을 표시합니다';
    $('rx-source-badge').textContent = '스냅샷';
  } catch (e) {
    dataSource = 'snapshot';
    setStatus('warn', '스냅샷 폴백');
    showWarning(`<b>스냅샷 파일(data/genrank_snapshot.json)을 불러오지 못해 내장 스냅샷(${esc(RX.meta.week_start)}, 방법론 v${esc(RX.meta.methodology_version)})으로 표시 중입니다.</b> 화면은 그대로 사용할 수 있습니다.`);
    $('rx-source-badge').textContent = '스냅샷';
  }
}

/* ---------- copy buttons ----------
   Mini-app screens (iOS WKWebView / Android WebView) often block navigator.clipboard,
   so try the synchronous execCommand path first, then the async Clipboard API, and if
   both fail, select the visible text so the user can press-and-hold → 복사. */
function legacyCopy(text) {
  try {
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.top = '0'; ta.style.left = '-9999px'; ta.style.fontSize = '16px';
    document.body.appendChild(ta);
    ta.focus(); ta.select(); ta.setSelectionRange(0, text.length);
    const ok = document.execCommand('copy');
    ta.remove();
    return ok;
  } catch (e) { return false; }
}
function selectNodeText(el) {
  try {
    const sel = window.getSelection(); const range = document.createRange();
    range.selectNodeContents(el); sel.removeAllRanges(); sel.addRange(range);
    return true;
  } catch (e) { return false; }
}
async function copyText(text, btn, srcEl) {
  let ok = legacyCopy(text);
  if (!ok && navigator.clipboard && navigator.clipboard.writeText) {
    try { await navigator.clipboard.writeText(text); ok = true; } catch (e) { ok = false; }
  }
  if (ok) {
    toast('복사됐어요!');
    if (btn) {
      const lab = btn.querySelector('span');
      const old = lab.textContent;
      btn.classList.add('done'); lab.textContent = '복사됨 ✓';
      setTimeout(() => { btn.classList.remove('done'); lab.textContent = old; }, 1700);
    }
  } else {
    if (srcEl) selectNodeText(srcEl);
    toast('문구를 선택했어요. 길게 눌러 ‘복사’를 눌러 주세요.');
  }
}

/* ---------- canvas export (1080 × 1350 PNG) ---------- */
function drawRxCanvas(canvas, rx) {
  const CV = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height, M = 76, CW = W - M * 2;
  const PAPER = '#FAF6EE', FOREST = '#1B4332', INK = '#1E2421', MUTED = '#5B655F', TERRA = '#C85A32', TERRA_INK = '#A2411D';
  const F_SERIF = "'Hahmlet','Nanum Myeongjo','AppleMyungjo',serif";
  const F_SANS = "'Pretendard','Apple SD Gothic Neo','Malgun Gothic',sans-serif";
  const F_MONO = "'JetBrains Mono',ui-monospace,Consolas,monospace";

  CV.fillStyle = PAPER; CV.fillRect(0, 0, W, H);
  // dotted paper grain
  CV.fillStyle = 'rgba(27,67,50,.07)';
  for (let yy = 20; yy < H; yy += 26) for (let xx = 20; xx < W; xx += 26) { CV.beginPath(); CV.arc(xx, yy, 1.1, 0, Math.PI * 2); CV.fill(); }
  CV.strokeStyle = FOREST; CV.lineWidth = 3; CV.strokeRect(34, 34, W - 68, H - 68);
  CV.lineWidth = 1; CV.strokeRect(44, 44, W - 88, H - 88);

  function wrap(text, maxW) {
    const out = []; let line = '';
    for (const ch of String(text)) {
      if (ch === '\n') { out.push(line); line = ''; continue; }
      const test = line + ch;
      if (CV.measureText(test).width > maxW && line) { out.push(line); line = ch; } else line = test;
    }
    if (line) out.push(line);
    return out;
  }
  function block(text, x, y, maxW, font, color, lh, maxLines) {
    CV.font = font; CV.fillStyle = color;
    const lines = wrap(text, maxW);
    const n = Math.min(lines.length, maxLines);
    for (let i = 0; i < n; i++) {
      let t = lines[i];
      if (i === n - 1 && lines.length > maxLines) t = t.slice(0, Math.max(0, t.length - 1)) + '…';
      CV.fillText(t, x, y + i * lh);
    }
    return n;
  }
  function dash(y) {
    CV.save(); CV.strokeStyle = 'rgba(27,67,50,.45)'; CV.lineWidth = 2; CV.setLineDash([7, 7]);
    CV.beginPath(); CV.moveTo(M, y); CV.lineTo(W - M, y); CV.stroke(); CV.restore();
  }
  function sectionHead(no, title, y) {
    CV.beginPath(); CV.arc(M + 16, y - 10, 17, 0, Math.PI * 2); CV.strokeStyle = TERRA; CV.lineWidth = 2.5; CV.stroke();
    CV.fillStyle = TERRA_INK; CV.font = `800 20px ${F_SERIF}`; CV.textAlign = 'center'; CV.textBaseline = 'middle';
    CV.fillText(no, M + 16, y - 9); CV.textAlign = 'left'; CV.textBaseline = 'alphabetic';
    CV.fillStyle = FOREST; CV.font = `800 29px ${F_SERIF}`; CV.fillText(title, M + 44, y);
  }

  // header
  CV.font = `700 21px ${F_MONO}`; CV.fillStyle = TERRA_INK;
  CV.fillText('GENRANK.COM 사각지대 레이더', M, 106);
  CV.font = `800 56px ${F_SERIF}`; CV.fillStyle = FOREST;
  CV.fillText('오픈 5분 전 AI 사각지대 레이더', M, 172);
  CV.font = `700 33px ${F_SANS}`; CV.fillStyle = INK;
  CV.fillText(`${rx.D} · ${rx.short}`, M, 222);
  CV.font = `500 19px ${F_MONO}`; CV.fillStyle = MUTED;
  CV.fillText(`처방번호 ${rx.no}  ·  측정 주 ${rx.week}  ·  방법론 v${rx.mv}`, M, 258);

  // stamp
  CV.save(); CV.translate(W - M - 78, 150); CV.rotate(-13 * Math.PI / 180);
  CV.strokeStyle = TERRA; CV.lineWidth = 5.5; CV.beginPath(); CV.arc(0, 0, 74, 0, Math.PI * 2); CV.stroke();
  CV.lineWidth = 2; CV.beginPath(); CV.arc(0, 0, 63, 0, Math.PI * 2); CV.stroke();
  CV.fillStyle = TERRA_INK; CV.textAlign = 'center'; CV.textBaseline = 'middle';
  CV.font = `800 31px ${F_SERIF}`; CV.fillText('처방', 0, -18); CV.fillText('완료', 0, 16);
  CV.font = `700 11px ${F_MONO}`; CV.fillText('GENRANK.COM', 0, 44);
  CV.restore(); CV.textAlign = 'left'; CV.textBaseline = 'alphabetic';

  dash(286);

  // ① real questions (3)
  sectionHead('1', 'AI가 이 업종을 추천할 때 묻는 실제 질문', 336);
  CV.font = `600 17px ${F_MONO}`; CV.fillStyle = MUTED; CV.textAlign = 'right';
  CV.fillText('출처: GenRank.com', W - M, 336); CV.textAlign = 'left';
  let y = 374;
  rx.questions.slice(0, 3).forEach((q, i) => {
    CV.font = `700 20px ${F_MONO}`; CV.fillStyle = TERRA_INK; CV.fillText('Q' + (i + 1), M, y + 22);
    const n = block(q.text, M + 48, y + 22, CW - 48, `600 24px ${F_SERIF}`, INK, 31, 2);
    y += n * 31 + 12;
  });

  // ② three copy treatments (first lines)
  sectionHead('2', '복붙해서 바로 쓰는 홍보 처방 3종', y + 48);
  y += 82;
  const rows = [
    ['네이버 플레이스 소개글', rx.naver.split('\n')[0], 2],
    ['인스타그램 게시물 · 해시태그', rx.insta.split('\n').slice(0, 3).join(' '), 2],
    ['자주 묻는 질문 1', 'Q. ' + rx.faq[0].q + '  /  A. ' + rx.faq[0].a, 2]
  ];
  rows.forEach(([label, text, ml]) => {
    CV.font = `700 16.5px ${F_MONO}`; CV.fillStyle = TERRA_INK; CV.fillText(label, M, y);
    const n = block(text, M, y + 27, CW, `500 21px ${F_SANS}`, INK, 28, ml);
    y += 27 + n * 28 + 9;
  });

  // ③ 7-day checklist (1 line each)
  sectionHead('3', '오늘부터 1주일 실행 체크리스트', y + 44);
  y += 78;
  rx.checklist.forEach((t, i) => {
    CV.strokeStyle = FOREST; CV.lineWidth = 2; CV.strokeRect(M, y - 15, 15, 15);
    let s = `${i + 1}일차 · ${t}`;
    CV.font = `500 19px ${F_SANS}`; CV.fillStyle = INK;
    while (CV.measureText(s).width > CW - 28 && s.length > 2) s = s.slice(0, -1);
    if (s !== `${i + 1}일차 · ${t}`) s = s.slice(0, -1) + '…';
    CV.fillText(s, M + 26, y);
    y += 27;
  });

  // footer
  dash(H - 122);
  CV.font = `700 18px ${F_MONO}`; CV.fillStyle = FOREST;
  CV.fillText(`출처: GenRank.com  ·  최신 측정 주 ${rx.week}  ·  방법론 v${rx.mv}`, M, H - 88);
  CV.font = `500 15px ${F_SANS}`; CV.fillStyle = MUTED;
  CV.fillText(rx.catUrl.replace('https://', '') + '  —  GenRank.com은 특정 가게를 보증하지 않습니다.', M, H - 62);
}

function saveRxImage() {
  if (!currentRx) return;
  try {
    const canvas = $('rx-canvas');
    drawRxCanvas(canvas, currentRx);
    const a = document.createElement('a');
    a.href = canvas.toDataURL('image/png');
    a.download = `AI-사각지대-레이더-${currentRx.D.replace(/\s+/g, '')}-${currentRx.short}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    toast('사각지대 카드 이미지를 저장했어요 (1080×1350 PNG)');
  } catch (e) {
    toast('이미지를 만들지 못했어요. 다시 한 번 눌러 주세요.');
  }
}

/* ---------- about modal ---------- */
let lastFocus = null;
function openAbout() {
  lastFocus = document.activeElement;
  $('about-modal').hidden = false;
  $('btn-about-close').focus();
}
function closeAbout() {
  $('about-modal').hidden = true;
  if (lastFocus && lastFocus.focus) lastFocus.focus();
}

/* ---------- data index: 질문 검색 · 필터 + 0건 빈 결과 안내 ---------- */
function initIndexSearch() {
  const inp = $('idx-q');
  if (!inp) return;
  const reset = $('idx-q-reset');
  const empty = $('idx-empty');
  const emptyQ = $('idx-empty-q');
  const emptyReset = $('idx-empty-reset');
  const count = $('idx-q-count');
  const cats = Array.from(document.querySelectorAll('#idx-acc .idx-cat'));
  const total = document.querySelectorAll('#idx-acc .idx-q').length;
  function apply() {
    const raw = (inp.value || '').trim();
    const q = raw.toLowerCase();
    let shown = 0;
    cats.forEach(cat => {
      const items = Array.from(cat.querySelectorAll('.idx-q'));
      let n = 0;
      items.forEach(a => {
        const hay = (a.textContent || '').toLowerCase();
        const ok = !q || hay.indexOf(q) >= 0;
        a.parentElement.hidden = !ok;
        if (ok) n++;
      });
      cat.hidden = n === 0;
      if (q && n > 0) cat.open = true;
      if (!q) cat.open = false;
      shown += n;
    });
    if (count) count.textContent = q ? `${shown} / ${total}개 질문` : `질문 ${total}개`;
    if (emptyQ) emptyQ.textContent = raw;
    if (empty) empty.hidden = !(q && shown === 0);
  }
  inp.addEventListener('input', apply);
  const clear = () => { inp.value = ''; apply(); inp.focus(); };
  if (reset) reset.addEventListener('click', clear);
  if (emptyReset) emptyReset.addEventListener('click', clear);
  apply();
}

/* ---------- events & boot ---------- */
document.addEventListener('DOMContentLoaded', () => {
  // footer / about static counts
  $('foot-week').textContent = RX.meta.week_start || '—';
  $('foot-mv').textContent = 'v' + (RX.meta.methodology_version || '—');
  $('foot-qcount').textContent = RX.meta.active_question_count;
  $('about-week').textContent = RX.meta.week_start || '—';
  const ac = $('about-counts');
  if (ac) ac.textContent = `동네 자영업 관련 한국어 카테고리 ${RX.meta.category_count}개에서 활성 질문 ${RX.meta.active_question_count}개와 상위 10곳 150슬롯을 분석했어요. (스냅샷 수집 ${String(RX.meta.generated_at || '').slice(0, 10)} · API v2 · 방법론 v${RX.meta.methodology_version})`;

  // 상태 배지 · 주간 점검표 초기화
  $('weekly-week').textContent = RX.meta.week_start || '—';
  $('status-week').textContent = RX.meta.week_start || '—';
  $('status-mv').textContent = 'v' + (RX.meta.methodology_version || '—');
  setStatus('snapshot', '정적 검증 스냅샷 v' + (RX.meta.methodology_version || '7.2'));
  $('status-note').textContent = '정적 검증 스냅샷 v' + (RX.meta.methodology_version || '7.2') + ' · 실시간 서버 연동 지원';
  updateWeeklyNext();
  updateWeeklyHistory();
  window.addEventListener('offline', () => {
    setStatus('warn', '오프라인 · 스냅샷');
    showWarning(`<b>오프라인 상태입니다.</b> 내장 스냅샷(측정 주 ${esc(RX.meta.week_start)})으로 화면을 계속 사용할 수 있어요.`);
  });
  window.addEventListener('online', () => {
    hideWarning();
    setStatus('snapshot', '정적 검증 스냅샷 v' + (RX.meta.methodology_version || '7.2'));
    $('status-note').textContent = '온라인 — 정적 검증 스냅샷 v' + (RX.meta.methodology_version || '7.2') + ' · 실시간 서버 연동 지원';
  });
  setInterval(updateWeeklyNext, 10 * 60 * 1000);

  renderCategoryCards();
  renderTargetChips();
  renderStrengthChips();
  restoreDraft();
  syncIntakePanel();
  window.addEventListener('resize', () => { const panel = $('intake-panel'); if (window.innerWidth >= 1040 && panel && !panel.open) panel.open = true; });
  initIndexSearch();

  $('inp-dong').addEventListener('input', () => { persistDraft(); updateIntakeMoreState(); scheduleLiveUpdate(); });
  $('inp-feature').addEventListener('input', () => { persistDraft(); scheduleLiveUpdate(); });
  $('inp-feature').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); liveUpdate(); } });

  const cmb = $('copy-more-btn');
  if (cmb) cmb.addEventListener('click', () => {
    const card = $('copy-first'); if (!card) return;
    const on = !card.classList.contains('expanded');
    card.classList.toggle('expanded', on);
    cmb.setAttribute('aria-expanded', on ? 'true' : 'false');
    cmb.textContent = on ? '접기 ▴' : '전체 문구 펼치기 ▾';
  });

  $('btn-issue').addEventListener('click', issue);
  $('btn-again').addEventListener('click', backToInput);
  $('btn-save-img').addEventListener('click', saveRxImage);

  document.querySelectorAll('.btn-copy').forEach(btn => {
    btn.addEventListener('click', () => {
      if (!currentRx) return;
      const which = btn.dataset.copy;
      const text = which === 'naver' ? currentRx.naver : which === 'insta' ? currentRx.insta : currentRx.faqText;
      const srcEl = which === 'naver' ? $('copy-naver') : which === 'insta' ? $('copy-insta') : $('copy-faq');
      Promise.resolve(copyText(text, btn, srcEl)).then(() => {
        if (btn.classList.contains('done')) markTask(which, true);
      });
    });
  });

  // 오늘 할 일 3개: 버튼 자체를 토글 (localStorage 저장 — 다음 주 월요일 오전 9시에 이어서 확인)
  const taskList = $('task-list');
  if (taskList) {
    taskList.addEventListener('click', (e) => {
      const btn = e.target.closest('.task-btn');
      if (!btn || !currentRx) return;
      const on = btn.getAttribute('aria-pressed') !== 'true';
      markTask(btn.dataset.task, on);
      if (on) toast('오늘 할 일 체크! 이 기기에 저장했어요.');
    });
  }

  $('chk-list').addEventListener('click', (e) => {
    const btn = e.target.closest('.chk');
    if (!btn || !currentRx) return;
    const i = Number(btn.dataset.idx);
    const on = btn.getAttribute('aria-pressed') !== 'true';
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    lsSet(`rx:chk:${currentRx.sig}:${i}`, on ? '1' : '0');
    updateChkProgress();
    updateWeeklyHistory();
    if (on && document.querySelectorAll('#chk-list .chk[aria-pressed="true"]').length === 7) toast('7일 체크 완주! 이제 GenRank에서 이번 주 질문을 다시 확인해 보세요.');
  });

  $('btn-about').addEventListener('click', openAbout);
  $('btn-about-close').addEventListener('click', closeAbout);
  $('about-modal').addEventListener('click', (e) => { if (e.target === $('about-modal')) closeAbout(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('about-modal').hidden) closeAbout(); });

  // 첫 화면: 기본값(미술학원 · 전주 경원동)으로 계산된 사각지대 레이더를 즉시 렌더링
  booted = true;
  const demo = getDemoState();
  let rx0 = null;
  try { rx0 = buildPrescription(); } catch (e) { rx0 = null; }
  if (rx0) { currentRx = rx0; renderResult(rx0); }
  if (demo) showDemoState(demo);
  if (rx0 && !demo) tryLiveRefresh(rx0);
});
</script>
</body>
</html>
