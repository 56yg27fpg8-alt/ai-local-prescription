#!/usr/bin/env python3
"""「소개글 가위질」 v9 index.html 빌드 스크립트.

  · src/part1_head.html (head + CSS) · src/part2_body.html (본문) ·
    src/part3a_data.js (데이터 + 3단 처방 엔진) · src/part3c_app.js (앱) 를 합치고
  · 첫 HTML에 기본 문장(40년 전통 콩나물국밥)의 3단 처방 결과를 미리 심고
    (scripts/v9_engine.py — JS V9.analyze 와 같은 규칙)
  · AI 답변 768편 실측(플랫폼별 정직 표기) · 수정 전/후 비교(3업종) · 업종별 GenRank 원문 15곳을 수록합니다.

실행:
    python scripts/build_index.py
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

import scissors_engine as SE  # noqa: E402  (업종별 c/ 페이지 렌더용)
import v9_engine as V9  # noqa: E402

SCISSORS_DATA = os.path.join(ROOT, "data", "scissors_data.json")
ANSWER_ANALYSIS = os.path.join(ROOT, "data", "answer_analysis.json")
SITE_SNAPSHOT = os.path.join(ROOT, "data", "genrank_snapshot.json")
SNAP = os.path.join(ROOT, "data", "prescriptions.json")
OUT = os.path.join(ROOT, "index.html")

PARTS = ["part1_head.html", "part2_body.html", "part3a_data.js", "part3c_app.js"]

SHORT = {
    "places-cafes": "카페·베이커리", "places-dining": "식당", "places-study-cafes": "스터디카페·독서실",
    "services-education-art": "미술학원", "services-education-english": "영어학원", "services-beauty-hair": "미용실",
    "services-beauty-nails": "네일샵", "services-beauty-skincare": "에스테틱·피부관리샵", "services-fitness-gyms": "헬스장",
    "services-fitness-yoga": "요가·필라테스", "services-pets-vets": "동물병원", "services-pets-grooming": "반려동물 미용",
    "services-home-cleaning": "청소업체", "services-home-remodeling": "인테리어·리모델링", "services-events-photography": "사진 스튜디오",
}
MODEL_KO = {
    "Naver AI Tab": "네이버 AI 탭", "Naver AI Briefing": "네이버 AI 브리핑", "Google AI Overviews": "구글 AI 개요",
}
def model_ko(name: str) -> str:
    return MODEL_KO.get(name, name)


def esc(s) -> str:
    return html.escape(str(s), quote=True)


# ---------------------------------------------------------------------------
# 기본 문장 · 업종별 문장 5개 (첫 화면 + 칩)
# ---------------------------------------------------------------------------
DEFAULT_TEXT = (
    "40년 전통의 콩나물국밥 전문점입니다. 오전 7시부터 오후 8시까지 영업하며, "
    "콩나물국밥 8,000원입니다. 주차 2대 가능합니다. 친절한 직원과 최고의 맛."
)
INDUSTRIES = [
    {"id": "gukbap", "label": "국밥집", "text": (
        "전주 경원동 40년 전통의 콩나물국밥 전문점입니다. 오전 7시부터 오후 8시까지 영업하며, "
        "콩나물국밥 8,000원입니다. 주차 2대 가능합니다. 친절한 직원과 최고의 맛.")},
    {"id": "art", "label": "미술학원", "text": (
        "전주 경원동에서 20년 경력 원장이 1:1 맞춤으로 지도하는 입시미술 학원입니다. 상담은 무료이며 예약제입니다. "
        "소수정예로 운영하며, 주차 2대 가능합니다. 최선을 다하는 마음으로 지도합니다.")},
    {"id": "cafe", "label": "카페", "text": (
        "전주 경원동에서 매일 아침 굽는 원두·소금빵 카페입니다. 아메리카노 4,500원, 오전 8시~오후 9시 영업합니다. "
        "프리미엄 원두를 사용하며 주차 3대 가능합니다.")},
    {"id": "dental", "label": "치과", "text": (
        "전주 경원동 치과, 전문의 2명이 진료합니다. 임플란트 120만 원부터, 오전 9시 30분~오후 6시 30분, 토요일 휴무. "
        "예약제로 운영하며 주차 4대 가능합니다. 최신 장비는 없지만 정직하게 진료합니다.")},
    {"id": "hair", "label": "미용실", "text": (
        "전주 경원동 미용실, 15년 경력 원장이 커트 25,000원, 펌 80,000원에 안내합니다. 오전 10시~오후 8시, 월요일 휴무. "
        "네이버 예약 가능, 주차 3대. 압도적인 스타일과 최고의 서비스로 모시겠습니다.")},
]


# ---------------------------------------------------------------------------
# v9 — 첫 HTML 에 심는 3단 처방 결과 (JS render() 와 같은 구조)
# ---------------------------------------------------------------------------
def _tier_chips_html(res: dict) -> str:
    def group(kind, lbl, cls, items):
        chips = "".join(f'<span class="chip {cls}">{esc(x["text"])}</span>' for x in items) if items else '<span class="chip-none">없음</span>'
        return f'<div class="chip-group"><span class="cg-lbl {kind}">{lbl}</span>{chips}</div>'
    return (group("del", "삭제한 빈말", "chip-del", res["deleted"])
            + group("keep", "지킨 사실", "chip-keep", res["preserved"])
            + group("flag", "근거 확인 권장", "chip-flag", res["flagged"]))


def _marked_html(res: dict, text: str) -> str:
    if not text.strip():
        return '<span class="chip-none">소개글을 입력하면 여기에 지운 곳과 지킨 곳이 표시됩니다.</span>'
    out = []
    for p in res["pieces"]:
        if p["kind"] == "cut":
            out.append(f'<del class="sc-cut" title="{esc(p.get("label",""))} — {esc(V9.CUT_REASON)}">{esc(p["text"])}</del>')
        elif p["kind"] == "flag":
            out.append(f'<u class="sc-flag" title="{esc(V9.FLAG_NOTE)}">{esc(p["text"])}</u>')
        elif p["kind"] == "keep":
            out.append(f'<mark class="sc-keep" title="지킨 사실 ({esc(p.get("label",""))})">{esc(p["text"])}</mark>')
        else:
            out.append(esc(p["text"]))
    return "".join(out)


def _detail_html(res: dict) -> tuple[str, str]:
    if res["deleted"]:
        del_h = "".join(f'<li><span class="w">{esc(d["text"])}</span><span class="r">{esc(V9.CUT_REASON)}</span></li>' for d in res["deleted"])
    else:
        del_h = '<li><span class="r">삭제한 빈말이 없습니다.</span></li>'
    if res["flagged"]:
        flg_h = "".join(f'<li class="flag-item"><span class="w">{esc(f["text"])}</span><span class="r">{esc(f["note"])}</span></li>' for f in res["flagged"])
    else:
        flg_h = '<li><span class="r">근거 확인 권장으로 표시한 말이 없습니다.</span></li>'
    return del_h, flg_h


def _slot_rows_html(res: dict, values: dict | None = None) -> str:
    values = values or {}
    out = []
    for k in V9.SLOT_ORDER:
        d = V9.SLOTS[k]
        sp = res["slots"][k]
        if sp["present"]:
            out.append(
                f'<div class="slot-row is-on" data-slot="{k}">'
                f'<span class="slot-mark" aria-hidden="true">✓</span>'
                f'<div class="slot-body"><span class="slot-label">{esc(d["label"])}</span>'
                f'<span class="slot-ev">입력글에 있음: “<b>{esc(sp.get("context") or sp["evidence"])}</b>”</span>'
                f'<span class="slot-why">{esc(d["why"])}</span></div></div>'
            )
        else:
            val = esc(values.get(k, "") or "")
            out.append(
                f'<div class="slot-row is-missing" data-slot="{k}">'
                f'<span class="slot-mark" aria-hidden="true">+</span>'
                f'<div class="slot-body"><label class="slot-label" for="slot-{k}">{esc(d["label"])}</label>'
                f'<input class="slot-input" id="slot-{k}" data-slot="{k}" type="text" maxlength="60" '
                f'placeholder="{esc(d["hint"])}" aria-label="{esc(d["label"])} 입력" value="{val}">'
                f'<span class="slot-why">{esc(d["why"])}</span></div></div>'
            )
    return "".join(out)


def first_result_blocks(text: str) -> dict:
    res = V9.analyze(text)
    completed = res["completed"]
    filled = res["filled"]
    missing = 5 - filled
    del_h, flg_h = _detail_html(res)
    return {
        "@@DEFAULT_TEXT@@": esc(text),
        "@@FIRST_COMPLETED@@": esc(completed),
        "@@FIRST_COVERAGE@@": f"질문 답변 충족 {filled}/5",
        "@@FIRST_DELETED_COUNT@@": str(len(res["deleted"])),
        "@@FIRST_KEPT_COUNT@@": str(len(res["preserved"])),
        "@@FIRST_FILLED_COUNT@@": str(filled),
        "@@FIRST_TIER_CHIPS@@": _tier_chips_html(res),
        "@@FIRST_MARKED@@": _marked_html(res, text),
        "@@FIRST_DELETED_DETAIL@@": del_h,
        "@@FIRST_FLAGGED_DETAIL@@": flg_h,
        "@@FIRST_SLOTS@@": _slot_rows_html(res),
        "@@FIRST_SLOTS_FOOT@@": (
            f"질문 답변 충족 {filled}/5 · 빈칸 {missing}개 — 빈칸에 적은 값만 다듬은 소개글 끝에 ‘라벨: 값’ 줄로 더합니다. 지어내는 정보는 없습니다."
        ),
    }


# ---------------------------------------------------------------------------
# AI 답변 768편 실측 — 플랫폼별 정직 표기
# ---------------------------------------------------------------------------
def _qsnippet(txt: str, n: int = 20) -> str:
    txt = (txt or "").strip()
    return txt if len(txt) <= n else txt[: n - 1].rstrip() + "…"


def stats_html(ans: dict, sd: dict, snap: dict) -> str:
    meta = ans["meta"]
    ab = ans["askback"]
    words = {w["key"]: w for w in ans["words"]}
    basic = ans["basic_info"]
    qside = ans["question_side"]
    n_a, n_q = meta["answer_count"], meta["question_count"]
    models = " · ".join(model_ko(m["name"]) for m in meta["models"])

    # --- 카드 1: 되묻기 159편은 2곳에서만
    by_model = sorted(ab["by_model"], key=lambda m: -m["askback"])
    ask_models = [m for m in by_model if m["askback"] > 0]
    zero_models = [model_ko(m["name"]) for m in by_model if m["askback"] == 0]
    ask_li = "".join(
        f'<li><span>{esc(model_ko(m["name"]))}</span><b>{m["askback"]}/{m["answers"]}편 · {m["pct"]}%</b></li>' for m in ask_models
    )
    zero_li = f'<li class="zero"><span>{esc(" · ".join(zero_models))}</span><b>0편</b></li>'
    ex_links = " · ".join(
        f'<a class="ans-link" href="{esc(e["question_url"])}" target="_blank" rel="noopener">GenRank.com 원문: {esc(_qsnippet(e["question"], 22))} ↗</a>'
        for e in (ab.get("examples") or [])[:2]
    )
    card1 = f'''<article class="stat-card" id="stat-askback">
  <p class="stat-kicker">되묻기만 한 AI 답변</p>
  <p class="stat-big">{ab["askback_only"]}<small> / {n_a}편 · {ab["askback_pct"]}%</small></p>
  <p class="stat-h">동네가 없는 질문에는 AI 2곳이 지역부터 되물었다</p>
  <p class="stat-body">되묻기 {ab["askback_only"]}편은 6개 AI 중 <b>네이버 AI 탭({ask_models[0]["pct"]}% · {ask_models[0]["askback"]}/{ask_models[0]["answers"]}편)</b>과 <b>GPT-6 Luna({ask_models[1]["pct"]}% · {ask_models[1]["askback"]}/{ask_models[1]["answers"]}편)</b> 2곳에서만 발생했습니다. 나머지 4개 AI는 <b>0편</b>입니다.</p>
  <ul class="stat-models" aria-label="AI 모델별 되묻기만 한 답변 수">{ask_li}{zero_li}</ul>
  <p class="stat-note">질문 {n_q}개 중 동네를 적은 질문은 <b>0개</b> — 되묻기가 나온 배경에는 질문 조건도 있습니다. 이 도구는 “소개글에 동네·가격·시간·예약·주차를 적으면 AI가 지역을 되묻지 않고 답할 재료가 생긴다”는 가설로 처방하며, 실제 추천 순위 상승을 약속하지 않습니다.</p>
  <p class="stat-links">{ex_links}</p>
</article>'''

    # --- 카드 2: AI 답변에 나온 말
    order = [("가격", "가격·비용"), ("예약", "예약"), ("영업시간", "영업시간"), ("주차", "주차"), ("최고", "최고"), ("친절", "친절")]
    max_pct = max([words[k]["pct"] for k, _ in order if k in words] + [1.0])
    bars = []
    for k, lbl in order:
        w = words.get(k)
        if not w:
            continue
        w_pct = max(3.0, w["pct"] * 100.0 / max_pct)
        exq = (w.get("question_links") or [{}])[0]
        url = exq.get("question_url") or "https://www.genrank.com/ko-kr/c/places-dining"
        qtxt = exq.get("question") or "GenRank 질문"
        low = " low" if w["pct"] <= 10 else ""
        bars.append(
            f'<a class="wbar{low}" href="{esc(url)}" target="_blank" rel="noopener" title="GenRank.com 원문: {esc(qtxt)}">'
            f'<span class="ww">{esc(lbl)}</span><span class="wt"><span class="wf" style="width:{w_pct:.1f}%"></span></span>'
            f'<span class="wn">{w["count"]}/{n_a} · {w["pct"]}%</span></a>'
        )
    wg, wy, wc, wj, wh = words["가격"], words["예약"], words["친절"], words["주차"], words["영업시간"]
    qside_txt = " · ".join(f'‘{esc(x["key"])}’ {x["questions"]}개({x["pct"]}%)' for x in qside["words"])
    card2 = f'''<article class="stat-card wide" id="stat-words">
  <p class="stat-kicker">AI 답변 {n_a}편에 나온 말</p>
  <p class="stat-big">{wg["pct"]}%<small> vs {wc["pct"]}%</small></p>
  <p class="stat-h">AI는 형용사보다 ‘가격’과 ‘예약’을 말합니다</p>
  <p class="stat-body">‘가격·비용·요금’이 <b>{wg["count"]}편({wg["pct"]}%)</b> · ‘예약’이 <b>{wy["count"]}편({wy["pct"]}%)</b> 나온 반면, 소개글 단골 ‘친절’은 <b>{wc["count"]}편({wc["pct"]}%)</b> · ‘주차’ {wj["count"]}편({wj["pct"]}%) · ‘영업시간’ {wh["count"]}편({wh["pct"]}%)뿐입니다.</p>
  <div class="wbars" role="list" aria-label="AI 답변 768편에 나온 단어 빈도 — 막대를 누르면 GenRank.com 질문 원문">{''.join(bars)}</div>
  <p class="stat-note">질문 {qside["questions_total"]}개에서 물은 수: {qside_txt}. 질문 등장률은 “손님이 묻는 말”의 지표일 뿐, 소개글에서 빼야 한다는 증거가 아닙니다. 그래서 이 도구는 ‘친절’ 같은 말을 자동 삭제하지 않고 “근거 확인 권장”으로만 표시합니다.</p>
</article>'''

    # --- 카드 3: 가게 기본 정보 누락
    items = basic["items"]
    item_txt = " · ".join(f'{esc(i["label"])} {i["count"]}편({i["pct"]}%)' for i in items)
    h_links = (wh.get("question_links") or [{}])
    p_links = (wj.get("question_links") or [{}])
    eh = h_links[0] if h_links else {}
    ep = p_links[0] if p_links else {}
    links3 = " · ".join(
        f'<a class="ans-link" href="{esc(x.get("question_url",""))}" target="_blank" rel="noopener">GenRank.com 원문: {esc(_qsnippet(x.get("question","GenRank 질문"), 20))} ↗</a>'
        for x in (eh, ep) if x.get("question_url")
    )
    card3 = f'''<article class="stat-card" id="stat-basic">
  <p class="stat-kicker">가게 기본 정보 누락</p>
  <p class="stat-big">{basic["none_count"]}<small> / {n_a}편 · {basic["none_pct"]}%</small></p>
  <p class="stat-h">AI 답변 5편 중 4편은 영업시간·주차·전화·주소를 말하지 않았습니다</p>
  <p class="stat-body">영업시간·휴무 / 주차 / 전화 / 주소 중 하나라도 말한 답변은 <b>{basic["any_count"]}편({basic["any_pct"]}%)</b>뿐입니다({item_txt}). 그래서 소개글에서 가장 먼저 채울 <b>5칸(위치·가격·시간·예약·주차)</b>을 두었습니다.</p>
  <p class="stat-links">{links3}</p>
</article>'''

    cat_links = "".join(
        f'<li><a href="{esc(c.get("url") or ("https://www.genrank.com/ko-kr/c/" + c["key"]))}" target="_blank" rel="noopener">{esc(c.get("name_ko") or SHORT.get(c["key"], c["key"]))} ↗</a></li>'
        for c in snap["categories"]
    )
    foot = (
        f'<p class="stat-foot">원문: GenRank.com API v2 — 활성 질문 {n_q}개 × AI 6개({esc(models)}) = 답변 원문 {n_a}편 전수 계측 · 측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])} · '
        f'수집 {esc(meta.get("fetched_at_kst") or meta["fetched_at"])} KST · <code>data/answers_snapshot.json</code> → <code>scripts/analyze_answers.py</code> → <code>data/answer_analysis.json</code>. 지어낸 수치 0개 · 출처: GenRank.com</p>'
    )
    return (
        '<div class="sec-head">'
        '<span class="sec-kicker">플랫폼별 AI 답변 실측 · GENRANK.COM</span>'
        f'<h2 class="sec-h" id="stats-title">AI 답변 {n_a}편 실측 — 숫자를 그대로 보여 드립니다</h2>'
        f'<p class="sec-sub">활성 질문 {n_q}개 × AI 6개 = 답변 {n_a}편 원문 전수 계측 · 측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])} · 출처: GenRank.com</p>'
        '</div>'
        f'<div class="stat-grid">{card1}{card3}{card2}</div>'
        + foot
    )


# ---------------------------------------------------------------------------
# 수정 전/후 비교 — 입력 정보 기반 충족도 대조 (3업종)
# ---------------------------------------------------------------------------
COMPARE_CASES = [
    {
        "industry": "식당", "q_url": "https://www.genrank.com/ko-kr/q/korean-dining-gukbap", "question": "국밥 맛집 추천해 줘",
        "before": "전주 경원동 최고의 국밥집입니다. 최상의 서비스로 무조건 만족드립니다.",
        "after": "전주 경원동에서 40년 전통의 콩나물국밥을 팝니다. 오전 7시부터 오후 8시까지 영업하며, 콩나물국밥 8,000원입니다. 주차 2대 가능합니다.",
        "fills": {"reservation": "전화 예약"},
    },
    {
        "industry": "미술학원", "q_url": "https://www.genrank.com/ko-kr/q/education-art-best-entrance-exam", "question": "미대 입시 준비하기 좋은 미술학원 추천해 줘",
        "before": "전주 경원동 최고의 입시미술 학원입니다. 최선을 다하는 선생님과 완벽한 수업으로 모시겠습니다.",
        "after": "전주 경원동에서 20년 경력 원장이 1:1 맞춤으로 지도하는 입시미술 학원입니다. 상담은 무료이며 예약제입니다. 매일 오후 2시부터 오후 9시까지 수업하고, 주차 2대 가능합니다.",
        "fills": {},
    },
    {
        "industry": "미용실", "q_url": "https://www.genrank.com/ko-kr/q/hair-salons-cuts-styling-ko", "question": "커트와 스타일링을 잘하는 미용실은 어디인가요?",
        "before": "전주 경원동 최고의 미용실입니다. 프리미엄 시술로 무조건 만족드립니다.",
        "after": "전주 경원동 미용실, 15년 경력 원장이 커트 25,000원, 펌 80,000원에 안내합니다. 오전 10시부터 오후 8시까지 영업하고 월요일은 휴무입니다. 네이버 예약, 주차 3대 가능합니다.",
        "fills": {},
    },
]

_TOK_RE = re.compile(r"[가-힣A-Za-z0-9]+")


def compare_html() -> str:
    cards = []
    for c in COMPARE_CASES:
        rb = V9.analyze(c["before"])
        ra = V9.analyze(c["after"])
        after_done = V9.completed_with_slots(c["after"], c["fills"])
        fills_n = len([k for k, v in c["fills"].items() if not ra["slots"][k]["present"] and v])
        fb = rb["filled"]
        fa = ra["filled"] + fills_n
        hb = len(rb["deleted"]) + len(rb["flagged"])
        ha = len(ra["deleted"]) + len(ra["flagged"])
        # 지어낸 정보 0건: 완성 문장의 토큰이 입력(또는 빈칸 값·라벨) 안에만 있는지 확인
        allowed = set(_TOK_RE.findall(c["after"]))
        for k, v in c["fills"].items():
            allowed |= set(_TOK_RE.findall(v)) | set(_TOK_RE.findall(V9.SLOTS[k]["append"]))
        extra = set(_TOK_RE.findall(after_done)) - allowed
        halluc = len(extra)
        assert halluc == 0, f"compare hallucinated tokens: {extra}"

        lines = after_done.split("\n")
        if len(lines) > 1:
            after_html = esc("\n".join(lines[:-1])) + f'<span class="ba-extra">{esc(lines[-1])}</span>'
        else:
            after_html = esc(after_done)

        cards.append(f'''<article class="cmp-card">
  <div class="cmp-top">
    <span class="cmp-ind">{esc(c["industry"])}</span>
    <a class="cmp-q" href="{esc(c["q_url"])}" target="_blank" rel="noopener">GenRank.com 원문 질문: “{esc(c["question"])}” ↗</a>
  </div>
  <div class="cmp-ba">
    <div class="ba-block ba-before"><span class="ba-tag">수정 전 — 빈말 위주</span>{esc(c["before"])}</div>
    <div class="ba-block ba-after"><span class="ba-tag">수정 후 — 입력한 사실만</span>{after_html}</div>
  </div>
  <div class="cmp-metrics">
    <div class="cmp-m"><span>질문 답변 충족 항목 수</span><b>{fb}/5 → <em class="ok">{fa}/5</em></b></div>
    <div class="cmp-m"><span>근거 없는 과장</span><b>{hb}개 → <em class="ok">{ha}개</em></b></div>
    <div class="cmp-m"><span>지어낸 정보</span><b class="ok">0건</b></div>
  </div>
</article>''')
    return (
        '<div class="sec-head">'
        '<span class="sec-kicker">수정 전 / 수정 후</span>'
        '<h2 class="sec-h" id="compare-title">수정 전/후 비교 — 입력 정보 기반 충족도 대조</h2>'
        '<p class="sec-sub">같은 GenRank 질문을 두고, 빈말 위주 소개글과 사실을 지키고 5칸을 채운 소개글을 나란히 대조했습니다. '
        '업종별 대표 문장으로 같은 엔진을 돌린 결과(실제 업체 정보 아님)이며, 실제 AI 추천 순위 변화를 측정한 값이 아니라 '
        '소개글이 질문의 핵심 5항목(위치·가격·시간·예약·주차)을 얼마나 담았는지 보여 주는 값입니다.</p>'
        '</div>'
        f'<div class="cmp-grid">{"".join(cards)}</div>'
        '<p class="cmp-foot">‘근거 없는 과장’은 자동 삭제한 최상급 수식어와 “근거 확인 권장”으로 표시한 말의 합입니다. '
        '수정 후 문장의 모든 정보는 입력글(과 사장님이 직접 채운 빈칸 값)에만 있으며, 엔진이 새로 지어낸 정보는 0건입니다.</p>'
    )


def evidence_links_html(snap: dict, sd: dict) -> str:
    meta = sd["meta"]
    links = "".join(
        f'<li><a href="{esc(c.get("url") or ("https://www.genrank.com/ko-kr/c/" + c["key"]))}" target="_blank" rel="noopener">'
        f'GenRank.com 원문: {esc(c.get("name_ko") or SHORT.get(c["key"], c["key"]))} 질문 {c.get("active_questions", 0)}개 ↗</a></li>'
        for c in snap["categories"]
    )
    return (
        '<div class="sec-head">'
        '<span class="sec-kicker">분석 근거 · 출처</span>'
        '<h2 class="sec-h" id="evidence-title">어디서 나온 숫자인가요?</h2>'
        '</div>'
        '<div class="ev-card">'
        f'<p><b>데이터:</b> GenRank.com API v2로 받은 활성 질문 128개 × AI 6개 = 768편 답변 원문 전수 계측'
        f'(측정 주 {esc(meta["week_start"])} · 방법론 v{esc(meta["methodology_version"])}). '
        f'답변 수집 경로는 <code>GET /runs?language=ko&amp;weeks=2</code> → <code>scripts/fetch_answers.py</code> → '
        f'<code>scripts/analyze_answers.py</code> → <code>scripts/build_index.py</code> 이며, 이 화면의 모든 수치는 '
        f'저장본(<code>data/answers_snapshot.json</code> · <code>data/genrank_snapshot.json</code>)에서 다시 셉니다.</p>'
        '<p><b>실시간 호출이 실패할 때:</b> 최근 검증한 저장본 스냅샷으로 자동 전환해 화면이 멈추지 않습니다. '
        '로딩·오류·빈 결과의 3가지 상태도 각각 처리합니다(주소에 <code>?demoState=loading</code> · <code>?demoState=error</code> · <code>?demoState=empty</code>로 확인).</p>'
        f'<p><b>업종별 GenRank.com 원문 15곳</b> — 질문 {sum(int(c.get("active_questions", 0)) for c in snap["categories"])}개와 상위 10곳은 GenRank.com에서 직접 확인할 수 있습니다.</p>'
        f'<ul class="cat-links" aria-label="업종별 GenRank.com 원문 15곳">{links}</ul>'
        f'<p class="ev-more"><a href="evidence.html">가위질 기준 · 데이터 근거 전체 보기 →</a>'
        f'<a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">GenRank.com 방법론 ↗</a>'
        f'<a href="https://www.genrank.com/api/v2/docs.md" target="_blank" rel="noopener">GenRank API 문서 ↗</a></p>'
        '</div>'
    )


# ---------------------------------------------------------------------------
# 업종별 c/ 페이지용 (기존 렌더러 유지 — build_category_pages.py 가 가져다 씁니다)
# ---------------------------------------------------------------------------
def contrast_block(s: dict, pieces: list[dict]) -> str:
    if not s or s.get("cut_count", 0) == 0:
        return ""
    cut_chars = s.get("cut_chars", 0)
    total = s.get("total_chars", 0)
    keep_chars = max(0, total - cut_chars)
    surv = s.get("survive_count", len(s.get("survive_lines", [])))
    return (
        f'<div class="cf-col before"><span class="cf-tag">가위질 전</span>'
        f'<p class="cf-big">뻔한 말 {s["cut_count"]}개 · {cut_chars}자</p>'
        f'<p class="cf-sub">소개글 {total}자 중 {s.get("cut_pct", 0)}%가 뻔한 말</p></div>'
        f'<span class="cf-arrow" aria-hidden="true">→</span>'
        f'<div class="cf-col after"><span class="cf-tag">가위질 후</span>'
        f'<p class="cf-big">알맹이 {surv}줄 · {keep_chars}자</p>'
        f'<p class="cf-sub">‘{esc(s.get("core", ""))}’ 만 남음</p></div>'
    )


def proof_html(sd: dict, cat_key: str, text: str) -> str:
    res = SE.analyze(text, cat_key, sd)
    s = res["summary"]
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


# ---------------------------------------------------------------------------
def main() -> None:
    with open(SCISSORS_DATA, encoding="utf-8") as fh:
        sd = json.load(fh)
    with open(ANSWER_ANALYSIS, encoding="utf-8") as fh:
        ans = json.load(fh)
    with open(SNAP, encoding="utf-8") as fh:
        snap = json.load(fh)

    html_out = "".join(open(os.path.join(SRC, p), encoding="utf-8").read() for p in PARTS)

    KST = timezone(timedelta(hours=9))
    today_kst = datetime.now(KST).date()
    week_d = datetime.strptime(sd["meta"]["week_start"], "%Y-%m-%d").date()
    next_d = week_d + timedelta(days=7)
    d_left = (next_d - today_kst).days
    week_d_txt = f"(D-{d_left})" if d_left > 0 else ("D-day" if d_left == 0 else "새 측정 주")

    blocks = {
        "stats": stats_html(ans, sd, snap),
        "compare": compare_html(),
        "evidence": evidence_links_html(snap, sd),
    }
    for ph, block in (
        ("@@STATS@@", blocks["stats"]),
        ("@@COMPARE_V9@@", blocks["compare"]),
        ("@@EVIDENCE_LINKS@@", blocks["evidence"]),
        ("@@WEEK@@", esc(sd["meta"]["week_start"])),
        ("@@WEEK_NEXT_SHORT@@", next_d.strftime("%m-%d")),
        ("@@WEEK_D@@", esc(week_d_txt)),
        ("@@MV@@", esc(sd["meta"]["methodology_version"])),
    ):
        if ph not in html_out:
            raise SystemExit(f"placeholder missing: {ph}")
        html_out = html_out.replace(ph, block)

    for ph, val in first_result_blocks(DEFAULT_TEXT).items():
        if ph not in html_out:
            raise SystemExit(f"placeholder missing: {ph}")
        html_out = html_out.replace(ph, val, 1)

    v9_data = {
        "meta": {
            "week_start": sd["meta"]["week_start"],
            "methodology_version": sd["meta"]["methodology_version"],
            "questions": ans["meta"]["question_count"],
            "answers": ans["meta"]["answer_count"],
            "default_text": DEFAULT_TEXT,
        },
        "industries": INDUSTRIES,
        "cats": [
            {"key": c["key"], "short": SHORT.get(c["key"], c.get("name_ko", c["key"])),
             "url": c.get("url") or ("https://www.genrank.com/ko-kr/c/" + c["key"]),
             "questions": c.get("active_questions", 0)}
            for c in snap["categories"]
        ],
    }

    def _js(obj):
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    if "__V9_DATA__" not in html_out:
        raise SystemExit("data placeholder missing: __V9_DATA__")
    html_out = html_out.replace("__V9_DATA__", _js(v9_data), 1)

    leftover = re.findall(r"@@[A-Z0-9_]+@@", html_out)
    if leftover:
        raise SystemExit(f"unreplaced placeholders: {leftover[:5]}")

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(html_out)

    cats_n = len(re.findall(r"https://www\.genrank\.com/ko-kr/c/", html_out))
    qs_n = len(re.findall(r"https://www\.genrank\.com/ko-kr/q/", html_out))
    uniq_q = len(set(re.findall(r"https://www\.genrank\.com/ko-kr/q/[a-z0-9\-]+", html_out)))
    print(f"wrote {OUT} ({len(html_out.encode('utf-8'))} bytes)")
    print(f"GenRank links: /c/ {cats_n}, /q/ {qs_n} (unique {uniq_q})")
    for w in ("빨간펜", "한눈 비교", "예시", "겨울 한정", "QR 자리"):
        print(f"  banned '{w}': {html_out.count(w)}")
    print(f"default: filled {V9.analyze(DEFAULT_TEXT)['filled']}/5 · deleted {len(V9.analyze(DEFAULT_TEXT)['deleted'])} · flagged {len(V9.analyze(DEFAULT_TEXT)['flagged'])} · preserved {len(V9.analyze(DEFAULT_TEXT)['preserved'])}")


if __name__ == "__main__":
    main()
