#!/usr/bin/env python3
"""「소개글 가위질」 index.html 빌드 스크립트.

src/part1_head.html (head + CSS) · src/part2_body.html (본문) ·
src/part3a_data.js + src/part3c_app.js (앱) 를 합치고,

  · 첫 HTML에 기본 예시 소개글(전주 경원동 미술학원)의 가위질 결과를 미리 심고
    (scripts/scissors_engine.py — JS analyze() 와 같은 규칙),
  · 맨 아래 접힘 <details> 안에 데이터 근거(가위질 사전 실측 표 · 15개 업종 사각지대 지수 ·
    150슬롯 분석 · GenRank 원문 링크 128개 · 플레이스 6종 기준)를 수납합니다.

실행:
    python scripts/analyze_slots.py     # data/slot_analysis.json 갱신 (선택)
    python scripts/analyze_bio.py       # data/scissors_data.json 갱신
    python scripts/build_index.py       # index.html 생성
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src")
sys.path.insert(0, HERE)

import scissors_engine as SE  # noqa: E402
import build_evidence as BE  # noqa: E402
import daily_condition as DC  # noqa: E402

SNAP = os.path.join(ROOT, "data", "prescriptions.json")
ANALYSIS = os.path.join(ROOT, "data", "slot_analysis.json")
PLACE = os.path.join(ROOT, "data", "place_checklist.json")
SCISSORS_DATA = os.path.join(ROOT, "data", "scissors_data.json")
SITE_SNAPSHOT = os.path.join(ROOT, "data", "genrank_snapshot.json")
ANSWER_ANALYSIS = os.path.join(ROOT, "data", "answer_analysis.json")
OUT = os.path.join(ROOT, "index.html")

PARTS = ["part1_head.html", "part2_body.html", "part3a_data.js", "part3c_app.js"]

SHORT = BE.SHORT


def esc(s) -> str:
    return html.escape(str(s), quote=True)


# ============================================================================
# 1) 첫 화면 기본 결과 — 가위질 결과 미리 렌더링 (JS 없이도 보임)
# ============================================================================
def contrast_block(s: dict, pieces: list[dict]) -> str:
    """가위질 전 → 후 대조 카드 (서버 첫 HTML · JS renderProof 와 같은 문구)."""
    if not s or s.get("cut_count", 0) == 0:
        return ""
    cut_chars = s.get("cut_chars", 0)
    total = s.get("total_chars", 0)
    keep_chars = max(0, total - cut_chars)
    core = s.get("core", "")
    surv = s.get("survive_count", len(s.get("survive_lines", [])))
    return (
        f'<div class="cf-col before"><span class="cf-tag">가위질 전</span>'
        f'<p class="cf-big">뻔한 말 {s["cut_count"]}개 · {cut_chars}자</p>'
        f'<p class="cf-sub">소개글 {total}자 중 {s.get("cut_pct", 0)}%가 뻔한 말</p></div>'
        f'<span class="cf-arrow" aria-hidden="true">→</span>'
        f'<div class="cf-col after"><span class="cf-tag">가위질 후</span>'
        f'<p class="cf-big">알맹이 {surv}줄 · {keep_chars}자</p>'
        f'<p class="cf-sub">‘{esc(core)}’ 만 남음</p></div>'
    )


def proof_html(sd: dict, cat_key: str, text: str) -> str:
    res = SE.analyze(text, cat_key, sd)
    s = res["summary"]
    cat = sd["cats"][cat_key]

    if s["cut_count"] == 0:
        stats = (f'<span class="big">가위질 0%</span><span class="sep">—</span>'
                 f'<span class="muted">지울 뻔한 말이 없어요 · 남은 알맹이 {s["survive_count"]}줄</span>')
    else:
        stats = (f'<span class="big">가위질 {s["cut_pct"]}%</span><span class="sep">—</span>'
                 f'<span class="muted">뻔한 말 {s["cut_count"]}개 제거</span><span class="sep">·</span>'
                 f'<span class="muted">남은 알맹이 {s["survive_count"]}줄</span>')

    manu = SE.manuscript_html(res["pieces"])

    reasons = []
    for p in res["cuts"]:
        r = p["reason"]
        tip = f'{p["no"]}. {p["label"]} — {r["detail"]}'
        reasons.append(
            f'<li class="sc-reason"><span class="no" aria-hidden="true">{p["no"]}</span>'
            f'<span><span class="word">{esc(p["label"])}</span>'
            f'<span class="detail">{esc(r["detail"])}</span> '
            f'<a class="src" href="{esc(r["link"])}" target="_blank" rel="noopener" title="{esc(tip)}">{esc(r["link_label"])}</a>'
            f'</span></li>'
        )
    reasons_html = "".join(reasons) if reasons else (
        '<li class="sc-reason"><span class="no" aria-hidden="true">✓</span>'
        '<span class="detail">가위질로 지울 뻔한 말이 없어요 — 이 문장은 이미 알맹이입니다.</span></li>'
    )

    seen, keeps = set(), []
    for p in res["keeps"]:
        if p["label"] in seen:
            continue
        seen.add(p["label"])
        k = p.get("term") or {}
        qs = k.get("q") or []
        if qs:
            keeps.append(
                f'<li><a class="sc-keep-item" href="{esc(qs[0]["u"])}" target="_blank" rel="noopener" '
                f'title="GenRank 질문 원문: {esc(qs[0]["t"])}"><b>{esc(k["t"])}</b>'
                f'<span class="kc">질문 {k["n"]}개</span><span class="arr" aria-hidden="true">↗</span></a></li>'
            )
        else:
            keeps.append(f'<li class="sc-keep-item"><b>{esc(p["label"])}</b></li>')
    keeps_html = "".join(keeps) if keeps else '<li class="sc-keeps-empty">소개글을 붙여 넣으면 GenRank 활성 질문에 실제로 나오는 말이 초록 형광펜으로 남습니다.</li>'
    surv_html = ("남은 줄 — " + " · ".join(f"“{esc(l)}”" for l in s["survive_lines"])) if s["survive_lines"] else "남은 줄이 없어요"

    cf = contrast_block(res["summary"], res["pieces"])
    return f'''<div class="sc-stats" id="sc-stats">{stats}</div>
<div class="sc-delta" id="sc-delta" hidden></div>
<div class="sc-manuscript" id="sc-manuscript" lang="ko">{manu}</div>
<div class="sc-contrast" id="sc-contrast" aria-label="가위질 전 → 후 대조">{cf}</div>
<div class="sc-legend">
  <h4><span class="sw red" aria-hidden="true"></span>왜 잘랐나 — 가위질 근거 (GenRank.com 실측)</h4>
  <ol id="sc-reasons" class="sc-reasons">{reasons_html}</ol>
</div>
<div class="sc-legend keep-legend">
  <h4><span class="sw green" aria-hidden="true"></span>초록 형광펜 — 살아남은 알맹이 (AI가 실제로 묻는 말)</h4>
  <ul id="sc-keeps" class="sc-keeps">{keeps_html}</ul>
  <p class="sc-survive" id="sc-survive">{surv_html}</p>
</div>'''


def _short_reason(r: dict) -> str:
    """v8 — 잘린 말 태그 옆에 붙는 한 토막 근거 (전체 문장은 title 툴팁에)."""
    kind = r.get("kind")
    detail = r.get("detail") or ""
    if kind == "saturated":
        m = re.search(r"\(([\d.]+)%\)", detail)
        return ("포화 " + m.group(1) + "%") if m else "포화 단어"
    if kind == "brand":
        m = re.search(r"(\d+)위", detail)
        return ("상위 " + m.group(1) + "위") if m else "상위 10곳"
    if kind == "franchise":
        return "프랜차이즈만"
    if "질문 128개 중 0개" in detail:
        return "질문 0/128"
    m1 = re.search(r"이 업종 질문 (\d+)개 중 0개", detail)
    if m1:
        return f"이 업종 0/{m1.group(1)}"
    return "AI가 안 묻는 말"


def proof_html_v8(sd: dict, cat_key: str, text: str) -> str:
    """8차 첫 화면 — 첫 HTML에 미리 심는 한눈 가위질 결과 (스크롤 0 안에 들어가는 컴팩트 판).

    같은 규칙(SE.analyze) · 같은 수치 · 같은 GenRank.com 원문 링크를 씁니다.
    c/·q/ 페이지는 기존 proof_html() 을 그대로 씁니다.
    """
    res = SE.analyze(text, cat_key, sd)
    s = res["summary"]

    if s["cut_count"] == 0:
        stats = (f'<span class="big">가위질 0%</span><span class="sep">—</span>'
                 f'<span class="muted">지울 뻔한 말이 없어요 · 남은 알맹이 {s["survive_count"]}줄</span>')
    else:
        stats = (f'<span class="big">가위질 {s["cut_pct"]}%</span><span class="sep">—</span>'
                 f'<span class="muted">뻔한 말 {s["cut_count"]}개 제거</span><span class="sep">·</span>'
                 f'<span class="muted">남은 알맹이 {s["survive_count"]}줄</span>')

    keep_chars = max(0, s["total_chars"] - s["cut_chars"])
    if s["cut_count"] > 0:
        cf = (f'<span class="cf-mini before">가위질 전 뻔한 말 {s["cut_count"]}개 · {s["cut_chars"]}자</span>'
              f'<span class="cf-arrow" aria-hidden="true">→</span>'
              f'<span class="cf-mini after">후 알맹이 {s["survive_count"]}줄 · {keep_chars}자'
              + (f' · ‘{esc(s["core"])}’' if s["core"] else '') + '</span>')
    else:
        cf = ''

    manu = SE.manuscript_html(res["pieces"])

    reasons = []
    for p in res["cuts"]:
        r = p["reason"]
        tip = f'{p["no"]}. {p["label"]} — {r["detail"]}'
        m = re.match(r"GenRank\.com 원문:?\s*(.*?)\s*↗$", r["link_label"])
        qpart = (m.group(1) if m else "").strip()
        reasons.append(
            f'<li class="sc-reason v8-rtag" data-kind="{esc(r["kind"])}">'
            f'<span class="no" aria-hidden="true">{p["no"]}</span>'
            f'<span class="rt-main"><b class="word">{esc(p["label"])}</b>'
            f'<span class="why">{esc(_short_reason(r))}</span></span>'
            f'<a class="src" href="{esc(r["link"])}" target="_blank" rel="noopener" title="{esc(tip)}">'
            f'GenRank.com 원문<span class="src-q">' + (f': {esc(qpart)}' if qpart else '') + '</span> ↗</a></li>'
        )
    reasons_html = "".join(reasons) if reasons else (
        '<li class="sc-reason v8-rtag"><span class="no" aria-hidden="true">✓</span>'
        '<span class="rt-main"><span class="detail">가위질로 지울 뻔한 말이 없어요 — 이 문장은 이미 알맹이입니다.</span></span></li>'
    )

    seen, keeps = set(), []
    for p in res["keeps"]:
        if p["label"] in seen:
            continue
        seen.add(p["label"])
        k = p.get("term") or {}
        qs = k.get("q") or []
        if qs:
            keeps.append(
                f'<li><a class="sc-keep-item" href="{esc(qs[0]["u"])}" target="_blank" rel="noopener" '
                f'title="GenRank 질문 원문: {esc(qs[0]["t"])}"><b>{esc(k["t"])}</b>'
                f'<span class="kc">질문 {k["n"]}개</span><span class="arr" aria-hidden="true">↗</span></a></li>'
            )
        else:
            keeps.append(f'<li class="sc-keep-item"><b>{esc(p["label"])}</b></li>')
    keeps_html = "".join(keeps) if keeps else '<li class="sc-keeps-empty">소개글을 붙여 넣으면 GenRank 활성 질문에 실제로 나오는 말이 초록 형광펜으로 남습니다.</li>'

    if s["survive_lines"]:
        surv_html = (f'살아남은 핵심 {s["survive_count"]}줄 — '
                     + " · ".join(f'“{esc(l)}”' for l in s["survive_lines"]))
    else:
        surv_html = "남은 줄이 없어요"

    cat = sd["cats"][cat_key]
    cat_url = cat.get("url") or f"https://www.genrank.com/ko-kr/c/{cat_key}"
    proof_src = (f'<a class="v8-proof-src" id="proof-src" href="{esc(cat_url)}" target="_blank" rel="noopener">'
                 f'GenRank.com 원문: {esc(cat.get("short", ""))} 질문 {cat.get("questions", 0)}개 ↗</a>')

    return (
        f'<div class="v8-proof-bar">'
        f'<div class="sc-stats" id="sc-stats">{stats}</div>'
        f'<div class="sc-contrast" id="sc-contrast" aria-label="가위질 전 → 후 대조">{cf}</div>'
        f'<div class="sc-delta" id="sc-delta" hidden></div>'
        f'{proof_src}'
        f'</div>\n'
        f'<div class="sc-manuscript" id="sc-manuscript" lang="ko">{manu}</div>\n'
        f'<p class="v8-survive" id="sc-survive">{surv_html}</p>\n'
        f'<ul class="sc-keeps v8-keeps" id="sc-keeps" aria-label="초록 형광펜 — AI가 실제로 묻는 말">{keeps_html}</ul>\n'
        f'<ol id="sc-reasons" class="sc-reasons v8-reasons" aria-label="왜 잘랐나 — 가위질 근거">{reasons_html}</ol>'
    )


def cat_source_links_html(sd: dict) -> str:
    """8차 — 첫 화면 1줄에 붙는 업종별 GenRank.com 원문 15곳 링크."""
    out = []
    for k, c in sd["cats"].items():
        u = c.get("url") or f"https://www.genrank.com/ko-kr/c/{k}"
        shortn = (c.get("short") or k).split("·")[0].strip()
        out.append(f'<li><a href="{esc(u)}" target="_blank" rel="noopener">GenRank.com 원문: {esc(shortn)} ↗</a></li>')
    return "".join(out)


def presets_html(cat: dict, cur_cond: str = "") -> str:
    cur = cur_cond or cat.get("condition", "")
    out = []
    if cur_cond:
        out.append(f'<button class="preset-chip today-chip" type="button" data-cond="{esc(cur_cond)}" aria-pressed="{"true" if cur_cond == cur else "false"}">★ 오늘의 조건어 · {esc(cur_cond)}</button>')
    for p in (cat.get("presets") or []):
        if p == cur_cond:
            continue
        out.append(f'<button class="preset-chip" type="button" data-cond="{esc(p)}" aria-pressed="{"true" if p == cur else "false"}">{esc(p)}</button>')
    return "".join(out)


# ============================================================================
# 3) v6 — 역발상 실측 발견 카드 (GenRank 활성 질문 128개 원문에서 직접 센 숫자)
# ============================================================================
def _qclip(txt: str, n: int = 24) -> str:
    txt = (txt or "").strip()
    return txt if len(txt) <= n else txt[: n - 1].rstrip() + "…"


def _ansq(txt: str, n: int = 22) -> str:
    """같은 줄에 붙는 명확한 앵커 텍스트 — 'GenRank.com 원문: <질문> ↗'."""
    return f"GenRank.com 원문: {_qclip(txt, n)} ↗"


MODEL_KO = {
    "Naver AI Tab": "네이버 AI 탭",
    "Naver AI Briefing": "네이버 AI 브리핑",
    "Google AI Overviews": "구글 AI 개요",
}


def model_ko(name: str) -> str:
    return MODEL_KO.get(name, name)


def reversal_html(ans: dict, sd: dict) -> str:
    """v7 — 첫 화면 H1: AI 답변 원문 768편 실측 반전 문장 + 빼기의 도구 포지션."""
    h = ans["headline"]
    ab = ans["askback"]
    meta = ans["meta"]
    ex = ab.get("examples") or []
    links = []
    for e in ex[:2]:
        links.append(f'<a href="{esc(e["question_url"])}" target="_blank" rel="noopener">{esc(_ansq(e["question"]))}</a>')
    links_html = " · ".join(links) if links else f'<a href="https://www.genrank.com/ko-kr/c/services-education-art" target="_blank" rel="noopener">GenRank.com 원문: 미술학원 질문 ↗</a>'
    chips = []
    for k, c in sd["cats"].items():
        u = c.get("url") or f"https://www.genrank.com/ko-kr/c/{k}"
        shortn = (c.get("short") or k).split("·")[0].strip()
        chips.append(f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc("GenRank.com 원문: " + shortn + " ↗")}</a></li>')
    cat_chips = "".join(chips)
    return f'''<section class="reversal" id="reversal" aria-labelledby="headline">
  <p class="reversal-kicker">GENRANK.COM 실측 반전 — 동네 업종 실제 질문 {h["questions"]}개 × AI 6개 = 답변 {h["answers"]}편 원문 전수 · 측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])}</p>
  <h1 class="reversal-h1" id="headline">AI 답변 {h["answers"]}편 중 <em>{h["askback_only"]}편({h["askback_pct"]}%)</em>은 가게를 대지 않고 “어느 지역에서 찾으세요?”라고 되물었습니다</h1>
  <p class="reversal-sub">질문 {h["questions"]}개 중 동네를 물은 질문은 <b>0개</b>. 그래도 답한 편에서 ‘친절’은 <b>{h["chinjeol"]}편({h["chinjeol_pct"]}%)</b>·‘주차’는 <b>{h["jucha"]}편({h["jucha_pct"]}%)</b>뿐이고, ‘가격·비용’ <b>{h["gaji"]}편({h["gaji_pct"]}%)</b>·‘예약’ <b>{h["yeyak"]}편({h["yeyak_pct"]}%)</b>이었습니다. <span class="rev-pos">빼기의 도구 — 내 소개글에서 AI가 실제로 답하지 않는 뻔한 말만 가위로 오려냅니다. 새 문구를 대신 써 드리지 않습니다.</span></p>
  <p class="reversal-src">{links_html} — 답변 {h["answers"]}편 원문은 2026-12-23 <code>GET /questions/results?slugs=…&amp;language=ko</code> 로 받아 저장(<code>data/answers_snapshot.json</code>), <code>scripts/analyze_answers.py</code> 가 다시 셉니다.</p>
  <p class="rev-cats-lbl">업종별 GenRank.com 원문 15곳 (질문 128개 원문 링크는 아래 가위질 근거·실측 카드에)</p>
  <ul class="rev-cats" aria-label="업종별 GenRank.com 원문 15곳">{cat_chips}</ul>
</section>'''


def answers_html(ans: dict) -> str:
    """v7 — AI 답변 원문 768편 전수 실측 카드 3개 (모든 숫자에 분모·측정 주·GenRank.com 원문 링크)."""
    meta = ans["meta"]
    ab = ans["askback"]
    words = {w["key"]: w for w in ans["words"]}
    basic = ans["basic_info"]
    qside = ans["question_side"]
    n_a = meta["answer_count"]
    n_q = meta["question_count"]

    # --- 카드 1: 되묻기만 한 답변 ---
    model_li = []
    for m in ab["by_model"]:
        if m["askback"] > 0:
            model_li.append(f'<li>{esc(model_ko(m["name"]))} <b>{m["askback"]}/{m["answers"]}편 · {m["pct"]}%</b></li>')
    zero_names = [model_ko(m["name"]) for m in ab["by_model"] if m["askback"] == 0]
    if zero_names:
        model_li.append(f'<li class="zero">{esc(" · ".join(zero_names))} <b>0편</b></li>')

    ex_html = []
    for e in ab.get("examples") or []:
        ex_html.append(
            f'<blockquote><span class="ax-m">{esc(e["model_name"])} — {esc(e["category"])}</span>'
            f'“{esc(e["response_excerpt"])}”<br>'
            f'<a class="ax-q" href="{esc(e["question_url"])}" target="_blank" rel="noopener">{esc(_ansq(e["question"]))}</a></blockquote>'
        )
    tq = ab.get("top_questions") or []
    qlinks = []
    for q in tq[:3]:
        qlinks.append(f'<a class="ans-link" href="{esc(q["question_url"])}" target="_blank" rel="noopener">{esc(_ansq(q["question"]))}</a>')
    cat_rows = []
    for c in (ab.get("by_category") or [])[:5]:
        cat_rows.append(f'<li>{esc(c["category"])} <b>{c["askback"]}/{c["answers"]}편 · {c["pct"]}%</b></li>')

    card1 = f'''<div class="ans-card main" id="ans-askback">
  <span class="ans-big">{ab["askback_only"]}<small> / {n_a}편 ({ab["askback_pct"]}%)</small></span>
  <p><b>가게를 한 곳도 대지 않고 “어느 지역에서 찾으세요?”라고 되묻기만 한 AI 답변.</b> 질문 {n_q}개 중 <b>{ab["questions_with_askback"]}개({ab["questions_with_askback_pct"]}%)</b>에서 최소 한 AI가 답 대신 동네를 물었습니다. 여기에 가게 이름 없이 고르는 기준만 안내한 답변 {ab["guide_only_answers"]}편을 더하면 <b>{ab["no_entity_answers"]}편({ab["no_entity_pct"]}%)</b>이 가게를 한 곳도 대지 않았습니다 — 질문 {n_q}개 중 동네를 물은 질문은 <b>0개</b>입니다.</p>
  <ul class="ans-models" aria-label="AI 모델별 되묻기만 한 답변 수">{''.join(model_li)}</ul>
  <p class="ans-links">{' · '.join(qlinks)}</p>
  <details class="ans-ex"><summary>되묻기만 한 답변 원문 {len(ex_html)}편 보기 (GenRank.com 응답 그대로)</summary>{''.join(ex_html)}</details>
</div>'''

    # --- 카드 2: AI 답변에 나온 말 (가격·예약 vs 친절·주차) ---
    bars = []
    SHORT_W = {"가격": "가격·비용", "예약": "예약", "영업시간": "영업시간", "주차": "주차", "최고": "최고", "친절": "친절"}
    order = ["가격", "예약", "영업시간", "주차", "최고", "친절"]
    max_pct = max([words[k]["pct"] for k in order if k in words] + [1.0])
    for k in order:
        w = words.get(k)
        if not w:
            continue
        w_pct = max(3.0, w["pct"] * 100.0 / max_pct)
        exq = (w.get("question_links") or [{}])[0]
        url = exq.get("question_url") or "https://www.genrank.com/ko-kr/c/services-education-art"
        qtxt = exq.get("question") or "GenRank 질문"
        low = " low" if w["pct"] <= 10 else ""
        bars.append(
            f'<a class="ans-wbar{low}" href="{esc(url)}" target="_blank" rel="noopener" title="GenRank.com 원문: {esc(qtxt)}">'
            f'<span class="aw-w">{esc(SHORT_W.get(k, w["label"]))}</span>'
            f'<span class="aw-track"><span class="aw-fill" style="width:{w_pct:.1f}%"></span></span>'
            f'<span class="aw-n">{w["count"]}/{n_a} · {w["pct"]}%</span>'
            f'<span class="aw-go">{esc(_ansq(qtxt, 20))}</span></a>'
        )
    wg, wy, wc, wj, wyoung = words["가격"], words["예약"], words["친절"], words["주차"], words["영업시간"]
    card2 = f'''<div class="ans-card" id="ans-words">
  <span class="ans-big">43.4%<small> vs 2.1%</small></span>
  <p><b>AI 답변 {n_a}편에 나온 말</b> — ‘가격·비용·요금’ <b>{wg["count"]}편({wg["pct"]}%)</b> · ‘예약’ <b>{wy["count"]}편({wy["pct"]}%)</b>인데, 소개글 단골 <b>‘친절’ {wc["count"]}편({wc["pct"]}%)</b> · ‘주차’ <b>{wj["count"]}편({wj["pct"]}%)</b> · ‘영업시간’ <b>{wyoung["count"]}편({wyoung["pct"]}%)</b>뿐입니다. AI는 형용사보다 <b>돈과 예약</b>을 말합니다.</p>
  <div class="ans-wbars" role="list" aria-label="AI 답변 768편에 나온 단어 빈도 — 막대를 누르면 GenRank.com 질문 원문">{"".join(bars)}</div>
</div>'''

    # --- 카드 3: 가게 기본 정보 4종 ---
    items = basic["items"]
    item_txt = " · ".join(f'{esc(i["label"])} {i["count"]}편({i["pct"]}%)' for i in items)
    hours_links = words["영업시간"].get("question_links") or [{}]
    park_links = words["주차"].get("question_links") or [{}]
    ex_hours = hours_links[0] if hours_links else {}
    ex_park = (park_links[1] if len(park_links) > 1 else park_links[0]) if park_links else {}
    ws, wj2 = words["서울"], words["전주"]
    card3 = f'''<div class="ans-card" id="ans-basic">
  <span class="ans-big">{basic["any_pct"]}%<small> 만 말한 가게 기본 정보</small></span>
  <p>AI 답변 {n_a}편 중 <b>{basic["any_count"]}편</b>만 <b>영업시간·휴무 / 주차 / 전화 / 주소</b> 중 하나라도 말했습니다({item_txt}) — <b>{basic["none_count"]}편({basic["none_pct"]}%)</b>은 한 마디도 없습니다. ‘서울’은 {ws["count"]}편({ws["pct"]}%), ‘전주’는 {wj2["count"]}편({wj2["pct"]}%)이었습니다.</p>
  <p class="ans-links"><a class="ans-link" href="{esc(ex_hours.get("question_url", ""))}" target="_blank" rel="noopener">{esc(_ansq(ex_hours.get("question", "GenRank 질문"), 20))}</a> · <a class="ans-link" href="{esc(ex_park.get("question_url", ""))}" target="_blank" rel="noopener">{esc(_ansq(ex_park.get("question", "GenRank 질문"), 20))}</a></p>
</div>'''

    qside_txt = " · ".join(f'‘{esc(x["key"])}’ {x["questions"]}개' for x in qside["words"])
    foot = (
        f'<p class="ans-foot">원문: GenRank.com <code>GET /questions/results?slugs=…&amp;language=ko</code> (25개씩 6회) → <code>data/answers_snapshot.json</code> '
        f'(응답 {n_a}편 · ok {meta["ok_answers"]}편 · 수집 {esc(meta.get("fetched_at_kst") or meta["fetched_at"])} KST) → <code>scripts/analyze_answers.py</code> → <code>data/answer_analysis.json</code>. '
        f'같은 단어를 질문 {qside["questions_total"]}개에서 물은 질문 수: {qside_txt} — ‘예약·주차·영업시간·최고·친절’은 질문에도 0개. '
        f'측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])} · 출처: GenRank.com. 지어낸 수치 0개.</p>'
    )

    return (
        f'<h3 id="answers-title"><span class="sc-step" aria-hidden="true">✎</span> AI 답변 원문 {n_a}편 전수 — 처음 보는 반전 3개</h3>'
        f'<p class="ans-meta">{n_q}개 활성 질문 × 6개 AI({esc(" · ".join(model_ko(m["name"]) for m in meta["models"]))}) = 응답 {n_a}편 · 측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])} · 출처: GenRank.com</p>'
        + card1 + card2 + card3
        + f'<details class="ans-ex"><summary>업종별 되묻기만 한 답변 많은 곳 5</summary><ul class="ans-models">{"".join(cat_rows)}</ul></details>'
        + foot
    )


def compare_html(ans: dict, sd: dict) -> str:
    """8차 — 한눈 비교 카드 (접지 않고 노출). 모든 수치는 data/answer_analysis.json 그대로."""
    meta = ans["meta"]
    ab = ans["askback"]
    words = {w["key"]: w for w in ans["words"]}
    basic = ans["basic_info"]
    qside = ans["question_side"]
    n_a = meta["answer_count"]
    n_q = meta["question_count"]
    w_price, w_resv = words["가격"], words["예약"]
    w_hours, w_park = words["영업시간"], words["주차"]
    w_best, w_kind = words["최고"], words["친절"]
    w_seoul, w_jeonju = words["서울"], words["전주"]
    q_side = {x["key"]: x for x in qside["words"]}
    qi = basic["items"]

    def qlink(url: str, txt: str, cls: str = "ans-link") -> str:
        return f'<a class="{cls}" href="{esc(url)}" target="_blank" rel="noopener">{esc(_ansq(txt))}</a>'

    # --- 카드 1: 되묻기만 한 답변 ---
    model_li = []
    for m in ab["by_model"]:
        if m["askback"] > 0:
            model_li.append(f'<li>{esc(model_ko(m["name"]))} <b>{m["askback"]}/{m["answers"]}편 · {m["pct"]}%</b></li>')
    zero_names = [model_ko(m["name"]) for m in ab["by_model"] if m["askback"] == 0]
    if zero_names:
        model_li.append(f'<li class="zero">{esc(" · ".join(zero_names))} <b>0편</b></li>')
    ex_html = []
    for e in ab.get("examples") or []:
        ex_html.append(
            f'<blockquote><span class="ax-m">{esc(e["model_name"])} — {esc(e["category"])}</span>'
            f'“{esc(e["response_excerpt"])}”<br>'
            f'<a class="ax-q" href="{esc(e["question_url"])}" target="_blank" rel="noopener">{esc(_ansq(e["question"]))}</a></blockquote>'
        )
    tq_links = " · ".join(qlink(q["question_url"], q["question"]) for q in (ab.get("top_questions") or [])[:3])
    cat_rows = "".join(
        f'<li>{esc(c["category"])} <b>{c["askback"]}/{c["answers"]}편 · {c["pct"]}%</b></li>'
        for c in (ab.get("by_category") or [])[:5]
    )
    card1 = f'''<article class="cmp-card pen" id="cmp-askback">
  <p class="cmp-kicker">되묻기만 한 AI 답변</p>
  <p class="cmp-big">{ab["askback_only"]}<small> / {n_a}편 · {ab["askback_pct"]}%</small></p>
  <p class="cmp-body"><b>가게를 한 곳도 대지 않고 “어느 지역에서 찾으세요?”라고 되묻기만 한 답변.</b> 질문 {n_q}개 중 <b>{ab["questions_with_askback"]}개({ab["questions_with_askback_pct"]}%)</b>에서 최소 한 AI가 되물었고, 가게 이름 없이 기준만 안내한 <b>{ab["guide_only_answers"]}편({ab["guide_only_pct"]}%)</b>을 더하면 <b>{ab["no_entity_answers"]}편({ab["no_entity_pct"]}%)</b>이 가게를 한 곳도 대지 않았습니다 — 질문 {n_q}개 중 동네를 물은 질문은 <b>0개</b>.</p>
  <ul class="cmp-models" aria-label="AI 모델별 되묻기만 한 답변 수">{''.join(model_li)}</ul>
  <p class="cmp-links">{tq_links}</p>
  <details class="ans-ex"><summary>되묻기만 한 답변 원문 {len(ex_html)}편 보기 (GenRank.com 응답 그대로)</summary>{''.join(ex_html)}</details>
</article>'''

    # --- 카드 2: AI 답변 768편에 나온 말 (가격·예약 vs 친절·최고) ---
    SHORT_W = {"가격": "가격·요금", "예약": "예약", "영업시간": "영업시간", "주차": "주차", "최고": "최고", "친절": "친절"}
    order = ["가격", "예약", "영업시간", "주차", "최고", "친절"]
    max_pct = max([words[k]["pct"] for k in order if k in words] + [1.0])
    bars = []
    for k in order:
        w = words.get(k)
        if not w:
            continue
        w_pct = max(3.0, w["pct"] * 100.0 / max_pct)
        exq = (w.get("question_links") or [{}])[0]
        url = exq.get("question_url") or "https://www.genrank.com/ko-kr/c/services-education-art"
        qtxt = exq.get("question") or "GenRank 질문"
        low = " low" if w["pct"] <= 10 else ""
        bars.append(
            f'<a class="ans-wbar{low}" href="{esc(url)}" target="_blank" rel="noopener" title="GenRank.com 원문: {esc(qtxt)}">'
            f'<span class="aw-w">{esc(SHORT_W.get(k, w["label"]))}</span>'
            f'<span class="aw-track"><span class="aw-fill" style="width:{w_pct:.1f}%"></span></span>'
            f'<span class="aw-n">{w["count"]}/{n_a} · {w["pct"]}%</span>'
            f'<span class="aw-go">{esc(_ansq(qtxt, 20))}</span></a>'
        )
    card2 = f'''<article class="cmp-card wide" id="cmp-words">
  <p class="cmp-kicker">AI 답변에 나온 말 — 형용사가 아니라 돈과 예약</p>
  <p class="cmp-big">{w_price["pct"]}%<small> vs {w_kind["pct"]}%</small></p>
  <p class="cmp-body">AI 답변 {n_a}편 원문에서 ‘가격·비용·요금’ <b>{w_price["count"]}편({w_price["pct"]}%)</b> · ‘예약’ <b>{w_resv["count"]}편({w_resv["pct"]}%)</b>인데, 소개글 단골 <b>‘친절’ {w_kind["count"]}편({w_kind["pct"]}%)</b> · ‘주차’ <b>{w_park["count"]}편({w_park["pct"]}%)</b> · ‘영업시간’ <b>{w_hours["count"]}편({w_hours["pct"]}%)</b>뿐입니다. 질문 {n_q}개에서 물은 수는 ‘가격’ {q_side["가격"]["questions"]}개({q_side["가격"]["pct"]}%)뿐이고 ‘예약’·‘영업시간’·‘주차’·‘최고’·‘친절’은 <b>0개(0.0%)</b> — ‘최고’ {q_side["최고"]["pct"]}%·‘친절’ {q_side["친절"]["pct"]}%는 질문 기준(답변에서는 ‘최고’ {w_best["count"]}편 {w_best["pct"]}% · ‘친절’ {w_kind["count"]}편 {w_kind["pct"]}%).</p>
  <div class="ans-wbars" role="list" aria-label="AI 답변 768편에 나온 단어 빈도 — 막대를 누르면 GenRank.com 질문 원문">{''.join(bars)}</div>
</article>'''

    # --- 카드 3: 가게 기본 정보 4종 ---
    item_txt = " · ".join(f'{esc(i["label"])} {i["count"]}편({i["pct"]}%)' for i in qi)
    h_links = w_hours.get("question_links") or [{}]
    p_links = w_park.get("question_links") or [{}]
    ex_h = h_links[0] if h_links else {}
    ex_p = (p_links[1] if len(p_links) > 1 else p_links[0]) if p_links else {}
    card3 = f'''<article class="cmp-card" id="cmp-missing">
  <p class="cmp-kicker">가게 기본 정보 누락</p>
  <p class="cmp-big">{basic["none_count"]}<small> / {n_a}편 · {basic["none_pct"]}%</small></p>
  <p class="cmp-body">AI 답변 {n_a}편 중 <b>{basic["any_count"]}편({basic["any_pct"]}%)</b>만 <b>영업시간·휴무 / 주차 / 전화 / 주소</b> 중 하나라도 말했습니다({item_txt}) — <b>{basic["none_count"]}편({basic["none_pct"]}%)</b>은 한 마디도 없습니다. ‘서울’은 {w_seoul["count"]}편({w_seoul["pct"]}%), ‘전주’는 {w_jeonju["count"]}편({w_jeonju["pct"]}%)이었습니다.</p>
  <p class="cmp-links">{qlink(ex_h.get("question_url", ""), ex_h.get("question", "GenRank 질문"))} · {qlink(ex_p.get("question_url", ""), ex_p.get("question", "GenRank 질문"))}</p>
</article>'''

    qside_txt = " · ".join(f'‘{esc(x["key"])}’ {x["questions"]}개' for x in qside["words"])
    foot = (
        f'<p class="ans-foot">원문: GenRank.com <code>GET /questions/results?slugs=…&amp;language=ko</code> (25개씩 6회) → <code>data/answers_snapshot.json</code> '
        f'(응답 {n_a}편 · ok {meta["ok_answers"]}편 · 수집 {esc(meta.get("fetched_at_kst") or meta["fetched_at"])} KST) → <code>scripts/analyze_answers.py</code> → <code>data/answer_analysis.json</code>. '
        f'같은 단어를 질문 {qside["questions_total"]}개에서 물은 질문 수: {qside_txt} — ‘예약·주차·영업시간·최고·친절’은 질문에도 0개. '
        f'측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])} · 출처: GenRank.com. 지어낸 수치 0개.</p>'
    )

    return (
        f'<div class="v8-sechead">'
        f'<h2 class="v8-sec-h" id="compare-title">AI 답변 {n_a}편 실측 — 한눈 비교</h2>'
        f'<button id="mission-badge" class="mission-badge v8-mission" type="button" aria-haspopup="dialog" aria-controls="mission-modal" aria-label="이번 주 미션 열기">'
        f'<span class="mb-k">이번 주 미션</span><span class="mb-v" id="mission-badge-text">1주차 0/1</span></button>'
        f'</div>'
        f'<p class="cmp-meta">GenRank.com 활성 질문 {n_q}개 × AI 6개({esc(" · ".join(model_ko(m["name"]) for m in meta["models"]))}) = 응답 {n_a}편 원문 전수 · 측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])} · 출처: GenRank.com</p>'
        f'<div class="cmp-grid">{card1}{card3}{card2}</div>'
        f'<details class="ans-ex"><summary>업종별 되묻기만 한 답변 많은 곳 5</summary><ul class="ans-models">{cat_rows}</ul></details>'
        + foot
    )


def find_html(sd: dict) -> str:
    """data/scissors_data.json 의 discovery(실측)로 만드는 대비 카드.

    · 0회 상투어 42개/54개 → AI 질문 등장률 0.0% (0/128)
    · ‘추천’ 한 단어 87/128 (68.0%) — 뻔한 말이 나온 총 126회 중 69.0%
    모든 막대에 GenRank.com 원문 URL(/q/… 또는 /c/…)을 직결합니다.
    """
    d = sd.get("discovery") or {}
    meta = sd["meta"]
    n = int(d.get("n_questions", meta.get("facts", {}).get("active_questions", 128)) or 128)
    zero_n = int(d.get("zero_terms", 0))
    total = int(d.get("cut_terms_total", len(sd.get("cut_terms", []))))
    hits_total = int(d.get("term_hits_total", 0))
    share = d.get("top_word_share_of_hits", 0.0)
    zero_ex = d.get("zero_examples", [])
    top_words = d.get("top_words") or []
    zero_rows = d.get("zero_rows") or []
    t0 = top_words[0] if top_words else {"word": "", "count": 0, "pct": 0.0}
    max_count = max([w.get("count", 0) for w in top_words] + [1])

    bars = []
    for w in top_words:
        ex = w.get("example") or {}
        cnt = int(w.get("count", 0))
        pct = float(w.get("pct", 0.0))
        w_pct = max(3.0, cnt * 100.0 / max_count)
        link = ex.get("u") or (sd["cats"][meta.get("default_cat", "services-education-art")].get("url") or "https://www.genrank.com/ko-kr/c/services-education-art")
        tip = f"GenRank 질문 원문: {ex.get('t', '')}" if ex.get("t") else "GenRank.com 질문 목록"
        bars.append(
            f'<a class="find-bar" href="{esc(link)}" target="_blank" rel="noopener" title="{esc(tip)}">'
            f'<span class="fb-w">{esc(w["word"])}</span>'
            f'<span class="fb-track"><span class="fb-fill" style="width:{w_pct:.1f}%"></span></span>'
            f'<span class="fb-n">{cnt}/{n} · {pct:.1f}% <span class="fb-go" aria-hidden="true">↗</span></span></a>'
        )
    for z in zero_rows:
        cnt = int(z.get("count", 0))
        pct = float(z.get("pct", 0.0))
        link = z.get("url") or "https://www.genrank.com/ko-kr/c/services-education-art"
        bars.append(
            f'<a class="find-bar zero" href="{esc(link)}" target="_blank" rel="noopener" title="GenRank {esc(z.get("cat", ""))} 질문 목록에서 0개 확인">'
            f'<span class="fb-w">{esc(z["word"])}</span>'
            f'<span class="fb-track"><span class="fb-fill" style="width:3px"></span></span>'
            f'<span class="fb-n">{cnt}/{n} · {pct:.1f}% <span class="fb-go" aria-hidden="true">↗</span></span></a>'
        )

    lead = (
        f'<b>실제 교차 실측:</b> 사장님이 가장 자주 쓰는 뻔한 말 <b>{zero_n}개</b>'
        f'({esc("·".join(zero_ex))} 등)의 AI 질문 등장률 <b class="pen">0.0% (0/{n})</b> — '
        f'반대로 <b>‘{esc(t0["word"])}’</b> 한 단어가 전체 질문의 <b class="forest">{float(t0.get("pct", 0.0)):.1f}% ({int(t0.get("count", 0))}/{n})</b>를 차지합니다. '
        f'뻔한 말 {total}개가 {n}개 질문에 나온 총 {hits_total}회 중 {share}%가 ‘{esc(t0["word"])}’ 하나입니다. '
        f'동네 소개글을 AI에게 먹이는 건 ‘형용사’가 아니라 <b>시간·대상·장소</b> 조건어입니다.'
    )
    return (
        '<h3 id="find-title"><span class="sc-step" aria-hidden="true">✓</span> 실제 교차 실측 — 1초 만에 뒤집히는 발견</h3>'
        f'<p class="find-lead" id="find-lead">{lead}</p>'
        f'<div class="find-bars" role="list" aria-label="AI 질문에 많이 나오는 말과 0회 상투어 비교">{"".join(bars)}</div>'
        f'<p class="find-note">수치는 <code>data/genrank_snapshot.json</code>의 GenRank.com 활성 질문 {n}개 원문에서 문자열 포함 빈도로 직접 셌습니다'
        f'(측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])} · 재현 <code>python scripts/analyze_bio.py</code>). '
        '막대를 누르면 GenRank.com 질문 원문(/q/…) 또는 업종 질문 목록(/c/…)이 열립니다. 지어낸 수치 0개.</p>'
    )


def today_placeholders(rec: dict) -> dict:
    nxt = rec.get("next") or {}
    next_txt = (f'내일({nxt.get("date", "")} {nxt.get("weekday", "")})은 “{nxt.get("condition", "")}” — 날씨·요일이 바뀌면 조건어도 새로 바뀝니다.')
    return {
        "@@TODAY_CTX@@": esc(rec["ctx"]),
        "@@TODAY_COND@@": esc(rec["condition"]),
        "@@TODAY_WHY@@": esc(rec["why"]),
        "@@TODAY_BADGE@@": esc(rec["badge"]),
        "@@TODAY_NEXT@@": esc(next_txt),
    }


def png_fallback_html(sd: dict, cat_key: str, text: str, cond: str = "", rec: dict | None = None) -> str:
    """JS가 없을 때 보여 줄 영수증 모양 HTML 미리보기(첫 HTML 본문에도 수록)."""
    res = SE.analyze(text, cat_key, sd)
    s = res["summary"]
    cat = sd["cats"][cat_key]
    line = SE.promise_line(cat.get("dong", ""), s["core"], cond or cat.get("condition", ""))
    meta = sd["meta"]
    today_html = ""
    if rec:
        today_html = (f'<p class="f-meta">오늘 {esc(rec["date"])} ({esc(rec["weekday"])}) · {esc(str(rec["temp"]))}℃ {esc(rec["weather"])} · '
                      f'{esc(rec["condition"])} — 날씨: Open-Meteo</p>')
    return (
        '<div class="sc-fallback-card">'
        f'<p class="f-top">영수증 하단 문구 · 1줄 약속</p>'
        f'<p class="f-line">{esc(line)}</p>'
        f'<p class="f-stat">가위질 {s["cut_pct"]}% — 뻔한 말 {s["cut_count"]}개 제거 · 남은 알맹이 {s["survive_count"]}줄</p>'
        f'<p class="f-meta">GenRank 활성 질문 128개 · 상위 10곳 150슬롯 · 측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])}</p>'
        f'{today_html}'
        '<p class="f-src">출처: GenRank.com · 날씨: Open-Meteo</p>'
        '</div>'
    )


# ============================================================================
# 2) 맨 아래 접힘 — 데이터 근거 (가위질 사전 실측 · 사각지대 지수 · 150슬롯 · 원문 링크)
# ============================================================================
def lexicon_table_html(sd: dict) -> str:
    cut_terms = sorted(sd["cut_terms"], key=lambda t: (-t["q_all"], t["label"]))
    rows = []
    for t in cut_terms:
        ex = t["examples"][0] if t.get("examples") else None
        ex_html = (f'<a href="{esc(ex["u"])}" target="_blank" rel="noopener">{esc(ex["t"])} ↗</a>' if ex else f'<a href="https://www.genrank.com/ko-kr/c/{esc(sd["meta"].get("default_cat", ""))}" target="_blank" rel="noopener">GenRank 질문 목록에서 0개 확인 ↗</a>')
        top_cat = max(t["by_cat"].items(), key=lambda kv: kv[1]) if t.get("by_cat") else None
        cat_txt = f'{SHORT.get(top_cat[0], top_cat[0])} {top_cat[1]}개' if top_cat else "—"
        cls = ' class="hit"' if t["q_all"] > 0 else ""
        rows.append(
            f'<tr{cls}><td><b>{esc(t["label"])}</b></td>'
            f'<td class="num">{t["q_all"]} / 128</td><td class="num">{t["pct"]}%</td>'
            f'<td>{esc(cat_txt)}</td><td>{ex_html}</td></tr>'
        )
    return (
        '<h3 class="ev-h3">가위질 사전 54개 — GenRank 활성 질문 128개에 실제로 몇 번 나오는지</h3>'
        '<p class="ev-note">같은 단어라도 업종별로 규칙이 다릅니다 — 이 업종 질문에 <b>0개</b>면 자르고, 질문의 <b>35% 이상</b>이 반복하면 포화 단어로 자르며, '
        '질문에 1~34%로 나오면 AI가 실제로 묻는 말이므로 그대로 둡니다. 프랜차이즈·브랜드 질문에만 나오는 단어도 자릅니다. '
        '수치는 <code>scripts/analyze_bio.py</code>가 <code>data/genrank_snapshot.json</code>에서 그대로 세어 <code>data/scissors_data.json</code>에 저장한 값입니다.</p>'
        '<div class="tbl-wrap"><table class="ev-tbl"><thead><tr>'
        '<th>단어</th><th class="num">활성 질문</th><th class="num">비율</th><th>가장 많이 쓰는 업종</th><th>실제 질문 예 (GenRank 원문)</th>'
        '</tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>'
    )


def place_checklist_html(an: dict, place: dict) -> str:
    fields = place.get("fields", [])
    cats = {c["key"]: c for c in an["categories"]}
    rows = []
    for f in fields:
        best = max(cats.values(), key=lambda c: (c.get("place_match", {}).get("field_hits", {}).get(f["id"], 0)))
        hit = best.get("place_match", {}).get("field_hits", {}).get(f["id"], 0)
        rows.append(f'<li><b>{esc(f["label"])}</b><small>{esc(f.get("hint", ""))}</small><small>가장 많이 묻는 업종: {esc(SHORT.get(best["key"], best["key"]))} — 활성 질문 {best["active_questions"]}개 중 {hit}개</small></li>')
    return (
        '<h3 class="ev-h3">플레이스 필수 항목 6종 기준표 — 소개글 첫 줄이 앉는 자리</h3>'
        '<p class="ev-note">네이버 플레이스 업체 정보에서 사업자가 직접 채우는 6개 항목입니다. GenRank 활성 질문 128개 중 <b>지역 단어가 들어간 질문은 0개</b> — 동네 이름을 AI가 읽게 하는 자리는 결국 플레이스 소개글 첫 줄입니다.</p>'
        '<ul class="ev-chk">' + "".join(rows) + '</ul>'
    )


def evidence_html(data: dict, an: dict, sd: dict, place: dict) -> str:
    meta = sd["meta"]
    f = meta.get("facts", {})
    bs = an.get("blindspot", {})
    zero_n = sum(1 for t in sd["cut_terms"] if t["q_all"] == 0)
    intro = f'''
<p class="ev-intro">이 페이지의 가위질 규칙은 전부 <b>GenRank.com API v2 한국어 지수</b>(측정 주 <b class="mono">{esc(meta["week_start"])}</b> · 방법론 <b class="mono">v{esc(meta["methodology_version"])}</b>)의 스냅샷에서 나왔습니다. 지어낸 수치 없이 <code>scripts/analyze_bio.py</code> → <code>data/scissors_data.json</code> 으로 그대로 재현됩니다.</p>
<ul class="ev-rules">
  <li><b>가위질 ① (0개):</b> 이 업종 GenRank 활성 질문에 한 번도 안 나오는 말 — AI가 묻지 않는 말입니다. <code>최고·완벽·친절·체계적·커리큘럼</code> 등 {zero_n}개가 활성 질문 128개에서 0회였습니다.</li>
  <li><b>가위질 ② (포화):</b> 이 업종 질문의 35% 이상이 반복하는 단어 — 모두가 쓰는 말이라 차별화가 0입니다. 예: 식당 ‘맛집’ 20개 중 8개(40.0%), ‘추천’ 128개 중 87개(68.0%).</li>
  <li><b>가위질 ③ (프랜차이즈·브랜드):</b> 프랜차이즈·브랜드 질문에만 나오는 말과 상위 10곳 브랜드명 — 이미 그 브랜드가 차지한 말입니다.</li>
  <li><b>초록 형광펜:</b> 이 업종 GenRank 질문에 실제로 나오는 구체 단어(업종별 손으로 고른 keep 사전) — 살아남은 알맹이입니다. 초록 강조는 같은 자리에 고른 <code>scripts/scissors_lexicon.py</code>의 keep 사전을 그대로 쓴 결과입니다.</li>
</ul>
<div class="ev-facts">
  <div class="ev-fact"><b>0개</b><span>활성 질문 128개 중 ‘동네·지역’ 단어가 든 질문</span></div>
  <div class="ev-fact"><b>{f.get("big_slots", 0)}/{f.get("slots", 150)}</b><span>상위 10곳 150슬롯 중 전국·대형 브랜드 ({f.get("big_pct", 72.0)}%)</span></div>
  <div class="ev-fact"><b>{f.get("recommend_endings", 110)}/128</b><span>‘추천해 줘’처럼 추천형으로 끝나는 질문 ({f.get("recommend_endings_pct", 85.9)}%)</span></div>
  <div class="ev-fact"><b>{f.get("franchise_cues", 30)}/128</b><span>프랜차이즈·체인·브랜드를 묻는 질문</span></div>
</div>
<p class="ev-note">이 페이지는 2026-12-22에 저장한 스냅샷을 내장하고 있어 바로 열립니다. GitHub Pages에서는 <code>data/genrank_snapshot.json</code>을 불러와 새 측정 주가 열렸는지 확인하고, <code>window.GENRANK_CONFIG.apiBase</code>가 설정된 서버 배포에서는 실시간 API를 호출합니다.</p>
'''
    return intro + lexicon_table_html(sd) + place_checklist_html(an, place) + BE.build_blindspot_html(an) + BE.build_analysis_html(data, an) + BE.build_index_html(data, an)


def evidence_page_html(ev_body: str, sd: dict) -> str:
    """2차 페이지 — 가위질 기준·데이터 근거 (1차 화면에서 리포트·사각지대 색인 격리)."""
    meta = sd["meta"]
    head_part = open(os.path.join(SRC, "part1_head.html"), encoding="utf-8").read()
    head_html = head_part[: head_part.index("</head>") + len("</head>")]
    head_html = re.sub(r"<title>.*?</title>",
                       "<title>가위질 기준 · 데이터 근거 — 소개글 가위질 | GenRank.com 실측</title>",
                       head_html, count=1, flags=re.S)
    head_html = re.sub(r'<meta name="description" content="[^"]*">',
                       '<meta name="description" content="소개글 가위질의 가위질 기준 — 가위질 사전 54개 실측 빈도 · 활성 질문 128개 원문 색인 · 150슬롯 분류 (GenRank.com API v2, 측정 주 ' + esc(meta["week_start"]) + ' · 방법론 v' + esc(meta["methodology_version"]) + ').">',
                       head_html, count=1)
    head_html = re.sub(r'<meta property="og:url" content="[^"]*">',
                       '<meta property="og:url" content="https://56yg27fpg8-alt.github.io/ai-local-prescription/evidence.html">',
                       head_html, count=1)
    head_html = re.sub(r'<link rel="canonical" href="[^"]*">',
                       '<link rel="canonical" href="https://56yg27fpg8-alt.github.io/ai-local-prescription/evidence.html">',
                       head_html, count=1)
    head_html = re.sub(r'<meta property="og:title" content="[^"]*">',
                       '<meta property="og:title" content="가위질 기준 · 데이터 근거 — 소개글 가위질">', head_html, count=1)
    return (
        head_html + "\n<body>\n"
        "<header class=\"masthead\"><div class=\"wrap brand-row\">"
        "<div class=\"brand\"><span class=\"brand-mark\" aria-hidden=\"true\">"
        "<svg viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.1\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"6.2\" cy=\"6\" r=\"2.6\"/><circle cx=\"6.2\" cy=\"18\" r=\"2.6\"/><path d=\"M8.3 7.6 20 17.6M8.3 16.4 20 6.4\"/></svg></span>"
        "<div><p class=\"brand-name\">소개글 가위질</p><p class=\"brand-sub\">2차 페이지 — 가위질 기준·데이터 근거 (1차 화면에서는 분리)</p></div></div>"
        "<a class=\"link-btn\" href=\"./\">← 메인 가위질</a></div></header>\n"
        "<main class=\"wrap\"><section class=\"sheet ev-zone\" id=\"evidence\"><div class=\"ev-body\">"
        + ev_body +
        "</div></section></main>\n"
        "<footer class=\"site-foot\"><div class=\"wrap\"><p><b>출처: GenRank.com</b> · 측정 주 " + esc(meta["week_start"]) + " · 방법론 v" + esc(meta["methodology_version"]) + " · <a href=\"./\">소개글 가위질 메인으로 →</a></p></div></footer>\n"
        "</body></html>"
    )


# ============================================================================
def main() -> None:
    with open(SNAP, encoding="utf-8") as fh:
        data = json.load(fh)
    with open(ANALYSIS, encoding="utf-8") as fh:
        an = json.load(fh)
    with open(PLACE, encoding="utf-8") as fh:
        place = json.load(fh)
    with open(SCISSORS_DATA, encoding="utf-8") as fh:
        sd = json.load(fh)
    ans = None
    if os.path.exists(ANSWER_ANALYSIS):
        with open(ANSWER_ANALYSIS, encoding="utf-8") as fh:
            ans = json.load(fh)

    default_cat = sd["meta"].get("default_cat", "services-education-art")
    cat = sd["cats"][default_cat]
    bio = cat["example_bio"]
    default_res = SE.analyze(bio, default_cat, sd)
    dong = sd["meta"].get("default_dong", "전주 경원동")
    core = default_res["summary"]["core"]

    # v6 — 오늘의 조건어(실시간 날씨 스냅샷 × 한국 요일·시즌·공휴일)
    regions = DC.load_regions()
    cal = DC.load_calendar()
    wsnap = DC.load_weather()
    rec = DC.pick(default_cat, dong, None, None, "snapshot", regions, cal, wsnap)
    cond = rec["condition"]

    # 사각지대 지수에 업종 원문 URL 을 붙여 둔다 (TOP 3 카드 링크용)
    url_by_key = {c["key"]: c.get("url") for c in an["categories"]}
    for bucket in ("top3_easy", "top3_crowded", "ranking"):
        for x in an["blindspot"][bucket]:
            x.setdefault("url", url_by_key.get(x["key"]))

    html_out = "".join(open(os.path.join(SRC, p), encoding="utf-8").read() for p in PARTS)

    # v7 — 측정 주 배지: 측정 주 2026-12-20 · 다음 측정 2026-12-27 (D-4)
    KST = timezone(timedelta(hours=9))
    today_kst = datetime.now(KST).date()
    week_d = datetime.strptime(sd["meta"]["week_start"], "%Y-%m-%d").date()
    next_d = week_d + timedelta(days=7)
    d_left = (next_d - today_kst).days
    week_d_txt = f"(D-{d_left})" if d_left > 0 else ("D-day" if d_left == 0 else "새 측정 주")
    ev_body = evidence_html(data, an, sd, place)
    blocks = {
        "@@SC_PROOF@@": proof_html_v8(sd, default_cat, bio),
        "@@FIND@@": find_html(sd),
        "@@COMPARE@@": (compare_html(ans, sd) if ans else ""),
        "@@CAT_SRC_LINKS@@": cat_source_links_html(sd),
    }
    for ph, block in blocks.items():
        if ph not in html_out:
            raise SystemExit(f"placeholder missing: {ph}")
        html_out = html_out.replace(ph, block, 1)

    tq = cat.get("top_question") or {}
    if tq:
        sc_txt = f"(질문 영향력 {tq['sc']:.1f})" if isinstance(tq.get("sc"), (int, float)) else ""
        fact_q = f'이 업종 1순위 질문은 “{esc(tq.get("t", ""))}”{sc_txt} — 그래서 동네를 문장 맨 앞에 박습니다.'
    else:
        fact_q = "그래서 동네를 문장 맨 앞에 박습니다."

    for ph, val in (
        ("@@PROMISE_FACT_Q@@", fact_q),
        ("@@BIO@@", esc(bio)),
        ("@@DONG@@", esc(dong)),
        ("@@CORE@@", esc(core)),
        ("@@COND@@", esc(cond)),
        ("@@PRESETS@@", presets_html(cat, cond)),
        ("@@PNG_FALLBACK@@", png_fallback_html(sd, default_cat, bio, cond, rec)),
        ("@@WEEK@@", esc(sd["meta"]["week_start"])),
        ("@@WEEK_NEXT_SHORT@@", next_d.strftime("%m-%d")),
        ("@@WEEK_D@@", esc(week_d_txt)),
        ("@@MV@@", esc(sd["meta"]["methodology_version"])),
        *today_placeholders(rec).items(),
    ):
        if ph not in html_out:
            raise SystemExit(f"placeholder missing: {ph}")
        html_out = html_out.replace(ph, val)

    def _js(obj):
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    if "__SCISSORS_DATA__" not in html_out:
        raise SystemExit("data placeholder missing")
    html_out = html_out.replace("__SCISSORS_DATA__", _js(sd), 1)
    build_meta = {
        "week_start": sd["meta"]["week_start"],
        "methodology_version": sd["meta"]["methodology_version"],
        "built_at": DC.kst_now().strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "weather_endpoint": "https://api.open-meteo.com/v1/forecast",
        "weather_source": "Open-Meteo",
        "calendar": "data/kr_season_calendar.json",
        "regions": "data/region_coords.json",
    }
    for ph, obj in (
        ("__REGION_COORDS__", regions),
        ("__KR_CALENDAR__", cal),
        ("__WEATHER_SNAPSHOT__", wsnap),
        ("__BUILD_META__", build_meta),
    ):
        if ph not in html_out:
            raise SystemExit(f"data placeholder missing: {ph}")
        html_out = html_out.replace(ph, _js(obj), 1)

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(html_out)

    # v7 — 데이터 근거(사전 54개 빈도·150슬롯·질문 색인)는 2차 페이지로 격리
    with open(os.path.join(ROOT, "evidence.html"), "w", encoding="utf-8") as fh:
        fh.write(evidence_page_html(ev_body, sd))

    # 정적 배포에서도 fetch 로 검증할 공개 스냅샷 파일
    with open(SITE_SNAPSHOT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))

    cats_n = len(re.findall(r'https://www\.genrank\.com/ko-kr/c/', html_out))
    qs_n = len(re.findall(r'https://www\.genrank\.com/ko-kr/q/', html_out))
    uniq_q = len(set(re.findall(r'https://www\.genrank\.com/ko-kr/q/[a-z0-9\-]+', html_out)))
    print(f"wrote {OUT} ({len(html_out.encode('utf-8'))} bytes)")
    print(f"wrote {SITE_SNAPSHOT} ({os.path.getsize(SITE_SNAPSHOT)} bytes)")
    print(f"GenRank links: /c/ {cats_n}, /q/ {qs_n} (unique {uniq_q})")
    print(f"default: {cat['short']} · 가위질 {default_res['summary']['cut_pct']}% · {default_res['summary']['cut_count']} cuts · core {core!r}")
    print(f"today: {rec['date']} ({rec['weekday']}) {rec['temp']}℃ {rec['weather']} · slot={rec['slot']} · condition={rec['condition']!r}")
    print(f"today next: {rec['next']['date']} ({rec['next']['weekday']}) {rec['next']['condition']!r}")


if __name__ == "__main__":
    main()
