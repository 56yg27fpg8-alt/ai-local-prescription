
/* =====================================================================
   「소개글 가위질」 v9 app — 보존·삭제·보완 3단 처방 · 5칸 빈칸 채우기 ·
   다듬은 소개글 복사 · 영수증/명함 PNG · 상태 처리(?demoState=loading|error|empty)
   ===================================================================== */
const $ = (id) => document.getElementById(id);
const DATA = V9_DATA;
const META = DATA.meta;
const INDUSTRIES = DATA.industries || [];
const DEFAULT_TEXT = META.default_text || '';
const IS_STATIC_HOST = /\.github\.io$/i.test(location.hostname);
const API_BASE = (window.GENRANK_CONFIG && window.GENRANK_CONFIG.apiBase) || '';

const state = {
  text: '', sample: null, lastRes: null, slotSig: '',
  slots: { place: '', price: '', hours: '', reservation: '', parking: '' },
  demo: null, demoBackup: null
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
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 2600);
}
function getDemoState() {
  const v = new URLSearchParams(location.search).get('demoState');
  return (v === 'loading' || v === 'error' || v === 'empty') ? v : null;
}
function kstNow() { return new Date(Date.now() + 9 * 3600 * 1000); }
function ymd(d) { return d.toISOString().slice(0, 10); }
function setStatusNote(txt) { const el = $('status-note'); if (el) el.textContent = txt; }
function showWarning(html) { const el = $('live-warning'); if (!el) return; el.innerHTML = html; el.hidden = false; }
function hideWarning() { const el = $('live-warning'); if (!el) return; el.hidden = true; el.innerHTML = ''; }
function inputEl() { return $('bio-input'); }
function currentText() { const el = inputEl(); return el ? el.value : ''; }
function typedSlotCount(res) {
  let n = 0;
  V9.SLOT_ORDER.forEach((k) => { if (!res.slots[k].present && String(state.slots[k] || '').trim()) n += 1; });
  return n;
}
function completedNow() { return V9.completedWithSlots(currentText(), state.slots); }

/* ---------- 5칸 ---------- */
function slotRowsHTML(res) {
  return V9.SLOT_ORDER.map((k) => {
    const def = V9.SLOTS[k];
    const sp = res.slots[k];
    if (sp.present) {
      return `<div class="slot-row is-on" data-slot="${k}">`
        + `<span class="slot-mark" aria-hidden="true">✓</span>`
        + `<div class="slot-body"><span class="slot-label">${esc(def.label)}</span>`
        + `<span class="slot-ev">입력글에 있음: “<b>${esc(sp.context || sp.evidence)}</b>”</span>`
        + `<span class="slot-why">${esc(def.why)}</span></div></div>`;
    }
    const val = esc(state.slots[k] || '');
    return `<div class="slot-row is-missing" data-slot="${k}">`
      + `<span class="slot-mark" aria-hidden="true">+</span>`
      + `<div class="slot-body"><label class="slot-label" for="slot-${k}">${esc(def.label)}</label>`
      + `<input class="slot-input" id="slot-${k}" data-slot="${k}" type="text" maxlength="60" placeholder="${esc(def.hint)}" aria-label="${esc(def.label)} 입력" value="${val}">`
      + `<span class="slot-why">${esc(def.why)}</span></div></div>`;
  }).join('');
}

/* ---------- 결과 렌더 ---------- */
function tierChipsHTML(res) {
  function group(kind, lbl, cls, items) {
    const chips = items.length
      ? items.map((x) => `<span class="chip ${cls}">${esc(x.text)}</span>`).join('')
      : '<span class="chip-none">없음</span>';
    return `<div class="chip-group"><span class="cg-lbl ${kind}">${lbl}</span>${chips}</div>`;
  }
  return group('del', '삭제한 빈말', 'chip-del', res.deleted)
    + group('keep', '지킨 사실', 'chip-keep', res.preserved)
    + group('flag', '근거 확인 권장', 'chip-flag', res.flagged);
}

function markedHTML(res) {
  if (!currentText().trim()) return '<span class="chip-none">소개글을 입력하면 여기에 지운 곳과 지킨 곳이 표시됩니다.</span>';
  return res.pieces.map((p) => {
    if (p.kind === 'cut') return `<del class="sc-cut" title="${esc(p.label)} — ${esc(V9.CUT_REASON)}">${esc(p.text)}</del>`;
    if (p.kind === 'flag') return `<u class="sc-flag" title="${esc(V9.FLAG_NOTE)}">${esc(p.text)}</u>`;
    if (p.kind === 'keep') return `<mark class="sc-keep" title="지킨 사실 (${esc(p.label)})">${esc(p.text)}</mark>`;
    return esc(p.text);
  }).join('');
}

function detailHTML(res) {
  const del = res.deleted.length
    ? res.deleted.map((d) => `<li><span class="w">${esc(d.text)}</span><span class="r">${esc(V9.CUT_REASON)}</span></li>`).join('')
    : '<li><span class="r">삭제한 빈말이 없습니다.</span></li>';
  const flg = res.flagged.length
    ? res.flagged.map((f) => `<li class="flag-item"><span class="w">${esc(f.text)}</span><span class="r">${esc(f.note)}</span></li>`).join('')
    : '<li><span class="r">근거 확인 권장으로 표시한 말이 없습니다.</span></li>';
  return { del: del, flg: flg };
}

function updateCounts(res) {
  const typed = typedSlotCount(res);
  const filled = res.filled + typed;
  const del = res.deleted.length, kept = res.preserved.length;
  if ($('tier-deleted-count')) $('tier-deleted-count').textContent = del;
  if ($('tier-kept-count')) $('tier-kept-count').textContent = kept;
  if ($('tier-filled-count')) $('tier-filled-count').textContent = filled;
  if ($('coverage')) $('coverage').textContent = `질문 답변 충족 ${filled}/5`;
  const missing = 5 - res.filled;
  if ($('slots-foot')) {
    $('slots-foot').textContent = `질문 답변 충족 ${filled}/5 · 빈칸 ${missing}개 — 빈칸에 적은 값만 다듬은 소개글 끝에 ‘라벨: 값’ 줄로 더합니다. 지어내는 정보는 없습니다.`;
  }
}

function updateCompletedOnly() {
  const res = state.lastRes || V9.analyze(currentText());
  const comp = completedNow();
  const box = $('completed-text');
  if (box) {
    if (comp && comp.trim()) { box.textContent = comp; box.classList.remove('is-empty'); }
    else { box.textContent = '소개글이 비어 있습니다 — 위에 가게 소개글을 붙여 넣거나 “업종별 문장 넣어 보기”를 눌러 보세요.'; box.classList.add('is-empty'); }
  }
  updateCounts(res);
}

function autoGrow() {
  const ta = inputEl(); if (!ta) return;
  ta.style.height = 'auto';
  const h = Math.min(Math.max(ta.scrollHeight + 2, 80), 220);
  ta.style.height = h + 'px';
}

function render() {
  state.text = currentText();
  const res = V9.analyze(state.text);
  state.lastRes = res;
  updateCompletedOnly();
  const chips = $('tier-chips'); if (chips) chips.innerHTML = tierChipsHTML(res);
  const mk = $('marked-text'); if (mk) mk.innerHTML = markedHTML(res);
  const det = detailHTML(res);
  const dd = $('deleted-detail'); if (dd) dd.innerHTML = det.del;
  const fd = $('flagged-detail'); if (fd) fd.innerHTML = det.flg;
  const sig = V9.SLOT_ORDER.map((k) => (res.slots[k].present ? '1' : '0')).join('');
  if (sig !== state.slotSig) {
    state.slotSig = sig;
    const rows = $('slot-rows'); if (rows) rows.innerHTML = slotRowsHTML(res);
  }
  document.querySelectorAll('#sample-chips .sample-chip').forEach((b) => {
    b.setAttribute('aria-pressed', b.dataset.id === state.sample ? 'true' : 'false');
  });
  autoGrow();
}

/* ---------- 업종별 문장 칩 ---------- */
function renderSampleChips() {
  const box = $('sample-chips'); if (!box) return;
  box.innerHTML = INDUSTRIES.map((it) =>
    `<button class="sample-chip" type="button" data-id="${esc(it.id)}" aria-pressed="${state.sample === it.id ? 'true' : 'false'}">${esc(it.label)}</button>`
  ).join('');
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
    setSaveStatus('완성 소개글 복사됨 ✓ — 네이버 플레이스·인스타그램에 바로 붙여 넣으세요');
    toast('완성 소개글 복사됨 ✓');
  } else {
    toast('복사가 막혔어요 — 소개글을 길게 눌러 직접 복사해 주세요');
  }
}

/* =====================================================================
   영수증 · 명함 뒷면 PNG — 입력한 사실만 담은 완성 문구
   ===================================================================== */
const SERIF = "'Hahmlet','Noto Serif CJK KR','Noto Serif KR','Nanum Myeongjo',serif";
const SANS = "'Pretendard','Pretendard Variable','Noto Sans CJK KR','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif";
const MONO = "'JetBrains Mono','Noto Sans Mono CJK KR',ui-monospace,Consolas,monospace";
const INK = '#1E2421', FOREST = '#1B4332', FOREST2 = '#2D6A4F', PEN = '#C9332A', MUTED = '#5B655C', PAPER = '#FBF8F1';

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
  const res = V9.analyze(currentText());
  const x = 48, y = 36, w = W - 96, h = H - 72;
  ctx.fillStyle = '#E7E0CF'; ctx.fillRect(0, 0, W, H);
  ctx.save();
  ctx.shadowColor = 'rgba(30,36,33,.22)'; ctx.shadowBlur = 26; ctx.shadowOffsetY = 10;
  ctx.fillStyle = '#FDFBF5';
  const teeth = 20, tw = w / teeth, th = 18;
  ctx.beginPath();
  ctx.moveTo(x, y + th);
  for (let i = 0; i < teeth; i++) { ctx.lineTo(x + tw * i + tw / 2, y); ctx.lineTo(x + tw * (i + 1), y + th); }
  ctx.lineTo(x + w, y + h); ctx.lineTo(x, y + h); ctx.closePath(); ctx.fill();
  ctx.restore();

  const cx = W / 2;
  ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = INK; ctx.font = `800 46px ${SERIF}`;
  ctx.fillText('우리 가게 소개', cx, 126);
  ctx.fillStyle = MUTED; ctx.font = `700 21px ${SANS}`;
  ctx.fillText('사장님이 입력한 사실만 담았습니다', cx, 162);
  dashHLine(ctx, x + 64, x + w - 64, 190, '#B9B2A2');

  // 완성 문구 (입력한 사실만)
  let body = text || '소개글이 비어 있습니다.';
  let fs = 31, lh = 48;
  ctx.font = `700 ${fs}px ${SERIF}`;
  let lines = wrapLines(ctx, body, w - 140);
  if (lines.length > 16) { fs = 25; lh = 40; ctx.font = `700 ${fs}px ${SERIF}`; lines = wrapLines(ctx, body, w - 140); }
  if (lines.length > 20) { lines = lines.slice(0, 19); lines.push('…'); }
  ctx.fillStyle = INK;
  let yy = 262;
  lines.forEach((ln) => { ctx.fillText(ln, cx, yy); yy += lh; });
  yy += 18;
  dashHLine(ctx, x + 64, x + w - 64, yy, '#B9B2A2');
  yy += 46;

  // 지킨 사실 (입력글에서 그대로)
  const facts = preservedFacts(res);
  if (facts.length) {
    ctx.fillStyle = FOREST; ctx.font = `800 25px ${SANS}`;
    ctx.fillText('꼭 지킨 사실', cx, yy); yy += 36;
    ctx.fillStyle = FOREST2; ctx.font = `700 24px ${SANS}`;
    const fl = wrapLines(ctx, facts.slice(0, 8).join(' · '), w - 160);
    fl.slice(0, 4).forEach((ln) => { ctx.fillText(ln, cx, yy); yy += 34; });
    yy += 14;
    dashHLine(ctx, x + 64, x + w - 64, yy, '#B9B2A2');
    yy += 44;
  }

  dashHLine(ctx, x + 64, x + w - 64, H - 210, '#B9B2A2');
  ctx.fillStyle = FOREST; ctx.font = `800 23px ${SANS}`;
  ctx.fillText('출처: GenRank.com · 활성 질문 128개 × AI 6개 = 답변 768편 실측 참고', cx, H - 164);
  ctx.fillStyle = MUTED; ctx.font = `600 20px ${MONO}`;
  ctx.fillText(`측정 주 ${META.week_start} · 방법론 v${META.methodology_version}`, cx, H - 130);
  ctx.fillStyle = MUTED; ctx.font = `600 19px ${SANS}`;
  ctx.fillText('지어낸 문장 0개 — 입력하신 정보만 담았습니다', cx, H - 98);
}

function drawCard(ctx, W, H) {
  const text = completedNow();
  const res = V9.analyze(currentText());
  ctx.fillStyle = '#E7E0CF'; ctx.fillRect(0, 0, W, H);
  ctx.save();
  ctx.shadowColor = 'rgba(30,36,33,.22)'; ctx.shadowBlur = 26; ctx.shadowOffsetY = 10;
  ctx.fillStyle = PAPER; roundRect(ctx, 44, 36, W - 88, H - 72, 20); ctx.fill();
  ctx.restore();
  ctx.save();
  ctx.strokeStyle = FOREST; ctx.lineWidth = 3; roundRect(ctx, 66, 58, W - 132, H - 116, 12); ctx.stroke();
  ctx.restore();

  const lx = 112;
  ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = PEN; ctx.font = `800 24px ${SANS}`;
  ctx.fillText('우리 가게 소개', lx, 128);
  ctx.fillStyle = MUTED; ctx.font = `600 21px ${SANS}`;
  ctx.fillText('사장님이 입력한 사실만 담았습니다', lx, 164);

  const body = text || '소개글이 비어 있습니다.';
  let fs = 44, lh = 62;
  ctx.font = `700 ${fs}px ${SERIF}`;
  let lines = wrapLines(ctx, body, W - 230);
  if (lines.length > 5) { fs = 34; lh = 48; ctx.font = `700 ${fs}px ${SERIF}`; lines = wrapLines(ctx, body, W - 230); }
  if (lines.length > 7) { lines = lines.slice(0, 6); lines.push('…'); }
  ctx.fillStyle = INK;
  let yy = 246;
  lines.forEach((ln) => { ctx.fillText(ln, lx, yy); yy += lh; });

  const facts = preservedFacts(res);
  if (facts.length) {
    ctx.fillStyle = FOREST2; ctx.font = `700 22px ${SANS}`;
    const fl = wrapLines(ctx, '꼭 지킨 사실 — ' + facts.slice(0, 6).join(' · '), W - 230);
    ctx.fillText(fl[0] || '', lx, H - 136);
  }
  ctx.fillStyle = FOREST; ctx.font = `800 21px ${SANS}`;
  ctx.fillText(`출처: GenRank.com · 측정 주 ${META.week_start} · 방법론 v${META.methodology_version}`, lx, H - 96);
  ctx.textAlign = 'right';
  ctx.fillStyle = MUTED; ctx.font = `600 19px ${SANS}`;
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
  const cv = drawPNG(kind);
  const name = PNG_FILE[kind];
  const done = (blob) => {
    if (!blob) { toast('PNG 저장에 실패했어요 — 다시 눌러 주세요.'); return; }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
    toast('저장 완료 ✓ — ' + name);
    setSaveStatus('저장 완료 ✓ — ' + name + ' (' + PNG_DIM[kind] + ') · 입력한 사실만 담았습니다');
    let dataUrl = '';
    try { dataUrl = cv.toDataURL('image/png'); } catch (e) {}
    if (dataUrl && !opts.noModal) openPngModal(kind, dataUrl);
  };
  if (cv.toBlob) cv.toBlob(done, 'image/png'); else done(null);
}

/* =====================================================================
   상태 처리 · 스냅샷 폴백
   ===================================================================== */
function hideWorkForState(hide) { const w = $('work'); if (w) w.hidden = hide; }
function bindClick(id, fn) { const el = $(id); if (el) el.addEventListener('click', fn); }
function showDemoState(kind, opts) {
  opts = opts || {};
  const box = $('demo-state'); if (!box) return;
  box.hidden = true; box.className = 'demo-state'; box.innerHTML = '';
  hideWarning();
  if (kind === 'loading') {
    state.demo = 'loading';
    box.hidden = false;
    box.innerHTML = `<span class="spinner" aria-hidden="true"></span>
      <span class="ds-title">실시간 API 응답을 기다리는 중입니다 (평균 1~2초)...</span>
      <span class="ds-sub">GenRank.com API v2에서 이번 주 활성 질문과 AI 답변을 확인하고 있어요. 잠시만 기다려 주세요.</span>
      <span class="ds-actions"><button type="button" class="ds-btn" id="ds-close">정상 화면으로</button></span>`;
    hideWorkForState(true);
    bindClick('ds-close', closeDemoState);
    setStatusNote('상태 화면: 로딩 — 실시간 API 응답 대기 중 (스피너)');
  } else if (kind === 'error') {
    state.demo = 'error';
    showWarning(`<b>실시간 서버 연결 실패 — 최근 검증 스냅샷(${esc(META.week_start)}, 방법론 v${esc(META.methodology_version)})으로 자동 전환했습니다.</b> 화면의 처방 결과와 복사·저장은 그대로 사용할 수 있습니다. <button type="button" class="lw-btn" id="lw-restore">정상 화면으로</button>`);
    bindClick('lw-restore', closeDemoState);
    hideWorkForState(false);
    setStatusNote('실시간 연결 실패 → 최근 검증 스냅샷 자동 전환 (저장본 폴백)');
  } else if (kind === 'empty') {
    if (!state.demoBackup) state.demoBackup = { text: inputEl().value, slots: Object.assign({}, state.slots), sample: state.sample };
    state.demo = 'empty';
    box.hidden = false;
    box.innerHTML = `<span class="ds-title">소개글이 비어 있어요 — 붙여 넣으면 바로 다듬어 드립니다.</span>
      <span class="ds-sub">빈 결과 상태입니다. ‘기본 문장 넣기’를 누르면 40년 전통 콩나물국밥 소개글로 돌아가 처방 결과를 다시 보여 드립니다.</span>
      <span class="ds-actions"><button type="button" class="ds-btn" id="ds-default">기본 문장 넣기</button><button type="button" class="ds-btn ds-btn-ghost" id="ds-close">정상 화면으로</button></span>`;
    inputEl().value = ''; state.text = '';
    hideWorkForState(true);
    bindClick('ds-default', resetDemoState);
    bindClick('ds-close', closeDemoState);
    setStatusNote('상태 화면: 빈 결과 — 입력한 소개글이 비어 있어요');
  }
}
function closeDemoState() {
  const backup = state.demoBackup;
  const wasEmpty = state.demo === 'empty';
  const box = $('demo-state');
  if (box) { box.hidden = true; box.innerHTML = ''; box.className = 'demo-state'; }
  hideWarning(); hideWorkForState(false);
  try { const u = new URL(location.href); u.searchParams.delete('demoState'); history.replaceState(null, '', u.pathname + u.search + u.hash); } catch (e) {}
  state.demo = null;
  if (wasEmpty && backup) {
    inputEl().value = backup.text || ''; state.slots = Object.assign({}, backup.slots || {}); state.sample = backup.sample || null;
    state.slotSig = ''; render();
  }
  state.demoBackup = null;
  setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 내장 스냅샷 사용 중`);
}
function resetDemoState() {
  state.demoBackup = null;
  const box = $('demo-state');
  if (box) { box.hidden = true; box.innerHTML = ''; box.className = 'demo-state'; }
  try { const u = new URL(location.href); u.searchParams.delete('demoState'); history.replaceState(null, '', u.pathname + u.search + u.hash); } catch (e) {}
  hideWarning(); hideWorkForState(false);
  state.demo = null;
  inputEl().value = DEFAULT_TEXT; state.sample = null;
  state.slots = { place: '', price: '', hours: '', reservation: '', parking: '' };
  state.slotSig = ''; render();
  setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 내장 스냅샷 사용 중`);
  toast('기본 문장으로 되돌렸어요');
}

async function checkRunsNewWeek() {
  if (!API_BASE || IS_STATIC_HOST) return;
  try {
    const r = await fetch(API_BASE.replace(/\/$/, '') + '/runs?language=ko&weeks=2', { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const d = await r.json();
    const wk = d && (d.latest_completed || d.week_start);
    if (wk && wk > META.week_start) {
      showWarning(`<b>GenRank.com 새 측정 주(${esc(wk)})가 열렸어요.</b> 이 화면은 ${esc(META.week_start)} 스냅샷 기준입니다 — 새로고침하면 새 주 질문으로 다시 빌드됩니다. <span class="lw-sub">확인 경로: <code>GET /runs?language=ko&amp;weeks=2</code> → <code>scripts/fetch_answers.py</code> → <code>scripts/analyze_answers.py</code> → <code>scripts/build_index.py</code></span>`);
      setStatusNote(`/runs?language=ko&weeks=2 → 새 측정 주 ${wk} 감지`);
    } else if (wk) {
      setStatusNote(`/runs?language=ko&weeks=2 확인 — 최신 완료 주 ${wk} (측정 주 ${META.week_start} 그대로)`);
    }
  } catch (e) {
    setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · /api/runs 확인 실패 — 저장본 스냅샷으로 계속 사용`);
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
      showWarning(`<b>새 측정 주(${esc(wk)})가 열렸습니다.</b> 이 화면은 ${esc(META.week_start)} 스냅샷으로 빌드했어요 — 새로고침하면 새 주 질문으로 갱신됩니다.`);
      setStatusNote(`새 측정 주 ${wk} 감지 — 새로고침하면 최신 질문으로 갱신`);
    } else if (wk) {
      setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · data/genrank_snapshot.json 확인됨 (측정 주 ${wk}) · 실패 시 저장본 스냅샷 폴백`);
    }
    lsSet('v9:lastcheck', String(Date.now()));
  } catch (e) {
    setStatusNote(`정적 검증 스냅샷 v${META.methodology_version} · 스냅샷 파일 확인 실패 — 내장 저장본 스냅샷으로 계속 사용`);
  }
  checkRunsNewWeek();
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

/* =====================================================================
   부트
   ===================================================================== */
function boot() {
  inputEl().value = DEFAULT_TEXT;
  state.sample = null;
  renderSampleChips();
  renderWeekBadge();
  render();

  // 업종별 문장 칩
  $('sample-chips').addEventListener('click', (e) => {
    const b = e.target.closest('.sample-chip'); if (!b) return;
    const it = INDUSTRIES.find((x) => x.id === b.dataset.id); if (!it) return;
    inputEl().value = it.text; state.sample = it.id;
    state.slots = { place: '', price: '', hours: '', reservation: '', parking: '' };
    state.slotSig = '';
    render();
    toast(`‘${it.label}’ 문장을 넣었습니다`);
  });
  // 내 글 쓰기 (입력창 비우기)
  $('btn-clear').addEventListener('click', () => {
    inputEl().value = ''; state.sample = null;
    state.slots = { place: '', price: '', hours: '', reservation: '', parking: '' };
    state.slotSig = '';
    render();
    inputEl().focus();
    toast('내 소개글을 붙여 넣어 보세요');
  });
  // 입력
  let inTimer = null;
  inputEl().addEventListener('input', () => {
    state.sample = null;
    clearTimeout(inTimer);
    inTimer = setTimeout(render, 40);
  });
  // 5칸 빈칸 입력 (이벤트 위임 — 입력 중 포커스 유지)
  $('slot-rows').addEventListener('input', (e) => {
    const t = e.target; if (!t || !t.dataset || !t.dataset.slot) return;
    state.slots[t.dataset.slot] = t.value;
    updateCompletedOnly();
  });
  $('slot-rows').addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target && e.target.classList && e.target.classList.contains('slot-input')) { e.preventDefault(); e.target.blur(); } });

  $('btn-copy-completed').addEventListener('click', copyCompleted);
  $('btn-save-receipt').addEventListener('click', () => savePNGFile('receipt'));
  $('btn-save-card').addEventListener('click', () => savePNGFile('card'));

  const pmClose = $('png-modal-close'); if (pmClose) pmClose.addEventListener('click', closePngModal);
  const pmClose2 = $('png-modal-close2'); if (pmClose2) pmClose2.addEventListener('click', closePngModal);
  const pmAgain = $('png-modal-again'); if (pmAgain) pmAgain.addEventListener('click', () => { savePNGFile(pmAgain.dataset.kind === 'card' ? 'card' : 'receipt', { noModal: true }); });
  const pngModalEl = $('png-modal'); if (pngModalEl) pngModalEl.addEventListener('click', (e) => { if (e.target === pngModalEl) closePngModal(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && $('png-modal') && !$('png-modal').hidden) closePngModal(); });

  window.addEventListener('offline', () => showWarning(`<b>오프라인 상태입니다.</b> 내장 저장본 스냅샷(측정 주 ${esc(META.week_start)})으로 처방은 그대로 됩니다.`));
  window.addEventListener('online', () => { hideWarning(); checkSnapshot(); });

  const demo = getDemoState();
  if (demo) showDemoState(demo); else checkSnapshot();
}
document.addEventListener('DOMContentLoaded', boot);
</script>
</body>
</html>
