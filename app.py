"""소개글 가위질 — Flask server.

Routes
------
GET  /                          the prescription page (index.html, snapshot data inlined)
GET  /api/live-categories       live question counts for the 15 업종 from GenRank.com API v2
                                (GET /categories?language=ko&limit=1000, filtered), ETag-cached
GET  /api/live-questions/<key>  live questions + top-10 leaders for one 업종
                                (GET /categories/{key}/questions + /rankings), ETag-cached,
                                falls back to the committed snapshot (data/prescriptions.json)
GET  /api/runs                  new measurement week check (GET /runs?language=ko&weeks=2),
                                falls back to the snapshot week
GET  /c/<key>                   server-rendered category page (first HTML already has the questions)
GET  /q/<slug>                  server-rendered question page
GET  /sitemap.xml, /robots.txt

The GenRank.com API v2 has no CORS headers, so the browser never calls it directly.
The API key lives only in the server environment variable GENRANK_API_KEY.
Source: GenRank.com
"""

from __future__ import annotations

import html as html_lib
import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlencode

import requests
from flask import Flask, Response, abort, jsonify, request, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT_PATH = os.path.join(BASE_DIR, "data", "prescriptions.json")
GENRANK_BASE = "https://www.genrank.com/api/v2"
KST = timezone(timedelta(hours=9))
HTTP_TIMEOUT = 8
LIVE_TTL_SECONDS = 30 * 60  # refresh live data at most every 30 minutes per key

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

_snapshot_lock = threading.Lock()
_snapshot_cache = {"mtime": None, "data": None}
_etag_lock = threading.Lock()
_etag_cache: dict[str, dict] = {}  # url -> {"etag", "data", "ts"}
_live_lock = threading.Lock()
_live_cache: dict[str, dict] = {}  # key -> {"ts", "payload"}
_cats_cache = {"ts": 0.0, "payload": None}


# ---------------------------------------------------------------------------
# snapshot
# ---------------------------------------------------------------------------
def load_snapshot() -> dict:
    try:
        mtime = os.path.getmtime(SNAPSHOT_PATH)
    except OSError:
        abort(503, description="prescriptions snapshot is missing")
    with _snapshot_lock:
        if _snapshot_cache["data"] is not None and _snapshot_cache["mtime"] == mtime:
            return _snapshot_cache["data"]
        with open(SNAPSHOT_PATH, encoding="utf-8") as f:
            data = json.load(f)
        _snapshot_cache["data"] = data
        _snapshot_cache["mtime"] = mtime
        return data


def snapshot_category(key: str):
    for c in load_snapshot()["categories"]:
        if c["key"] == key:
            return c
    return None


def snapshot_question(slug: str):
    for c in load_snapshot()["categories"]:
        for q in c["questions"]:
            if q["slug"] == slug:
                return c, q
    return None, None


def key_configured() -> bool:
    return bool(os.environ.get("GENRANK_API_KEY", "").strip())


# ---------------------------------------------------------------------------
# GenRank.com API v2 client (server-side only; ETag / If-None-Match aware)
# ---------------------------------------------------------------------------
def gr_get(path: str, params: dict):
    """GET https://www.genrank.com/api/v2<path>?params.

    Returns (data | None, status) where status is one of:
    live | cached(304) | stale | no_key | rate_limited | error | http_<code>.
    """
    api_key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not api_key:
        return None, "no_key"
    url = GENRANK_BASE + path + "?" + urlencode(params)
    with _etag_lock:
        cached = _etag_cache.get(url)
    headers = {
        "Authorization": "Bearer " + api_key,
        "Accept": "application/json",
        "User-Agent": "local-ai-prescription/1.0 (+https://www.genrank.com)",
    }
    if cached and cached.get("etag"):
        headers["If-None-Match"] = cached["etag"]
    try:
        r = requests.get(url, headers=headers, timeout=HTTP_TIMEOUT)
    except requests.RequestException:
        return (cached["data"], "stale") if cached else (None, "error")
    if r.status_code == 304 and cached:
        return cached["data"], "cached"
    if r.status_code == 200:
        try:
            data = r.json()
        except ValueError:
            return (cached["data"], "stale") if cached else (None, "error")
        with _etag_lock:
            _etag_cache[url] = {"etag": r.headers.get("ETag"), "data": data, "ts": time.time()}
        return data, "live"
    if r.status_code == 429:
        return (cached["data"], "stale") if cached else (None, "rate_limited")
    return (cached["data"], "stale") if cached else (None, "http_%d" % r.status_code)


def _question_row(x: dict) -> dict:
    return {
        "slug": x.get("slug"),
        "text": x.get("text"),
        "intent": x.get("intent"),
        "status": x.get("status"),
        "score": (x.get("rank") or {}).get("score"),
        "url": "https://www.genrank.com/ko-kr/q/" + str(x.get("slug")),
        "first_measured_week": x.get("first_measured_week"),
        "weeks_measured": x.get("weeks_measured"),
    }


def _sort_questions(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda a: (a.get("score") is None, -(a.get("score") or 0), a.get("slug") or ""))


def _snapshot_payload(key: str, served_as: str = "snapshot", error: str | None = None) -> dict:
    snap = load_snapshot()
    cat = snapshot_category(key)
    if cat is None:
        abort(404)
    payload = {
        "served_as": served_as,
        "key": key,
        "week_start": cat.get("week_start") or snap["meta"].get("week_start"),
        "methodology_version": snap["meta"].get("methodology_version"),
        "category": {"key": cat["key"], "name_ko": cat["name_ko"], "url": cat["url"]},
        "total_questions": cat.get("total_questions"),
        "active_questions": cat.get("active_questions"),
        "total_ranked": cat.get("total_ranked"),
        "questions": cat.get("questions", []),
        "leaders": cat.get("leaders", []),
        "fetched_at": snap["meta"].get("generated_at"),
    }
    if error:
        payload["fallback_reason"] = error
    return payload


# ---------------------------------------------------------------------------
# pages
# ---------------------------------------------------------------------------
@app.get("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/evidence.html")
def evidence_page():
    """2차 페이지 — 가위질 기준·데이터 근거 (1차 화면에서 리포트·색인 격리)."""
    return send_from_directory(BASE_DIR, "evidence.html")


@app.get("/api/live-categories")
def api_live_categories():
    snap = load_snapshot()
    keys = [c["key"] for c in snap["categories"]]
    now = time.time()
    with _live_lock:
        if _cats_cache["payload"] is not None and now - _cats_cache["ts"] < LIVE_TTL_SECONDS:
            return jsonify(_cats_cache["payload"])

    data, status = gr_get("/categories", {"language": "ko", "limit": 1000})
    if data and isinstance(data.get("categories"), list):
        by_key = {c.get("key"): c for c in data["categories"]}
        cats = []
        for key in keys:
            c = by_key.get(key)
            snap_c = snapshot_category(key)
            cats.append({
                "key": key,
                "name_ko": (c or {}).get("name_ko") or snap_c["name_ko"],
                "questions": (c or {}).get("questions", snap_c.get("total_questions")),
                "brands": (c or {}).get("brands"),
                "leaders": [{"name": l.get("name"), "slug": l.get("slug"), "score": l.get("score")}
                            for l in ((c or {}).get("leaders") or [])[:3]],
            })
        payload = {
            "served_as": "live" if status in ("live", "cached") else "stale",
            "fetched_at": datetime.now(KST).isoformat(timespec="seconds"),
            "meta": {
                "source": "GenRank.com",
                "language": "ko",
                "week_start": snap["meta"].get("week_start"),
                "methodology_version": data.get("meta", {}).get("methodology_version") or snap["meta"].get("methodology_version"),
                "api_route": "GET /categories?language=ko&limit=1000",
            },
            "categories": cats,
        }
    else:
        payload = {
            "served_as": "snapshot",
            "fallback_reason": status,
            "fetched_at": snap["meta"].get("generated_at"),
            "meta": {
                "source": "GenRank.com",
                "language": "ko",
                "week_start": snap["meta"].get("week_start"),
                "methodology_version": snap["meta"].get("methodology_version"),
                "api_route": "GET /categories?language=ko&limit=1000",
            },
            "categories": [{
                "key": c["key"], "name_ko": c["name_ko"], "questions": c.get("total_questions"),
                "active_questions": c.get("active_questions"), "brands": None,
                "leaders": [{"name": l["name"], "slug": l["slug"], "score": l["score"]} for l in c.get("leaders", [])[:3]],
            } for c in snap["categories"]],
        }
    with _live_lock:
        _cats_cache["ts"] = time.time()
        _cats_cache["payload"] = payload
    return jsonify(payload)


@app.get("/api/live-questions/<key>")
def api_live_questions(key: str):
    snap_cat = snapshot_category(key)
    if snap_cat is None:
        return jsonify({"error": "unknown category key", "code": "NOT_FOUND"}), 404

    now = time.time()
    with _live_lock:
        hit = _live_cache.get(key)
        if hit and now - hit["ts"] < LIVE_TTL_SECONDS:
            out = dict(hit["payload"])
            out["cached"] = True
            return jsonify(out)

    q_data, q_status = gr_get("/categories/%s/questions" % quote(key), {"language": "ko", "limit": 200})
    r_data, r_status = gr_get("/categories/%s/rankings" % quote(key), {"language": "ko", "limit": 10})

    if q_data and isinstance(q_data.get("questions"), list):
        rows = _sort_questions([_question_row(x) for x in q_data["questions"]])
        active = [a for a in rows if a.get("status") == "active"]
        if r_data and isinstance(r_data.get("rankings"), list):
            leaders = [{"rank": x.get("rank"), "name": x.get("name"), "slug": x.get("slug"),
                        "score": round(x.get("score") or 0, 2)} for x in r_data["rankings"][:10]]
            week = r_data.get("week_start") or q_data.get("meta", {}).get("week_start") or snap_cat.get("week_start")
            total_ranked = r_data.get("total")
        else:
            leaders = snap_cat.get("leaders", [])
            week = q_data.get("meta", {}).get("week_start") or snap_cat.get("week_start")
            total_ranked = snap_cat.get("total_ranked")
        payload = {
            "served_as": "live" if q_status in ("live", "cached") else "stale",
            "key": key,
            "week_start": week,
            "methodology_version": q_data.get("meta", {}).get("methodology_version") or load_snapshot()["meta"].get("methodology_version"),
            "category": {"key": key, "name_ko": q_data.get("category", {}).get("name_ko") or snap_cat["name_ko"], "url": snap_cat["url"]},
            "total_questions": q_data.get("total", snap_cat.get("total_questions")),
            "active_questions": len(active),
            "total_ranked": total_ranked,
            "questions": rows,
            "leaders": leaders,
            "fetched_at": datetime.now(KST).isoformat(timespec="seconds"),
            "api_routes": [
                "GET /categories/%s/questions?language=ko&limit=200" % key,
                "GET /categories/%s/rankings?language=ko&limit=10" % key,
            ],
        }
        with _live_lock:
            _live_cache[key] = {"ts": time.time(), "payload": payload}
        return jsonify(payload)

    # upstream failed or no API key → committed snapshot (never an error screen)
    reason = q_status if q_status != "no_key" else "no_key"
    out = _snapshot_payload(key, served_as="snapshot", error=reason)
    out["cached"] = False
    return jsonify(out)


# ---------------------------------------------------------------------------
# server-rendered pages (first HTML already carries the data; SEO + share cards)
# ---------------------------------------------------------------------------
SSR_CSS = """
*{box-sizing:border-box}body{margin:0;background:#FAF6EE;color:#1E2421;font-family:'Pretendard',-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;line-height:1.6}
.wrap{max-width:820px;margin:0 auto;padding:0 18px}
header{background:#1B4332;color:#FAF6EE;padding:16px 0}header a{color:#FAF6EE;text-decoration:none;font-weight:800;font-family:'Hahmlet','Nanum Myeongjo',serif;font-size:19px}
main{padding:26px 0 40px}
.crumb{font-size:13px;color:#5B655F;margin-bottom:10px}.crumb a{color:#2D6A4F}
h1{font-family:'Hahmlet','Nanum Myeongjo',serif;font-size:30px;line-height:1.3;letter-spacing:-.02em;margin:0 0 8px}
.lead{color:#5B655F;font-size:15px;margin:0 0 18px}
.chip{display:inline-block;font-size:12px;font-weight:700;background:#E3EDE5;color:#1B4332;border-radius:6px;padding:3px 8px;margin-right:6px}
.chip.t{background:#F8E4D9;color:#A2411D}
ol{list-style:none;padding:0;margin:14px 0 0;display:flex;flex-direction:column;gap:9px}
li.q{border:1.5px solid rgba(27,67,50,.32);border-radius:10px;padding:12px 14px;background:#FFFDF7}
li.q .n{font-family:'JetBrains Mono',ui-monospace,monospace;font-weight:700;color:#A2411D;font-size:13px;margin-right:8px}
li.q .t{font-family:'Hahmlet','Nanum Myeongjo',serif;font-weight:600;font-size:17px;text-decoration:none;color:#1E2421}
li.q .m{font-size:13px;color:#5B655F;margin-top:6px}
li.q a.ext{color:#2D6A4F;font-weight:600}
.cta{display:inline-flex;align-items:center;justify-content:center;min-height:52px;padding:0 22px;border-radius:12px;background:#1B4332;color:#FAF6EE;font-weight:800;text-decoration:none;font-family:'Hahmlet','Nanum Myeongjo',serif;font-size:18px;margin-top:16px}
.box{border:1.5px dashed rgba(27,67,50,.32);border-radius:12px;background:#F4EFE1;padding:16px}
footer{border-top:1.5px solid rgba(27,67,50,.25);background:#F4EFE1;padding:18px 0;font-size:13px;color:#5B655F}
footer a{color:#2D6A4F;font-weight:600}
"""


def _shell(title: str, desc: str, canonical_path: str, body: str) -> Response:
    full_title = html_lib.escape(title)
    full_desc = html_lib.escape(desc)
    base = request.url_root.rstrip("/")
    canonical = html_lib.escape(base + canonical_path)
    og_image = html_lib.escape(base + "/static/og.png")
    page = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{full_desc}">
<meta name="theme-color" content="#1B4332">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="소개글 가위질">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="{full_title}">
<meta property="og:description" content="{full_desc}">
<meta property="og:image" content="{og_image}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{full_title}">
<meta name="twitter:description" content="{full_desc}">
<meta name="twitter:image" content="{og_image}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%231B4332'/%3E%3Ccircle cx='32' cy='32' r='21' fill='%23FAF6EE'/%3E%3Cpath d='M32 17v30M17 32h30' stroke='%231B4332' stroke-width='7' stroke-linecap='round'/%3E%3C/svg%3E">
<style>{SSR_CSS}</style>
</head>
<body>
<header><div class="wrap"><a href="/">소개글 가위질</a></div></header>
<main class="wrap">{body}</main>
<footer><div class="wrap"><b>출처: GenRank.com</b> · 측정 주 <span style="font-family:monospace">{html_lib.escape(str(load_snapshot()['meta'].get('week_start')))}</span> · 방법론 v{html_lib.escape(str(load_snapshot()['meta'].get('methodology_version')))} · <a href="https://www.genrank.com/methodology">GenRank.com 방법론</a> · <a href="/">소개글 가위질하러 가기</a></div></footer>
</body>
</html>"""
    return Response(page, mimetype="text/html; charset=utf-8")


@app.get("/c/<key>")
def category_page(key: str):
    snap = load_snapshot()
    cat = snapshot_category(key)
    if cat is None:
        abort(404)
    questions = [q for q in cat["questions"] if q.get("status") == "active"]
    rows = []
    for i, q in enumerate(questions, 1):
        ik = {"best": "추천형", "transactional": "가격·조건형", "compare": "비교형", "choose": "선택형"}.get(q.get("intent"), "일반 질문")
        cls = "chip t" if q.get("intent") == "transactional" else "chip"
        score = q.get("score")
        score_txt = "" if score is None else f" · 질문 영향력 {score:.0f}"
        rows.append(
            f'<li class="q"><span class="n">Q{i}</span>'
            f'<a class="t" href="/q/{quote(q["slug"])}">{html_lib.escape(q["text"])}</a>'
            f'<div class="m"><span class="{cls}">{ik}</span>{html_lib.escape(score_txt)} '
            f'· <a class="ext" href="{html_lib.escape(q["url"])}" target="_blank" rel="noopener">GenRank.com 질문 원문 ↗</a></div></li>'
        )
    body = f"""
<p class="crumb"><a href="/">홈</a> › 업종별 처방전 › {html_lib.escape(cat['name_ko'])}</p>
<h1>{html_lib.escape(cat['name_ko'])} 소개글 가위질 — GenRank 활성 질문 {cat.get('active_questions', len(questions))}개</h1>
<p class="lead">GenRank.com 한국어 지수에 실제로 측정된 ‘{html_lib.escape(cat['name_ko'])}’ 질문 {cat.get('active_questions', len(questions))}개(활성)를 모두 모았어요. 이 업종에서 6대 AI가 고객에게 추천할 때 실제로 받는 질문들입니다.</p>
<p><span class="chip">측정 주 {html_lib.escape(str(cat.get('week_start') or snap['meta'].get('week_start')))}</span><span class="chip">방법론 v{html_lib.escape(str(snap['meta'].get('methodology_version')))}</span><span class="chip">GenRank.com</span></p>
<ol>{''.join(rows)}</ol>
<p><a class="cta" href="/?cat={quote(key)}">‘{html_lib.escape(cat['name_ko'])}’ 소개글 가위질하기 →</a></p>
<p class="lead" style="margin-top:14px">원본 데이터: <a href="{html_lib.escape(cat['url'])}" target="_blank" rel="noopener">GenRank.com ‘{html_lib.escape(cat['name_ko'])}’ 페이지 ↗</a></p>
"""
    desc = f"GenRank.com 실제 질문 {cat.get('active_questions', len(questions))}개로 보는 {cat['name_ko']} 소개글 가위질. AI가 이미 뺏어 간 뻔한 말에 가위로 잘라 내고 1줄 약속 문장을 받아 보세요. 출처: GenRank.com"
    return _shell(f"{cat['name_ko']} 소개글 가위질 — 가위질 기준과 활성 질문 | 소개글 가위질", desc, f"/c/{key}", body)


@app.get("/q/<slug>")
def question_page(slug: str):
    snap = load_snapshot()
    cat, q = snapshot_question(slug)
    if q is None:
        abort(404)
    ik = {"best": "추천형", "transactional": "가격·조건형", "compare": "비교형", "choose": "선택형"}.get(q.get("intent"), "일반 질문")
    score = q.get("score")
    score_txt = "—" if score is None else f"{score:.0f}"
    sibs = [x for x in cat["questions"] if x.get("status") == "active" and x["slug"] != slug][:12]
    sib_html = "".join(
        f'<li class="q"><a class="t" href="/q/{quote(x["slug"])}">{html_lib.escape(x["text"])}</a></li>' for x in sibs
    )
    body = f"""
<p class="crumb"><a href="/">홈</a> › <a href="/c/{quote(cat['key'])}">{html_lib.escape(cat['name_ko'])}</a> › 질문</p>
<h1>{html_lib.escape(q['text'])}</h1>
<p><span class="chip">{ik}</span><span class="chip">질문 영향력 {html_lib.escape(score_txt)}</span><span class="chip">측정 주 {html_lib.escape(str(cat.get('week_start') or snap['meta'].get('week_start')))}</span><span class="chip">출처: GenRank.com</span></p>
<div class="box">
<p style="margin:0"><b>이 질문은 누가 하나요?</b><br>GenRank.com이 6대 AI(ChatGPT, 네이버 AI 브리핑, 네이버 AI탭, Claude, Gemini, 구글 AI 개요)에 실제로 던져 이번 주 답변을 측정한 ‘{html_lib.escape(cat['name_ko'])}’ 질문입니다. 이 질문에 대해 AI가 답할 때, 어떤 가게를 왜 추천했는지가 순위에 반영됩니다.</p>
<p style="margin:10px 0 0"><a href="{html_lib.escape(q['url'])}" target="_blank" rel="noopener">GenRank.com에서 이 질문의 AI 답변·순위 보기 ↗</a></p>
</div>
<p><a class="cta" href="/?cat={quote(cat['key'])}">‘{html_lib.escape(cat['name_ko'])}’ 소개글 가위질하기 →</a></p>
<h2 style="font-family:'Hahmlet','Nanum Myeongjo',serif;font-size:20px;margin:26px 0 0">같은 업종의 다른 실제 질문</h2>
<ol>{sib_html}</ol>
"""
    desc = f"GenRank.com 실제 측정 질문: ‘{q['text']}’ — {cat['name_ko']} 업종 질문. 소개글 가위질에서 이 질문이 가위질·초록 형광펜 기준으로 하는 일을 확인해 보세요. 출처: GenRank.com"
    return _shell(f"{q['text']} — {cat['name_ko']} 소개글 가위질 기준 | 소개글 가위질", desc, f"/q/{slug}", body)


@app.get("/sitemap.xml")
def sitemap():
    snap = load_snapshot()
    base = request.url_root.rstrip("/")
    urls = [f"{base}/"]
    for c in snap["categories"]:
        urls.append(f"{base}/c/{quote(c['key'])}")
        for q in c["questions"]:
            if q.get("status") == "active":
                urls.append(f"{base}/q/{quote(q['slug'])}")
    body = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        body.append(f"<url><loc>{html_lib.escape(u)}</loc></url>")
    body.append("</urlset>")
    return Response("\n".join(body), mimetype="application/xml")


@app.get("/robots.txt")
def robots():
    base = request.url_root.rstrip("/")
    return Response(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", mimetype="text/plain")


@app.get("/api/runs")
def api_runs():
    """새 측정 주 감지 — GenRank.com GET /runs?language=ko&weeks=2 를 서버에서 대신 확인한다.

    응답: { served_as, source, api_route, week_start(화면 스냅샷 주), latest_completed(최신 완료 주),
           methodology_version, runs[], checked_at }
    업스트림 실패·키 없음 → served_as:"snapshot" 으로 스냅샷 주를 그대로 알려 준다(오류 화면 없음).
    """
    snap = load_snapshot()
    try:
        weeks = max(1, min(26, int(request.args.get("weeks", "2"))))
    except ValueError:
        weeks = 2
    data, status = gr_get("/runs", {"language": "ko", "scope": "national", "weeks": weeks})
    if data and isinstance(data.get("runs"), list):
        runs = [{"week_start": r.get("week_start"), "status": r.get("status"),
                 "questions_total": r.get("questions_total"), "questions_completed": r.get("questions_completed"),
                 "completed_at": r.get("completed_at")} for r in data["runs"]]
        done = [r for r in runs if r.get("status") == "completed"]
        return jsonify({
            "served_as": "live" if status in ("live", "cached") else "stale",
            "source": "GenRank.com",
            "api_route": "GET /runs?language=ko&weeks=%d" % weeks,
            "week_start": snap["meta"].get("week_start"),
            "latest_completed": done[0]["week_start"] if done else None,
            "methodology_version": (data.get("meta") or {}).get("methodology_version"),
            "runs": runs,
            "checked_at": datetime.now(KST).isoformat(timespec="seconds"),
        })
    return jsonify({
        "served_as": "snapshot",
        "fallback_reason": status,
        "source": "GenRank.com",
        "api_route": "GET /runs?language=ko&weeks=%d" % weeks,
        "week_start": snap["meta"].get("week_start"),
        "latest_completed": snap["meta"].get("week_start"),
        "methodology_version": snap["meta"].get("methodology_version"),
        "runs": [],
        "checked_at": datetime.now(KST).isoformat(timespec="seconds"),
    })


@app.get("/api/meta")
def api_meta():
    snap = load_snapshot()
    return jsonify({
        "source": "GenRank.com",
        "week_start": snap["meta"].get("week_start"),
        "methodology_version": snap["meta"].get("methodology_version"),
        "category_count": snap["meta"].get("category_count"),
        "active_question_count": snap["meta"].get("active_question_count"),
        "key_configured": key_configured(),
        "api_routes": snap["meta"].get("api_routes"),
    })


@app.errorhandler(404)
def not_found(_e):
    if request.path.startswith("/api/"):
        return jsonify({"error": "not found", "code": "NOT_FOUND"}), 404
    return Response("<!doctype html><meta charset='utf-8'><title>찾을 수 없어요</title><p style='font-family:sans-serif;padding:24px'><a href='/'>소개글 가위질</a> — 찾을 수 없는 페이지예요.</p>", status=404, mimetype="text/html; charset=utf-8")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
