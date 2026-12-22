
/* =====================================================================
   App logic
   ===================================================================== */
const $ = (id) => document.getElementById(id);
const RX_BY_KEY = Object.fromEntries(RX.categories.map(c => [c.key, c]));
const INTENT_KO = { best: '추천형', transactional: '가격·조건형', compare: '비교형', choose: '선택형' };
const INTENT_ICON = { best: '추천', transactional: '가격', compare: '비교', choose: '선택' };
/* 첫 화면 업종 카드용 짧은 이름 — 모바일 4열 그리드에서 한 줄에 들어가는 길이로 다듬었다 */
const CARD_LABEL = {
  'places-cafes': '카페·베이커리',
  'places-dining': '식당',
  'places-study-cafes': '스터디카페',
  'services-education-art': '미술학원',
  'services-education-english': '영어학원',
  'services-beauty-hair': '미용실',
  'services-beauty-nails': '네일샵',
  'services-beauty-skincare': '에스테틱·피부',
  'services-fitness-gyms': '헬스장',
  'services-fitness-yoga': '요가·필라테스',
  'services-pets-vets': '동물병원',
  'services-pets-grooming': '반려동물 미용',
  'services-home-cleaning': '청소업체',
  'services-home-remodeling': '인테리어',
  'services-events-photography': '사진 스튜디오'
};
const state = { cat: null, target: null, strengths: [], dong: '', feature: '' };
let currentRx = null;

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
    el.innerHTML = '아직 점검 기록이 없어요 — 첫 처방전을 받고 체크리스트를 시작해 보세요.';
    return;
  }
  const done = chkDoneCount(v.sig);
  const week = esc(v.week || RX.meta.week_start);
  const title = esc(v.title || '내 처방전');
  const tail = done >= 7
    ? '<span class="sub">7일 처방 완주! 새 측정 주가 열리면 새 질문으로 다시 점검해 보세요.</span>'
    : `<span class="sub">남은 ${7 - done}개 — 체크리스트에서 이어서 지워 보세요.</span>`;
  el.innerHTML = `측정 주 <b>${week}</b> · ${title} — 지난 점검 이후 체크 <b>${done} / 7</b> 완료${tail}`;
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
  });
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
    h.textContent = `${p.short} · ${TARGETS.find(t => t.id === state.target).label} · 강점 2개 — 처방전을 발급할 수 있어요.`;
  } else {
    const miss = [];
    if (!state.cat) miss.push('업종');
    if (!state.target) miss.push('주 고객');
    if (state.strengths.length < 2) miss.push(`강점 ${2 - state.strengths.length}개`);
    h.textContent = `${miss.join(' · ')}를 고르면 발급 버튼이 열려요.`;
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
    if (typeof d.dong === 'string') $('inp-dong').value = d.dong.slice(0, 18);
    if (typeof d.feature === 'string') $('inp-feature').value = d.feature.slice(0, 36);
  }
  if (state.cat) {
    state.cat = state.cat;
    selectCategory(state.cat);
  }
  if (state.target) {
    document.querySelectorAll('#target-chips .chip').forEach(b => b.setAttribute('aria-checked', b.dataset.target === state.target ? 'true' : 'false'));
  }
  syncStrengthChips();
  updateIssueState();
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

  return {
    no, sig, catKey: state.cat, D, F, short: p.short, full: cat.name_ko, noun: p.noun,
    targetLabel: T.label, sLabels: S.map(s => s.label), sLong: S.map(s => s.long), sShort: S.map(s => s.short),
    week: RX.meta.week_start, mv: RX.meta.methodology_version,
    activeCount, totalCount: cat.total_questions,
    questions, leaderNote: p.leaderNote, aiChecks: p.aiChecks.slice(),
    naver, insta, faq, faqText, checklist, catUrl: cat.url, mapKw, mapUrl
  };
}

/* ---------- render the prescription ---------- */
function renderResult(rx, opts) {
  opts = opts || {};
  $('rx-no').textContent = rx.no;
  $('rx-week').textContent = rx.week;
  $('rx-mv').textContent = 'v' + rx.mv;
  $('rx-title').innerHTML = `<span class="rx-l1 rx-dong">${esc(rx.D)}</span><span class="rx-l2">${esc(rx.short)}</span><span class="rx-l3">AI 입소문 처방전</span>`;
  $('rx-sub').innerHTML = `‘${esc(rx.F)}’ · 주 고객 <b>${esc(rx.targetLabel)}</b> · 강점 <b>${esc(rx.sLabels[0])}</b>, <b>${esc(rx.sLabels[1])}</b> ${opts.live ? '<span class="badge terra" style="margin-left:4px">실시간 갱신</span>' : ''}`;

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
  $('foot-cat-links').innerHTML = `이번 처방 원본: <a href="${esc(rx.catUrl)}" target="_blank" rel="noopener">GenRank.com ${esc(rx.full)}</a>` +
    (q0 ? ` · <a href="${esc(q0.url)}" target="_blank" rel="noopener">질문 ‘${esc(q0.text)}’</a>` : '');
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
    $('step-input').hidden = true;
    $('step-result').hidden = false;
    window.scrollTo(0, 0);
    const stamp = $('rx-stamp');
    stamp.classList.remove('stamp-in');
    void stamp.offsetWidth;
    stamp.classList.add('stamp-in');
    tryLiveRefresh(rx);
  }, 900);
}

function backToInput() {
  $('step-result').hidden = true;
  $('step-input').hidden = false;
  $('step-input').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* ---------- live refresh (서버 버전에서만; GitHub Pages 정적 배포는 호출하지 않음) ----------
   GitHub Pages 에는 /api/live-questions/{key} 경로가 없어 404 콘솔 오류가 나므로,
   *.github.io 호스트에서는 요청 자체를 건너뛰고 항상 스냅샷 배지를 유지한다. */
async function tryLiveRefresh(rx) {
  if (IS_STATIC_HOST) {
    dataSource = 'snapshot';
    setStatus('snapshot', '스냅샷 기준');
    $('status-note').textContent = 'GitHub Pages 정적 배포 — 내장 스냅샷으로 즉시 열림';
    $('rx-source-badge').textContent = '스냅샷';
    return;
  }
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 2500);
    let res;
    try {
      res = await fetch('api/live-questions/' + encodeURIComponent(rx.catKey), { signal: ctrl.signal, cache: 'no-store' });
    } finally { clearTimeout(timer); }
    if (res.status === 404) {
      // 서버 경로가 없는 정적 호스팅: 조용히 스냅샷 유지
      dataSource = 'snapshot';
      setStatus('snapshot', '스냅샷 기준');
      $('status-note').textContent = '정적 배포 — 내장 스냅샷으로 즉시 열림';
      return;
    }
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const data = await res.json();
    if (!data || data.served_as === 'snapshot' || data.served_as === 'stale' || !Array.isArray(data.questions) || !data.questions.length) {
      dataSource = 'snapshot';
      setStatus('warn', '스냅샷 폴백');
      showWarning(`<b>실시간 갱신을 쓸 수 없어 ${esc(RX.meta.week_start)} 스냅샷으로 표시 중입니다.</b> 서버에 GenRank API 키가 설정되지 않았거나 일시적으로 응답하지 않았어요. 화면은 그대로 사용할 수 있습니다.`);
      return;
    }
    if (data.week_start === RX.meta.week_start && data.served_as === 'live' && data.cached_same_week) {
      dataSource = 'live';
      setStatus('live', '실시간 갱신');
      $('status-note').textContent = '서버가 같은 측정 주의 최신 데이터를 확인했습니다';
      hideWarning();
      return;
    }
    const cat = RX_BY_KEY[rx.catKey];
    cat.questions = data.questions;
    if (Array.isArray(data.leaders) && data.leaders.length) cat.leaders = data.leaders;
    if (data.week_start) { cat.week_start = data.week_start; RX.meta.week_start = data.week_start; }
    if (data.methodology_version) RX.meta.methodology_version = data.methodology_version;
    dataSource = 'live';
    setStatus('live', '실시간 갱신');
    $('status-note').textContent = '서버가 GenRank.com API에서 방금 불러온 데이터입니다';
    hideWarning();
    const rx2 = buildPrescription();
    currentRx = rx2;
    renderResult(rx2, { live: true });
    updateWeeklyNext();
    toast(`최신 측정 주(${RX.meta.week_start}) 데이터로 갱신했어요`);
  } catch (e) {
    // 네트워크 실패 → 친절한 경고 + 스냅샷 폴백 설명 (화면은 계속 동작)
    dataSource = 'snapshot';
    setStatus('warn', '스냅샷 폴백');
    showWarning(`<b>실시간 서버에 연결하지 못해 ${esc(RX.meta.week_start)} 스냅샷으로 표시 중입니다.</b> 네트워크가 끊겼거나 서버가 응답하지 않았어요. 내장 스냅샷으로 처방전을 계속 사용할 수 있습니다.`);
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
  CV.fillText('GENRANK.COM 실제 질문 처방전', M, 106);
  CV.font = `800 56px ${F_SERIF}`; CV.fillStyle = FOREST;
  CV.fillText('동네 사장님 AI 입소문 처방전', M, 172);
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
    a.download = `AI-입소문-처방전-${currentRx.D.replace(/\s+/g, '')}-${currentRx.short}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    toast('처방전 이미지를 저장했어요 (1080×1350 PNG)');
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
  $('about-counts').textContent = `동네 자영업 관련 한국어 카테고리 ${RX.meta.category_count}개에서 활성 질문 ${RX.meta.active_question_count}개와 상위 10곳 150슬롯을 분석했어요. (스냅샷 수집 ${String(RX.meta.generated_at || '').slice(0, 10)} · API v2 · 방법론 v${RX.meta.methodology_version})`;

  // 상태 배지 · 주간 점검표 초기화
  $('weekly-week').textContent = RX.meta.week_start || '—';
  $('status-week').textContent = RX.meta.week_start || '—';
  $('status-mv').textContent = 'v' + (RX.meta.methodology_version || '—');
  setStatus('snapshot', '스냅샷 기준');
  $('status-note').textContent = IS_STATIC_HOST ? 'GitHub Pages 정적 배포 — 내장 스냅샷으로 즉시 열림' : '내장 스냅샷으로 즉시 열림 · 서버 연결 시 실시간 갱신';
  updateWeeklyNext();
  updateWeeklyHistory();
  window.addEventListener('offline', () => {
    setStatus('warn', '오프라인 · 스냅샷');
    showWarning(`<b>오프라인 상태입니다.</b> 내장 스냅샷(측정 주 ${esc(RX.meta.week_start)})으로 화면을 계속 사용할 수 있어요.`);
  });
  window.addEventListener('online', () => {
    hideWarning();
    setStatus('snapshot', '스냅샷 기준');
    $('status-note').textContent = IS_STATIC_HOST ? 'GitHub Pages 정적 배포 — 내장 스냅샷으로 즉시 열림' : '온라인 — 처방전을 발급하면 최신 주로 갱신을 시도합니다';
  });
  setInterval(updateWeeklyNext, 10 * 60 * 1000);

  renderCategoryCards();
  renderTargetChips();
  renderStrengthChips();
  restoreDraft();
  initIndexSearch();

  $('inp-dong').addEventListener('input', persistDraft);
  $('inp-feature').addEventListener('input', persistDraft);
  $('inp-feature').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); if (!$('btn-issue').disabled) issue(); } });

  $('btn-issue').addEventListener('click', issue);
  $('btn-again').addEventListener('click', backToInput);
  $('btn-save-img').addEventListener('click', saveRxImage);

  document.querySelectorAll('.btn-copy').forEach(btn => {
    btn.addEventListener('click', () => {
      if (!currentRx) return;
      const which = btn.dataset.copy;
      const text = which === 'naver' ? currentRx.naver : which === 'insta' ? currentRx.insta : currentRx.faqText;
      const srcEl = which === 'naver' ? $('copy-naver') : which === 'insta' ? $('copy-insta') : $('copy-faq');
      copyText(text, btn, srcEl);
    });
  });

  $('chk-list').addEventListener('click', (e) => {
    const btn = e.target.closest('.chk');
    if (!btn || !currentRx) return;
    const i = Number(btn.dataset.idx);
    const on = btn.getAttribute('aria-pressed') !== 'true';
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    lsSet(`rx:chk:${currentRx.sig}:${i}`, on ? '1' : '0');
    updateChkProgress();
    updateWeeklyHistory();
    if (on && document.querySelectorAll('#chk-list .chk[aria-pressed="true"]').length === 7) toast('7일 처방 완주! 이제 GenRank에서 이번 주 질문을 다시 확인해 보세요.');
  });

  $('btn-about').addEventListener('click', openAbout);
  $('btn-about-close').addEventListener('click', closeAbout);
  $('about-modal').addEventListener('click', (e) => { if (e.target === $('about-modal')) closeAbout(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('about-modal').hidden) closeAbout(); });
});
</script>
</body>
</html>
