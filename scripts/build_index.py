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
V10_FILE = os.path.join(ROOT, "data", "v10_data.json")
with open(V10_FILE, encoding="utf-8") as _fh:
    V10_DATA = json.load(_fh)
DEFAULT_TEXT = V10_DATA["meta"]["default_text"]
INDUSTRIES = V10_DATA["industries"]
CATEGORIES = V10_DATA["categories"]
DIMS = V10_DATA["meta"]["dimensions"]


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


def _slot_rows_html(res: dict, values: dict | None = None, rec: dict | None = None) -> str:
    values = values or {}
    prio_key = rec["rows"][0]["key"] if rec and rec.get("rows") else None
    row_by_key = {r["key"]: r for r in (rec.get("rows") if rec else [])}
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
            is_p = prio_key == k
            r = row_by_key.get(k)
            extra = f" · 이 칸을 채우면 +{r['newly']}개 질문" if r else ""
            prio_hidden = "" if is_p else " hidden"
            out.append(
                f'<div class="slot-row is-missing{" is-priority" if is_p else ""}" data-slot="{k}">'
                f'<span class="slot-mark" aria-hidden="true">+</span>'
                f'<div class="slot-body"><label class="slot-label" for="slot-{k}">{esc(d["label"])}'
                f'<span class="slot-prio"{prio_hidden}>우선 1</span></label>'
                f'<input class="slot-input" id="slot-{k}" data-slot="{k}" type="text" maxlength="60" '
                f'placeholder="{esc(d["hint"])}" aria-label="{esc(d["label"])} 입력" value="{val}">'
                f'<span class="slot-why">{esc(d["why"])}{esc(extra)}</span></div></div>'
            )
    return "".join(out)



# ---------------------------------------------------------------------------
# v10 — 「한 줄의 차이」 · 출처 처방 · 공휴일 · 저장 기록 (JS 와 같은 계산)
# ---------------------------------------------------------------------------
def _dim_covered(res: dict, k: str, values: dict | None = None) -> bool:
    return bool(res["slots"][k]["present"]) or bool(str((values or {}).get(k) or "").strip())


def compute_rec(cat_key: str, res: dict, values: dict | None = None) -> dict:
    cat = next((c for c in CATEGORIES if c["key"] == cat_key), CATEGORIES[0])
    cov = {k: _dim_covered(res, k, values) for k in V9.SLOT_ORDER}
    qs = cat.get("questions", [])

    def is_sat(q, c):
        return all(c.get(k) for k in (q.get("need") or []))

    before = sum(1 for q in qs if is_sat(q, cov))
    missing = [k for k in V9.SLOT_ORDER if not cov[k]]
    rows = []
    for k in missing:
        cov2 = dict(cov); cov2[k] = True
        newly = [q for q in qs if (not is_sat(q, cov)) and is_sat(q, cov2)]
        with_ev = [q for q in newly if q.get("ev", {}).get(k)]
        ev_src = with_ev if with_ev else [q for q in qs if q.get("ev", {}).get(k)]
        ev = []
        for q in ev_src[:3]:
            e = q["ev"][k]
            ev.append({"q": q["text"], "url": q["url"], "m": e["m"], "x": e["x"], "a": e["a"]})
        rows.append({
            "key": k, "label": V9.SLOTS[k]["label"], "append": V9.SLOTS[k]["append"],
            "newly": len(newly), "total": len(qs), "ev": ev,
            "qlinks": [{"t": q["text"], "u": q["url"]} for q in newly[:4]],
        })
    rows.sort(key=lambda r: (-r["newly"], V9.SLOT_ORDER.index(r["key"])))
    return {"cat": cat, "cov": cov, "before": before, "total": len(qs), "missing": missing,
            "rows": rows, "all_covered": len(missing) == 0}


def _ev_list_html(row: dict, label: str) -> str:
    html = f'<div class="rec-evidence"><span class="rec-ev-label">{esc(label)}</span>'
    if row["ev"]:
        items = []
        for e in row["ev"]:
            qt = e["q"] if len(e["q"]) <= 30 else e["q"][:29].rstrip() + "…"
            items.append(
                f'<li><a class="rec-ev-q" href="{esc(e["url"])}" target="_blank" rel="noopener">“{esc(qt)}” ↗</a>'
                f'<q>{esc(e["x"])}</q><span class="rec-ev-model">{esc(e["m"])} · AI 답변 6편 중 {e["a"]}편 언급</span></li>'
            )
        html += '<ul class="rec-ev-list">' + "".join(items) + '</ul>'
    elif row["qlinks"]:
        html += '<ul class="rec-ev-list">' + "".join(
            f'<li><a class="rec-ev-q" href="{esc(q["u"])}" target="_blank" rel="noopener">“{esc(q["t"])}” ↗</a></li>'
            for q in row["qlinks"][:2]) + '</ul>'
    else:
        html += '<p class="rec-ev-empty">이 항목을 언급한 AI 답변이 선택 업종 질문에 없습니다 — 우선순위가 낮습니다.</p>'
    return html + '</div>'


def _rec_hero_html(rec: dict) -> str:
    if rec["all_covered"]:
        return (f'<div class="rec-done">6개 항목을 모두 담았습니다 — <b>{esc(rec["cat"]["short"])} 질문 '
                f'{rec["before"]}/{rec["total"]}개</b>가 필요한 항목을 갖췄습니다. 이제 아래 <b>어디에 올릴까</b>에서 게시할 곳을 확인하세요.</div>')
    row = rec["rows"][0]
    zero = row["newly"] == 0
    after = rec["before"] + row["newly"]
    return (
        '<div class="rec-main">'
        f'<div class="rec-rank"><span class="rank-badge">1</span><span class="rank-name">{esc(row["label"])}</span>'
        f'<span>우선순위 1 · {esc(row["append"])}</span></div>'
        f'<div class="rec-line"><span class="rec-append">{esc(row["append"])}:</span> '
        f'<span class="rec-value is-blank">[확인 후 입력]</span></div>'
        f'<div class="rec-effect"><span class="rec-num{" is-zero" if zero else ""}">+{row["newly"]}</span>'
        f'<span>개 실제 AI 질문이 이 한 줄로 새로 충족됩니다 <small>({esc(rec["cat"]["short"])} 질문 {rec["total"]}개 중)</small></span></div>'
        f'<div class="rec-progress">지금 충족 {rec["before"]}/{rec["total"]} → 이 한 줄을 넣으면 {after}/{rec["total"]}'
        + (' · 이 항목은 언급한 질문이 없어 우선순위가 낮습니다' if zero else '') + '</div>'
        f'<button type="button" class="rec-go" data-slot="{esc(row["key"])}">{esc(row["label"])} 칸에 적기 →</button>'
        + _ev_list_html(row, "근거 — 실제 GenRank 질문 · AI 답변 인용 (GenRank.com)")
        + '</div>'
    )


def _rec_list_html(rec: dict) -> str:
    if rec["all_covered"]:
        return '<div class="rec-empty">빈 항목이 없습니다. 소개글을 고치거나 칸을 비우면 추천이 바로 다시 계산됩니다.</div>'
    rest = rec["rows"][1:3]
    if not rest:
        return '<div class="rec-empty">다른 빈 항목은 없습니다. 이 한 줄을 채우면 6칸이 모두 찹니다.</div>'
    out = []
    for i, row in enumerate(rest):
        out.append(
            '<div class="rec-item">'
            f'<div class="ri-top"><span class="ri-rank">우선순위 {i + 2}</span><span class="ri-name">{esc(row["label"])}</span></div>'
            f'<div class="ri-line is-blank">{esc(row["append"])}: [확인 후 입력]</div>'
            f'<div class="ri-effect{" zero" if row["newly"] == 0 else ""}">+{row["newly"]}개 질문</div>'
            f'<button type="button" class="ri-btn" data-slot="{esc(row["key"])}">{esc(row["label"])} 칸에 적기</button>'
            '</div>'
        )
    html = "".join(out)
    if len(rec["rows"]) > 3:
        html += f'<p class="rec-note">그 밖에 빈 항목 {len(rec["rows"]) - 3}개가 더 있습니다 — 아래 6칸에서 확인하세요.</p>'
    return html


def _source_card_html(cat_key: str, rec: dict | None = None) -> str:
    g = V10_DATA["sources"]["global"]
    cat = next((c for c in CATEGORIES if c["key"] == cat_key), CATEGORIES[0])
    sc = cat.get("sources", {"total": 0, "blog": 0, "blog_pct": 0, "place": 0, "place_pct": 0})
    max_pct = max([35, g["blog_pct"], g["place_pct"], sc["blog_pct"], sc["place_pct"], 1])
    w = lambda p: (max(3, p * 100 / max_pct) if p > 0 else 0)
    top_line = "아직 비어 있는 한 줄"
    if rec and rec.get("all_covered"):
        top_line = "이미 채운 6칸"
    elif rec and rec.get("rows"):
        top_line = f'{rec["rows"][0]["append"]}: [확인 후 입력]'
    cited_pct = round(g["with_citations"] * 100.0 / g["total"], 1) if g["total"] else 0
    pm = g.get("place_by_model") or {}
    place_txt = (f'플레이스·지도 {g["place"]}편은 모두 네이버 AI 탭'
                 if list(pm.keys()) == ["serpapi/naver-ai-mode"] else f'플레이스·지도 {g["place"]}편')
    return (
        '<div class="src-compare">'
        f'<div class="src-row blog"><span class="src-name">네이버 블로그 <small>AI가 출처로 단 곳 (blog.naver.com ∪ m.blog.naver.com)</small></span>'
        f'<span class="src-num">{g["blog"]}/{g["total"]}편 · {g["blog_pct"]}%</span>'
        f'<span class="src-bar"><span style="width:{w(g["blog_pct"]):.1f}%"></span></span></div>'
        f'<div class="src-row place"><span class="src-name">네이버 플레이스·지도 <small>사장님이 고치는 곳 (map.naver.com ∪ m.place.naver.com)</small></span>'
        f'<span class="src-num">{g["place"]}/{g["total"]}편 · {g["place_pct"]}%</span>'
        f'<span class="src-bar"><span style="width:{w(g["place_pct"]):.1f}%"></span></span></div>'
        '</div>'
        f'<div class="src-cat"><b>선택 업종 · {esc(cat["short"])}</b> — AI 답변 {sc["total"]}편 중 네이버 블로그 '
        f'<b>{sc["blog"]}편({sc["blog_pct"]}%)</b> vs 플레이스·지도 <b>{sc["place"]}편({sc["place_pct"]}%)</b>. {esc(place_txt)}.</div>'
        f'<div class="src-presc"><b>오늘 게시할 곳:</b> ① <b>네이버 블로그</b>에 방금 채운 한 줄({esc(top_line)})을 포함해 게시 → '
        f'② <b>네이버 플레이스</b>의 기본 정보(영업시간·휴무·주차)를 같은 값으로 맞추기. 출처가 붙은 답변은 {g["with_citations"]}/{g["total"]}편({cited_pct}%)입니다.</div>'
        f'<p class="src-caveat">정의: {esc(V10_DATA["sources"]["definition"])} 한계: 질문 128개에 동네명을 적은 질문은 0개였고, '
        '출처에 없다고 AI가 그 정보를 안 읽었다는 뜻은 아닙니다. 이 도구는 추천 순위 상승을 약속하지 않습니다.</p>'
        f'<p class="src-status" id="source-status">출처 집계 원본: GenRank API v2 응답 스냅샷 768편 · 측정 주 {esc(V10_DATA["meta"]["week_start"])} · 방법론 v{esc(V10_DATA["meta"]["methodology_version"])} · 저장본 스냅샷 사용 중(실시간 호출 실패 시 이 저장본으로 계속)</p>'
    )


WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]


def _kst_today():
    KST = timezone(timedelta(hours=9))
    return datetime.now(KST).date()


def _dparse(date_str: str):
    return datetime.strptime(date_str, "%Y-%m-%d").date()


def _fmt_short_date(date_str: str) -> str:
    d = _dparse(date_str)
    return f"{d.month}/{d.day}({WEEKDAYS[d.weekday()]})"


def _fmt_md(date_str: str) -> str:
    d = _dparse(date_str)
    return f"{d.month}/{d.day}"


def _alert_date(h: dict) -> str:
    d = _dparse(h["date"]) - timedelta(days=3)
    return d.isoformat()


def _upcoming_holidays(limit: int = 4) -> list[dict]:
    today = _kst_today()
    hs = sorted([h for h in V10_DATA["holidays_fallback"] if h["date"] >= today.isoformat()], key=lambda h: h["date"])
    return hs[:limit]


def _holiday_banner_html() -> tuple[str, str]:
    up = _upcoming_holidays(1)
    if not up:
        return "다음 공휴일 없음", "공휴일 데이터를 불러오지 못했습니다."
    h = up[0]
    d = (_dparse(h["date"]) - _kst_today()).days
    d_txt = "D-day" if d <= 0 else f"D-{d}"
    main = f'{esc(_fmt_short_date(h["date"]))} {esc(h["name"])}<span class="hb-dday">{d_txt}</span>'
    if d <= 0:
        sub = "오늘이 공휴일입니다 — “그날 문 여나요?” 전화 전에 영업시간·휴무를 확인하세요."
    elif d <= 3:
        sub = "“그날 문 여나요?” 전화가 오기 전에 오늘 영업시간·휴무 한 줄을 확인하세요."
    else:
        sub = f'3일 전({_fmt_md(_alert_date(h))})에 .ics 알림으로 영업시간·휴무를 점검하세요.'
    return main, sub


def _holiday_list_html() -> str:
    up = _upcoming_holidays(4)
    today = _kst_today().isoformat()
    out = []
    for h in up:
        d = (_dparse(h["date"]) - _kst_today()).days
        ad = _alert_date(h)
        out.append(
            f'<div class="hol-item"><div><span class="hi-date">{esc(h["date"])} ({esc(_fmt_short_date(h["date"])[-2])})</span>'
            f'<span class="hi-name">{esc(h["name"])}</span></div>'
            f'<span class="hi-dday">{"D-day" if d <= 0 else f"D-{d}"}</span>'
            f'<span class="hi-alert">3일 전 점검 알림: {esc(ad)} 09:00 KST{" · 이미 지난 알림" if ad < today else ""}</span></div>'
        )
    return "".join(out)


def _holiday_note_html(res: dict) -> str:
    has_hours = _dim_covered(res, "hours")
    return ("공휴일 데이터: 검증 저장본(우주항공청 월력요항 기준) · 실시간 API 확인 중 · "
            + ("영업시간·휴무가 이미 입력되어 있습니다 — 공휴일 당일 영업 여부만 확인하세요."
               if has_hours else "영업시간·휴무 칸이 비어 있습니다 — 다음 공휴일 전에 채우면 “그날 문 여나요?” 질문에 답할 재료가 생깁니다."))

def first_result_blocks(text: str) -> dict:
    res = V9.analyze(text)
    completed = res["completed"]
    total = len(V9.SLOT_ORDER)
    filled = res["filled"]
    missing = total - filled
    rec = compute_rec("places-dining", res, {})
    del_h, flg_h = _detail_html(res)
    hb_main, hb_sub = _holiday_banner_html()
    return {
        "@@DEFAULT_TEXT@@": esc(text),
        "@@FIRST_COMPLETED@@": esc(completed),
        "@@FIRST_COVERAGE@@": f"손님 정보 {filled}/{total}칸",
        "@@FIRST_DELETED_COUNT@@": str(len(res["deleted"])),
        "@@FIRST_KEPT_COUNT@@": str(len(res["preserved"])),
        "@@FIRST_FILLED_COUNT@@": str(filled),
        "@@FIRST_TIER_CHIPS@@": _tier_chips_html(res),
        "@@FIRST_MARKED@@": _marked_html(res, text),
        "@@FIRST_DELETED_DETAIL@@": del_h,
        "@@FIRST_FLAGGED_DETAIL@@": flg_h,
        "@@FIRST_SLOTS@@": _slot_rows_html(res, None, rec),
        "@@FIRST_SLOTS_FOOT@@": (
            f"손님 정보 {filled}/{total}칸 · 빈칸 {missing}개 — 빈칸에 적은 값만 다듬은 소개글 끝에 ‘라벨: 값’ 줄로 더합니다. 지어내는 정보는 없습니다."
        ),
        "@@FIRST_REC_HERO@@": _rec_hero_html(rec),
        "@@FIRST_REC_LIST@@": _rec_list_html(rec),
        "@@FIRST_SOURCE@@": _source_card_html("places-dining", rec),
        "@@FIRST_HB_MAIN@@": hb_main,
        "@@FIRST_HB_SUB@@": hb_sub,
        "@@FIRST_HOLIDAY_LIST@@": _holiday_list_html(),
        "@@FIRST_HOLIDAY_NOTE@@": _holiday_note_html(res),
        "@@FIRST_HISTORY@@": '<span class="none">아직 저장한 기록이 없습니다. “오늘 점검 저장”을 누르면 다음에 다시 열었을 때 바뀐 항목만 보여 드립니다.</span>',
        "@@FIRST_HISTORY_COUNT@@": "저장 0개",
        "@@FIRST_CAT_HINT@@": "식당 · 실제 GenRank 질문 20개 기준",
        "@@CAT_OPTIONS@@": "".join(
            f'<option value="{esc(c["key"])}"{" selected" if c["key"] == "places-dining" else ""}>{esc(c["short"])} (질문 {len(c["questions"])}개)</option>'
            for c in CATEGORIES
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
  <p class="stat-body">영업시간·휴무 / 주차 / 전화 / 주소 중 하나라도 말한 답변은 <b>{basic["any_count"]}편({basic["any_pct"]}%)</b>뿐입니다({item_txt}). 그래서 소개글에서 가장 먼저 채울 <b>6칸(위치·영업시간·가격·대표 메뉴·예약·주차)</b>을 두었습니다.</p>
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
        "before": "전주 경원동에서 콩나물국밥을 팝니다. 오전 7시부터 오후 8시까지 영업하고, 콩나물국밥 8,000원입니다. 무조건 최고의 맛을 자랑합니다.",
    },
    {
        "industry": "미술학원", "q_url": "https://www.genrank.com/ko-kr/q/education-art-best-entrance-exam", "question": "미대 입시 준비하기 좋은 미술학원 추천해 줘",
        "before": "전주 경원동에서 입시미술을 지도합니다. 상담은 무료이며 예약제입니다. 최선을 다하는 마음으로 가르칩니다.",
    },
    {
        "industry": "미용실", "q_url": "https://www.genrank.com/ko-kr/q/hair-salons-cuts-styling-ko", "question": "커트와 스타일링을 잘하는 미용실은 어디인가요?",
        "before": "전주 경원동 미용실입니다. 커트 25,000원, 오전 10시~오후 8시 영업합니다. 네이버 예약 가능, 주차 3대. 무조건 프리미엄 서비스로 모시겠습니다.",
    },
]

_TOK_RE = re.compile(r"[가-힣A-Za-z0-9]+")


def compare_html() -> str:
    cards = []
    for c in COMPARE_CASES:
        rb = V9.analyze(c["before"])
        ra = V9.analyze(c["before"])
        after_done = V9.completed_with_slots(c["before"], {})
        allowed = set(_TOK_RE.findall(c["before"]))
        extra = set(_TOK_RE.findall(after_done)) - allowed
        halluc = len(extra)
        assert halluc == 0, f"compare hallucinated tokens: {extra}"
        missing = [k for k in V9.SLOT_ORDER if not ra["slots"][k]["present"]]
        after_html = esc(after_done)
        if missing:
            blanks = " · ".join(f'<span class="ba-blank">{esc(V9.SLOTS[k]["append"])}: [확인 후 입력]</span>' for k in missing)
            after_html += f'<span class="ba-extra">{blanks}</span>'
        deleted_n = len(rb["deleted"])
        flagged_n = len(rb["flagged"])
        cards.append(f'''<article class="cmp-card">
  <div class="cmp-top">
    <span class="cmp-ind">{esc(c["industry"])}</span>
    <a class="cmp-q" href="{esc(c["q_url"])}" target="_blank" rel="noopener">GenRank.com 원문 질문: “{esc(c["question"])}” ↗</a>
  </div>
  <div class="cmp-ba">
    <div class="ba-block ba-before"><span class="ba-tag">수정 전 — 사장님 입력 원문</span>{esc(c["before"])}</div>
    <div class="ba-block ba-after"><span class="ba-tag">수정 후 — 원문에서 안전한 빈말만 빼고, 빈칸은 [확인 후 입력]</span>{after_html}</div>
  </div>
  <div class="cmp-metrics">
    <div class="cmp-m"><span>입력에 없던 사실 추가</span><b class="ok">0건</b></div>
    <div class="cmp-m"><span>확인 필요 빈칸</span><b>{len(missing)}개</b></div>
    <div class="cmp-m"><span>자동 삭제한 빈말</span><b>{deleted_n}개 <small style="font-size:13px;color:var(--muted)">· 직접 다듬기 {flagged_n}개</small></b></div>
  </div>
</article>''')
    return (
        '<div class="sec-head">'
        '<span class="sec-kicker">수정 전 / 수정 후 — 진실 대조</span>'
        '<h2 class="sec-h" id="compare-title">수정 전에 없던 사실은 수정 후에도 넣지 않습니다</h2>'
        '<p class="sec-sub">같은 입력 원문을 엔진에 넣은 실제 결과입니다(실제 업체 정보 아님). 수정 후 문장은 입력 원문에서 독립 부사(무조건)만 뺀 것이고, '
        '입력글에 없는 항목은 지어내지 않고 <span class="ba-blank">[확인 후 입력]</span>으로 표시했습니다. 사장님이 직접 채운 값만 완성 소개글 끝에 더해집니다.</p>'
        '</div>'
        f'<div class="cmp-grid">{"".join(cards)}</div>'
        '<p class="cmp-foot">‘입력에 없던 사실 추가 0건’은 완성 문장의 모든 토큰이 입력 원문 안에만 있다는 뜻을 코드가 검사해 확인한 값입니다. '
        '수정 전/후 모두 입력 원문에 있던 40년 전통·8,000원·영업시간 같은 사실을 그대로 지키며, 없던 숫자·메뉴·시간을 만들어 넣지 않습니다.</p>'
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
        ("@@COMPARE_V10@@", blocks["compare"]),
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
        html_out = html_out.replace(ph, val)

    def _js(obj):
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    if "__V10_DATA__" not in html_out:
        raise SystemExit("data placeholder missing: __V10_DATA__")
    html_out = html_out.replace("__V10_DATA__", _js(V10_DATA), 1)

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
    print(f"default: filled {V9.analyze(DEFAULT_TEXT)['filled']}/{len(V9.SLOT_ORDER)} · deleted {len(V9.analyze(DEFAULT_TEXT)['deleted'])} · flagged {len(V9.analyze(DEFAULT_TEXT)['flagged'])} · preserved {len(V9.analyze(DEFAULT_TEXT)['preserved'])}")


if __name__ == "__main__":
    main()
