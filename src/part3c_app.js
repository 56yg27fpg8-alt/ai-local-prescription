
/* =====================================================================
   「소개글 가위질」 v10 app
   · 한 줄의 차이 — GenRank 질문 128개 × AI 답변 768편에서 새로 충족되는
     실제 질문이 가장 많은 한 줄을 계산 (V10_DATA.categories[].questions[].need/ev)
   · 어디에 올릴까 — citations[] 실측 출처 격차 (블로그 vs 플레이스·지도)
   · 공휴일 외부 데이터 — Nager.Date 실시간 + 검증 저장본, D-Day, .ics
   · localStorage 저장·비교, 로딩 스켈레톤·오류 재시도·빈 결과 상태
   ===================================================================== */
const $ = (id) => document.getElementById(id);
const DATA = V10_DATA;
const META = DATA.meta;
const INDUSTRIES = DATA.industries || [];
const CATS = DATA.categories || [];
const DIMS = META.dimensions || [];
const DEFAULT_TEXT = META.default_text || '';
const IS_STATIC_HOST = /\.github\.io$/i.test(location.hostname);
const API_BASE = (window.GENRANK_CONFIG && window.GENRANK_CONFIG.apiBase) || '';
const HIST_KEY = 'v10:checks';
const NAGER = 'https://date.nager.at/api/v3/PublicHolidays/';

const state = {
  text: '', sample: null, lastRes: null, slotSig: '', cat: 'places-dining', rec: null,
  slots: Object.fromEntries(DIMS.map((d) => [d.key, ''])),
  demo: null, demoBackup: null,
  holidays: (DATA.holidays_fallback || []).slice(), holidayLive: false, holidayTried: false,
  history: [], liveData: 'snapshot'
};

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
let toastTimer = null;
function toast(msg) {
  const el = $('toast'); if (!el) return;
  el.textContent = msg; el.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 3200);
}
function getDemoState() {
  const v = new URLSearchParams(location.search).get('demoState');
  return (v === 'loading' || v === 'error' || v === 'empty') ? v : null;
}
function kstNow() { return new Date(Date.now() + 9 * 3600 * 1000); }
function ymd(d) { return d.toISOString().slice(0, 10); }
function kstToday() { return ymd(kstNow()); }
function setStatusNote(txt) { const el = $('status-note'); if (el) el.textContent = txt; }
function inputEl() { return $('bio-input'); }
function currentText() { const el = inputEl(); return el ? el.value : ''; }
function catByKey(k) { return CATS.find((c) => c.key === k) || CATS[0]; }
function catShort(k) { const c = CATS.find((x) => x.key === k); return c ? c.short : (k || '업종'); }
function dimLabel(k) { return (V10.SLOTS[k] && V10.SLOTS[k].label) || k; }
function slotVal(k) { return String(state.slots[k] || '').trim(); }
function dimCovered(res, k) { return !!(res.slots[k] && res.slots[k].present) || !!slotVal(k); }
function coveredMap(res) { const m = {}; V10.SLOT_ORDER.forEach((k) => { m[k] = dimCovered(res, k); }); return m; }
function coveredCount(res) { return V10.SLOT_ORDER.filter((k) => dimCovered(res, k)).length; }
function coveredList(res) { return V10.SLOT_ORDER.filter((k) => dimCovered(res, k)); }
function completedNow() { return V10.completedWithSlots(currentText(), state.slots); }
function fmtShortDate(dateStr) {
  const d = new Date(dateStr + 'T00:00:00Z');
  const wd = ['일', '월', '화', '수', '목', '금', '토'][d.getUTCDay()];
  return `${d.getUTCMonth() + 1}/${d.getUTCDate()}(${wd})`;
}
function fmtMd(dateStr) {
  const d = new Date(dateStr + 'T00:00:00Z');
  return `${d.getUTCMonth() + 1}/${d.getUTCDate()}`;
}
function fmtAt(iso) {
  try {
    const d = new Date(new Date(iso).getTime() + 9 * 3600 * 1000);
    const mm = String(d.getUTCMonth() + 1).padStart(2, '0');
    const dd = String(d.getUTCDate()).padStart(2, '0');
    const hh = String(d.getUTCHours()).padStart(2, '0');
    const mi = String(d.getUTCMinutes()).padStart(2, '0');
    return `${mm}/${dd} ${hh}:${mi}`;
  } catch (e) { return '저장본'; }
}

/* =====================================================================
   한 줄의 차이 — 실제 GenRank 질문·AI 답변 근거로 계산
   ===================================================================== */
function computeRec(res) {
  const cat = catByKey(state.cat);
  if (!cat) return null;
  const cov = coveredMap(res);
  const qs = cat.questions || [];
  const isSat = (q, c) => (q.need || []).every((k) => c[k]);
  const before = qs.filter((q) => isSat(q, cov)).length;
  const missing = V10.SLOT_ORDER.filter((k) => !cov[k]);
  const order = (k) => V10.SLOT_ORDER.indexOf(k);
  const rows = missing.map((k) => {
    const cov2 = Object.assign({}, cov, { [k]: true });
    const newly = qs.filter((q) => !isSat(q, cov) && isSat(q, cov2));
    const withEv = newly.filter((q) => q.ev && q.ev[k]);
    const evSrc = withEv.length ? withEv : qs.filter((q) => q.ev && q.ev[k]);
    const ev = evSrc.slice(0, 3).map((q) => Object.assign({ q: q.text, url: q.url }, q.ev[k]));
    return {
      key: k, label: dimLabel(k), append: V10.SLOTS[k].append,
      newly: newly.length, total: qs.length, ev: ev,
      qlinks: newly.slice(0, 4).map((q) => ({ t: q.text, u: q.url }))
    };
  }).sort((a, b) => (b.newly - a.newly) || (order(a.key) - order(b.key)));
  return { cat: cat, cov: cov, before: before, total: qs.length, missing: missing, rows: rows, allCovered: missing.length === 0 };
}

function evListHTML(row, label) {
  let html = `<div class="rec-evidence"><span class="rec-ev-label">${esc(label)}</span>`;
  if (row.ev && row.ev.length) {
    html += '<ul class="rec-ev-list">' + row.ev.map((e) => {
      const qt = e.q.length > 30 ? e.q.slice(0, 29).replace(/\s+$/, '') + '…' : e.q;
      return `<li><a class="rec-ev-q" href="${esc(e.url)}" target="_blank" rel="noopener">“${esc(qt)}” ↗</a>`
        + `<q>${esc(e.x)}</q><span class="rec-ev-model">${esc(e.m)} · AI 답변 6편 중 ${e.a}편 언급</span></li>`;
    }).join('') + '</ul>';
  } else if (row.qlinks && row.qlinks.length) {
    html += '<ul class="rec-ev-list">' + row.qlinks.slice(0, 2).map((q) =>
      `<li><a class="rec-ev-q" href="${esc(q.u)}" target="_blank" rel="noopener">“${esc(q.t)}” ↗</a></li>`).join('') + '</ul>';
  } else {
    html += '<p class="rec-ev-empty">이 항목을 언급한 AI 답변이 선택 업종 질문에 없습니다 — 우선순위가 낮습니다.</p>';
  }
  return html + '</div>';
}

function recHeroHTML(rec) {
  if (!rec) return '<div class="rec-empty">업종 데이터를 불러오지 못했습니다.</div>';
  if (rec.allCovered) {
    return `<div class="rec-done">6개 항목을 모두 담았습니다 — <b>${esc(rec.cat.short)} 질문 ${rec.before}/${rec.total}개</b>가 필요한 항목을 갖췄습니다. 이제 아래 <b>어디에 올릴까</b>에서 게시할 곳을 확인하세요.</div>`;
  }
  const row = rec.rows[0];
  const zero = row.newly === 0;
  const after = rec.before + row.newly;
  const main = `<div class="rec-main">`
    + `<div class="rec-rank"><span class="rank-badge">1</span><span class="rank-name">${esc(row.label)}</span><span>우선순위 1 · ${esc(row.append)}</span></div>`
    + `<div class="rec-line"><span class="rec-append">${esc(row.append)}:</span> <span class="rec-value is-blank">[확인 후 입력]</span></div>`
    + `<div class="rec-effect"><span class="rec-num ${zero ? 'is-zero' : ''}">+${row.newly}</span><span>개 실제 AI 질문이 이 한 줄로 새로 충족됩니다 <small>(${esc(rec.cat.short)} 질문 ${rec.total}개 중)</small></span></div>`
    + `<div class="rec-progress">지금 충족 ${rec.before}/${rec.total} → 이 한 줄을 넣으면 ${after}/${rec.total}${zero ? ' · 이 항목은 언급한 질문이 없어 우선순위가 낮습니다' : ''}</div>`
    + `<button type="button" class="rec-go" data-slot="${esc(row.key)}">${esc(row.label)} 칸에 적기 →</button>`
    + evListHTML(row, '근거 — 실제 GenRank 질문 · AI 답변 인용 (GenRank.com)')
    + `</div>`;
  return main;
}

function recListHTML(rec) {
  if (!rec) return '';
  if (rec.allCovered) return `<div class="rec-empty">빈 항목이 없습니다. 소개글을 고치거나 칸을 비우면 추천이 바로 다시 계산됩니다.</div>`;
  const rest = rec.rows.slice(1, 3);
  if (!rest.length) return `<div class="rec-empty">다른 빈 항목은 없습니다. 이 한 줄을 채우면 6칸이 모두 찹니다.</div>`;
  let html = rest.map((row, i) => `<div class="rec-item">`
    + `<div class="ri-top"><span class="ri-rank">우선순위 ${i + 2}</span><span class="ri-name">${esc(row.label)}</span></div>`
    + `<div class="ri-line is-blank">${esc(row.append)}: [확인 후 입력]</div>`
    + `<div class="ri-effect ${row.newly ? '' : 'zero'}">+${row.newly}개 질문</div>`
    + `<button type="button" class="ri-btn" data-slot="${esc(row.key)}">${esc(row.label)} 칸에 적기</button>`
    + `</div>`).join('');
  if (rec.rows.length > 3) html += `<p class="rec-note">그 밖에 빈 항목 ${rec.rows.length - 3}개가 더 있습니다 — 아래 6칸에서 확인하세요.</p>`;
  return html;
}

function renderRec(rec) {
  const h = $('rec-hero'); if (h) h.innerHTML = recHeroHTML(rec);
  const l = $('rec-list'); if (l) l.innerHTML = recListHTML(rec);
}

/* =====================================================================
   6칸 슬롯 · 다듬은 소개글
   ===================================================================== */
function slotRowsHTML(res, rec) {
  const prioKey = rec && rec.rows[0] ? rec.rows[0].key : null;
  const rowByKey = {};
  (rec ? rec.rows : []).forEach((r) => { rowByKey[r.key] = r; });
  return V10.SLOT_ORDER.map((k) => {
    const def = V10.SLOTS[k];
    const sp = res.slots[k];
    if (sp.present) {
      return `<div class="slot-row is-on" data-slot="${k}">`
        + `<span class="slot-mark" aria-hidden="true">✓</span>`
        + `<div class="slot-body"><span class="slot-label">${esc(def.label)}</span>`
        + `<span class="slot-ev">입력글에 있음: “<b>${esc(sp.context || sp.evidence)}</b>”</span>`
        + `<span class="slot-why">${esc(def.why)}</span></div></div>`;
    }
    const val = esc(state.slots[k] || '');
    const isP = prioKey === k;
    const r = rowByKey[k];
    const extra = r ? ` · 이 칸을 채우면 +${r.newly}개 질문` : '';
    return `<div class="slot-row is-missing${isP ? ' is-priority' : ''}" data-slot="${k}">`
      + `<span class="slot-mark" aria-hidden="true">+</span>`
      + `<div class="slot-body"><label class="slot-label" for="slot-${k}">${esc(def.label)}<span class="slot-prio"${isP ? '' : ' hidden'}>우선 1</span></label>`
      + `<input class="slot-input" id="slot-${k}" data-slot="${k}" type="text" maxlength="60" placeholder="${esc(def.hint)}" aria-label="${esc(def.label)} 입력" value="${val}">`
      + `<span class="slot-why">${esc(def.why)}${esc(extra)}</span></div></div>`;
  }).join('');
}

function applySlotPriority(rec) {
  const prioKey = rec && rec.rows[0] ? rec.rows[0].key : null;
  document.querySelectorAll('#slot-rows .slot-row').forEach((row) => {
    const k = row.dataset.slot;
    const isP = prioKey === k;
    row.classList.toggle('is-priority', isP && row.classList.contains('is-missing'));
    const p = row.querySelector('.slot-prio'); if (p) p.hidden = !isP;
  });
}

function tierChipsHTML(res) {
  function group(kind, lbl, cls, items) {
    const chips = items.length
      ? items.map((x) => `<span class="chip ${cls}">${esc(x.text)}</span>`).join('')
      : '<span class="chip-none">없음</span>';
    return `<div class="chip-group"><span class="cg-lbl ${kind}">${lbl}</span>${chips}</div>`;
  }
  return group('del', '자동 삭제한 빈말', 'chip-del', res.deleted)
    + group('keep', '지킨 사실', 'chip-keep', res.preserved)
    + group('flag', '직접 다듬기·근거 확인 권장', 'chip-flag', res.flagged);
}

function markedHTML(res) {
  if (!currentText().trim()) return '<span class="chip-none">소개글을 입력하면 여기에 지운 곳과 지킨 곳이 표시됩니다.</span>';
  return res.pieces.map((p) => {
    if (p.kind === 'cut') return `<del class="sc-cut" title="${esc(p.label)} — ${esc(V10.CUT_REASON)}">${esc(p.text)}</del>`;
    if (p.kind === 'flag') return `<u class="sc-flag" title="${esc(V10.REWRITE_NOTE)}">${esc(p.text)}</u>`;
    if (p.kind === 'keep') return `<mark class="sc-keep" title="지킨 사실 (${esc(p.label)})">${esc(p.text)}</mark>`;
    return esc(p.text);
  }).join('');
}

function detailHTML(res) {
  const del = res.deleted.length
    ? res.deleted.map((d) => `<li><span class="w">${esc(d.text)}</span><span class="r">${esc(V10.CUT_REASON)}</span></li>`).join('')
    : '<li><span class="r">자동 삭제한 빈말이 없습니다 — 관형 수식어는 문장을 지키기 위해 “직접 다듬기 권장”으로만 표시했습니다.</span></li>';
  const flg = res.flagged.length
    ? res.flagged.map((f) => `<li class="flag-item"><span class="w">${esc(f.text)}</span><span class="r">${esc(f.note)}</span></li>`).join('')
    : '<li><span class="r">직접 다듬기·근거 확인 권장으로 표시한 말이 없습니다.</span></li>';
  return { del: del, flg: flg };
}

function updateCompleted(res) {
  const comp = completedNow();
  const box = $('completed-text');
  if (box) {
    if (comp && comp.trim()) { box.textContent = comp; box.classList.remove('is-empty'); }
    else { box.textContent = '소개글이 비어 있습니다 — 위에 가게 소개글을 붙여 넣거나 “업종별 문장 넣어 보기”를 눌러 보세요.'; box.classList.add('is-empty'); }
  }
}
function updateCounts(res) {
  const total = V10.SLOT_ORDER.length;
  const covered = coveredCount(res);
  const del = res.deleted.length, kept = res.preserved.length;
  if ($('tier-deleted-count')) $('tier-deleted-count').textContent = del;
  if ($('tier-kept-count')) $('tier-kept-count').textContent = kept;
  if ($('tier-filled-count')) $('tier-filled-count').textContent = covered;
  const covTxt = `손님 정보 ${covered}/${total}칸`;
  if ($('coverage')) $('coverage').textContent = covTxt;
  if ($('coverage-result')) $('coverage-result').textContent = covTxt;
  if ($('slots-foot')) {
    $('slots-foot').textContent = `${covTxt} · 빈칸 ${total - covered}개 — 빈칸에 적은 값만 다듬은 소개글 끝에 ‘라벨: 값’ 줄로 더합니다. 지어내는 정보는 없습니다.`;
  }
}

/* =====================================================================
   어디에 올릴까 — 출처 처방 카드
   ===================================================================== */
function sourceStatusText() {
  const base = `출처 집계 원본: GenRank API v2 응답 스냅샷 768편 · 측정 주 ${META.week_start} · 방법론 v${META.methodology_version}`;
  return state.liveData === 'live' ? `${base} · 실시간 확인됨` : `${base} · 저장본 스냅샷 사용 중(실시간 호출 실패 시 이 저장본으로 계속)`;
}

function sourceCardHTML() {
  const g = DATA.sources.global;
  const cat = catByKey(state.cat);
  const s = cat.sources || { total: 0, blog: 0, blog_pct: 0, place: 0, place_pct: 0 };
  const maxPct = Math.max(35, g.blog_pct, g.place_pct, s.blog_pct, s.place_pct);
  const w = (p) => p > 0 ? Math.max(3, p * 100 / maxPct) : 0;
  const rec = state.rec;
  let topLine = '아직 비어 있는 한 줄';
  if (rec && rec.allCovered) topLine = '이미 채운 6칸';
  else if (rec && rec.rows[0]) topLine = `${rec.rows[0].append}: [확인 후 입력]`;
  const citedPct = g.total ? Math.round(g.with_citations * 1000 / g.total) / 10 : 0;
  const placeOnlyModel = Object.keys(g.place_by_model || {});
  const placeModelTxt = placeOnlyModel.length === 1 && placeOnlyModel[0] === 'serpapi/naver-ai-mode'
    ? '플레이스·지도 ' + g.place + '편은 모두 네이버 AI 탭' : '플레이스·지도 ' + g.place + '편';
  return ''
    + '<div class="src-compare">'
    + `<div class="src-row blog"><span class="src-name">네이버 블로그 <small>AI가 출처로 단 곳 (blog.naver.com ∪ m.blog.naver.com)</small></span><span class="src-num">${g.blog}/${g.total}편 · ${g.blog_pct}%</span><span class="src-bar"><span style="width:${w(g.blog_pct).toFixed(1)}%"></span></span></div>`
    + `<div class="src-row place"><span class="src-name">네이버 플레이스·지도 <small>사장님이 고치는 곳 (map.naver.com ∪ m.place.naver.com)</small></span><span class="src-num">${g.place}/${g.total}편 · ${g.place_pct}%</span><span class="src-bar"><span style="width:${w(g.place_pct).toFixed(1)}%"></span></span></div>`
    + '</div>'
    + `<div class="src-cat"><b>선택 업종 · ${esc(cat.short)}</b> — AI 답변 ${s.total}편 중 네이버 블로그 <b>${s.blog}편(${s.blog_pct}%)</b> vs 플레이스·지도 <b>${s.place}편(${s.place_pct}%)</b>. ${esc(placeModelTxt)}.</div>`
    + `<div class="src-presc"><b>오늘 게시할 곳:</b> ① <b>네이버 블로그</b>에 방금 채운 한 줄(${esc(topLine)})을 포함해 게시 → ② <b>네이버 플레이스</b>의 기본 정보(영업시간·휴무·주차)를 같은 값으로 맞추기. 출처가 붙은 답변은 ${g.with_citations}/${g.total}편(${citedPct}%)입니다.</div>`
    + `<p class="src-caveat">정의: ${esc(DATA.sources.definition)} 한계: 질문 128개에 동네명을 적은 질문은 0개였고, 출처에 없다고 AI가 그 정보를 안 읽었다는 뜻은 아닙니다. 이 도구는 추천 순위 상승을 약속하지 않습니다.</p>`
    + `<p class="src-status" id="source-status">${esc(sourceStatusText())}</p>`;
}
function renderSource() {
  const box = $('source-card-body');
  if (box) box.innerHTML = sourceCardHTML();
}

/* =====================================================================
   공휴일 — Nager.Date 실시간 + 검증 저장본, D-Day, .ics
   ===================================================================== */
function daysUntil(dateStr) {
  const now = kstNow();
  const todayUTC = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const d = Date.parse(dateStr + 'T00:00:00Z');
  return Math.round((d - todayUTC) / 86400000);
}
function alertDate(h) {
  const d = new Date(h.date + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() - 3);
  return d.toISOString().slice(0, 10);
}
function upcomingHolidays(limit) {
  const today = kstToday();
  return state.holidays.filter((h) => h.date >= today).sort((a, b) => a.date.localeCompare(b.date)).slice(0, limit || 4);
}
function mergeLiveHolidays(live) {
  const map = new Map();
  state.holidays.forEach((h) => map.set(h.date + '|' + h.name, h));
  const dates = new Set(state.holidays.map((h) => h.date));
  live.forEach((h) => {
    if (!dates.has(h.date)) { map.set(h.date + '|' + h.name, h); dates.add(h.date); }
  });
  state.holidays = Array.from(map.values()).sort((a, b) => a.date.localeCompare(b.date));
}
async function fetchHolidayYear(y) {
  const ctrl = new AbortController(); const t = setTimeout(() => ctrl.abort(), 4000);
  try {
    const r = await fetch(NAGER + y + '/KR', { signal: ctrl.signal, cache: 'force-cache' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const d = await r.json();
    return (Array.isArray(d) ? d : []).map((x) => ({ date: x.date, name: x.localName || x.name, live: true }));
  } finally { clearTimeout(t); }
}
async function loadHolidayLive() {
  state.holidayTried = true;
  const y = kstNow().getUTCFullYear();
  try {
    const res = await Promise.all([fetchHolidayYear(y), fetchHolidayYear(y + 1)]);
    const live = res[0].concat(res[1]);
    if (live.length) { mergeLiveHolidays(live); state.holidayLive = true; renderHolidays(); return; }
    throw new Error('empty');
  } catch (e) {
    state.holidayLive = false; renderHolidays();
  }
}
function holidayStatusText() {
  if (!state.holidayTried) return '공휴일 데이터: 검증 저장본(우주항공청 월력요항 기준) · 실시간 API 확인 중';
  return state.holidayLive
    ? '공휴일 데이터: Nager.Date 공개 API 실시간 응답 확인 ✓ + 검증 저장본 대조 (2026~2027)'
    : '공휴일 데이터: 저장본 폴백 — date.nager.at 응답 실패 · 우주항공청 월력요항 기준 저장본';
}
function renderHolidays() {
  const up = upcomingHolidays(4);
  const next = up[0];
  const st = $('holiday-status'); if (st) st.textContent = holidayStatusText();
  if (next) {
    const d = daysUntil(next.date);
    const dTxt = d <= 0 ? 'D-day' : 'D-' + d;
    const main = $('hb-main');
    if (main) main.innerHTML = `${esc(fmtShortDate(next.date))} ${esc(next.name)}<span class="hb-dday">${dTxt}</span>`;
    const sub = $('hb-sub');
    if (sub) sub.textContent = d <= 0 ? '오늘이 공휴일입니다 — “그날 문 여나요?” 전화 전에 영업시간·휴무를 확인하세요.'
      : (d <= 3 ? '“그날 문 여나요?” 전화가 오기 전에 오늘 영업시간·휴무 한 줄을 확인하세요.'
        : `3일 전(${fmtMd(alertDate(next))})에 .ics 알림으로 영업시간·휴무를 점검하세요.`);
  }
  const list = $('holiday-list');
  if (list) {
    list.innerHTML = up.map((h) => {
      const d = daysUntil(h.date);
      const ad = alertDate(h);
      const past = ad < kstToday();
      return `<div class="hol-item"><div><span class="hi-date">${esc(h.date)} (${esc(fmtShortDate(h.date).slice(-2, -1))})</span><span class="hi-name">${esc(h.name)}</span></div>`
        + `<span class="hi-dday">${d <= 0 ? 'D-day' : 'D-' + d}</span>`
        + `<span class="hi-alert">3일 전 점검 알림: ${esc(ad)} 09:00 KST${past ? ' · 이미 지난 알림' : ''}</span></div>`;
    }).join('');
  }
  const note = $('holiday-note');
  if (note) {
    const res = state.lastRes || V10.analyze(currentText());
    const hasHours = dimCovered(res, 'hours');
    note.textContent = holidayStatusText()
      + ' · ' + (hasHours ? '영업시간·휴무가 이미 입력되어 있습니다 — 공휴일 당일 영업 여부만 확인하세요.'
        : '영업시간·휴무 칸이 비어 있습니다 — 다음 공휴일 전에 채우면 “그날 문 여나요?” 질문에 답할 재료가 생깁니다.');
  }
}
function icsEscape(s) { return String(s).replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/,/g, '\\,').replace(/;/g, '\\;'); }
function icsStamp() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}T${p(d.getUTCHours())}${p(d.getUTCMinutes())}${p(d.getUTCSeconds())}Z`;
}
function buildICS() {
  const today = kstToday();
  let cands = upcomingHolidays(8).filter((h) => alertDate(h) >= today).slice(0, 4);
  if (!cands.length) cands = upcomingHolidays(1);
  const lines = [
    'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//소개글 가위질//연휴 영업시간 점검//KO', 'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH', 'X-WR-CALNAME:연휴 영업시간 점검', 'X-WR-TIMEZONE:Asia/Seoul',
    'BEGIN:VTIMEZONE', 'TZID:Asia/Seoul', 'BEGIN:STANDARD', 'DTSTART:19700101T000000', 'TZOFFSETFROM:+0900', 'TZOFFSETTO:+0900', 'TZNAME:KST', 'END:STANDARD', 'END:VTIMEZONE'
  ];
  cands.forEach((h, i) => {
    const ad = alertDate(h).replace(/-/g, '');
    const desc = `다가오는 공휴일 ${h.date} ${h.name} D-3입니다. "그날 문 여나요?" 전화 전에 네이버 플레이스와 블로그의 영업시간·휴무 한 줄을 같은 값으로 확인하세요. 소개글 가위질 https://56yg27fpg8-alt.github.io/ai-local-prescription/`;
    lines.push('BEGIN:VEVENT',
      `UID:v10-holiday-${h.date}-${i}@ai-local-prescription`,
      `DTSTAMP:${icsStamp()}`,
      `DTSTART;TZID=Asia/Seoul:${ad}T090000`,
      `DTEND;TZID=Asia/Seoul:${ad}T093000`,
      `SUMMARY:${icsEscape('연휴 영업시간·휴무 점검 — ' + h.name + ' D-3')}`,
      `DESCRIPTION:${icsEscape(desc)}`,
      'URL:https://56yg27fpg8-alt.github.io/ai-local-prescription/',
      'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:연휴 영업시간 점검', 'TRIGGER:PT0M', 'END:VALARM',
      'END:VEVENT');
  });
  lines.push('END:VCALENDAR');
  return lines.join('\r\n');
}
function downloadICS() {
  const text = buildICS();
  const blob = new Blob([text], { type: 'text/calendar;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = '연휴_영업시간_점검.ics';
  document.body.appendChild(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 1500);
  const next = upcomingHolidays(1)[0];
  toast('연휴 영업시간 점검 .ics 저장됨 ✓' + (next ? ' — ' + fmtMd(alertDate(next)) + ' 09:00 알림' : ''));
}
function focusHoursSlot() {
  const res = state.lastRes || V10.analyze(currentText());
  if (res.slots.hours && res.slots.hours.present) { toast('영업시간·휴무가 이미 입력글에 있습니다 — 공휴일 당일 영업 여부만 확인하세요'); return; }
  const el = $('slot-hours');
  if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); setTimeout(() => el.focus(), 260); }
  else toast('영업시간·휴무 칸으로 이동했습니다');
}

/* =====================================================================
   저장·비교 — localStorage
   ===================================================================== */
function loadHistory() {
  try { const x = JSON.parse(lsGet(HIST_KEY) || '[]'); return Array.isArray(x) ? x : []; } catch (e) { return []; }
}
function makeSnapshot(res, rec) {
  return {
    at: new Date().toISOString(), cat: state.cat, text: currentText(),
    covered: coveredList(res),
    top: rec && rec.rows[0] ? rec.rows[0].key : null,
    topNewly: rec && rec.rows[0] ? rec.rows[0].newly : 0,
    allCovered: !!(rec && rec.allCovered),
    sources: (catByKey(state.cat).sources || {})
  };
}
function saveCheck() {
  if (!currentText().trim()) { toast('먼저 소개글을 입력해 주세요'); return; }
  const res = state.lastRes || V10.analyze(currentText());
  const rec = state.rec || computeRec(res);
  const h = loadHistory(); h.push(makeSnapshot(res, rec));
  const trimmed = h.slice(-10);
  lsSet(HIST_KEY, JSON.stringify(trimmed)); state.history = trimmed;
  renderHistory(state.lastRes, state.rec);
  const st = $('history-status'); if (st) { st.textContent = '오늘 점검 저장됨 ✓'; st.classList.add('on'); }
  toast('오늘 점검 저장됨 ✓ — 다음에 다시 열면 바뀐 항목만 보여 드립니다');
}
function renderHistory(res, rec) {
  if (!res) res = state.lastRes || V10.analyze(currentText());
  if (!rec) rec = state.rec || computeRec(res);
  const hist = loadHistory(); state.history = hist;
  const count = $('history-count'); if (count) count.textContent = `저장 ${hist.length}개`;
  const diffBox = $('history-diff');
  const listBox = $('history-list');
  if (listBox) {
    listBox.innerHTML = hist.slice(-4).reverse().map((x) => `<span>${esc(fmtAt(x.at))} · ${esc(catShort(x.cat))} ${x.covered.length}/${V10.SLOT_ORDER.length}칸</span>`).join('');
  }
  if (!diffBox) return;
  if (!hist.length) {
    diffBox.innerHTML = '<span class="none">아직 저장한 기록이 없습니다. “오늘 점검 저장”을 누르면 다음에 다시 열었을 때 바뀐 항목만 보여 드립니다.</span>';
    return;
  }
  const last = hist[hist.length - 1];
  const changes = [];
  if (last.cat !== state.cat) changes.push(`업종: <b>${esc(catShort(last.cat))} → ${esc(catShort(state.cat))}</b>`);
  const nowCov = coveredList(res);
  const added = nowCov.filter((k) => !last.covered.includes(k));
  const removed = last.covered.filter((k) => !nowCov.includes(k));
  if (added.length) changes.push(`새로 채운 항목: <b>${esc(added.map(dimLabel).join(', '))}</b>`);
  if (removed.length) changes.push(`비어진 항목: <b>${esc(removed.map(dimLabel).join(', '))}</b>`);
  const nowTop = rec && rec.rows[0] ? rec.rows[0].key : null;
  if (last.top !== nowTop) {
    const prev = last.top ? dimLabel(last.top) : (last.allCovered ? '남은 항목 없음' : '없음');
    const curr = nowTop ? dimLabel(nowTop) : (rec && rec.allCovered ? '남은 항목 없음' : '없음');
    changes.push(`추천 한 줄: <b>${esc(prev)} → ${esc(curr)}</b>`);
  }
  if ((last.text || '').trim() !== currentText().trim()) changes.push('소개글 문장이 바뀌었습니다');
  if (!changes.length) {
    diffBox.innerHTML = `<span class="hd-when">지난 저장본 · ${esc(fmtAt(last.at))} ${esc(catShort(last.cat))} · ${last.covered.length}/${V10.SLOT_ORDER.length}칸</span><span class="none">달라진 항목이 없습니다.</span>`;
  } else {
    diffBox.innerHTML = `<span class="hd-when">지난 저장본 · ${esc(fmtAt(last.at))} ${esc(catShort(last.cat))} · ${last.covered.length}/${V10.SLOT_ORDER.length}칸 — 바뀐 항목만</span><ul>${changes.map((c) => `<li>${c}</li>`).join('')}</ul>`;
  }
}
async function copyTopLine() {
  if (!currentText().trim()) { toast('먼저 소개글을 입력해 주세요'); return; }
  const rec = state.rec || computeRec(state.lastRes || V10.analyze(currentText()));
  if (!rec || !rec.rows.length) { toast('빈 한 줄이 없습니다 — 다듬은 소개글 복사 버튼을 쓰세요'); return; }
  const row = rec.rows[0];
  const line = `${row.append}: ${slotVal(row.key) || '[확인 후 입력]'}`;
  const ok = await copyText(line);
  if (ok) { const st = $('history-status'); if (st) { st.textContent = `한 줄 복사됨 ✓ “${line}”`; st.classList.add('on'); } toast('한 줄 복사됨 ✓ — [확인 후 입력]만 바꿔 쓰세요'); }
  else toast('복사가 막혔어요 — 직접 길게 눌러 복사해 주세요');
}

/* =====================================================================
   렌더 · 업종 · 입력
   ===================================================================== */
function autoGrow() {
  const ta = inputEl(); if (!ta) return;
  ta.style.height = 'auto';
  const h = Math.min(Math.max(ta.scrollHeight + 2, 82), 240);
  ta.style.height = h + 'px';
}
function renderDynamic(res) {
  state.lastRes = res;
  const rec = computeRec(res);
  state.rec = rec;
  renderRec(rec);
  updateCompleted(res);
  updateCounts(res);
  renderSource();
  renderHistory(res, rec);
  renderHolidays();
  applySlotPriority(rec);
}
function updateCompletedOnly() {
  const res = V10.analyze(currentText());
  renderDynamic(res);
}
function render() {
  state.text = currentText();
  const res = V10.analyze(state.text);
  state.lastRes = res;
  const rec = computeRec(res); state.rec = rec;
  renderRec(rec);
  updateCompleted(res);
  updateCounts(res);
  const chips = $('tier-chips'); if (chips) chips.innerHTML = tierChipsHTML(res);
  const mk = $('marked-text'); if (mk) mk.innerHTML = markedHTML(res);
  const det = detailHTML(res);
  const dd = $('deleted-detail'); if (dd) dd.innerHTML = det.del;
  const fd = $('flagged-detail'); if (fd) fd.innerHTML = det.flg;
  renderSource();
  renderHistory(res, rec);
  renderHolidays();
  const sig = V10.SLOT_ORDER.map((k) => (res.slots[k].present ? '1' : '0')).join('');
  if (sig !== state.slotSig) {
    state.slotSig = sig;
    const rows = $('slot-rows'); if (rows) rows.innerHTML = slotRowsHTML(res, rec);
  }
  applySlotPriority(rec);
  document.querySelectorAll('#sample-chips .sample-chip').forEach((b) => {
    b.setAttribute('aria-pressed', b.dataset.id === state.sample ? 'true' : 'false');
  });
  autoGrow();
}
function renderSampleChips() {
  const box = $('sample-chips'); if (!box) return;
  box.innerHTML = INDUSTRIES.map((it) =>
    `<button class="sample-chip" type="button" data-id="${esc(it.id)}" aria-pressed="${state.sample === it.id ? 'true' : 'false'}">${esc(it.label)}</button>`
  ).join('');
}
function renderCatSelect() {
  const sel = $('cat-select'); if (!sel) return;
  sel.value = state.cat;
  updateCatHint();
}
function updateCatHint() {
  const c = catByKey(state.cat);
  const el = $('cat-hint');
  if (el && c) el.textContent = `${c.short} · 실제 GenRank 질문 ${c.questions.length}개 기준`;
}

/* =====================================================================
   복사 · PNG
   ===================================================================== */
async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; }
  } catch (e) {}
  try {
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', '');
    ta.style.position = 'fixed'; ta.style.left = '-9999px'; ta.style.top = '0';
    document.body.appendChild(ta); ta.focus(); ta.select();
    const ok = document.execCommand('copy'); ta.remove(); return ok;
  } catch (e) { return false; }
}
function flashLabel(id, temp, ms) {
  const el = $(id); if (!el) return;
  if (!el.dataset.orig) el.dataset.orig = el.textContent;
  el.textContent = temp;
  const k = '_flash_' + id;
  clearTimeout(flashLabel[k]);
  flashLabel[k] = setTimeout(() => { el.textContent = el.dataset.orig; }, ms || 2400);
}
function setSaveStatus(msg) {
  const st = $('v9-save-status'); if (!st) return;
  st.textContent = msg; st.classList.add('on');
  clearTimeout(setSaveStatus._t);
  setSaveStatus._t = setTimeout(() => { st.textContent = ''; st.classList.remove('on'); }, 6000);
}
async function copyCompleted() {
  const text = completedNow();
  if (!text || !text.trim()) { toast('먼저 소개글을 입력해 주세요'); const el = inputEl(); if (el) el.focus(); return; }
  const ok = await copyText(text);
  if (ok) {
    flashLabel('btn-copy-completed-label', '복사됨 ✓', 2400);
    setSaveStatus('완성 소개글 복사됨 ✓ — 네이버 블로그·플레이스·인스타그램에 바로 붙여 넣으세요');
    toast('완성 소개글 복사됨 ✓');
  } else toast('복사가 막혔어요 — 소개글을 길게 눌러 직접 복사해 주세요');
}

const SERIF = "'Hahmlet','Noto Serif CJK KR','Noto Serif KR','Nanum Myeongjo',serif";
const SANS = "'Pretendard','Pretendard Variable','Noto Sans CJK KR','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif";
const MONO = "'JetBrains Mono','Noto Sans Mono CJK KR',ui-monospace,Consolas,monospace";
const INK = '#1E2421', FOREST = '#1B4332', FOREST2 = '#2D6A4F', PEN = '#C9332A', MUTED = '#5B655C', PAPER = '#FBF8F1';

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h); ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r); ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath();
}
function wrapLines(ctx, text, maxW) {
  const out = []; let line = '';
  for (const ch of String(text)) {
    if (ch === '\n') { out.push(line); line = ''; continue; }
    const test = line + ch;
    if (ctx.measureText(test).width > maxW && line.length) {
      const sp = line.lastIndexOf(' ');
      if (sp > 0 && ch !== ' ') { out.push(line.slice(0, sp)); line = line.slice(sp + 1) + ch; }
      else { out.push(line); line = ch; }
    } else line = test;
  }
  if (line) out.push(line);
  return out;
}
function dashHLine(ctx, x1, x2, y, color) {
  ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = 2.5; ctx.setLineDash([10, 8]);
  ctx.beginPath(); ctx.moveTo(x1, y); ctx.lineTo(x2, y); ctx.stroke(); ctx.restore();
}
function preservedFacts(res) {
  const seen = [], out = [];
  res.preserved.forEach((p) => { const t = p.text.replace(/\s+/g, ' ').trim(); if (t && seen.indexOf(t) < 0 && !/…$/.test(t)) { seen.push(t); out.push(t); } });
  return out;
}
function drawReceipt(ctx, W, H) {
  const text = completedNow();
  const res = V10.analyze(currentText());
  const x = 48, y = 36, w = W - 96, h = H - 72;
  ctx.fillStyle = '#E7E0CF'; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.shadowColor = 'rgba(30,36,33,.22)'; ctx.shadowBlur = 26; ctx.shadowOffsetY = 10;
  ctx.fillStyle = '#FDFBF5'; const teeth = 20, tw = w / teeth, th = 18;
  ctx.beginPath(); ctx.moveTo(x, y + th);
  for (let i = 0; i < teeth; i++) { ctx.lineTo(x + tw * i + tw / 2, y); ctx.lineTo(x + tw * (i + 1), y + th); }
  ctx.lineTo(x + w, y + h); ctx.lineTo(x, y + h); ctx.closePath(); ctx.fill(); ctx.restore();
  const cx = W / 2;
  ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = INK; ctx.font = `800 46px ${SERIF}`; ctx.fillText('우리 가게 소개', cx, 126);
  ctx.fillStyle = MUTED; ctx.font = `700 21px ${SANS}`; ctx.fillText('사장님이 입력한 사실만 담았습니다', cx, 162);
  dashHLine(ctx, x + 64, x + w - 64, 190, '#B9B2A2');
  let body = text || '소개글이 비어 있습니다.';
  let fs = 31, lh = 48; ctx.font = `700 ${fs}px ${SERIF}`;
  let lines = wrapLines(ctx, body, w - 140);
  if (lines.length > 16) { fs = 25; lh = 40; ctx.font = `700 ${fs}px ${SERIF}`; lines = wrapLines(ctx, body, w - 140); }
  if (lines.length > 20) { lines = lines.slice(0, 19); lines.push('…'); }
  ctx.fillStyle = INK; let yy = 262; lines.forEach((ln) => { ctx.fillText(ln, cx, yy); yy += lh; });
  yy += 18; dashHLine(ctx, x + 64, x + w - 64, yy, '#B9B2A2'); yy += 46;
  const facts = preservedFacts(res);
  if (facts.length) {
    ctx.fillStyle = FOREST; ctx.font = `800 25px ${SANS}`; ctx.fillText('꼭 지킨 사실', cx, yy); yy += 36;
    ctx.fillStyle = FOREST2; ctx.font = `700 24px ${SANS}`;
    const fl = wrapLines(ctx, facts.slice(0, 8).join(' · '), w - 160);
    fl.slice(0, 4).forEach((ln) => { ctx.fillText(ln, cx, yy); yy += 34; });
    yy += 14; dashHLine(ctx, x + 64, x + w - 64, yy, '#B9B2A2'); yy += 44;
  }
  dashHLine(ctx, x + 64, x + w - 64, H - 210, '#B9B2A2');
  ctx.fillStyle = FOREST; ctx.font = `800 23px ${SANS}`; ctx.fillText('출처: GenRank.com · 활성 질문 128개 × AI 6개 = 답변 768편 실측 참고', cx, H - 164);
  ctx.fillStyle = MUTED; ctx.font = `600 20px ${MONO}`; ctx.fillText(`측정 주 ${META.week_start} · 방법론 v${META.methodology_version}`, cx, H - 130);
  ctx.fillStyle = MUTED; ctx.font = `600 19px ${SANS}`; ctx.fillText('지어낸 문장 0개 — 입력하신 정보만 담았습니다', cx, H - 98);
}
function drawCard(ctx, W, H) {
  const text = completedNow();
  const res = V10.analyze(currentText());
  ctx.fillStyle = '#E7E0CF'; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.shadowColor = 'rgba(30,36,33,.22)'; ctx.shadowBlur = 26; ctx.shadowOffsetY = 10;
  ctx.fillStyle = PAPER; roundRect(ctx, 44, 36, W - 88, H - 72, 20); ctx.fill(); ctx.restore();
  ctx.save(); ctx.strokeStyle = FOREST; ctx.lineWidth = 3; roundRect(ctx, 66, 58, W - 132, H - 116, 12); ctx.stroke(); ctx.restore();
  const lx = 112;
  ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = PEN; ctx.font = `800 24px ${SANS}`; ctx.fillText('우리 가게 소개', lx, 128);
  ctx.fillStyle = MUTED; ctx.font = `600 21px ${SANS}`; ctx.fillText('사장님이 입력한 사실만 담았습니다', lx, 164);
  const body = text || '소개글이 비어 있습니다.';
  let fs = 44, lh = 62; ctx.font = `700 ${fs}px ${SERIF}`;
  let lines = wrapLines(ctx, body, W - 230);
  if (lines.length > 5) { fs = 34; lh = 48; ctx.font = `700 ${fs}px ${SERIF}`; lines = wrapLines(ctx, body, W - 230); }
  if (lines.length > 7) { lines = lines.slice(0, 6); lines.push('…'); }
  ctx.fillStyle = INK; let yy = 246; lines.forEach((ln) => { ctx.fillText(ln, lx, yy); yy += lh; });
  const facts = preservedFacts(res);
  if (facts.length) {
    ctx.fillStyle = FOREST2; ctx.font = `700 22px ${SANS}`;
    const fl = wrapLines(ctx, '꼭 지킨 사실 — ' + facts.slice(0, 6).join(' · '), W - 230);
    ctx.fillText(fl[0] || '', lx, H - 136);
  }
  ctx.fillStyle = FOREST; ctx.font = `800 21px ${SANS}`;
  ctx.fillText(`출처: GenRank.com · 측정 주 ${META.week_start} · 방법론 v${META.methodology_version}`, lx, H - 96);
  ctx.textAlign = 'right'; ctx.fillStyle = MUTED; ctx.font = `600 19px ${SANS}`;
  ctx.fillText('입력한 사실만 · 지어낸 정보 0건', W - 112, H - 96);
}
let pngCanvas = null;
function getCanvas() {
  if (!pngCanvas) { pngCanvas = document.createElement('canvas'); pngCanvas.id = 'png-canvas'; pngCanvas.style.display = 'none'; document.body.appendChild(pngCanvas); }
  return pngCanvas;
}
const PNG_FILE = { receipt: '우리가게_소개_영수증.png', card: '우리가게_소개_명함뒷면.png' };
const PNG_TITLE = { receipt: '영수증 PNG 저장 완료 ✓', card: '명함 뒷면 PNG 저장 완료 ✓' };
const PNG_DIM = { receipt: '900×1200', card: '1440×810' };
function openPngModal(kind, dataUrl) {
  const m = $('png-modal'); if (!m) return;
  const t = $('png-modal-title'); if (t) t.textContent = PNG_TITLE[kind];
  const img = $('png-modal-img'); if (img) { img.src = dataUrl; img.alt = PNG_TITLE[kind] + ' 미리보기'; }
  const meta = $('png-modal-meta'); if (meta) meta.textContent = PNG_FILE[kind] + ' · ' + PNG_DIM[kind] + ' · 저장 완료 ✓';
  const again = $('png-modal-again'); if (again) again.dataset.kind = kind;
  m.hidden = false;
  const c = $('png-modal-close'); if (c) c.focus();
}
function closePngModal() { const m = $('png-modal'); if (m) m.hidden = true; }
function drawPNG(kind) {
  const cv = getCanvas(); const ctx = cv.getContext('2d'); if (!ctx) return cv;
  if (kind === 'receipt') { cv.width = 900; cv.height = 1200; drawReceipt(ctx, 900, 1200); }
  else { cv.width = 1440; cv.height = 810; drawCard(ctx, 1440, 810); }
  return cv;
}
function savePNGFile(kind, opts) {
  opts = opts || {};
  const text = completedNow();
  if (!text || !text.trim()) { toast('먼저 소개글을 입력해 주세요'); return; }
  const cv = drawPNG(kind); const name = PNG_FILE[kind];
  const done = (blob) => {
    if (!blob) { toast('PNG 저장에 실패했어요 — 다시 눌러 주세요.'); return; }
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
    toast('저장 완료 ✓ — ' + name);
    setSaveStatus('저장 완료 ✓ — ' + name + ' (' + PNG_DIM[kind] + ') · 입력한 사실만 담았습니다');
    let dataUrl = ''; try { dataUrl = cv.toDataURL('image/png'); } catch (e) {}
    if (dataUrl && !opts.noModal) openPngModal(kind, dataUrl);
  };
  if (cv.toBlob) cv.toBlob(done, 'image/png'); else done(null);
}

/* =====================================================================
   상태 처리 · 스냅샷 폴백 · 재시도
   ===================================================================== */
function hideWorkForState(hide) { const w = $('work'); if (w) w.hidden = hide; }
function bindClick(id, fn) { const el = $(id); if (el) el.addEventListener('click', fn); }
function hideWarning() { const el = $('live-warning'); if (!el) return; el.hidden = true; el.innerHTML = ''; }
function showErrorBanner(msg) {
  const el = $('live-warning'); if (!el) return;
  el.innerHTML = `<b>${msg}</b> 화면의 처방 결과와 복사·저장은 그대로 사용할 수 있습니다. <button type="button" class="lw-btn" id="lw-retry">다시 시도</button><button type="button" class="lw-btn" id="lw-restore">정상 화면으로</button>`;
  el.hidden = false;
  bindClick('lw-retry', retryFromError);
  bindClick('lw-restore', closeDemoState);
}
function showDemoState(kind) {
  const box = $('demo-state'); if (!box) return;
  box.hidden = true; box.className = 'demo-state'; box.innerHTML = ''; hideWarning();
  if (kind === 'loading') {
    state.demo = 'loading';
    box.hidden = false;
    box.innerHTML = `<div class="skeleton-wrap" aria-hidden="true"><div class="sk-line w40"></div><div class="sk-line w80"></div><div class="sk-block"></div><div class="sk-line w60"></div></div>`
      + `<span class="spinner" aria-hidden="true"></span>`
      + `<span class="ds-title">GenRank.com API v2 응답을 기다리는 중입니다 (평균 1~2초)...</span>`
      + `<span class="ds-sub">이번 주 활성 질문 128개와 AI 답변 768편을 확인하고 있어요. 잠시만 기다려 주세요.</span>`
      + `<span class="ds-actions"><button type="button" class="ds-btn" id="ds-close">정상 화면으로</button></span>`;
    hideWorkForState(true); bindClick('ds-close', closeDemoState);
    setStatusNote('상태 화면: 로딩 — 스켈레톤·스피너로 실시간 API 응답 대기 안내');
  } else if (kind === 'error') {
    state.demo = 'error';
    showErrorBanner(`실시간 서버 연결 실패 — 최근 검증 스냅샷(${esc(META.week_start)}, 방법론 v${esc(META.methodology_version)})으로 자동 전환했습니다.`);
    hideWorkForState(false);
    setStatusNote('실시간 연결 실패 → 최근 검증 스냅샷 자동 전환 (저장본 폴백) · “다시 시도” 버튼 동작');
  } else if (kind === 'empty') {
    if (!state.demoBackup) state.demoBackup = { text: inputEl().value, slots: Object.assign({}, state.slots), sample: state.sample, cat: state.cat };
    state.demo = 'empty';
    box.hidden = false;
    box.innerHTML = `<span class="ds-title">소개글이 비어 있어요 — 붙여 넣으면 “한 줄의 차이”를 바로 계산해 드립니다.</span>`
      + `<span class="ds-sub">빈 결과 상태입니다. ‘기본 문장 넣기’를 누르면 40년 전통 콩나물국밥 소개글로 돌아가 GenRank 질문과 비교한 결과를 다시 보여 드립니다.</span>`
      + `<span class="ds-actions"><button type="button" class="ds-btn" id="ds-default">기본 문장 넣기</button><button type="button" class="ds-btn ds-btn-ghost" id="ds-close">정상 화면으로</button></span>`;
    inputEl().value = ''; state.text = '';
    hideWorkForState(true);
    bindClick('ds-default', resetDemoState); bindClick('ds-close', closeDemoState);
    setStatusNote('상태 화면: 빈 결과 — 입력한 소개글이 비어 있어요');
  }
}
function closeDemoState() {
  const backup = state.demoBackup; const wasEmpty = state.demo === 'empty';
  const box = $('demo-state'); if (box) { box.hidden = true; box.innerHTML = ''; box.className = 'demo-state'; }
  hideWarning(); hideWorkForState(false);
  try { const u = new URL(location.href); u.searchParams.delete('demoState'); history.replaceState(null, '', u.pathname + u.search + u.hash); } catch (e) {}
  state.demo = null;
  if (wasEmpty && backup) {
    inputEl().value = backup.text || ''; state.slots = Object.assign({}, backup.slots || state.slots);
    state.sample = backup.sample || null; state.cat = backup.cat || state.cat;
    const sel = $('cat-select'); if (sel) sel.value = state.cat;
    state.slotSig = ''; render();
  }
  state.demoBackup = null;
  setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 내장 스냅샷 사용 중`);
}
function resetDemoState() {
  state.demoBackup = null;
  const box = $('demo-state'); if (box) { box.hidden = true; box.innerHTML = ''; box.className = 'demo-state'; }
  try { const u = new URL(location.href); u.searchParams.delete('demoState'); history.replaceState(null, '', u.pathname + u.search + u.hash); } catch (e) {}
  hideWarning(); hideWorkForState(false); state.demo = null;
  inputEl().value = DEFAULT_TEXT; state.sample = null; state.cat = 'places-dining';
  const sel = $('cat-select'); if (sel) sel.value = state.cat;
  state.slots = Object.fromEntries(DIMS.map((d) => [d.key, '']));
  state.slotSig = ''; render();
  setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 내장 스냅샷 사용 중`);
  toast('기본 문장으로 되돌렸어요');
}
async function retryFromError() {
  setStatusNote('다시 시도 중 — 스냅샷을 다시 확인하고 있습니다…');
  const ok = await checkSnapshot(true);
  if (ok) {
    closeDemoState();
    setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 스냅샷 재확인 성공`);
    toast('스냅샷으로 복구했습니다 ✓');
  } else {
    showErrorBanner(`다시 시도에도 실패했습니다 — 저장본 스냅샷(${esc(META.week_start)}, 방법론 v${esc(META.methodology_version)})으로 계속 사용합니다.`);
    setStatusNote('다시 시도 실패 → 저장본 스냅샷으로 계속 사용');
  }
}
function checkRunsNewWeek() {
  if (!API_BASE || IS_STATIC_HOST) return Promise.resolve(false);
  return fetch(API_BASE.replace(/\/$/, '') + '/runs?language=ko&weeks=2', { cache: 'no-store' })
    .then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then((d) => {
      const wk = d && (d.latest_completed || d.week_start);
      if (wk && wk > META.week_start) {
        showErrorBanner(`GenRank.com 새 측정 주(${esc(wk)})가 열렸어요 — 이 화면은 ${esc(META.week_start)} 스냅샷 기준입니다.`);
        setStatusNote(`/runs?language=ko&weeks=2 → 새 측정 주 ${wk} 감지`);
      } else if (wk) setStatusNote(`/runs?language=ko&weeks=2 확인 — 최신 완료 주 ${wk} (측정 주 ${META.week_start} 그대로)`);
      state.liveData = 'live'; renderSource(); return true;
    });
}
async function checkSnapshot(force) {
  if (!/^https?:$/.test(location.protocol)) { setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 내장 스냅샷 사용 중`); return true; }
  try {
    if (API_BASE && !IS_STATIC_HOST && force) await checkRunsNewWeek();
    const r = await fetch('data/v10_data.json', { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const snap = await r.json();
    const wk = snap && snap.meta && snap.meta.week_start;
    if (wk && wk > META.week_start) {
      showErrorBanner(`새 측정 주(${esc(wk)})가 열렸습니다 — 이 화면은 ${esc(META.week_start)} 스냅샷으로 빌드했어요. 새로고침하면 새 주 질문으로 갱신됩니다.`);
      setStatusNote(`새 측정 주 ${wk} 감지 — 새로고침하면 최신 질문으로 갱신`);
    } else if (wk) {
      setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · data/v10_data.json 확인됨 (측정 주 ${wk}) · 실패 시 저장본 스냅샷 폴백`);
    }
    if (!state.liveData) state.liveData = 'snapshot';
    renderSource();
    return true;
  } catch (e) {
    state.liveData = 'snapshot';
    showErrorBanner(`스냅샷 파일 확인 실패 — 내장 저장본 스냅샷(${esc(META.week_start)})으로 계속 사용합니다.`);
    setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 스냅샷 파일 확인 실패 — 내장 저장본 스냅샷으로 계속 사용`);
    return false;
  }
}
function renderWeekBadge() {
  const now = kstNow(); const todayKey = ymd(now);
  const metaWeek = META.week_start;
  const next = new Date(metaWeek + 'T00:00:00Z'); next.setUTCDate(next.getUTCDate() + 7);
  const nextKey = ymd(next);
  const dLeft = Math.round((Date.parse(nextKey + 'T00:00:00Z') - Date.parse(todayKey + 'T00:00:00Z')) / 86400000);
  const dEl = $('week-badge-d');
  if (dEl) {
    dEl.textContent = dLeft > 0 ? `(D-${dLeft})` : (dLeft === 0 ? 'D-day' : '새 측정 주');
    dEl.classList.toggle('due', dLeft <= 0);
  }
}
function focusSlot(k) {
  const res = state.lastRes || V10.analyze(currentText());
  if (res.slots[k] && res.slots[k].present) { toast('이미 입력글에 있는 항목입니다'); return; }
  const el = $('slot-' + k);
  if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); setTimeout(() => el.focus(), 260); }
  else toast('이미 채워진 칸입니다');
}

/* =====================================================================
   부트
   ===================================================================== */
function boot() {
  state.history = loadHistory();
  inputEl().value = DEFAULT_TEXT;
  state.sample = null;
  state.cat = 'places-dining';
  state.slots = Object.fromEntries(DIMS.map((d) => [d.key, '']));
  renderCatSelect();
  renderSampleChips();
  renderWeekBadge();
  state.holidayTried = false;
  renderHolidays();
  render();

  const sel = $('cat-select');
  if (sel) sel.addEventListener('change', () => {
    state.cat = sel.value; state.slotSig = ''; updateCatHint(); render();
    toast(`‘${catShort(state.cat)}’ GenRank 질문 ${catByKey(state.cat).questions.length}개 기준으로 다시 계산했습니다`);
  });
  const chipsBox = $('sample-chips');
  if (chipsBox) chipsBox.addEventListener('click', (e) => {
    const b = e.target.closest('.sample-chip'); if (!b) return;
    const it = INDUSTRIES.find((x) => x.id === b.dataset.id); if (!it) return;
    inputEl().value = it.text; state.sample = it.id;
    if (it.cat) { state.cat = it.cat; const s = $('cat-select'); if (s) s.value = state.cat; updateCatHint(); }
    state.slots = Object.fromEntries(DIMS.map((d) => [d.key, '']));
    state.slotSig = ''; render();
    toast(`‘${it.label}’ 문장을 넣었습니다`);
  });
  const btnClear = $('btn-clear');
  if (btnClear) btnClear.addEventListener('click', () => {
    inputEl().value = ''; state.sample = null;
    state.slots = Object.fromEntries(DIMS.map((d) => [d.key, '']));
    state.slotSig = ''; render(); inputEl().focus(); toast('내 소개글을 붙여 넣어 보세요');
  });
  let inTimer = null;
  inputEl().addEventListener('input', () => {
    state.sample = null; clearTimeout(inTimer); inTimer = setTimeout(render, 40);
  });
  const slotRows = $('slot-rows');
  if (slotRows) {
    slotRows.addEventListener('input', (e) => {
      const t = e.target; if (!t || !t.dataset || !t.dataset.slot) return;
      state.slots[t.dataset.slot] = t.value; updateCompletedOnly();
    });
    slotRows.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && e.target && e.target.classList && e.target.classList.contains('slot-input')) { e.preventDefault(); e.target.blur(); }
    });
  }
  const lineCard = $('line-card');
  if (lineCard) lineCard.addEventListener('click', (e) => {
    const b = e.target.closest('[data-slot]'); if (!b) return;
    focusSlot(b.dataset.slot);
  });
  bindClick('btn-copy-completed', copyCompleted);
  bindClick('btn-save-receipt', () => savePNGFile('receipt'));
  bindClick('btn-save-card', () => savePNGFile('card'));
  bindClick('btn-save-check', saveCheck);
  bindClick('btn-save-copy', copyTopLine);
  bindClick('btn-ics', downloadICS);
  bindClick('btn-ics-top', downloadICS);
  bindClick('btn-holiday-hours', focusHoursSlot);
  bindClick('btn-holiday-hours-2', focusHoursSlot);

  const pmClose = $('png-modal-close'); if (pmClose) pmClose.addEventListener('click', closePngModal);
  const pmClose2 = $('png-modal-close2'); if (pmClose2) pmClose2.addEventListener('click', closePngModal);
  const pmAgain = $('png-modal-again'); if (pmAgain) pmAgain.addEventListener('click', () => { savePNGFile(pmAgain.dataset.kind === 'card' ? 'card' : 'receipt', { noModal: true }); });
  const pngModalEl = $('png-modal'); if (pngModalEl) pngModalEl.addEventListener('click', (e) => { if (e.target === pngModalEl) closePngModal(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && $('png-modal') && !$('png-modal').hidden) closePngModal(); });

  window.addEventListener('offline', () => showErrorBanner(`오프라인 상태입니다 — 내장 저장본 스냅샷(측정 주 ${esc(META.week_start)})으로 처방은 그대로 됩니다.`));
  window.addEventListener('online', () => { hideWarning(); checkSnapshot(true); });

  const demo = getDemoState();
  if (demo) showDemoState(demo); else checkSnapshot(false);
  loadHolidayLive();
}
document.addEventListener('DOMContentLoaded', boot);
</script>
</body>
</html>
