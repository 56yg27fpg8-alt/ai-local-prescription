
/* =====================================================================
   「소개글 가위질」 app logic — 실시간 빨간펜 교정 · 1줄 약속 · 영수증/명함 PNG · 주간 미션
   ===================================================================== */
const $ = (id) => document.getElementById(id);
const SD = SCISSORS;
const META = SD.meta;
const DEFAULT_CAT = META.default_cat || 'services-education-art';
const DEFAULT_DONG = META.default_dong || '전주 경원동';
const TAIL = "(?:의|은|는|이|가|을|를|과|와|도|만|로|으로|에|에서|까지|부터|처럼|보다|마다|이나|나|이란|란|이랑|랑)?";
const IS_STATIC_HOST = /\.github\.io$/i.test(location.hostname);
const API_BASE = (window.GENRANK_CONFIG && window.GENRANK_CONFIG.apiBase) || '';

const state = {
  cat: DEFAULT_CAT, text: '', dong: DEFAULT_DONG, cond: '', core: '', promise: '',
  coreEdited: false, condEdited: false, textEdited: false, tab: 'receipt', demo: null
};

/* ---------- util ---------- */
function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
function escapeRe(s) { return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
let toastTimer = null;
function toast(msg) {
  const el = $('toast'); if (!el) return;
  el.textContent = msg; el.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 2600);
}
function getDemoState() {
  const v = new URLSearchParams(location.search).get('demoState');
  return (v === 'loading' || v === 'error' || v === 'empty') ? v : null;
}
function getParamCat() {
  const v = new URLSearchParams(location.search).get('cat');
  return (v && SD.cats[v]) ? v : null;
}
function kstNow() { return new Date(Date.now() + 9 * 3600 * 1000); }
function ymd(d) { return d.toISOString().slice(0, 10); }
function weekStartKey(d) {
  const dow = d.getUTCDay(); // 0 = 일요일 (GenRank 측정 주 시작)
  const s = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() - dow));
  return ymd(s);
}
function addDays(key, n) {
  const d = new Date(key + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return ymd(d);
}

/* =====================================================================
   가위질 엔진 (scripts/scissors_engine.py 와 같은 규칙)
   ===================================================================== */
const TERMS_CACHE = {};
function termsFor(catKey) {
  if (TERMS_CACHE[catKey]) return TERMS_CACHE[catKey];
  const cat = SD.cats[catKey];
  const list = [];
  (cat.protected || []).forEach((p) => { if (p) list.push({ re: new RegExp(escapeRe(p), 'g'), kind: 'protected', prio: 1, label: p }); });
  (cat.keep || []).forEach((k) => list.push({ re: new RegExp(k.pat, 'g'), kind: 'keep', prio: 0, label: k.t, term: k }));
  SD.cut_terms.forEach((t) => list.push({ re: new RegExp('(?:' + t.pat + ')' + TAIL, 'g'), kind: 'cut', prio: 2, label: t.label, term: t }));
  (cat.leaders || []).forEach((l) => {
    const nm = String(l.name || '').replace(/\s*[\(（].*?[\)）]\s*/g, '').trim();
    if (nm.length >= 3 && nm !== cat.name_ko) {
      list.push({ re: new RegExp(escapeRe(nm), 'g'), kind: 'cut', prio: 2, label: nm, brand: { name: nm, rank: l.rank, score: l.score } });
    }
  });
  TERMS_CACHE[catKey] = list;
  return list;
}

function cutReason(t, catKey, kCat, pctCat) {
  const cat = SD.cats[catKey];
  const short = cat.short || '';
  const nCat = cat.questions || 0;
  const catUrl = cat.url || ('https://www.genrank.com/ko-kr/c/' + catKey);
  const kNf = (t.by_cat_nf && t.by_cat_nf[catKey]) || 0;
  const sat = Number(META.saturated_pct || 35);
  const catEx = (t.examples || []).find((e) => e.c === catKey) || null;
  const ex = catEx || (t.examples && t.examples[0]) || null;

  if (kCat > 0 && pctCat >= sat) {
    return ex
      ? { kind: 'saturated', detail: `이 업종 질문 ${nCat}개 중 ${kCat}개(${pctCat.toFixed(1)}%)가 이 말을 씀 — 모두가 쓰는 포화 단어`, link: ex.u, linkLabel: '질문 원문 ↗', tip: ex.t }
      : { kind: 'saturated', detail: `이 업종 질문 ${nCat}개 중 ${kCat}개(${pctCat.toFixed(1)}%)가 이 말을 씀 — 모두가 쓰는 포화 단어`, link: catUrl, linkLabel: `GenRank ${short} 질문 ${nCat}개 보기 ↗`, tip: '' };
  }
  if (kCat === 0) {
    if (t.q_all === 0) {
      return { kind: 'zero', detail: 'GenRank 활성 질문 128개 중 0개(0.0%) — AI가 묻지 않는 말', link: catUrl, linkLabel: `GenRank ${short} 질문 ${nCat}개 보기 ↗`, tip: '128개 질문에 한 번도 안 나온 말 — AI는 이 말을 묻지 않습니다.' };
    }
    const ex0 = (t.examples && t.examples[0]) || null;
    if (ex0) {
      return { kind: 'zero', detail: `이 업종 질문 ${nCat}개 중 0개 · 전체 128개 중 ${t.q_all}개(${t.pct}%) — '${ex0.t}' 같은 다른 업종 질문에만`, link: ex0.u, linkLabel: '질문 원문 ↗', tip: ex0.t };
    }
    return { kind: 'zero', detail: `이 업종 질문 ${nCat}개 중 0개 · 전체 128개 중 ${t.q_all}개(${t.pct}%)`, link: catUrl, linkLabel: `GenRank ${short} 질문 ${nCat}개 보기 ↗`, tip: '' };
  }
  if (kCat > 0 && kNf === 0 && catEx) {
    return { kind: 'franchise', detail: `이 업종 질문 ${nCat}개 중 0개 — 프랜차이즈·브랜드 질문('${catEx.t}')에만 나오는 말`, link: catEx.u, linkLabel: '질문 원문 ↗', tip: catEx.t };
  }
  return { kind: 'zero', detail: `이 업종 질문 ${nCat}개 중 0개`, link: catUrl, linkLabel: `GenRank ${short} 질문 ${nCat}개 보기 ↗`, tip: '' };
}

function brandReason(b, catKey) {
  const cat = SD.cats[catKey];
  const catUrl = cat.url || ('https://www.genrank.com/ko-kr/c/' + catKey);
  const sc = (typeof b.score === 'number') ? ` (${b.score.toFixed(1)}점)` : '';
  return { kind: 'brand', detail: `GenRank ${cat.short} 상위 10곳 ${b.rank}위 브랜드명 '${b.name}'${sc} — 이미 그 브랜드가 차지한 말`, link: catUrl, linkLabel: `GenRank ${cat.short} 상위 10곳 보기 ↗`, tip: '' };
}

function cleanSurv(s) {
  s = s.replace(/\s+/g, ' ');
  s = s.replace(/\s+([,.!?·])/g, '$1');
  s = s.replace(/[,，]\s*(?=[.!?]|$)/g, '');
  s = s.replace(/([.!?])\s*[,，]+/g, '$1');
  s = s.replace(/([,.!?·])\1+/g, '$1');
  s = s.replace(/([.!?·])(?:\s*[,.!?·])+/g, '$1');
  s = s.replace(/[,，·]+(?=[.!?])/g, '');
  s = s.replace(/^[\s,，·]+/, '');
  s = s.trim();
  if (/^[\s,，、.!?~·\-—:;'"]+$/.test(s)) return '';
  return s;
}

function analyze(text, catKey) {
  const cat = SD.cats[catKey];
  const nCat = Math.max(1, cat.questions || 0);
  const sat = Number(META.saturated_pct || 35);
  const cands = [];
  termsFor(catKey).forEach((t) => {
    t.re.lastIndex = 0;
    let m;
    while ((m = t.re.exec(text)) !== null) {
      if (!m[0].length) { t.re.lastIndex++; continue; }
      cands.push({ start: m.index, end: m.index + m[0].length, kind: t.kind, prio: t.prio, label: t.label, surface: m[0], term: t.term || null, brand: t.brand || null });
    }
  });
  cands.sort((a, b) => (a.start - b.start) || ((b.end - b.start) - (a.end - a.start)) || (a.prio - b.prio));
  const chosen = [];
  let lastEnd = 0;
  cands.forEach((c) => { if (c.start >= lastEnd) { chosen.push(c); lastEnd = c.end; } });

  const pieces = [];
  let cursor = 0, cutNo = 0;
  chosen.forEach((c) => {
    if (c.start > cursor) pieces.push({ kind: 'plain', text: text.slice(cursor, c.start) });
    if (c.kind === 'cut') {
      if (c.brand) {
        cutNo += 1;
        pieces.push({ kind: 'cut', text: c.surface, no: cutNo, label: c.label, reason: brandReason(c.brand, catKey) });
      } else {
        const t = c.term;
        const kCat = (t.by_cat && t.by_cat[catKey]) || 0;
        const pctCat = kCat * 100 / nCat;
        const kNf = (t.by_cat_nf && t.by_cat_nf[catKey]) || 0;
        if (kCat === 0 || pctCat >= sat) {
          cutNo += 1;
          pieces.push({ kind: 'cut', text: c.surface, no: cutNo, label: t.label, reason: cutReason(t, catKey, kCat, pctCat) });
        } else if (kNf === 0) {
          cutNo += 1;
          pieces.push({ kind: 'cut', text: c.surface, no: cutNo, label: t.label, reason: cutReason(t, catKey, kCat, pctCat) });
        } else {
          pieces.push({ kind: 'plain', text: c.surface });
        }
      }
    } else if (c.kind === 'keep') {
      pieces.push({ kind: 'keep', text: c.surface, label: c.label, term: c.term });
    } else {
      pieces.push({ kind: 'plain', text: c.surface });
    }
    cursor = c.end;
  });
  if (cursor < text.length) pieces.push({ kind: 'plain', text: text.slice(cursor) });

  const merged = [];
  pieces.forEach((p) => {
    if (p.kind === 'plain' && !p.text) return;
    if (merged.length && p.kind === 'plain' && merged[merged.length - 1].kind === 'plain') merged[merged.length - 1].text += p.text;
    else merged.push(p);
  });

  // 요약
  const total = text.replace(/\s+/g, '').length || 1;
  let cutChars = 0, cutCount = 0;
  merged.forEach((p) => { if (p.kind === 'cut') { cutChars += p.text.length; cutCount += 1; } });
  const lines = [[]];
  merged.forEach((p) => {
    if (p.kind === 'cut') return;
    const seg = p.text;
    if (seg.indexOf('\n') >= 0) {
      const parts = seg.split('\n');
      lines[lines.length - 1].push(parts[0]);
      for (let i = 1; i < parts.length; i++) lines.push([parts[i]]);
    } else lines[lines.length - 1].push(seg);
  });
  const survLines = [];
  lines.forEach((ch) => { const s = cleanSurv(ch.join('')); if (s) survLines.push(s); });
  const coreList = [];
  merged.forEach((p) => { if (p.kind === 'keep') { const t = p.text.trim(); if (t && coreList.indexOf(t) < 0) coreList.push(t); } });

  return {
    pieces: merged,
    cutPct: Math.round(cutChars * 100 / total),
    cutCount: cutCount,
    cutChars: cutChars,
    totalChars: total,
    surviveLines: survLines,
    core: coreList.join('·'),
    keepLabels: (() => { const seen = [], out = []; merged.forEach((p) => { if (p.kind === 'keep' && seen.indexOf(p.label) < 0) { seen.push(p.label); out.push(p); } }); return out; })()
  };
}

/* ---------- 교정 결과 렌더 ---------- */
function manuscriptHTML(res) {
  if (!state.text.trim()) {
    return '<span class="sc-empty">붙여 넣은 문장이 비어 있어요 — 소개글을 붙여 넣으면 여기에 빨간 줄이 그어집니다.</span>';
  }
  let out = '';
  res.pieces.forEach((p) => {
    if (p.kind === 'cut') {
      const tip = `${p.no}. ${p.label} — ${p.reason.detail}`;
      out += `<del class="sc-cut" title="${esc(tip)}" aria-label="${esc(tip)}" data-no="${p.no}">${esc(p.text)}<span class="sc-cutno" aria-hidden="true">${p.no}</span></del>`;
    } else if (p.kind === 'keep') {
      const k = p.term;
      const tip = (k && k.q && k.q[0]) ? `GenRank 질문에 실제로 나오는 말 — '${k.q[0].t}'` : 'GenRank 질문에 실제로 나오는 말';
      out += `<mark class="sc-keep" title="${esc(tip)}">${esc(p.text)}</mark>`;
    } else out += esc(p.text);
  });
  return out;
}

function renderProof(res) {
  const stats = $('sc-stats');
  const manu = $('sc-manuscript');
  const reasons = $('sc-reasons');
  const keeps = $('sc-keeps');
  if (!stats || !manu) return;
  const empty = !state.text.trim();
  if (empty) {
    stats.innerHTML = '<span class="big">가위질 0%</span><span class="sep">—</span><span class="muted">아직 붙여 넣은 문장이 없어요</span>';
  } else if (res.cutCount === 0) {
    stats.innerHTML = '<span class="big">가위질 0%</span><span class="sep">—</span><span class="muted">지울 뻔한 말이 없어요 · 남은 알맹이 ' + res.surviveLines.length + '줄</span>';
  } else {
    stats.innerHTML = `<span class="big">가위질 ${res.cutPct}%</span><span class="sep">—</span><span class="muted">뻔한 말 ${res.cutCount}개 제거</span><span class="sep">·</span><span class="muted">남은 알맹이 ${res.surviveLines.length}줄</span>`;
  }
  manu.innerHTML = manuscriptHTML(res);

  const cuts = res.pieces.filter((p) => p.kind === 'cut');
  if (!cuts.length) {
    reasons.innerHTML = '<li class="sc-reason"><span class="no" aria-hidden="true">✓</span><span class="detail">' +
      (empty ? '소개글을 붙여 넣으면 여기에 빨간 줄의 이유가 하나씩 붙습니다.' : '빨간 줄로 지울 뻔한 말이 없어요 — 이 문장은 이미 알맹이입니다.') + '</span></li>';
  } else {
    reasons.innerHTML = cuts.map((p) => {
      const r = p.reason;
      return `<li class="sc-reason"><span class="no" aria-hidden="true">${p.no}</span><span><span class="word">${esc(p.label)}</span><span class="detail">${esc(r.detail)}</span> <a class="src" href="${esc(r.link)}" target="_blank" rel="noopener" title="${esc(r.tip || r.detail)}">${esc(r.linkLabel)}</a></span></li>`;
    }).join('');
  }

  const cat = SD.cats[state.cat];
  if (empty) {
    keeps.innerHTML = '<li class="sc-keeps-empty">소개글을 붙여 넣으면 GenRank 활성 질문에 실제로 나오는 말이 초록 형광펜으로 남습니다.</li>';
  } else if (!res.keepLabels.length) {
    const ex = (cat.keep || []).slice(0, 4).map((k) => k.t).join(', ');
    keeps.innerHTML = `<li class="sc-keeps-empty">살아남은 구체 단어가 없어요 — 이 업종 GenRank 질문에 실제로 나오는 말(예: ${esc(ex)})을 소개글에 넣어 보세요.</li>`;
  } else {
    keeps.innerHTML = res.keepLabels.map((p) => {
      const k = p.term || (cat.keep || []).find((x) => x.t === p.label);
      if (!k || !k.q || !k.q.length) return `<li class="sc-keep-item"><b>${esc(p.label)}</b></li>`;
      return `<li><a class="sc-keep-item" href="${esc(k.q[0].u)}" target="_blank" rel="noopener" title="GenRank 질문 원문: ${esc(k.q[0].t)}"><b>${esc(k.t)}</b><span class="kc">질문 ${k.n}개</span><span class="arr" aria-hidden="true">↗</span></a></li>`;
    }).join('');
  }
  const sv = $('sc-survive');
  if (sv) sv.textContent = res.surviveLines.length ? ('남은 줄 — ' + res.surviveLines.map((l) => '“' + l + '”').join(' · ')) : '남은 줄이 없어요';
}

/* ---------- 카테고리 칩 · 조건 예시 ---------- */
function autoGrow() {
  const ta = $('bio-input'); if (!ta) return;
  ta.style.height = 'auto';
  const h = Math.min(Math.max(ta.scrollHeight + 2, 72), 230);
  ta.style.height = h + 'px';
}
function scrollChipIntoView() {
  const box = $('cat-chips'); if (!box) return;
  const el = box.querySelector('.cat-chip[aria-checked="true"]');
  if (el) box.scrollLeft = Math.max(0, el.offsetLeft - 10);
}
function renderChips() {
  const box = $('cat-chips'); if (!box) return;
  box.innerHTML = CAT_KEYS.map((k) => {
    const c = SD.cats[k];
    return `<button class="cat-chip" type="button" role="radio" data-cat="${esc(k)}" aria-checked="${k === state.cat ? 'true' : 'false'}" aria-label="${esc(c.short)} — 활성 질문 ${c.questions}개">${esc(c.short)}<span class="cc-q" aria-hidden="true">${c.questions}</span></button>`;
  }).join('');
  requestAnimationFrame(scrollChipIntoView);
}

function renderPresets() {
  const box = $('sc-presets'); if (!box) return;
  const cat = SD.cats[state.cat];
  const cur = $('inp-cond').value.trim();
  box.innerHTML = '<span class="lbl">조건 예시</span>' + (cat.presets || []).map((p) =>
    `<button class="preset-chip" type="button" data-cond="${esc(p)}" aria-pressed="${p === cur ? 'true' : 'false'}">${esc(p)}</button>`
  ).join('');
}

/* ---------- 1줄 약속 ---------- */
function fitInput(el) {
  const n = Math.max(3, (el.value || '').length);
  const maxEm = window.innerWidth < 700 ? 13 : 24;
  el.style.width = Math.min(maxEm, n + 1) + 'em';
}
function promiseLine() {
  const dong = $('inp-dong').value.trim();
  const core = $('inp-core').value.trim();
  const cond = $('inp-cond').value.trim();
  const head = [dong, core].filter(Boolean).join(' · ');
  return cond ? (head ? head + ' — ' + cond : cond) : head;
}
function updatePromise() {
  ['inp-dong', 'inp-core', 'inp-cond'].forEach((id) => { const el = $(id); if (el) fitInput(el); });
  state.dong = $('inp-dong').value.trim();
  state.core = $('inp-core').value.trim();
  state.cond = $('inp-cond').value.trim();
  state.promise = promiseLine();
  const cur = state.cond;
  document.querySelectorAll('#sc-presets .preset-chip').forEach((b) => b.setAttribute('aria-pressed', b.dataset.cond === cur ? 'true' : 'false'));
  scheduleDraw();
}

function persistDraft() {
  lsSet('sc:draft', JSON.stringify({
    cat: state.cat, text: state.text, dong: state.dong, core: state.core, cond: state.cond,
    coreEdited: state.coreEdited, condEdited: state.condEdited, textEdited: state.textEdited, ts: Date.now()
  }));
}
function restoreDraft() {
  try {
    const raw = lsGet('sc:draft'); if (!raw) return null;
    const d = JSON.parse(raw); if (!d || !SD.cats[d.cat]) return null;
    return d;
  } catch (e) { return null; }
}

function refresh(opts) {
  opts = opts || {};
  state.text = $('bio-input').value;
  const res = analyze(state.text, state.cat);
  state.lastRes = res;
  renderProof(res);
  if (!state.coreEdited) {
    $('inp-core').value = res.core;
  }
  updatePromise();
  autoGrow();
  const fq = $('promise-fact-q');
  if (fq) {
    const tq = SD.cats[state.cat].top_question;
    fq.textContent = tq ? (`이 업종 1순위 질문은 “${tq.t}”` + (typeof tq.sc === 'number' ? `(질문 영향력 ${tq.sc})` : '') + ' — 그래서 동네를 문장 맨 앞에 박습니다.') : '그래서 동네를 문장 맨 앞에 박습니다.';
  }
  if (!opts.skipDraft) persistDraft();
}

function selectCat(key) {
  if (!SD.cats[key] || key === state.cat) return;
  const prev = SD.cats[state.cat];
  const cur = state.text != null ? $('bio-input').value : '';
  const wasExample = (!cur.trim() || cur.trim() === prev.example_bio.trim());
  state.cat = key;
  const cat = SD.cats[key];
  if (wasExample) {
    $('bio-input').value = cat.example_bio;
    state.text = cat.example_bio;
    state.textEdited = false;
  }
  if (!state.condEdited) {
    $('inp-cond').value = cat.condition;
    state.cond = cat.condition;
  }
  state.coreEdited = false;
  renderChips();
  renderPresets();
  refresh();
}

/* ---------- 복사 ---------- */
async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; }
  } catch (e) {}
  try {
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', '');
    ta.style.position = 'fixed'; ta.style.left = '-9999px'; ta.style.top = '0';
    document.body.appendChild(ta); ta.focus(); ta.select();
    const ok = document.execCommand('copy'); ta.remove();
    return ok;
  } catch (e) { return false; }
}
function setCopyStatus(msg) {
  const el = $('copy-status'); if (!el) return;
  el.textContent = msg; el.classList.add('on');
  clearTimeout(setCopyStatus._t);
  setCopyStatus._t = setTimeout(() => { el.textContent = ''; el.classList.remove('on'); }, 5000);
}
function shareText() {
  const res = state.lastRes || analyze(state.text, state.cat);
  const head = `✂ 소개글 가위질 결과 — 가위질 ${res.cutPct}% (뻔한 말 ${res.cutCount}개 제거 · 남은 알맹이 ${res.surviveLines.length}줄)`;
  const line = state.promise || promiseLine();
  const url = 'https://56yg27fpg8-alt.github.io/ai-local-prescription/';
  return [head, line, `내 소개글에서 AI가 이미 뺏어 간 뻔한 말만 빨간 줄로 지워 드립니다 → ${url}`, '출처: GenRank.com (측정 주 ' + META.week_start + ' · 방법론 v' + META.methodology_version + ')'].join('\n');
}

/* =====================================================================
   영수증 · 명함 PNG (Canvas)
   ===================================================================== */
const SERIF = "'Hahmlet','Noto Serif CJK KR','Noto Serif KR','Nanum Myeongjo',serif";
const SANS = "'Pretendard','Pretendard Variable','Noto Sans CJK KR','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif";
const MONO = "'JetBrains Mono','Noto Sans Mono CJK KR',ui-monospace,Consolas,monospace";
const INK = '#1E2421', FOREST = '#1B4332', FOREST2 = '#2D6A4F', PEN = '#C9332A', MUTED = '#6B655C', PAPER = '#FBF8F1', PAPER2 = '#F4EFE1';

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h); ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath();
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
function dashHLine(ctx, x1, x2, y, color, dash) {
  ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = 2.5; ctx.setLineDash(dash || [10, 8]);
  ctx.beginPath(); ctx.moveTo(x1, y); ctx.lineTo(x2, y); ctx.stroke(); ctx.restore();
}
function drawScissors(ctx, cx, cy, r, color) {
  ctx.save(); ctx.strokeStyle = color; ctx.fillStyle = color; ctx.lineWidth = Math.max(3, r * 0.16); ctx.lineCap = 'round';
  ctx.beginPath(); ctx.arc(cx - r * 0.55, cy - r * 0.55, r * 0.36, 0, Math.PI * 2); ctx.stroke();
  ctx.beginPath(); ctx.arc(cx - r * 0.55, cy + r * 0.55, r * 0.36, 0, Math.PI * 2); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(cx - r * 0.3, cy - r * 0.32); ctx.lineTo(cx + r * 0.95, cy + r * 0.62);
  ctx.moveTo(cx - r * 0.3, cy + r * 0.32); ctx.lineTo(cx + r * 0.95, cy - r * 0.62); ctx.stroke();
  ctx.restore();
}
function noiseDots(ctx, W, H) {
  ctx.save();
  for (let i = 0; i < 260; i++) {
    const x = (i * 7919) % W, y = (i * 104729) % H;
    ctx.fillStyle = (i % 3 === 0) ? 'rgba(27,67,50,.035)' : 'rgba(201,51,42,.03)';
    ctx.fillRect(x, y, 2, 2);
  }
  ctx.restore();
}

function drawReceipt(ctx, W, H) {
  const x = 48, y = 36, w = W - 96, h = H - 72;
  ctx.fillStyle = '#E7E0CF'; ctx.fillRect(0, 0, W, H);
  // 종이
  ctx.save();
  ctx.shadowColor = 'rgba(30,36,33,.22)'; ctx.shadowBlur = 26; ctx.shadowOffsetY = 10;
  ctx.fillStyle = '#FDFBF5';
  const teeth = 20, tw = w / teeth, th = 18;
  ctx.beginPath();
  ctx.moveTo(x, y + th);
  for (let i = 0; i < teeth; i++) {
    ctx.lineTo(x + tw * i + tw / 2, y);
    ctx.lineTo(x + tw * (i + 1), y + th);
  }
  ctx.lineTo(x + w, y + h); ctx.lineTo(x, y + h); ctx.closePath(); ctx.fill();
  ctx.restore();
  noiseDots(ctx, W, H);

  const cx = W / 2;
  ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';

  // header
  ctx.fillStyle = INK; ctx.font = `800 46px ${SERIF}`;
  ctx.fillText('소개글 가위질', cx, 128);
  ctx.fillStyle = MUTED; ctx.font = `700 20px ${MONO}`;
  ctx.fillText('RECEIPT  ·  영수증 하단 문구', cx, 162);
  dashHLine(ctx, x + 64, x + w - 64, 190, '#B9B2A2');

  // promise line
  ctx.fillStyle = FOREST; ctx.font = `800 44px ${SERIF}`;
  const pl = wrapLines(ctx, state.promise || promiseLine(), w - 150);
  let yy = 262;
  pl.slice(0, 4).forEach((ln) => { ctx.fillText(ln, cx, yy); yy += 58; });

  dashHLine(ctx, x + 64, x + w - 64, yy - 12, '#B9B2A2');
  yy += 42;

  const res = state.lastRes || analyze(state.text, state.cat);
  ctx.fillStyle = PEN; ctx.font = `800 30px ${SANS}`;
  ctx.fillText(`가위질 ${res.cutPct}% — 뻔한 말 ${res.cutCount}개 제거 · 남은 알맹이 ${res.surviveLines.length}줄`, cx, yy);
  yy += 44;
  ctx.fillStyle = INK; ctx.font = `600 23px ${SANS}`;
  ctx.fillText(`GenRank 활성 질문 128개 · 상위 10곳 150슬롯 실측`, cx, yy);
  yy += 34;
  ctx.fillStyle = MUTED; ctx.font = `600 21px ${MONO}`;
  ctx.fillText(`측정 주 ${META.week_start} · 방법론 v${META.methodology_version}`, cx, yy);
  yy += 26;
  dashHLine(ctx, x + 64, x + w - 64, yy, '#B9B2A2');
  yy += 46;

  // 뻔한 말 제거 내역 (영수증 품목처럼)
  const cuts = res.pieces.filter((p) => p.kind === 'cut');
  ctx.textAlign = 'left';
  ctx.fillStyle = MUTED; ctx.font = `700 21px ${MONO}`;
  ctx.fillText(`뻔한 말 제거 내역  ·  ${cuts.length}개`, x + 78, yy);
  yy += 42;
  const colW = (w - 150) / 2;
  const rows = Math.ceil(cuts.length / 2);
  ctx.font = `600 27px ${SANS}`;
  cuts.slice(0, 14).forEach((p, i) => {
    const col = i < rows ? 0 : 1;
    const row = i % rows;
    const tx = x + 84 + col * colW;
    const ty = yy + row * 40;
    const word = p.label.length > 12 ? p.label.slice(0, 11) + '…' : p.label;
    ctx.fillStyle = INK;
    ctx.fillText(word, tx, ty);
    const tw2 = ctx.measureText(word).width;
    ctx.save();
    ctx.strokeStyle = PEN; ctx.lineWidth = 3; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(tx - 2, ty - 9); ctx.lineTo(tx + tw2 + 2, ty - 9); ctx.stroke();
    ctx.restore();
  });
  yy += rows * 40 + 4;
  ctx.fillStyle = FOREST; ctx.font = `700 25px ${SANS}`;
  ctx.fillText(`남은 알맹이 — ${res.core || '없음'}`, x + 84, yy + 8);
  yy += 28;
  dashHLine(ctx, x + 64, x + w - 64, yy, '#B9B2A2');
  yy += 48;

  // 발급번호
  const now = kstNow();
  const no = String(now.getUTCFullYear()) + String(now.getUTCMonth() + 1).padStart(2, '0') + String(now.getUTCDate()).padStart(2, '0') + '-0396';
  ctx.textAlign = 'center';
  ctx.fillStyle = INK; ctx.font = `700 24px ${MONO}`;
  ctx.fillText(`No. ${no}`, cx, yy);
  yy += 28;

  // barcode
  ctx.save();
  let bx = cx - 250; let seed = 7;
  for (let i = 0; i < 70; i++) {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    const bw = 2 + (seed % 5);
    ctx.fillStyle = INK; ctx.fillRect(bx, yy, bw, 58);
    bx += bw + 2 + ((seed >> 3) % 4);
    if (bx > cx + 250) break;
  }
  ctx.restore();
  yy += 96;

  ctx.fillStyle = FOREST; ctx.font = `800 24px ${SANS}`;
  ctx.fillText('출처: GenRank.com', cx, yy);
  ctx.fillStyle = MUTED; ctx.font = `500 19px ${SANS}`;
  ctx.fillText('이 문장은 GenRank.com 실제 질문 128개와 대조해 살아남은 한 줄입니다', cx, yy + 30);
}

function drawCard(ctx, W, H) {
  ctx.fillStyle = '#E7E0CF'; ctx.fillRect(0, 0, W, H);
  ctx.save();
  ctx.shadowColor = 'rgba(30,36,33,.22)'; ctx.shadowBlur = 26; ctx.shadowOffsetY = 10;
  ctx.fillStyle = PAPER; roundRect(ctx, 44, 36, W - 88, H - 72, 20); ctx.fill();
  ctx.restore();
  noiseDots(ctx, W, H);
  ctx.save();
  ctx.strokeStyle = FOREST; ctx.lineWidth = 3; roundRect(ctx, 66, 58, W - 132, H - 116, 12); ctx.stroke();
  ctx.restore();

  // left block
  const lx = 116;
  ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = PEN; ctx.font = `700 23px ${MONO}`;
  ctx.fillText('우리 동네 · 오프라인 약속 한 줄', lx, 146);

  const dong = ($('inp-dong').value || '').trim() || DEFAULT_DONG;
  const core = ($('inp-core').value || '').trim();
  const cond = ($('inp-cond').value || '').trim();

  ctx.fillStyle = PEN; ctx.font = `800 80px ${SERIF}`;
  ctx.fillText(dong, lx, 254);
  if (core) {
    ctx.fillStyle = FOREST; ctx.font = `700 42px ${SERIF}`;
    const cl = wrapLines(ctx, core, 760);
    let cyy = 322;
    cl.slice(0, 2).forEach((ln) => { ctx.fillText(ln, lx, cyy); cyy += 56; });
  }
  ctx.fillStyle = PEN; ctx.fillRect(lx, 402, 110, 5);

  ctx.fillStyle = INK; ctx.font = `700 46px ${SERIF}`;
  const lines = wrapLines(ctx, cond, 780);
  let y2 = 486;
  lines.slice(0, 2).forEach((ln) => { ctx.fillText(ln, lx, y2); y2 += 62; });

  const res = state.lastRes || analyze(state.text, state.cat);
  const cutLabels = res.pieces.filter((p) => p.kind === 'cut').map((p) => p.label);
  if (cutLabels.length) {
    ctx.fillStyle = PEN; ctx.font = `700 21px ${MONO}`;
    ctx.fillText(`빼낸 뻔한 말 ${res.cutCount}개`, lx, 610);
    ctx.fillStyle = MUTED; ctx.font = `600 22px ${SANS}`;
    const cl2 = wrapLines(ctx, cutLabels.slice(0, 9).join(' · ') + (cutLabels.length > 9 ? ' …' : ''), 820);
    let ly = 646;
    cl2.slice(0, 2).forEach((ln) => { ctx.fillText(ln, lx, ly); ly += 32; });
  }
  ctx.fillStyle = MUTED; ctx.font = `600 21px ${MONO}`;
  ctx.fillText(`가위질 ${res.cutPct}% · 뻔한 말 ${res.cutCount}개 제거 · GenRank 활성 질문 128개 실측 · 측정 주 ${META.week_start}`, lx, H - 96);

  // right: QR 자리
  const qx = W - 356, qy = 168, qs = 232;
  ctx.save();
  ctx.strokeStyle = '#9AA39B'; ctx.lineWidth = 3; ctx.setLineDash([10, 8]);
  roundRect(ctx, qx, qy, qs, qs, 14); ctx.stroke();
  ctx.restore();
  ctx.textAlign = 'center';
  ctx.fillStyle = '#9AA39B'; ctx.font = `800 58px ${MONO}`;
  ctx.fillText('QR', qx + qs / 2, qy + qs / 2 - 2);
  ctx.font = `700 24px ${MONO}`;
  ctx.fillText('자리', qx + qs / 2, qy + qs / 2 + 40);
  ctx.fillStyle = MUTED; ctx.font = `600 19px ${SANS}`;
  ctx.fillText('네이버 플레이스 · 인스타 링크', qx + qs / 2, qy + qs + 40);
  ctx.fillText('넣는 자리 (10mm)', qx + qs / 2, qy + qs + 68);

  // bottom right: 출처 + 가위
  ctx.fillStyle = FOREST; ctx.font = `800 22px ${SANS}`;
  ctx.fillText(`출처: GenRank.com`, qx + qs / 2, H - 136);
  ctx.fillStyle = MUTED; ctx.font = `600 18px ${SANS}`;
  ctx.fillText(`방법론 v${META.methodology_version}`, qx + qs / 2, H - 108);
  drawScissors(ctx, W - 112, 108, 22, PEN);
}

function drawPNG() {
  const cv = $('png-canvas'); if (!cv) return;
  const ctx = cv.getContext('2d');
  if (!ctx) return;
  if (state.tab === 'receipt') {
    if (cv.width !== 900) { cv.width = 900; cv.height = 1200; }
    drawReceipt(ctx, 900, 1200);
  } else {
    if (cv.width !== 1440) { cv.width = 1440; cv.height = 810; }
    drawCard(ctx, 1440, 810);
  }
  const note = $('png-note');
  if (note) note.textContent = state.tab === 'receipt'
    ? '영수증 하단 문구 — 900 × 1200 PNG (열전사 영수증 질감 · 발급번호 · 출처: GenRank.com)'
    : '명함·안내문 뒷면 — 1440 × 810 PNG (동네 · 약속 한 줄 · QR 자리 · 출처: GenRank.com)';
}
let drawTimer = null;
function scheduleDraw() {
  clearTimeout(drawTimer);
  drawTimer = setTimeout(() => { try { drawPNG(); } catch (e) {} }, 90);
}

function savePNG() {
  const cv = $('png-canvas'); if (!cv) return;
  const name = state.tab === 'receipt' ? '소개글가위질_영수증_하단문구.png' : '소개글가위질_명함_안내문.png';
  const done = (blob) => {
    if (!blob) { toast('PNG 저장에 실패했어요 — 다시 눌러 주세요.'); return; }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
    toast('PNG 저장 — ' + name);
  };
  if (cv.toBlob) cv.toBlob(done, 'image/png');
  else { const a = document.createElement('a'); a.href = cv.toDataURL('image/png'); a.download = name; a.click(); }
}

/* =====================================================================
   이번 주 미션 (localStorage · 주차별 스트릭)
   ===================================================================== */
let MISSION_BASE = META.week_start || weekStartKey(kstNow());
function missionWeekKey() { return weekStartKey(kstNow()); }
function missionWeekNo(key) {
  const a = new Date(MISSION_BASE + 'T00:00:00Z').getTime();
  const b = new Date(key + 'T00:00:00Z').getTime();
  return Math.max(1, Math.round((b - a) / (7 * 86400000)) + 1);
}
function missionDone(key) { return lsGet('sc:mission:' + key) === '1'; }
function missionSet(key, on) { lsSet('sc:mission:' + key, on ? '1' : '0'); }
function missionStreak(key) {
  let n = 0, k = missionDone(key) ? key : addDays(key, -7);
  for (let i = 0; i < 60; i++) { if (!missionDone(k)) break; n += 1; k = addDays(k, -7); }
  return n;
}
function renderMission() {
  const wk = missionWeekKey();
  const no = missionWeekNo(wk);
  const done = missionDone(wk);
  const streak = missionStreak(wk);
  const badgeText = `${no}주차 ${done ? 1 : 0}/1` + (streak > 0 ? ` · ${streak}주 연속` : '');
  const btext = $('mission-badge-text');
  if (btext) btext.textContent = badgeText;
  const badge = $('mission-badge');
  if (badge) badge.classList.toggle('done', done);
  const wl = $('mission-weeklabel');
  if (wl) wl.textContent = `${no}주차 · ${wk} 주`;
  const mc = $('mission-count');
  if (mc) mc.textContent = `${done ? 1 : 0} / 1`;
  const st = $('mission-streak-text');
  if (st) st.textContent = `연속 ${streak}주`;
  const chk = $('mission-check');
  if (chk) chk.setAttribute('aria-pressed', done ? 'true' : 'false');
  const box = $('mission-streak');
  if (box) {
    let h = '';
    for (let i = 1; i <= Math.max(no, 4); i++) {
      const k = addDays(MISSION_BASE, (i - 1) * 7);
      h += `<span class="wk${missionDone(k) ? ' on' : ''}${i === no ? ' now' : ''}" title="${k} 주">${i}주</span>`;
    }
    box.innerHTML = h;
  }
}
function openMission() {
  cropMission();
  $('mission-modal').hidden = false;
  const c = $('mission-close'); if (c) c.focus();
}
function cropMission() { renderMission(); }
function closeMission() { $('mission-modal').hidden = true; const b = $('mission-badge'); if (b) b.focus(); }
function toggleMission() {
  const wk = missionWeekKey();
  const on = !missionDone(wk);
  missionSet(wk, on);
  renderMission();
  toast(on ? `이번 주 미션 완료 — ${missionWeekNo(wk)}주차 1/1 · ${missionStreak(wk)}주 연속` : '이번 주 미션 체크를 해제했어요');
}

/* =====================================================================
   상태 UI (?demoState=loading|error|empty) · 스냅샷 확인
   ===================================================================== */
function showWarning(html) { const el = $('live-warning'); if (!el) return; el.innerHTML = html; el.hidden = false; }
function hideWarning() { const el = $('live-warning'); if (!el) return; el.hidden = true; el.innerHTML = ''; }
function setStatusNote(txt) { const el = $('status-note'); if (el) el.textContent = txt; }

function hideInteractiveForState(hide) {
  ['sc-proof', 'sc-promise', 'sc-png'].forEach((id) => { const el = $(id); if (el) el.hidden = hide; });
}
function showDemoState(kind) {
  const box = $('demo-state'); if (!box) return;
  state.demo = kind;
  if (kind === 'loading') {
    box.className = 'demo-state loading'; box.hidden = false;
    box.innerHTML = `<div class="spinner" aria-hidden="true"></div>
      <span class="ds-title">실시간 API 응답을 기다리는 중입니다 (평균 1~2초)...</span>
      <span class="ds-sub">GenRank.com API v2에서 이번 주 질문과 상위 10곳을 불러오고 있어요. 잠시만 기다려 주세요.</span>`;
    hideInteractiveForState(true);
  } else if (kind === 'error') {
    box.hidden = true; box.innerHTML = '';
    hideInteractiveForState(false);
    showWarning(`<b>실시간 서버 연결 실패 — 최근 검증 스냅샷(${esc(META.week_start)}, 방법론 v${esc(META.methodology_version)})으로 자동 전환했습니다.</b> 화면의 빨간펜 결과와 1줄 약속 문장은 그대로 사용할 수 있습니다.`);
    setStatusNote('실시간 연결 실패 → 최근 검증 스냅샷 자동 전환');
  } else if (kind === 'empty') {
    box.className = 'demo-state empty'; box.hidden = false;
    box.innerHTML = `<span class="ds-title">가위질할 문장이 비어 있어요 — 소개글을 붙여 넣거나 예시로 다시 채워 보세요.</span>
      <span class="ds-sub">소개글이 비어 있으면 빨간 줄을 그을 문장이 없습니다. '예시 소개글로 다시 채우기'를 누르면 기본값(미술학원 · 전주 경원동)으로 돌아가 바로 다시 잘립니다.</span>
      <button type="button" class="ds-btn" id="ds-reset">예시 소개글로 다시 채우기</button>`;
    $('bio-input').value = ''; state.text = '';
    hideInteractiveForState(true);
    const rb = $('ds-reset'); if (rb) rb.addEventListener('click', resetDemoState);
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
  hideWarning(); hideInteractiveForState(false);
  state.cat = DEFAULT_CAT; state.demo = null;
  const cat = SD.cats[state.cat];
  $('bio-input').value = cat.example_bio; state.text = cat.example_bio;
  $('inp-dong').value = DEFAULT_DONG; state.dong = DEFAULT_DONG;
  $('inp-cond').value = cat.condition; state.cond = cat.condition;
  state.coreEdited = false; state.condEdited = false; state.textEdited = false;
  renderChips(); renderPresets(); refresh();
  setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · data/genrank_snapshot.json 확인됨`);
  toast('예시 소개글(미술학원 · 전주 경원동)로 되돌렸어요');
}

async function checkSnapshot() {
  if (!/^https?:$/.test(location.protocol)) { setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 내장 스냅샷 사용 중`); return; }
  try {
    const r = await fetch('data/genrank_snapshot.json', { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const snap = await r.json();
    const wk = snap && snap.meta && snap.meta.week_start;
    if (wk && wk > META.week_start) {
      showWarning(`<b>새 측정 주(${esc(wk)})가 열렸습니다.</b> 이 화면은 ${esc(META.week_start)} 스냅샷으로 자르고 있어요 — 새로고침하면 새 주 질문으로 다시 잘립니다.`);
      setStatusNote(`새 측정 주 ${wk} 감지 — 새로고침하면 최신 질문으로 갱신`);
    } else if (wk) {
      setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · data/genrank_snapshot.json 확인됨 (측정 주 ${wk})`);
    }
    lsSet('sc:lastcheck', String(Date.now()));
  } catch (e) {
    setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 스냅샷 파일 확인 실패 — 내장 스냅샷으로 계속 사용`);
  }
}

/* =====================================================================
   부트
   ===================================================================== */
function boot() {
  const draft = restoreDraft();
  const pCat = getParamCat();
  state.cat = pCat || (draft && SD.cats[draft.cat] ? draft.cat : DEFAULT_CAT);
  const cat = SD.cats[state.cat];
  const useDraft = draft && draft.cat === state.cat && draft.text;
  state.text = useDraft ? draft.text : cat.example_bio;
  $('bio-input').value = state.text;
  state.dong = (draft && draft.dong) ? draft.dong : DEFAULT_DONG;
  $('inp-dong').value = state.dong;
  state.cond = (useDraft && draft.cond) ? draft.cond : cat.condition;
  $('inp-cond').value = state.cond;
  state.condEdited = !!(useDraft && draft.condEdited);
  state.coreEdited = !!(useDraft && draft.coreEdited);
  if (useDraft && draft.coreEdited && draft.core) $('inp-core').value = draft.core;

  // 정적 값
  $('sc-week').textContent = META.week_start || '—';
  const pw = $('proof-week'); if (pw) pw.textContent = META.week_start || '—';
  $('foot-week').textContent = META.week_start || '—';
  $('foot-mv').textContent = 'v' + (META.methodology_version || '—');
  $('foot-qcount').textContent = META.facts ? META.facts.active_questions : '128';
  setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 내장 스냅샷 사용 중`);

  const fl = $('foot-cat-links');
  if (fl) fl.innerHTML = CAT_KEYS.map((k) => `<a href="c/${esc(k)}/" style="margin-right:10px;white-space:nowrap">${esc(SHORT[k])}</a>`).join('');

  renderChips();
  renderPresets();
  renderMission();
  refresh({ skipDraft: true });

  // 이벤트: 업종 칩
  $('cat-chips').addEventListener('click', (e) => {
    const b = e.target.closest('.cat-chip'); if (!b) return;
    selectCat(b.dataset.cat);
  });
  // 소개글 입력 (실시간)
  let inTimer = null;
  $('bio-input').addEventListener('input', () => {
    state.textEdited = true;
    clearTimeout(inTimer);
    inTimer = setTimeout(() => refresh(), 40);
  });
  // 약속 한 줄 입력
  ['inp-dong', 'inp-core', 'inp-cond'].forEach((id) => {
    const el = $(id); if (!el) return;
    el.addEventListener('input', () => {
      if (id === 'inp-core') state.coreEdited = true;
      if (id === 'inp-cond') state.condEdited = true;
      updatePromise(); persistDraft();
    });
    el.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); el.blur(); } });
  });
  $('sc-presets').addEventListener('click', (e) => {
    const b = e.target.closest('.preset-chip'); if (!b) return;
    $('inp-cond').value = b.dataset.cond;
    state.condEdited = false;
    updatePromise(); persistDraft();
  });
  // 복사 · 공유 · 되돌리기
  $('btn-copy').addEventListener('click', async () => {
    const line = state.promise || promiseLine();
    if (!line) { toast('복사할 약속 문장이 비어 있어요'); return; }
    const ok = await copyText(line);
    if (ok) { setCopyStatus('복사했어요 — "' + line + '"'); toast('약속 문장을 복사했어요'); }
    else { setCopyStatus('복사가 막혔어요 — 아래 문장을 길게 눌러 직접 복사해 주세요: ' + line); }
  });
  $('btn-share').addEventListener('click', async () => {
    const ok = await copyText(shareText());
    if (ok) { setCopyStatus('단톡 공유 문구를 복사했어요 — 가위질 %와 약속 한 줄이 함께 들어 있습니다.'); toast('공유 문구를 복사했어요'); }
    else toast('복사가 막혔어요 — 잠시 후 다시 눌러 주세요');
  });
  $('btn-reset').addEventListener('click', () => {
    const c = SD.cats[state.cat];
    $('bio-input').value = c.example_bio; state.text = c.example_bio;
    $('inp-dong').value = DEFAULT_DONG; state.dong = DEFAULT_DONG;
    $('inp-cond').value = c.condition; state.cond = c.condition;
    state.coreEdited = false; state.condEdited = false; state.textEdited = false;
    renderPresets(); refresh();
    toast('예시 소개글로 되돌렸어요');
  });
  // PNG 탭
  document.querySelectorAll('.sc-tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      state.tab = tab.dataset.tab;
      document.querySelectorAll('.sc-tab').forEach((t) => t.setAttribute('aria-selected', t === tab ? 'true' : 'false'));
      const stage = $('png-stage'); if (stage) stage.setAttribute('aria-labelledby', tab.id);
      drawPNG();
    });
  });
  $('btn-png').addEventListener('click', savePNG);
  // 주간 미션 모달
  $('mission-badge').addEventListener('click', openMission);
  $('mission-close').addEventListener('click', closeMission);
  $('mission-check').addEventListener('click', toggleMission);
  $('mission-modal').addEventListener('click', (e) => { if (e.target === $('mission-modal')) closeMission(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('mission-modal').hidden) closeMission(); });

  window.addEventListener('resize', () => { ['inp-dong', 'inp-core', 'inp-cond'].forEach((id) => { const el = $(id); if (el) fitInput(el); }); scheduleDraw(); });
  window.addEventListener('offline', () => showWarning(`<b>오프라인 상태입니다.</b> 내장 스냅샷(측정 주 ${esc(META.week_start)})으로 가위질은 그대로 됩니다.`));
  window.addEventListener('online', () => { hideWarning(); checkSnapshot(); });

  // 폰트 준비 후 캔버스 한 번 더
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { try { drawPNG(); } catch (e) {} }).catch(() => {});
  drawPNG();

  // demoState ?demoState=loading|error|empty
  const demo = getDemoState();
  if (demo) showDemoState(demo);
  else checkSnapshot();
}

document.addEventListener('DOMContentLoaded', boot);
</script>
</body>
</html>
