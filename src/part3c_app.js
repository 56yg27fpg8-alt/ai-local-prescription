
/* =====================================================================
   「소개글 가위질」 app logic — 실시간 가위질 · 1줄 약속 · 영수증/명함 PNG · 주간 미션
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
  coreEdited: false, condEdited: false, textEdited: false, tab: 'receipt', demo: null, demoBackup: null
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

function clipQ(txt, n) { txt = String(txt || '').trim(); n = n || 22; return txt.length <= n ? txt : txt.slice(0, n - 1).replace(/\s+$/, '') + '…'; }
function linkQ(txt) { return 'GenRank.com 원문: ' + clipQ(txt) + ' ↗'; }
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
      ? { kind: 'saturated', detail: `이 업종 질문 ${nCat}개 중 ${kCat}개(${pctCat.toFixed(1)}%)가 이 말을 씀 — 모두가 쓰는 포화 단어`, link: ex.u, linkLabel: linkQ(ex.t), tip: ex.t }
      : { kind: 'saturated', detail: `이 업종 질문 ${nCat}개 중 ${kCat}개(${pctCat.toFixed(1)}%)가 이 말을 씀 — 모두가 쓰는 포화 단어`, link: catUrl, linkLabel: `GenRank.com 원문: ${short} 질문 ${nCat}개 ↗`, tip: '' };
  }
  if (kCat === 0) {
    if (t.q_all === 0) {
      return { kind: 'zero', detail: 'GenRank 활성 질문 128개 중 0개(0.0%) — AI가 묻지 않는 말', link: catUrl, linkLabel: `GenRank.com 원문: ${short} 질문 ${nCat}개 ↗`, tip: '128개 질문에 한 번도 안 나온 말 — AI는 이 말을 묻지 않습니다.' };
    }
    const ex0 = (t.examples && t.examples[0]) || null;
    if (ex0) {
      return { kind: 'zero', detail: `이 업종 질문 ${nCat}개 중 0개 · 전체 128개 중 ${t.q_all}개(${t.pct}%) — '${ex0.t}' 같은 다른 업종 질문에만`, link: ex0.u, linkLabel: linkQ(ex0.t), tip: ex0.t };
    }
    return { kind: 'zero', detail: `이 업종 질문 ${nCat}개 중 0개 · 전체 128개 중 ${t.q_all}개(${t.pct}%)`, link: catUrl, linkLabel: `GenRank.com 원문: ${short} 질문 ${nCat}개 ↗`, tip: '' };
  }
  if (kCat > 0 && kNf === 0 && catEx) {
    return { kind: 'franchise', detail: `이 업종 질문 ${nCat}개 중 0개 — 프랜차이즈·브랜드 질문('${catEx.t}')에만 나오는 말`, link: catEx.u, linkLabel: linkQ(catEx.t), tip: catEx.t };
  }
  return { kind: 'zero', detail: `이 업종 질문 ${nCat}개 중 0개`, link: catUrl, linkLabel: `GenRank.com 원문: ${short} 질문 ${nCat}개 ↗`, tip: '' };
}

function brandReason(b, catKey) {
  const cat = SD.cats[catKey];
  const catUrl = cat.url || ('https://www.genrank.com/ko-kr/c/' + catKey);
  const sc = (typeof b.score === 'number') ? ` (${b.score.toFixed(1)}점)` : '';
  return { kind: 'brand', detail: `GenRank ${cat.short} 상위 10곳 ${b.rank}위 브랜드명 '${b.name}'${sc} — 이미 그 브랜드가 차지한 말`, link: catUrl, linkLabel: `GenRank.com 원문: ${cat.short} 상위 10곳 ↗`, tip: '' };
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
    return '<span class="sc-empty">붙여 넣은 문장이 비어 있어요 — 소개글을 붙여 넣으면 여기에 가위로 잘려 나갑니다.</span>';
  }
  let out = '';
  res.pieces.forEach((p) => {
    if (p.kind === 'cut') {
      const tip = `${p.no}. ${p.label} — ${p.reason.detail}`;
      out += `<del class="sc-cut" title="${esc(tip)}" aria-label="${esc(tip)}" data-no="${p.no}" style="--i:${p.no}">${esc(p.text)}<span class="sc-cutno" aria-hidden="true">${p.no}</span></del>`;
    } else if (p.kind === 'keep') {
      const k = p.term;
      const tip = (k && k.q && k.q[0]) ? `GenRank 질문에 실제로 나오는 말 — '${k.q[0].t}'` : 'GenRank 질문에 실제로 나오는 말';
      out += `<mark class="sc-keep" title="${esc(tip)}">${esc(p.text)}</mark>`;
    } else out += esc(p.text);
  });
  return out;
}

function contrastHTML(res, empty) {
  if (empty || !res.cutCount) return '';
  const keep = Math.max(0, res.totalChars - res.cutChars);
  return `<span class="cf-mini before">가위질 전 뻔한 말 ${res.cutCount}개 · ${res.cutChars}자</span>`
    + `<span class="cf-arrow" aria-hidden="true">→</span>`
    + `<span class="cf-mini after">후 알맹이 ${res.surviveLines.length}줄 · ${keep}자` + (res.core ? ` · ‘${esc(res.core)}’` : '') + `</span>`;
}

/* ---------- v8 — 잘린 말 태그 옆 한 토막 근거 ---------- */
function shortReason(p) {
  const r = (p && p.reason) || {};
  const d = r.detail || '';
  if (r.kind === 'saturated') { const m = d.match(/\(([\d.]+)%\)/); return m ? ('포화 ' + m[1] + '%') : '포화 단어'; }
  if (r.kind === 'brand') { const m = d.match(/(\d+)위/); return m ? ('상위 ' + m[1] + '위') : '상위 10곳'; }
  if (r.kind === 'franchise') return '프랜차이즈만';
  if (d.indexOf('질문 128개 중 0개') >= 0) return '질문 0/128';
  const m1 = d.match(/이 업종 질문 (\d+)개 중 0개/);
  if (m1) return '이 업종 0/' + m1[1];
  return 'AI가 안 묻는 말';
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
  const cfBox = $('sc-contrast');
  if (cfBox) cfBox.innerHTML = contrastHTML(res, empty);

  const cuts = res.pieces.filter((p) => p.kind === 'cut');
  if (!cuts.length) {
    reasons.innerHTML = '<li class="sc-reason v8-rtag"><span class="no" aria-hidden="true">✓</span><span class="rt-main"><span class="detail">' +
      (empty ? '소개글을 붙여 넣으면 여기에 가위질의 이유가 하나씩 붙습니다.' : '가위질로 지울 뻔한 말이 없어요 — 이 문장은 이미 알맹이입니다.') + '</span></span></li>';
  } else {
    reasons.innerHTML = cuts.map((p) => {
      const r = p.reason;
      const ll = r.linkLabel || '';
      const qm = ll.match(/^GenRank\.com 원문:?\s*(.*?)\s*↗$/);
      const qpart = qm ? qm[1] : '';
      const tip = `${p.no}. ${p.label} — ${r.detail}`;
      return `<li class="sc-reason v8-rtag" data-kind="${esc(r.kind || '')}">`
        + `<span class="no" aria-hidden="true">${p.no}</span>`
        + `<span class="rt-main"><b class="word">${esc(p.label)}</b><span class="why">${esc(shortReason(p))}</span></span>`
        + `<a class="src" href="${esc(r.link)}" target="_blank" rel="noopener" title="${esc(tip)}">GenRank.com 원문<span class="src-q">${qpart ? ': ' + esc(qpart) : ''}</span> ↗</a></li>`;
    }).join('');
  }

  const cat = SD.cats[state.cat];
  const psrc = $('proof-src');
  if (psrc) {
    psrc.href = cat.url || ('https://www.genrank.com/ko-kr/c/' + state.cat);
    psrc.textContent = 'GenRank.com 원문: ' + (cat.short || '') + ' 질문 ' + (cat.questions || 0) + '개 ↗';
  }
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
  if (sv) sv.textContent = res.surviveLines.length ? ('살아남은 핵심 ' + res.surviveLines.length + '줄 — ' + res.surviveLines.map((l) => '“' + l + '”').join(' · ')) : '남은 줄이 없어요';
  animateProof(res, empty);
  updateDelta(res, empty);
}

/* ---------- v7 — 가위질 잘림(0.4초) + ‘가위질 XX%’ 도장(0.5초) ---------- */
let lastProofSig = null;
function animateProof(res, empty) {
  const sig = [state.cat, res.cutCount, res.cutChars, empty ? 'e' : 't'].join('|');
  if (sig === lastProofSig) return;
  lastProofSig = sig;
  const manu = $('sc-manuscript'), stats = $('sc-stats');
  if (manu) {
    manu.classList.remove('pen-anim');
    void manu.offsetWidth;
    if (!empty && res.cutCount > 0) manu.classList.add('pen-anim');
  }
  if (stats) {
    stats.classList.remove('stamped');
    void stats.offsetWidth;
    if (!empty && res.cutCount > 0) stats.classList.add('stamped');
  }
}

/* ---------- v7 — 주간 재측정 루프: localStorage 에 지난 측정 주·가위질 % 저장 ---------- */
const MEASURE_KEY = 'sc:measure';
let PREV_MEASURE = null, measureTimer = null;
function loadMeasure() {
  try {
    const d = JSON.parse(lsGet(MEASURE_KEY) || 'null');
    return (d && d.week && typeof d.pct === 'number') ? d : null;
  } catch (e) { return null; }
}
function saveMeasure(pct) {
  lsSet(MEASURE_KEY, JSON.stringify({ week: META.week_start, pct: pct, at: Date.now() }));
}
function updateDelta(res, empty) {
  const el = $('sc-delta'); if (!el) return;
  if (empty) { el.hidden = true; el.textContent = ''; return; }
  const cur = res.cutPct;
  if (PREV_MEASURE) {
    const prev = PREV_MEASURE.pct;
    const d = cur - prev;
    const sameWeek = PREV_MEASURE.week === META.week_start;
    const label = sameWeek ? '지난 방문 대비' : ('지난주(' + PREV_MEASURE.week + ') 대비');
    const arrow = d < 0 ? ('▼ ' + Math.abs(d) + '%p') : d > 0 ? ('▲ ' + d + '%p') : '= 0%p';
    const tail = d < 0 ? '가위질이 ' + Math.abs(d) + '%p 줄었어요' : d > 0 ? '가위질이 ' + d + '%p 늘었어요' : '그대로예요';
    el.className = 'sc-delta ' + (d < 0 ? 'down' : d > 0 ? 'up' : 'same');
    el.innerHTML = '<span class="sd-k">' + esc(label) + '</span> <span class="sd-v">' + prev + '% → <b>' + cur + '%</b></span> <span class="sd-d">' + arrow + '</span> <span class="sd-t">' + tail + '</span>';
    el.hidden = false;
  } else {
    el.className = 'sc-delta first';
    el.innerHTML = '<span class="sd-k">이번 주 첫 측정</span> <span class="sd-v"><b>' + cur + '%</b></span> <span class="sd-t">다음에 다시 오면 지난주와 비교해 드려요</span>';
    el.hidden = false;
  }
  clearTimeout(measureTimer);
  measureTimer = setTimeout(() => { saveMeasure(cur); }, 700);
}

/* ---------- v7 — 측정 주 배지: 측정 주 2026-12-20 · 다음 측정 2026-12-27 (D-N) ---------- */
function renderWeekBadge() {
  const now = kstNow();
  const todayKey = ymd(now);
  const curWeek = weekStartKey(now);
  const metaWeek = META.week_start || curWeek;
  const nextWeek = addDays(metaWeek, 7);
  const dLeft = Math.round((Date.parse(nextWeek + 'T00:00:00Z') - Date.parse(todayKey + 'T00:00:00Z')) / 86400000);
  const elW = $('week-badge-wk'), elN = $('week-badge-next'), elD = $('week-badge-d'), elB = $('week-badge');
  if (elW) elW.textContent = metaWeek;
  if (elN) elN.textContent = nextWeek.slice(5);
  const due = curWeek > metaWeek || dLeft <= 0;
  if (elD) {
    elD.textContent = due ? (curWeek > metaWeek ? '새 측정 주 열림' : 'D-day') : ('(D-' + dLeft + ')');
    if (due) elD.classList.add('due'); else elD.classList.remove('due');
  }
  if (elB) elB.classList.toggle('due', due);
  if (curWeek > metaWeek) {
    showWarning('<b>새 측정 주(' + esc(curWeek) + ')가 열렸어요.</b> 이 화면은 ' + esc(metaWeek) + ' 스냅샷 기준입니다 — 새로고침하면 새 주 질문으로 다시 잘립니다. <span class="lw-sub">자동 갱신 <code>scripts/check_new_week.py</code> 가 <code>GET /runs?language=ko&amp;weeks=2</code> 로 새 주를 확인해 스냅샷과 화면을 다시 만듭니다(GitHub Actions <code>scripts/weekly_refresh.workflow.yml</code>).</span>');
  }
  return { curWeek: curWeek, metaWeek: metaWeek, nextWeek: nextWeek, dLeft: dLeft };
}

/* ---------- 카테고리 칩 · 조건 칩 ---------- */
function autoGrow() {
  const ta = $('bio-input'); if (!ta) return;
  ta.style.height = 'auto';
  const h = Math.min(Math.max(ta.scrollHeight + 2, 52), 130);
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
  const todayCond = (TODAY.rec && TODAY.rec.condition) ? TODAY.rec.condition : '';
  let html = '<span class="lbl">조건 칩</span>';
  if (todayCond) {
    html += `<button class="preset-chip today-chip" type="button" data-cond="${esc(todayCond)}" aria-pressed="${todayCond === cur ? 'true' : 'false'}">★ 오늘의 조건어 · ${esc(todayCond)}</button>`;
  }
  html += (cat.presets || []).filter((p) => p !== todayCond).map((p) =>
    `<button class="preset-chip" type="button" data-cond="${esc(p)}" aria-pressed="${p === cur ? 'true' : 'false'}">${esc(p)}</button>`
  ).join('');
  box.innerHTML = html;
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
  applyToday(true);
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
  const rec = todayRec();
  const out = [head, line];
  if (rec) out.push(`오늘의 조건어: ${rec.condition} (${rec.date} ${rec.weekday} · ${rec.temp === null ? '' : Number(rec.temp).toFixed(1) + '℃ ' + rec.weather} · Open-Meteo)`);
  out.push(`AI 답변 768편 중 159편(20.7%)은 가게를 대지 않고 ‘어느 지역에서 찾으세요?’라고 되물었습니다 — 내 소개글에서 뻔한 말만 가위로 오려냅니다 → ${url}`);
  out.push('출처: GenRank.com (측정 주 ' + META.week_start + ' · 방법론 v' + META.methodology_version + ')');
  return out.join('\n');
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
  yy += 32;
  ctx.fillStyle = MUTED; ctx.font = `600 21px ${MONO}`;
  ctx.fillText(`측정 주 ${META.week_start} · 방법론 v${META.methodology_version}`, cx, yy);
  yy += 28;
  // v6 — 오늘 날짜 · 실시간 기온/날씨 · 오늘의 조건어 (Open-Meteo)
  const recT = todayRec();
  if (recT) {
    ctx.fillStyle = FOREST2; ctx.font = `700 22px ${SANS}`;
    const tline = `오늘 ${recT.date.slice(5).replace('-', '.')} (${recT.weekday}) ${recT.temp === null ? '' : Number(recT.temp).toFixed(1) + '℃ ' + recT.weather + ' · '}${recT.condition}`;
    const tls = wrapLines(ctx, tline, w - 150);
    tls.slice(0, 2).forEach((ln, i) => ctx.fillText(ln, cx, yy + i * 30));
    yy += Math.min(tls.length, 2) * 30 + 2;
  }
  yy += 8;
  dashHLine(ctx, x + 64, x + w - 64, yy, '#B9B2A2');
  yy += 42;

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
  ctx.fillText('출처: GenRank.com · 날씨: Open-Meteo', cx, yy);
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
    ctx.fillText(`빼낸 뻔한 말 ${res.cutCount}개`, lx, 596);
    ctx.fillStyle = MUTED; ctx.font = `600 22px ${SANS}`;
    const cl2 = wrapLines(ctx, cutLabels.slice(0, 9).join(' · ') + (cutLabels.length > 9 ? ' …' : ''), 820);
    let ly = 632;
    cl2.slice(0, 2).forEach((ln) => { ctx.fillText(ln, lx, ly); ly += 30; });
  }
  // v6 — 오늘 날짜 · 실시간 기온/날씨 · 오늘의 조건어 (Open-Meteo)
  const recC = todayRec();
  if (recC) {
    ctx.fillStyle = FOREST2; ctx.font = `700 21px ${SANS}`;
    const cline = `오늘 ${recC.date.slice(5).replace('-', '.')} (${recC.weekday}) ${recC.temp === null ? '' : Number(recC.temp).toFixed(1) + '℃ ' + recC.weather + ' · '}${recC.condition}`;
    ctx.fillText(wrapLines(ctx, cline, 800)[0] || '', lx, H - 114);
  }
  ctx.fillStyle = MUTED; ctx.font = `600 21px ${MONO}`;
  ctx.fillText(`가위질 ${res.cutPct}% · 뻔한 말 ${res.cutCount}개 제거 · GenRank 활성 질문 128개 실측 · 측정 주 ${META.week_start}`, lx, H - 86);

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

  // bottom right: 출처 + 날씨 + 가위
  ctx.fillStyle = FOREST; ctx.font = `800 21px ${SANS}`;
  ctx.fillText('출처: GenRank.com', qx + qs / 2, H - 152);
  ctx.fillStyle = FOREST2; ctx.font = `700 19px ${SANS}`;
  ctx.fillText('날씨: Open-Meteo', qx + qs / 2, H - 126);
  ctx.fillStyle = MUTED; ctx.font = `600 18px ${SANS}`;
  ctx.fillText(`방법론 v${META.methodology_version}`, qx + qs / 2, H - 100);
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

/* ---------- v8 — PNG 저장 + 저장 완료 미리보기 모달 ---------- */
const PNG_FILE = { receipt: '소개글가위질_영수증_하단문구.png', card: '소개글가위질_명함_안내문.png' };
const PNG_TITLE = { receipt: '영수증 PNG 저장 완료 ✓', card: '명함 뒷면 PNG 저장 완료 ✓' };
const PNG_DIM = { receipt: '900×1200', card: '1440×810' };

function setTab(kind) {
  state.tab = kind;
  document.querySelectorAll('.sc-tab').forEach((t) => t.setAttribute('aria-selected', t.dataset.tab === kind ? 'true' : 'false'));
  const stage = $('png-stage');
  const active = document.querySelector('.sc-tab[data-tab="' + kind + '"]');
  if (stage && active) stage.setAttribute('aria-labelledby', active.id);
  drawPNG();
}
function flashLabel(id, temp, ms) {
  const el = $(id); if (!el) return;
  if (!el.dataset.orig) el.dataset.orig = el.textContent;
  el.textContent = temp;
  const k = '_flash_' + id;
  clearTimeout(flashLabel[k]);
  flashLabel[k] = setTimeout(() => { el.textContent = el.dataset.orig; }, ms || 2400);
}
function openPngModal(kind, dataUrl) {
  const m = $('png-modal'); if (!m) return;
  const t = $('png-modal-title'); if (t) t.textContent = PNG_TITLE[kind];
  const img = $('png-modal-img'); if (img) { img.src = dataUrl; img.alt = PNG_TITLE[kind] + ' 미리보기'; }
  const meta = $('png-modal-meta'); if (meta) meta.textContent = PNG_FILE[kind] + ' · ' + PNG_DIM[kind] + ' · 저장 완료 ✓';
  const again = $('png-modal-again'); if (again) again.dataset.kind = kind;
  m.hidden = false;
  const c = $('png-modal-close'); if (c) c.focus();
}
function closePngModal() {
  const m = $('png-modal'); if (m) m.hidden = true;
}
function savePNGFile(kind, opts) {
  opts = opts || {};
  if (state.tab !== kind) setTab(kind); else drawPNG();
  const cv = $('png-canvas'); if (!cv) return;
  const name = PNG_FILE[kind];
  const done = (blob) => {
    if (!blob) { toast('PNG 저장에 실패했어요 — 다시 눌러 주세요.'); return; }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
    toast('저장 완료 ✓ — ' + name);
    const st = $('v8-save-status');
    if (st) { st.textContent = '저장 완료 ✓ — ' + name + ' (' + PNG_DIM[kind] + ')'; st.classList.add('on'); }
    flashLabel(kind === 'receipt' ? 'btn-save-receipt-label' : 'btn-save-card-label', '저장 완료 ✓', 2400);
    let dataUrl = '';
    try { dataUrl = cv.toDataURL('image/png'); } catch (e) {}
    if (dataUrl && !opts.noModal) openPngModal(kind, dataUrl);
  };
  if (cv.toBlob) cv.toBlob(done, 'image/png');
  else done(null);
}
function savePNG() { savePNGFile(state.tab === 'card' ? 'card' : 'receipt'); }

/* ---------- v8 — 잘라낸 문구 복사 ---------- */
function cutCopyText() {
  const res = state.lastRes || analyze(state.text, state.cat);
  const cuts = res.pieces.filter((p) => p.kind === 'cut');
  const L = [];
  L.push('✂ 소개글 가위질 — 잘라낸 뻔한 말 ' + cuts.length + '개 (가위질 ' + res.cutPct + '%)');
  cuts.forEach((p, i) => L.push((i + 1) + '. ' + p.label + ' — ' + shortReason(p)));
  if (res.core) L.push('살아남은 알맹이: ' + res.core);
  if (res.surviveLines.length) L.push('살아남은 줄: ' + res.surviveLines.join(' / '));
  L.push('출처: GenRank.com · 측정 주 ' + META.week_start + ' · 방법론 v' + META.methodology_version);
  return { text: L.join('\n'), cuts: cuts };
}
async function copyCuts() {
  const r = cutCopyText();
  if (!r.cuts.length) { toast('잘라낸 뻔한 말이 없어요 — 이미 알맹이 문장입니다'); return; }
  const ok = await copyText(r.text);
  if (ok) {
    flashLabel('btn-copy-cut-label', '복사됨 ✓', 2400);
    const st = $('v8-save-status'); if (st) { st.textContent = '복사됨 ✓ — 잘라낸 뻔한 말 ' + r.cuts.length + '개를 클립보드에 담았어요'; st.classList.add('on'); }
    toast('복사됨 ✓ — 잘라낸 뻔한 말 ' + r.cuts.length + '개');
  } else toast('복사가 막혔어요 — 잠시 후 다시 눌러 주세요');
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
  ['sc-proof', 'sc-promise', 'sc-png', 'v8-actions'].forEach((id) => { const el = $(id); if (el) el.hidden = hide; });
}
function setDemoToggles(kind) {
  document.querySelectorAll('.ds-toggle').forEach((b) => {
    b.setAttribute('aria-pressed', b.dataset.demo === kind ? 'true' : 'false');
  });
}
function scrollToEl(el, block) {
  if (!el) return;
  try { el.scrollIntoView({ behavior: 'smooth', block: block || 'center' }); } catch (e) { try { el.scrollIntoView(); } catch (e2) {} }
}
function bindClick(id, fn) { const el = $(id); if (el) el.addEventListener('click', fn); }

function showDemoState(kind, opts) {
  opts = opts || {};
  const box = $('demo-state'); if (!box) return;
  box.hidden = true; box.className = 'demo-state'; box.innerHTML = '';
  hideWarning(); hideInteractiveForState(false);
  if (kind === 'loading') {
    state.demo = 'loading';
    box.className = 'demo-state loading'; box.hidden = false;
    box.innerHTML = `<div class="spinner" aria-hidden="true"></div>
      <span class="ds-title">실시간 API 응답을 기다리는 중입니다 (평균 1~2초)...</span>
      <span class="ds-sub">GenRank.com API v2에서 이번 주 질문과 상위 10곳을 불러오고, Open-Meteo에서 오늘 날씨를 확인하고 있어요. 잠시만 기다려 주세요.</span>
      <span class="ds-actions"><button type="button" class="ds-btn" id="ds-close">정상 화면으로</button></span>`;
    hideInteractiveForState(true);
    bindClick('ds-close', closeDemoState);
    setStatusNote('상태 화면: 로딩 — 실시간 API 응답 대기 중 (스피너)');
    if (opts.fromToggle) scrollToEl(box);
  } else if (kind === 'error') {
    state.demo = 'error';
    const w = TODAY.weather; const rn = regionName(TODAY.regionKey);
    const wt = (w && typeof w.temperature_2m === 'number') ? `${rn} ${Number(w.temperature_2m).toFixed(1)}℃ ${weatherLabel(w.weather_code)}` : `${rn}`;
    showWarning(`<b>실시간 서버 연결 실패 — 최근 검증 스냅샷(${esc(META.week_start)}, 방법론 v${esc(META.methodology_version)})으로 자동 전환했습니다.</b> 화면의 가위질 결과와 1줄 약속 문장은 그대로 사용할 수 있습니다.<span class="lw-sub">날씨도 저장된 Open-Meteo 스냅샷(${esc(wt)})으로 표시합니다.</span> <button type="button" class="lw-btn" id="lw-restore">정상 화면으로</button>`);
    bindClick('lw-restore', closeDemoState);
    setStatusNote('실시간 연결 실패 → 최근 검증 스냅샷 자동 전환 · 날씨 스냅샷 폴백 표시');
    if (opts.fromToggle) scrollToEl($('live-warning'), 'start');
  } else if (kind === 'empty') {
    if (!state.demoBackup) state.demoBackup = { text: $('bio-input').value, cat: state.cat };
    state.demo = 'empty';
    box.className = 'demo-state empty'; box.hidden = false;
    box.innerHTML = `<span class="ds-title">가위질할 문장이 비어 있어요 — 소개글을 붙여 넣거나 초기 문장으로 다시 채워 보세요.</span>
      <span class="ds-sub">소개글이 비어 있으면 가위질을 그을 문장이 없습니다. '초기 문장으로'를 누르면 기본 문장(미술학원 · 전주 경원동)으로 돌아가 바로 다시 잘립니다.</span>
      <span class="ds-actions"><button type="button" class="ds-btn" id="ds-reset">초기 문장으로</button><button type="button" class="ds-btn ds-btn-ghost" id="ds-close">정상 화면으로</button></span>`;
    $('bio-input').value = ''; state.text = '';
    hideInteractiveForState(true);
    bindClick('ds-reset', resetDemoState);
    bindClick('ds-close', closeDemoState);
    setStatusNote('상태 화면: 빈 결과 — 가위질할 문장이 비어 있어요 (초기 문장 안내)');
    if (opts.fromToggle) scrollToEl(box);
  }
  setDemoToggles(kind);
}
function closeDemoState() {
  const backup = state.demoBackup;
  const wasEmpty = state.demo === 'empty';
  const box = $('demo-state');
  if (box) { box.hidden = true; box.innerHTML = ''; box.className = 'demo-state'; }
  hideWarning(); hideInteractiveForState(false);
  try {
    const u = new URL(location.href);
    u.searchParams.delete('demoState');
    history.replaceState(null, '', u.pathname + u.search + u.hash);
  } catch (e) {}
  state.demo = null;
  if (wasEmpty && backup) {
    $('bio-input').value = backup.text || ''; state.text = backup.text || '';
    if (backup.cat && SD.cats[backup.cat]) state.cat = backup.cat;
    renderChips(); applyToday(false); refresh();
  }
  state.demoBackup = null;
  setDemoToggles(null);
  setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · data/genrank_snapshot.json 확인됨`);
}
function resetDemoState() {
  state.demoBackup = null;
  const box = $('demo-state');
  if (box) { box.hidden = true; box.innerHTML = ''; box.className = 'demo-state'; }
  try {
    const u = new URL(location.href);
    u.searchParams.delete('demoState');
    history.replaceState(null, '', u.pathname + u.search + u.hash);
  } catch (e) {}
  hideWarning(); hideInteractiveForState(false);
  state.demo = null;
  state.cat = DEFAULT_CAT;
  const cat = SD.cats[state.cat];
  $('bio-input').value = cat.example_bio; state.text = cat.example_bio;
  $('inp-dong').value = DEFAULT_DONG; state.dong = DEFAULT_DONG;
  state.coreEdited = false; state.condEdited = false; state.textEdited = false;
  renderChips();
  const res0 = resolveRegion(DEFAULT_DONG);
  if (res0.key !== TODAY.regionKey) { TODAY.regionKey = res0.key; TODAY.region = res0.region; TODAY.weather = snapshotWeather(res0.key); TODAY.source = 'snapshot'; }
  applyToday(true);
  refresh();
  fetchLiveWeather();
  setDemoToggles(null);
  setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · data/genrank_snapshot.json 확인됨`);
  toast('초기 문장(미술학원 · 전주 경원동)으로 되돌렸어요');
}

async function checkRunsNewWeek() {
  // 실시간 경로: window.GENRANK_CONFIG.apiBase 가 설정된 서버(Flask)에서만 호출 —
  // 서버 /api/runs 가 GenRank.com  GET /runs?language=ko&weeks=2  를 대신 불러 줍니다.
  if (!API_BASE || IS_STATIC_HOST) return;
  try {
    const r = await fetch(API_BASE.replace(/\/$/, '') + '/runs?language=ko&weeks=2', { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const d = await r.json();
    const wk = d && (d.latest_completed || d.week_start);
    if (wk && wk > META.week_start) {
      showWarning(`<b>GenRank.com 새 측정 주(${esc(wk)})가 열렸어요.</b> 이 화면은 ${esc(META.week_start)} 스냅샷 기준입니다 — 새로고침하면 새 주 질문으로 다시 잘립니다. <span class="lw-sub">확인 경로: <code>/api/runs</code> → <code>GET /runs?language=ko&amp;weeks=2</code></span>`);
      setStatusNote(`/runs?language=ko&weeks=2 → 새 측정 주 ${wk} 감지 (완료 ${d.served_as || 'live'})`);
    } else if (wk) {
      setStatusNote(`/runs?language=ko&weeks=2 확인 — 최신 완료 주 ${wk} (측정 주 ${META.week_start} 그대로)`);
    }
  } catch (e) {
    setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · /api/runs 확인 실패 — 내장 스냅샷으로 계속 사용`);
  }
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
      setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · data/genrank_snapshot.json 확인됨 (측정 주 ${wk}) · 새 주는 scripts/check_new_week.py (GET /runs) 가 확인`);
    }
    lsSet('sc:lastcheck', String(Date.now()));
  } catch (e) {
    setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 스냅샷 파일 확인 실패 — 내장 스냅샷으로 계속 사용`);
  }
  checkRunsNewWeek();
}

/* =====================================================================
   v6 — 오늘의 조건어: Open-Meteo 실시간 날씨 × 한국 요일·월말·방학·공휴일
   · REGION_COORDS(동네 좌표) · KR_CALENDAR(공휴일·방학·요일 규칙) · WEATHER_SNAPSHOT(폴백)
   · 실패·지연 시 콘솔 에러 없이 스냅샷으로 폴백하고 상태 배지로 알립니다.
   ===================================================================== */
const TODAY = { weather: null, source: 'snapshot', regionKey: null, region: null, rec: null, parts: null };
const TODAY_LABELS = { 0: '맑음', 1: '대체로 맑음', 2: '구름 조금', 3: '흐림', 45: '안개', 48: '서리 안개', 51: '약한 이슬비', 53: '이슬비', 55: '짙은 이슬비', 56: '어는 이슬비', 57: '어는 이슬비', 61: '약한 비', 63: '비', 65: '강한 비', 66: '어는 비', 67: '어는 비', 71: '약한 눈', 73: '눈', 75: '강한 눈', 77: '진눈깨비', 80: '약한 소나기', 81: '소나기', 82: '강한 소나기', 85: '눈 소나기', 86: '강한 눈 소나기', 95: '뇌우', 96: '우박 동반 뇌우', 99: '우박 동반 뇌우' };
const RAIN_CODES = [51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99];
const SNOW_CODES = [71, 73, 75, 77, 85, 86];
let weatherAbort = null, weatherTimer = null, weatherReqSeq = 0;

function weatherLabel(code) {
  if (code === null || code === undefined) return '날씨 정보 없음';
  return TODAY_LABELS[Number(code)] || '날씨 정보 없음';
}
function normStr(s) { return String(s || '').replace(/\s+/g, ''); }
function regionName(key) { const r = ((REGION_COORDS && REGION_COORDS.regions) || {})[key]; return r ? (r.name || key) : (key || '전주'); }
function resolveRegion(dong) {
  const regions = (REGION_COORDS && REGION_COORDS.regions) || {};
  const defKey = (REGION_COORDS && REGION_COORDS.meta && REGION_COORDS.meta.default) || '전주';
  const text = normStr(dong);
  let best = null;
  if (text) {
    Object.keys(regions).forEach((key) => {
      (regions[key].aliases || []).forEach((a) => {
        const al = normStr(a);
        if (al && text.indexOf(al) >= 0 && (!best || al.length > best.len)) best = { key: key, len: al.length };
      });
    });
  }
  const key = best ? best.key : defKey;
  return { key: key, region: regions[key] || regions[defKey] || null };
}
function weatherSlot(temp, precip, code) {
  if (temp === null || temp === undefined) return null;
  const t = Number(temp), p = Number(precip || 0), c = Number(code);
  if (SNOW_CODES.indexOf(c) >= 0 || (p > 0 && t <= 1.5)) return 'snow';
  if (RAIN_CODES.indexOf(c) >= 0 || p >= 1) return 'rain';
  if (t <= 0) return 'cold';
  if (t >= 28) return 'hot';
  return null;
}
function datePartsFromKst(d) {
  return { date: ymd(d), y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, day: d.getUTCDate(), dow: d.getUTCDay(), hour: d.getUTCHours(), minute: d.getUTCMinutes() };
}
function partsFromKey(key, hour) {
  const d = new Date(key + 'T00:00:00Z');
  return { date: key, y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, day: d.getUTCDate(), dow: d.getUTCDay(), hour: (hour === undefined || hour === null) ? 12 : hour, minute: 0 };
}
function holidayFor(key) { return (KR_CALENDAR.holidays || []).find((h) => h.date === key) || null; }
function periodFor(id) { return (KR_CALENDAR.periods || []).find((p) => p.id === id) || null; }
function inPeriod(key, p) { return !!(p && p.start && p.start <= key && key <= (p.end || '9999-12-31')); }
function mdOf(key) { return key ? (parseInt(key.slice(5, 7), 10) + '/' + parseInt(key.slice(8, 10), 10)) : ''; }
function calendarSlot(parts) {
  const meta = KR_CALENDAR.meta || {};
  const key = parts.date;
  if (holidayFor(key)) return 'holiday';
  const eveDays = meta.weekend_eve_days || [4, 5];
  if (eveDays.indexOf(parts.dow) >= 0) return 'weekend_eve';
  if (parts.dow === 1 && parts.hour < (meta.monday_hour_before || 12)) return 'monday';
  if (parts.dow === 0 || parts.dow === 6) return 'weekend';
  if (inPeriod(key, periodFor('year_end'))) return 'year_end';
  const dim = new Date(Date.UTC(parts.y, parts.m, 0)).getUTCDate();
  if (parts.day > dim - (meta.month_end_days || 5)) return 'month_end';
  if (inPeriod(key, periodFor('winter_vacation'))) return 'winter_vacation';
  if (inPeriod(key, periodFor('summer_vacation'))) return 'summer_vacation';
  return 'default';
}
function pickCondition(catKey, slot, parts) {
  const by = (KR_CALENDAR.by_cat || {})[catKey] || {};
  let vals = by[slot]; if (vals === undefined || vals === null) vals = by['default'] || '';
  if (Array.isArray(vals)) {
    if (!vals.length) return { cond: '', idx: 0, n: 0 };
    const idx = (parts.day - 1) % vals.length;
    return { cond: vals[idx], idx: idx, n: vals.length };
  }
  return { cond: String(vals), idx: 0, n: 1 };
}
function slotReason(slot, parts) {
  const key = parts.date;
  const wd = ((KR_CALENDAR.meta && KR_CALENDAR.meta.weekdays) || ['일', '월', '화', '수', '목', '금', '토'])[parts.dow];
  if (slot === 'holiday') { const h = holidayFor(key); return '공휴일(' + (h ? h.name : '') + ')'; }
  if (slot === 'weekend_eve') return wd + '요일 — 주말 전날';
  if (slot === 'monday') return '월요일 오전';
  if (slot === 'weekend') return wd + '요일 — 주말';
  if (slot === 'year_end') { const p = periodFor('year_end') || {}; return '연말(' + mdOf(p.start) + '~' + mdOf(p.end) + ')'; }
  if (slot === 'month_end') return '월말';
  if (slot === 'winter_vacation' || slot === 'summer_vacation') { const p = periodFor(slot) || {}; return (p.label || slot) + '(' + mdOf(p.start) + '~' + mdOf(p.end) + ')'; }
  if (slot === 'snow' || slot === 'rain' || slot === 'cold' || slot === 'hot') return ((KR_CALENDAR.slots || {})[slot] || {}).label || slot;
  return '평일';
}
function snapshotWeather(regionKey) {
  const regs = (WEATHER_SNAPSHOT && WEATHER_SNAPSHOT.regions) || {};
  const def = (REGION_COORDS && REGION_COORDS.meta && REGION_COORDS.meta.default) || '전주';
  const r = regs[regionKey] || regs[def] || null;
  return (r && r.current) ? r.current : null;
}
function buildRec(catKey, parts, weather, source, dong) {
  const temp = (weather && weather.temperature_2m !== undefined && weather.temperature_2m !== null) ? Number(weather.temperature_2m) : null;
  const precip = (weather && weather.precipitation !== undefined && weather.precipitation !== null) ? Number(weather.precipitation) : 0;
  const code = (weather && weather.weather_code !== undefined && weather.weather_code !== null) ? Number(weather.weather_code) : null;
  const wlabel = weatherLabel(code);
  const wslot = weatherSlot(temp, precip, code);
  const slot = wslot || calendarSlot(parts);
  const pc = pickCondition(catKey, slot, parts);
  const wd = ((KR_CALENDAR.meta && KR_CALENDAR.meta.weekdays) || ['일', '월', '화', '수', '목', '금', '토'])[parts.dow];
  const tempTxt = temp === null ? '—' : Number(temp).toFixed(1) + '℃';
  const precipTxt = precip ? (' · 강수 ' + precip.toFixed(1) + 'mm') : '';
  const captured = (weather && weather.time) || '';
  const hm = String(parts.hour).padStart(2, '0') + ':' + String(parts.minute).padStart(2, '0');
  const srcLabel = source === 'live' ? 'Open-Meteo 실시간' : ('Open-Meteo 스냅샷 ' + (captured ? captured.slice(5, 10).replace('-', '/') + ' ' + captured.slice(11, 16) : ''));
  const reason = slotReason(slot, parts);
  return {
    date: parts.date, weekday: wd, time: hm, temp: temp, precip: precip, code: code, weather: wlabel,
    slot: slot, slot_label: ((KR_CALENDAR.slots || {})[slot] || {}).label || slot,
    reason: reason, condition: pc.cond, variants: pc.n, variant: pc.idx + 1,
    source: source, source_label: srcLabel, captured: captured,
    ctx: dong + ' · ' + parts.date + ' (' + wd + ') · ' + tempTxt + ' · ' + wlabel + ' · ' + hm + ' KST',
    why: '왜: ' + wd + '요일 · ' + tempTxt + ' ' + wlabel + precipTxt + ' · ' + reason + ' — ' + srcLabel,
    badge: source === 'live' ? '날씨: Open-Meteo 실시간' : ('날씨: 스냅샷 폴백' + (captured ? ' (' + captured.slice(11, 16) + ')' : ''))
  };
}
function currentDong() { const el = $('inp-dong'); return (el && el.value.trim()) || state.dong || DEFAULT_DONG; }
function todayRec() {
  if (TODAY.rec) return TODAY.rec;
  try { return buildRec(state.cat, datePartsFromKst(kstNow()), TODAY.weather, TODAY.source, currentDong()); } catch (e) { return null; }
}
let visitChecked = false;
function renderTodayVisit(parts, rec) {
  const el = $('today-visit'); if (!el) return;
  let prev = null;
  try { prev = JSON.parse(lsGet('sc:visit') || 'null'); } catch (e) { prev = null; }
  if (!visitChecked) {
    visitChecked = true;
    if (prev && prev.date && prev.date !== parts.date) {
      el.hidden = false;
      el.textContent = '지난 방문(' + prev.date.slice(5).replace('-', '/') + ')의 조건어: “' + prev.cond + '” → 오늘은 “' + rec.condition + '” — 날씨·요일·시즌이 바뀌면 조건어가 새로 골라집니다.';
    } else if (prev && prev.date === parts.date && prev.ts && (Date.now() - prev.ts) > 3600000) {
      el.hidden = false;
      el.textContent = '오늘 다시 오셨네요 — 오늘의 조건어는 “' + rec.condition + '”입니다. 날씨가 바뀌면 조건어도 다시 골라집니다.';
    } else { el.hidden = true; el.textContent = ''; }
  }
  lsSet('sc:visit', JSON.stringify({ date: parts.date, cond: rec.condition, ts: Date.now() }));
}
function renderToday() {
  const parts = datePartsFromKst(kstNow());
  const dong = currentDong();
  const rec = buildRec(state.cat, parts, TODAY.weather, TODAY.source, dong);
  TODAY.rec = rec; TODAY.parts = parts;
  const ctx = $('today-ctx'), cond = $('today-cond'), why = $('today-why'), badge = $('today-badge'), next = $('today-next');
  if (ctx) ctx.textContent = rec.ctx;
  if (cond) cond.textContent = '“' + rec.condition + '”';
  if (why) why.textContent = rec.why;
  if (badge) { badge.textContent = rec.badge; badge.classList.toggle('live', TODAY.source === 'live'); badge.classList.toggle('fallback', TODAY.source !== 'live'); }
  if (next) {
    const nk = addDays(parts.date, 1);
    const np = partsFromKey(nk, 10);
    const nslot = calendarSlot(np);
    const npc = pickCondition(state.cat, nslot, np);
    const nwd = ((KR_CALENDAR.meta && KR_CALENDAR.meta.weekdays) || ['일', '월', '화', '수', '목', '금', '토'])[np.dow];
    next.textContent = '내일(' + nk + ' ' + nwd + ')은 “' + npc.cond + '” — 날씨·요일이 바뀌면 조건어도 새로 바뀝니다.';
  }
  const dot = $('sb-dot'), lt = $('sb-live-text');
  if (dot) { dot.classList.toggle('live', TODAY.source === 'live'); dot.classList.toggle('fallback', TODAY.source !== 'live'); }
  if (lt) lt.textContent = (TODAY.source === 'live' ? '날씨 Open-Meteo 실시간 ' : '날씨 스냅샷 폴백 ') + (rec.temp === null ? '—' : Number(rec.temp).toFixed(1) + '℃ ' + rec.weather);
  renderTodayVisit(parts, rec);
  return rec;
}
function initToday() {
  const res = resolveRegion(currentDong());
  TODAY.regionKey = res.key; TODAY.region = res.region;
  TODAY.weather = snapshotWeather(res.key);
  TODAY.source = 'snapshot';
}
function applyToday(autoCond) {
  const dong = currentDong();
  const res = resolveRegion(dong);
  if (res.key !== TODAY.regionKey) {
    TODAY.regionKey = res.key; TODAY.region = res.region;
    TODAY.weather = snapshotWeather(res.key); TODAY.source = 'snapshot';
  }
  if (TODAY.weather === null) TODAY.weather = snapshotWeather(res.key);
  renderToday();
  if (autoCond && !state.condEdited) { $('inp-cond').value = TODAY.rec.condition; }
  renderPresets();
  updatePromise();
}
function fetchLiveWeather() {
  const res = resolveRegion(currentDong());
  const region = res.region;
  if (!region || typeof fetch !== 'function') return;
  const seq = ++weatherReqSeq;
  const url = 'https://api.open-meteo.com/v1/forecast?latitude=' + region.lat + '&longitude=' + region.lon + '&current=temperature_2m,precipitation,weather_code&timezone=Asia/Seoul';
  try { if (weatherAbort) weatherAbort.abort(); } catch (e) {}
  weatherAbort = (typeof AbortController !== 'undefined') ? new AbortController() : null;
  clearTimeout(weatherTimer);
  if (weatherAbort) weatherTimer = setTimeout(() => { try { weatherAbort.abort(); } catch (e) {} }, 3500);
  const opts = { cache: 'no-store' };
  if (weatherAbort) opts.signal = weatherAbort.signal;
  Promise.resolve().then(() => fetch(url, opts)).then((r) => {
    if (!r || !r.ok) throw new Error('HTTP ' + (r ? r.status : 0));
    return r.json();
  }).then((data) => {
    if (seq !== weatherReqSeq) return;
    const cur = data && data.current;
    if (!cur || typeof cur.temperature_2m !== 'number') throw new Error('no current');
    const nowRes = resolveRegion(currentDong());
    if (nowRes.key !== res.key) return;
    TODAY.weather = { time: cur.time || null, temperature_2m: cur.temperature_2m, precipitation: cur.precipitation, weather_code: cur.weather_code, units: data.current_units || null };
    TODAY.source = 'live';
    applyToday(true);
    persistDraft();
    clearTimeout(weatherTimer);
  }).catch(() => {
    if (seq !== weatherReqSeq) return;
    clearTimeout(weatherTimer);
    if (TODAY.source !== 'live') {
      const nowRes = resolveRegion(currentDong());
      TODAY.regionKey = nowRes.key; TODAY.region = nowRes.region;
      TODAY.weather = snapshotWeather(nowRes.key);
      TODAY.source = 'snapshot';
      renderToday();
      if (!state.condEdited) { $('inp-cond').value = TODAY.rec.condition; }
      updatePromise();
    }
  });
}

/* =====================================================================
   부트
   ===================================================================== */
function boot() {
  PREV_MEASURE = loadMeasure();
  renderWeekBadge();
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
  const elWeek = $('sc-week'); if (elWeek) elWeek.textContent = META.week_start || '—';
  const pw = $('proof-week'); if (pw) pw.textContent = META.week_start || '—';
  $('foot-week').textContent = META.week_start || '—';
  $('foot-mv').textContent = 'v' + (META.methodology_version || '—');
  $('foot-qcount').textContent = META.facts ? META.facts.active_questions : '128';
  setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 내장 스냅샷 사용 중`);

  const fl = $('foot-cat-links');
  if (fl) fl.innerHTML = CAT_KEYS.map((k) => `<a href="c/${esc(k)}/" style="margin-right:10px;white-space:nowrap">${esc(SHORT[k])}</a>`).join('');

  initToday();
  renderChips();
  applyToday(true);
  renderMission();
  refresh({ skipDraft: true });
  fetchLiveWeather();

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
  // v7 — 내 소개글 바로 붙여넣기 · 초기 문장으로 (입력창 바로 옆)
  const pasteBtn = $('btn-paste');
  if (pasteBtn) pasteBtn.addEventListener('click', async () => {
    let txt = '';
    try {
      if (navigator.clipboard && navigator.clipboard.readText) txt = await navigator.clipboard.readText();
    } catch (e) { txt = ''; }
    if (!txt || !txt.trim()) {
      toast('클립보드가 비어 있거나 읽기 권한이 없어요 — 입력창을 길게 눌러 붙여넣어 주세요');
      const ta = $('bio-input'); if (ta) ta.focus();
      return;
    }
    $('bio-input').value = txt.trim().slice(0, 1200);
    state.textEdited = true;
    refresh();
    toast('붙여넣은 소개글에 가위질을 그었어요');
  });
  const resetInputBtn = $('btn-reset-input');
  if (resetInputBtn) resetInputBtn.addEventListener('click', () => {
    const c = SD.cats[state.cat];
    $('bio-input').value = c.example_bio; state.text = c.example_bio; state.textEdited = false;
    refresh();
    toast('초기 문장으로 되돌렸어요');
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
  // v6 — 오늘의 조건어 적용 · 동네 변경 시 좌표 재조회 · 하단 상태 화면 토글 3종
  const applyCondBtn = $('btn-apply-cond');
  if (applyCondBtn) applyCondBtn.addEventListener('click', () => {
    if (!TODAY.rec) return;
    $('inp-cond').value = TODAY.rec.condition;
    state.condEdited = false;
    updatePromise(); persistDraft();
    toast('오늘의 조건어를 약속 한 줄에 넣었어요 — ' + TODAY.rec.condition);
  });
  let dongTimer = null;
  const dongEl = $('inp-dong');
  if (dongEl) dongEl.addEventListener('input', () => {
    clearTimeout(dongTimer);
    dongTimer = setTimeout(() => {
      const res = resolveRegion(currentDong());
      if (res.key !== TODAY.regionKey) {
        TODAY.regionKey = res.key; TODAY.region = res.region;
        TODAY.weather = snapshotWeather(res.key); TODAY.source = 'snapshot';
        applyToday(true); persistDraft();
        fetchLiveWeather();
      } else {
        renderToday();
      }
    }, 450);
  });
  document.querySelectorAll('.ds-toggle').forEach((b) => {
    b.addEventListener('click', () => {
      const kind = b.dataset.demo;
      if (state.demo === kind) { closeDemoState(); return; }
      showDemoState(kind, { fromToggle: true });
    });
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
    state.coreEdited = false; state.condEdited = false; state.textEdited = false;
    const res0 = resolveRegion(DEFAULT_DONG);
    if (res0.key !== TODAY.regionKey) {
      TODAY.regionKey = res0.key; TODAY.region = res0.region;
      TODAY.weather = snapshotWeather(res0.key); TODAY.source = 'snapshot';
      fetchLiveWeather();
    }
    applyToday(true); refresh();
    toast('초기 문장으로 되돌렸어요');
  });
  // PNG 탭
  document.querySelectorAll('.sc-tab').forEach((tab) => {
    tab.addEventListener('click', () => { setTab(tab.dataset.tab === 'card' ? 'card' : 'receipt'); });
  });
  $('btn-png').addEventListener('click', savePNG);
  // v8 — 첫 화면 즉시 실행·저장 버튼 3종
  const btnCopyCut = $('btn-copy-cut');
  if (btnCopyCut) btnCopyCut.addEventListener('click', copyCuts);
  const btnSaveReceipt = $('btn-save-receipt');
  if (btnSaveReceipt) btnSaveReceipt.addEventListener('click', () => savePNGFile('receipt'));
  const btnSaveCard = $('btn-save-card');
  if (btnSaveCard) btnSaveCard.addEventListener('click', () => savePNGFile('card'));
  // 저장 완료 미리보기 모달
  const pmClose = $('png-modal-close'); if (pmClose) pmClose.addEventListener('click', closePngModal);
  const pmClose2 = $('png-modal-close2'); if (pmClose2) pmClose2.addEventListener('click', closePngModal);
  const pmAgain = $('png-modal-again'); if (pmAgain) pmAgain.addEventListener('click', () => { savePNGFile(pmAgain.dataset.kind === 'card' ? 'card' : 'receipt', { noModal: true }); });
  const pngModalEl = $('png-modal'); if (pngModalEl) pngModalEl.addEventListener('click', (e) => { if (e.target === pngModalEl) closePngModal(); });
  // 주간 미션 모달
  $('mission-badge').addEventListener('click', openMission);
  $('mission-close').addEventListener('click', closeMission);
  $('mission-check').addEventListener('click', toggleMission);
  $('mission-modal').addEventListener('click', (e) => { if (e.target === $('mission-modal')) closeMission(); });
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    if (!$('mission-modal').hidden) closeMission();
    else if ($('png-modal') && !$('png-modal').hidden) closePngModal();
  });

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
  setDemoToggles(demo || null);
}

document.addEventListener('DOMContentLoaded', boot);
</script>
</body>
</html>
