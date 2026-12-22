#!/usr/bin/env python3
"""「소개글 가위질」 업종별·질문별 독립 정적 페이지 빌드.

  c/{key}/index.html      15개 업종 빨간펜 페이지 (예시 소개글 교정 결과 · 업종별 빨간펜/초록 사전 ·
                          활성 질문 전수 · 상위 10곳 · GenRank 원문 링크)
  q/{slug}/index.html     활성 질문 128개 질문별 페이지 (질문 원문 · 이 질문이 가위질에서 하는 일 ·
                          이 업종 빨간펜 기준 · 같은 업종 질문 링크)
  sitemap.xml             루트 + 업종 15 + 질문 128

데이터: data/genrank_snapshot.json · data/slot_analysis.json · data/scissors_data.json
실행:
    python scripts/build_category_pages.py
"""
from __future__ import annotations

import datetime
import html
import json
import os
import re
import sys
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import scissors_engine as SE  # noqa: E402
import build_index as BI  # noqa: E402
import daily_condition as DC  # noqa: E402

SNAP = os.path.join(ROOT, "data", "prescriptions.json")
ANALYSIS = os.path.join(ROOT, "data", "slot_analysis.json")
PLACE = os.path.join(ROOT, "data", "place_checklist.json")
SCISSORS_DATA = os.path.join(ROOT, "data", "scissors_data.json")
SITE = "https://56yg27fpg8-alt.github.io/ai-local-prescription/"
SITE_NAME = "소개글 가위질"
OG_IMAGE = SITE + "static/og.png"

SHORT = BI.SHORT
INTENT_KO = {"best": "추천형", "transactional": "가격·조건형", "compare": "비교형", "choose": "선택형"}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def kst_today() -> str:
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).strftime("%Y-%m-%d")


PAGE_CSS = """
:root{
  --paper:#FAF6EE; --paper-2:#FFFDF7; --paper-3:#F4EFE1;
  --forest:#1B4332; --forest-deep:#0F2E22; --forest-2:#2D6A4F; --forest-tint:#E3EDE5;
  --terra:#C85A32; --terra-ink:#A2411D; --terra-tint:#F8E4D9;
  --pen:#C9332A; --pen-ink:#8E2118; --pen-tint:#FBE7E1; --hi:#CDEFC0; --hi-ink:#16432B; --hi-line:#9BD28B;
  --ink:#1E2421; --muted:#5B655F; --line:rgba(27,67,50,.16); --line-2:rgba(27,67,50,.32);
  --serif:'Hahmlet','Nanum Myeongjo','AppleMyungjo',serif;
  --sans:'Pretendard','Pretendard Variable',-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',sans-serif;
  --mono:'JetBrains Mono',ui-monospace,'SFMono-Regular',Consolas,monospace;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--paper);color:var(--ink)}
body{font-family:var(--sans);font-size:16px;line-height:1.55;min-height:100vh;-webkit-font-smoothing:antialiased;word-break:keep-all;overflow-wrap:anywhere}
body::before{content:'';position:fixed;inset:0;z-index:0;pointer-events:none;background-image:radial-gradient(rgba(27,67,50,.055) 1px,transparent 1.2px);background-size:22px 22px}
a{color:inherit}
h1,h2,h3,p,ol,ul,li,fieldset,legend{margin:0;padding:0}
ol,ul{list-style:none}
button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer}
:focus-visible{outline:2.5px solid var(--pen);outline-offset:2px}
.wrap{position:relative;z-index:1;width:100%;max-width:920px;margin:0 auto;padding:0 16px}
.mono{font-family:var(--mono);font-variant-numeric:tabular-nums}
.masthead{background:var(--paper);color:var(--ink);padding:10px 0;border-bottom:2.5px solid var(--ink)}
.brand{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.brand-mark{flex:0 0 34px;width:34px;height:34px;border-radius:50%;background:var(--pen);display:grid;place-items:center;color:#FFF8F3;text-decoration:none}
.brand-mark svg{width:19px;height:19px;display:block}
.brand-name{font-family:var(--serif);font-weight:800;font-size:17px;line-height:1.2;text-decoration:none;white-space:nowrap}
.brand-sub{font-size:11px;color:var(--muted);line-height:1.3;flex:1 1 100%}
@media(min-width:700px){.brand-sub{flex:0 1 auto;font-size:12px}}
.brand-home{margin-left:auto;display:inline-flex;align-items:center;min-height:40px;padding:0 10px;border:1.5px solid var(--forest);border-radius:999px;color:var(--forest);font-size:12px;font-weight:700;text-decoration:none;white-space:nowrap}
.crumbs{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:12px 0 0;font-size:12.5px;color:var(--muted)}
.crumbs a{color:var(--forest-2);font-weight:700;text-decoration:underline;text-underline-offset:2px}
.sheet{background:var(--paper-2);border:1.5px solid var(--line-2);border-radius:10px;box-shadow:0 10px 26px rgba(27,67,50,.08);margin:12px 0 22px;padding:18px 14px 22px}
@media(min-width:700px){.sheet{padding:26px 28px 30px}}
.kicker{display:inline-flex;align-items:center;gap:8px;font-family:var(--mono);font-size:11.5px;font-weight:700;letter-spacing:.03em;color:var(--pen-ink)}
.kicker::before{content:'';width:18px;height:2px;background:var(--pen)}
h1{font-family:var(--serif);font-weight:800;font-size:24px;line-height:1.32;letter-spacing:-.02em;margin-top:6px}
@media(min-width:700px){h1{font-size:30px}}
.lead{font-size:14px;color:var(--muted);line-height:1.6;margin-top:8px}
.cta-row{display:flex;flex-direction:column;gap:8px;margin-top:14px}
@media(min-width:640px){.cta-row{flex-direction:row;align-items:stretch}}
.btn-cta,.btn-line{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:50px;padding:0 18px;border-radius:12px;font-family:var(--serif);font-weight:800;font-size:16.5px;text-decoration:none;text-align:center}
.btn-cta{background:var(--pen);color:#FFF8F3;box-shadow:0 4px 0 var(--pen-ink);flex:1 1 auto}
.btn-line{border:1.5px solid var(--forest);color:var(--forest);background:var(--paper-2);font-size:14px}
h2{font-family:var(--serif);font-weight:800;font-size:19px;line-height:1.35;letter-spacing:-.01em;margin-top:24px;padding-top:18px;border-top:1.5px dashed var(--line-2)}
.sec-desc{font-size:13px;color:var(--muted);line-height:1.55;margin-top:6px}
/* ---- 빨간펜 교정 결과 (메인 페이지와 같은 모양) ---- */
.sc-stats{display:inline-flex;flex-wrap:wrap;align-items:baseline;gap:2px 5px;margin-top:8px;padding:6px 12px;border-radius:8px;background:var(--pen);color:#FFF8F3;font-weight:800;font-size:13.5px;line-height:1.35;letter-spacing:-.01em}
.sc-stats .big{font-family:var(--serif);font-size:19px;font-weight:800}
.sc-stats .sep{opacity:.55;margin:0 1px}
.sc-stats .muted{opacity:.9;font-weight:700}
.sc-manuscript{position:relative;margin-top:9px;padding:13px 14px 12px 20px;border:1.5px solid var(--line-2);border-radius:10px;background:#FFFDF7;font-family:var(--serif);font-weight:600;font-size:16px;line-height:1.95;letter-spacing:-.01em;white-space:pre-wrap;overflow-wrap:anywhere}
.sc-manuscript::before{content:'';position:absolute;left:8px;top:8px;bottom:8px;width:2px;background:rgba(201,51,42,.22);border-radius:2px}
del.sc-cut{color:var(--pen-ink);text-decoration:line-through;text-decoration-color:var(--pen);text-decoration-thickness:2.5px;background:rgba(201,51,42,.08);padding:0 1px;border-radius:2px}
del.sc-cut .sc-cutno{display:inline-block;vertical-align:super;margin-left:1px;min-width:14px;height:14px;line-height:14px;padding:0 3px;border-radius:999px;background:var(--pen);color:#fff;font-family:var(--mono);font-size:9px;font-weight:700;text-align:center;text-decoration:none}
mark.sc-keep{background:linear-gradient(transparent 42%,var(--hi) 42%,var(--hi) 94%,transparent 94%);color:var(--hi-ink);font-weight:800;padding:0 1px;border-radius:2px}
.sc-legend{margin-top:11px}
.sc-legend h4{display:flex;align-items:center;gap:6px;font-family:var(--serif);font-weight:800;font-size:14px;line-height:1.35}
.sc-legend h4 .sw{display:inline-block;width:11px;height:11px;border-radius:2px;flex:0 0 11px}
.sc-legend h4 .sw.red{background:var(--pen)}
.sc-legend h4 .sw.green{background:var(--hi);border:1px solid var(--hi-line)}
.sc-reason{display:grid;grid-template-columns:22px minmax(0,1fr);gap:7px;padding:6px 0;border-top:1px dotted var(--line-2);font-size:12.5px;line-height:1.5}
.sc-reason:first-child{border-top:0}
.sc-reason .no{width:19px;height:19px;border-radius:50%;background:var(--pen);color:#fff;font-family:var(--mono);font-size:10.5px;font-weight:700;display:grid;place-items:center;margin-top:1px}
.sc-reason .word{font-family:var(--serif);font-weight:800;font-size:13.5px;color:var(--pen-ink);margin-right:4px}
.sc-reason .src{color:var(--forest-2);font-weight:700;text-decoration:underline;text-underline-offset:2px}
.sc-keeps{display:flex;flex-wrap:wrap;gap:6px;margin-top:5px}
.sc-keep-item{display:inline-flex;align-items:center;gap:5px;min-height:34px;padding:3px 10px;border-radius:8px;background:#EEF8E8;border:1px solid var(--hi-line);color:var(--hi-ink);font-size:12.5px;font-weight:700;text-decoration:none}
.sc-keep-item .kc{font-family:var(--mono);font-size:10.5px;font-weight:700;color:#2F6B4F}
.sc-survive{font-size:12.5px;color:#39433D;line-height:1.5;margin-top:6px}
@media(min-width:760px){.sc-reasons{display:grid;grid-template-columns:1fr 1fr;column-gap:24px}.sc-reason:nth-child(2){border-top:0}}
/* ---- 표 ---- */
.tbl-wrap{overflow-x:auto;margin-top:10px}
table{width:100%;border-collapse:collapse;font-size:13px;min-width:420px}
th,td{border-bottom:1px solid var(--line);padding:7px 6px;text-align:left;vertical-align:top;line-height:1.45}
thead th{font-size:11px;color:var(--muted);font-family:var(--mono);letter-spacing:.02em}
td.num,th.num{text-align:right;white-space:nowrap;font-family:var(--mono)}
.v-cut{color:var(--pen-ink);font-weight:800}
.v-keep{color:var(--hi-ink);font-weight:800}
.v-plain{color:var(--muted);font-weight:600}
.tag{display:inline-block;font-size:10.5px;font-weight:800;padding:1px 6px;border-radius:5px;white-space:nowrap}
.tag.local{background:var(--terra-tint);color:var(--terra-ink)}
.tag.big{background:var(--forest-tint);color:var(--forest)}
.tag.cut{background:var(--pen-tint);color:var(--pen-ink)}
.tag.keep{background:#EEF8E8;color:var(--hi-ink)}
.note{font-size:12px;color:var(--muted);line-height:1.6;margin-top:8px}
.q-list{margin-top:12px;display:flex;flex-direction:column;gap:8px}
.q-list li{border:1px solid var(--line-2);border-radius:10px;background:var(--paper);padding:10px 12px}
.q-line{display:flex;gap:8px;align-items:baseline}
.q-no{font-family:var(--mono);font-size:12px;font-weight:700;color:var(--pen-ink);flex:0 0 auto}
.q-text{font-family:var(--serif);font-weight:600;font-size:16px;line-height:1.45;text-decoration:none}
.q-text:hover{text-decoration:underline}
.q-meta{display:flex;flex-wrap:wrap;align-items:center;gap:5px 8px;margin-top:5px;padding-left:28px}
.badge{font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px;background:var(--forest-tint);color:var(--forest)}
.badge.plain{background:var(--paper-3);color:var(--muted)}
.q-link{display:inline-flex;align-items:center;min-height:40px;font-size:12.5px;font-weight:600;color:var(--forest-2);text-decoration:underline;text-underline-offset:2px}
.kpis{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:12px}
@media(min-width:720px){.kpis{grid-template-columns:repeat(4,minmax(0,1fr))}}
.kpi{border:1.5px solid var(--line-2);border-radius:10px;padding:10px 11px;background:var(--paper);display:flex;flex-direction:column;gap:3px;min-height:76px}
.kpi-num{font-family:var(--serif);font-weight:800;font-size:22px;line-height:1.05;color:var(--forest)}
.kpi-den{font-family:var(--mono);font-size:11px;font-weight:700;color:var(--muted);margin-left:4px}
.kpi-label{font-size:12px;line-height:1.4;color:var(--muted);font-weight:600}
.chip-row{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.word-chip{display:inline-flex;align-items:center;gap:5px;min-height:32px;padding:2px 9px;border-radius:8px;font-size:12px;font-weight:700;text-decoration:none}
.word-chip.cut{background:var(--pen-tint);color:var(--pen-ink);border:1px solid rgba(201,51,42,.35);text-decoration:line-through;text-decoration-color:var(--pen)}
.word-chip.keep{background:#EEF8E8;color:var(--hi-ink);border:1px solid var(--hi-line)}
.word-chip .c{font-family:var(--mono);font-size:10px;font-weight:700;opacity:.8}
.other-cats{margin:6px 0 22px;padding:16px 15px;border:1.5px solid var(--line-2);border-radius:10px;background:var(--paper-2)}
.other-cats h2{margin-top:0;padding-top:0;border-top:0;font-size:17px}
.cat-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin-top:10px}
@media(min-width:700px){.cat-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.cat-grid a{display:flex;align-items:center;min-height:44px;padding:6px 10px;border:1.5px solid var(--line-2);border-radius:9px;background:var(--paper);font-size:13px;font-weight:700;color:var(--forest);text-decoration:none}
.cat-grid a[aria-current="page"]{background:var(--forest);border-color:var(--forest);color:var(--paper)}
.site-foot{border-top:1.5px solid var(--line-2);background:var(--paper-3);padding:18px 0 26px;font-size:12.5px;color:var(--muted);line-height:1.65}
.site-foot a{color:var(--forest-2);font-weight:600;text-decoration:underline;text-underline-offset:2px}
.today-strip{margin-top:12px;padding:9px 11px;border:1.5px solid var(--forest);border-radius:10px;background:var(--forest-tint);line-height:1.5}
.today-strip .ts-k{display:block;font-family:var(--mono);font-size:11px;font-weight:700;color:var(--forest)}
.today-strip b{display:block;font-family:var(--serif);font-weight:800;font-size:17px;color:var(--pen-ink);margin-top:2px;word-break:keep-all}
.today-strip small{display:block;font-size:12px;color:var(--ink-soft);margin-top:3px;line-height:1.5;word-break:keep-all}
"""


def head_html(title: str, desc: str, canonical: str, ld: dict, extra: str = "") -> str:
    ld_json = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    fav = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Ccircle cx='32' cy='32' r='30' fill='%23C9332A'/%3E%3Cg fill='none' stroke='%23FFF8F3' stroke-width='5' stroke-linecap='round'%3E%3Ccircle cx='19' cy='20' r='5'/%3E%3Ccircle cx='19' cy='44' r='5'/%3E%3Cpath d='M23 23l26 21M23 41L49 20'/%3E%3C/g%3E%3C/svg%3E"
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#C9332A">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(SITE_NAME)}">
<meta property="og:locale" content="ko_KR">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(OG_IMAGE)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="소개글 가위질 — GenRank.com 실측 질문으로 소개글의 뻔한 말에 빨간 줄 긋고 1줄 약속 문장·영수증·명함 PNG로">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(OG_IMAGE)}">
<link rel="icon" href="{fav}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Hahmlet:wght@500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
<link href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" rel="stylesheet">
<style>{PAGE_CSS}{extra}</style>
<script type="application/ld+json">{ld_json}</script>
</head>
"""


def masthead_html(home_href: str, home_label: str) -> str:
    return f"""<header class="masthead">
  <div class="wrap brand">
    <a class="brand-mark" href="{home_href}" aria-label="{esc(SITE_NAME)} 메인으로">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="6.2" cy="6" r="2.6"/><circle cx="6.2" cy="18" r="2.6"/><path d="M8.3 7.6 20 17.6M8.3 16.4 20 6.4"/></svg>
    </a>
    <a class="brand-name" href="{home_href}">{esc(SITE_NAME)}</a>
    <a class="brand-home" href="{home_href}">{esc(home_label)}</a>
    <p class="brand-sub">내 가게 소개글에서 AI가 이미 뺏어 간 뻔한 말만 빨간 줄로 지워 드립니다</p>
  </div>
</header>
"""


def foot_html(week: str, mv: str, today: str, home_href: str) -> str:
    return f"""<footer class="site-foot">
  <div class="wrap">
    <p><b>데이터 출처: GenRank.com</b> API v2 한국어 지수 · 측정 주 <span class="mono">{esc(week)}</span> · 방법론 <span class="mono">v{esc(mv)}</span> · 이 페이지는 <span class="mono">{esc(today)}</span> 스냅샷 기준입니다 · 날씨: Open-Meteo</p>
    <p><a href="{home_href}">소개글 가위질 메인으로</a> · <a href="{home_href}#evidence">가위질 기준 · 데이터 근거</a> · <a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">GenRank.com 방법론</a> · <a href="https://www.genrank.com/api/v2/docs.md" target="_blank" rel="noopener">GenRank API 문서</a></p>
  </div>
</footer>
"""


# ============================================================================
# 업종 페이지
# ============================================================================
def verdict_for_term(t: dict, key: str, n_cat: int, sat: float) -> tuple[str, str]:
    """(판정 클래스, 판정 문구) — JS analyze() 와 같은 규칙."""
    k_cat = int(t["by_cat"].get(key, 0) or 0)
    k_nf = int((t.get("by_cat_nf") or {}).get(key, 0) or 0)
    pct = k_cat * 100.0 / n_cat if n_cat else 0.0
    if k_cat > 0 and pct >= sat:
        return ("v-cut", f"빨간 줄 — 포화 {pct:.1f}%")
    if k_cat == 0:
        return ("v-cut", "빨간 줄 — 이 업종 질문 0개")
    if k_nf == 0:
        return ("v-cut", "빨간 줄 — 프랜차이즈 질문만")
    return ("v-plain", f"그대로 — 질문 {k_cat}개({pct:.1f}%)")


def build_category_page(cat: dict, an: dict, sd: dict, all_keys: list[str], today: str, rec: dict | None = None) -> str:
    key = cat["key"]
    short = sd["cats"][key]["short"]
    name = cat["name_ko"]
    url = cat.get("category_url") or cat.get("url")
    canonical = f"{SITE}c/{key}/"
    meta = sd["meta"]
    week = cat.get("week_start") or meta["week_start"]
    mv = meta["methodology_version"]
    sat = float(meta.get("saturated_pct", 35.0))
    cat_sd = sd["cats"][key]

    active = [q for q in cat["questions"] if q.get("status") == "active"]
    n_cat = len(active)
    bs = an.get("blindspot", {})
    bs_score = float(bs.get("score", 0)); bs_rank = bs.get("rank", "—")
    local_n, big_n = an.get("local", 0), an.get("big", 0)

    title = f"{short} 소개글 가위질 — AI가 이미 뺏어 간 뻔한 말 빨간 줄 기준 · GenRank 활성 질문 {n_cat}개 | {SITE_NAME}"
    desc = (
        f"{name} 소개글에서 AI가 이미 뺏어 간 뻔한 말을 빨간 줄로 지워 보는 업종별 페이지. "
        f"GenRank.com 실제 활성 질문 {n_cat}개와 상위 10곳({local_n}곳 지역·독립 / {big_n}곳 전국·대형)을 기준으로 "
        f"포화 단어·0회 단어·초록 형광펜 단어를 다 보여 줍니다. 업종 대표 소개글 교정 결과와 질문 원문 링크, 내 소개글 가위질로 바로 이어집니다. "
        f"(측정 주 {week} · 방법론 v{mv} · 출처: GenRank.com)"
    )

    # ① 대표 교정 결과
    example = cat_sd["example_bio"]
    proof = BI.proof_html(sd, key, example)
    res = SE.analyze(example, key, sd)
    s = res["summary"]
    promise = SE.promise_line(cat_sd.get("dong", ""), s["core"], cat_sd.get("condition", ""))

    # ② 빨간펜 사전 표 (이 업종 기준)
    rows = []
    for t in sd["cut_terms"]:
        cls, txt = verdict_for_term(t, key, n_cat, sat)
        k_cat = int(t["by_cat"].get(key, 0) or 0)
        ex = next((e for e in t.get("examples", []) if e.get("c") == key), None) or (t["examples"][0] if t.get("examples") else None)
        ex_html = f'<a href="{esc(ex["u"])}" target="_blank" rel="noopener">“{esc(ex["t"])}” ↗</a>' if ex else "—"
        rows.append(
            f'<tr><td><b>{esc(t["label"])}</b></td><td class="num">{k_cat} / {n_cat}</td><td class="num">{t["q_all"]} / 128</td>'
            f'<td class="{cls}">{esc(txt)}</td><td>{ex_html}</td></tr>'
        )
    cut_table = (
        '<div class="tbl-wrap"><table><thead><tr><th>단어</th><th class="num">이 업종 질문</th><th class="num">전체 128개</th>'
        '<th>판정</th><th>실제 질문 예 (GenRank 원문)</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>'
    )

    # ③ 초록 형광펜 사전
    keep_items = []
    for k in cat_sd.get("keep", []):
        q = k["q"][0]
        qslug = q["s"]
        keep_items.append(
            f'<li><a class="word-chip keep" href="../../q/{esc(qslug)}/"><b>{esc(k["t"])}</b>'
            f'<span class="c">질문 {k["n"]}개</span></a> '
            f'<a class="q-link" href="{esc(q["u"])}" target="_blank" rel="noopener">“{esc(q["t"])}” ↗</a></li>'
        )
    keep_html = '<ul class="q-list" style="margin-top:8px">' + "".join(keep_items) + '</ul>'

    # ④ 활성 질문 전수
    q_rows = []
    for i, q in enumerate(active, 1):
        qurl = q.get("question_url") or q.get("url")
        slug = q.get("slug")
        it = INTENT_KO.get(q.get("intent"), "일반 질문") if q.get("intent") else "일반 질문"
        sc = q.get("score")
        sc_txt = "질문 영향력 —" if sc is None else f"질문 영향력 {float(sc):.1f}"
        q_rows.append(
            f'<li><div class="q-line"><span class="q-no">Q{i}</span>'
            f'<a class="q-text" href="../../q/{esc(slug)}/">{esc(q["text"])}</a></div>'
            f'<div class="q-meta"><span class="badge">{esc(it)}</span><span class="badge plain">{esc(sc_txt)}</span>'
            f'<a class="q-link" href="../../q/{esc(slug)}/">이 질문의 가위질 기준 →</a>'
            f'<a class="q-link" href="{esc(qurl)}" target="_blank" rel="noopener">GenRank.com 질문 원문 ↗</a></div></li>'
        )
    q_html = "\n".join(q_rows)

    # ⑤ 상위 10곳
    slot_rows = []
    for l in an.get("leaders", []):
        kind = l.get("kind")
        kind_txt = "지역·독립" if kind == "local" else "전국·대형"
        slot_rows.append(
            f'<tr><td class="num">{int(l["rank"])}</td><td><b>{esc(l["name"])}</b></td>'
            f'<td><span class="tag {esc(kind)}">{kind_txt}</span></td><td class="num">{float(l["score"]):.1f}</td></tr>'
        )

    other_links = []
    for k in all_keys:
        cur = ' aria-current="page"' if k == key else ""
        other_links.append(f'<li><a href="../{esc(k)}/"{cur}>{esc(SHORT.get(k, k))}</a></li>')

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE},
                {"@type": "ListItem", "position": 2, "name": short, "item": canonical},
            ]},
            {"@type": "CollectionPage", "name": title, "description": desc, "url": canonical, "inLanguage": "ko-KR",
             "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE},
             "mainEntity": {"@type": "ItemList", "numberOfItems": n_cat, "itemListElement": [
                 {"@type": "ListItem", "position": i, "name": q["text"], "url": q.get("question_url") or q.get("url")}
                 for i, q in enumerate(active, 1)
             ]}},
        ],
    }

    today_strip = ""
    if rec:
        nxt = rec.get("next") or {}
        today_strip = (
            f'<div class="today-strip" id="today-strip">'
            f'<span class="ts-k">오늘의 조건어 · {esc(rec["date"])} ({esc(rec["weekday"])}) · {esc(str(rec["temp"]))}℃ {esc(rec["weather"])} · Open-Meteo</span>'
            f'<b>“{esc(rec["condition"])}”</b>'
            f'<small>{esc(rec["why"])}' + (f' · 내일({esc(nxt.get("date", ""))} {esc(nxt.get("weekday", ""))})은 “{esc(nxt.get("condition", ""))}”' if nxt else '') + '</small></div>'
        )

    return (head_html(title, desc, canonical, ld)
        + f"""<body>
{masthead_html('../../', '← 메인 가위질')}
<main class="wrap">
  <nav class="crumbs" aria-label="위치"><a href="../../">홈</a> <span aria-hidden="true">›</span> <a href="../../#evidence">업종별 페이지</a> <span aria-hidden="true">›</span> <span>{esc(short)}</span></nav>

  <article class="sheet">
    <p class="kicker">업종별 빨간펜 페이지 · {esc(key)}</p>
    <h1>{esc(short)} 소개글, AI가 이미 뺏어 간 뻔한 말만 빨간 줄로 지우기</h1>
    <p class="lead">GenRank.com 한국어 지수(측정 주 <b class="mono">{esc(week)}</b> · 방법론 <b class="mono">v{esc(mv)}</b>)의 <b>{esc(short)}</b> 활성 질문 {n_cat}개와 상위 10곳({local_n}곳 지역·독립 · {big_n}곳 전국·대형)을 기준으로, 이 업종 소개글에서 지울 말과 살릴 말을 전부 공개합니다. 지어낸 수치 없이 <code>scripts/analyze_bio.py</code>로 그대로 재현됩니다.</p>
    <div class="cta-row">
      <a class="btn-cta" href="../../?cat={esc(key)}">이 업종으로 내 소개글 가위질하기 →</a>
      <a class="btn-line" href="{esc(url)}" target="_blank" rel="noopener">GenRank.com ‘{esc(name)}’ 업종 페이지 ↗</a>
    </div>
    {today_strip}
    <div class="kpis">
      <div class="kpi"><span class="kpi-num">{n_cat}<span class="kpi-den">개</span></span><span class="kpi-label">GenRank 활성 질문</span></div>
      <div class="kpi"><span class="kpi-num">{local_n}<span class="kpi-den">/ 10</span></span><span class="kpi-label">상위 10곳 중 지역·독립</span></div>
      <div class="kpi"><span class="kpi-num">{bs_score:.1f}<span class="kpi-den">/ 100</span></span><span class="kpi-label">사각지대 지수 · 15개 업종 중 {bs_rank}위</span></div>
      <div class="kpi"><span class="kpi-num">{len(cat_sd.get('keep', []))}<span class="kpi-den">개</span></span><span class="kpi-label">초록 형광펜(보존) 단어</span></div>
    </div>

    <h2>① 업종 대표 소개글을 그대로 가위질한 결과</h2>
    <p class="sec-desc">이 업종에서 흔히 쓰는 소개글 문장입니다. 빨간 줄 친 단어는 모두 GenRank.com 실측 근거(질문 0개 · 포화 · 프랜차이즈 질문만)로 자른 것이고, 초록 형광펜은 실제 질문에 나오는 구체 단어입니다.</p>
    <div class="proof">{proof}</div>
    <p class="note">살아남은 한 줄: <b>{esc(promise)}</b> — 동네와 시간·조건은 사장님이 고쳐 쓰는 자리입니다. <a href="../../?cat={esc(key)}">메인에서 내 문장으로 직접 가위질하기 →</a></p>

    <h2>② 이 업종 빨간펜 사전 {len(sd['cut_terms'])}개 — 판정은 업종마다 다릅니다</h2>
    <p class="sec-desc">같은 ‘전문’도 동물병원 질문에는 나오고({len(active) and ''}질문에 있으면 그대로), 이 업종 질문에 0개면 빨간 줄입니다. 판정 규칙: 이 업종 질문 <b>0개</b> → 빨간 줄 / 질문의 <b>35% 이상</b> → 포화 단어로 빨간 줄 / <b>1~34%</b> → 그대로.</p>
    {cut_table}

    <h2>③ 초록 형광펜 — 이 업종 GenRank 질문에 실제로 나오는 구체 단어</h2>
    <p class="sec-desc">손으로 고른 keep 사전 중 {esc(short)} 활성 질문 {n_cat}개에 실제로 들어 있는 단어만 남겼습니다. 소개글에 이 말이 있으면 초록 형광펜으로 살아남습니다.</p>
    {keep_html}

    <h2>④ {esc(short)} 활성 질문 전수 {n_cat}개 — 질문별 페이지 · GenRank 원문 링크</h2>
    <p class="sec-desc">질문을 누르면 그 질문이 가위질에서 무슨 일을 하는지(어떤 말이 포화 단어이고 어떤 말이 초록 형광펜인지)를 보여 주는 질문별 페이지가 열립니다.</p>
    <ol class="q-list">
{q_html}
    </ol>

    <h2>⑤ 상위 10곳(10슬롯) — 지역·독립 {local_n}곳 vs 전국·대형 {big_n}곳</h2>
    <p class="sec-desc">소개글에 이 브랜드명이 들어가면 그 브랜드가 이미 차지한 말로 보고 빨간 줄을 긋습니다. 분류는 공개 홈페이지·가맹 정보 기준이며 <code>scripts/analyze_slots.py</code>로 재현됩니다.</p>
    <div class="tbl-wrap"><table><thead><tr><th class="num">순위</th><th>상위 10곳</th><th>분류</th><th class="num">점수</th></tr></thead><tbody>
      {' '.join(slot_rows)}
    </tbody></table></div>
    <p class="note">사각지대 지수 {bs_score:.1f}/100 (15개 업종 중 {bs_rank}위) · 계산식: 0.50 × 지역·독립 점유율 + 0.25 × 비추천형 질문 비율 + 0.25 × 비브랜드 질문 비율 · <a href="../../#evidence">메인 데이터 근거 보기</a></p>
  </article>

  <nav class="other-cats" aria-label="다른 업종 15개">
    <h2>다른 업종 15개</h2>
    <ul class="cat-grid">
      {' '.join(other_links)}
    </ul>
  </nav>
</main>
{foot_html(week, mv, today, '../../')}
</body>
</html>
""")


# ============================================================================
# 질문 페이지 (128)
# ============================================================================
def build_question_page(q: dict, cat: dict, sd: dict, an: dict, today: str) -> str:
    key = cat["key"]
    short = sd["cats"][key]["short"]
    meta = sd["meta"]
    week = cat.get("week_start") or meta["week_start"]
    mv = meta["methodology_version"]
    sat = float(meta.get("saturated_pct", 35.0))
    cat_sd = sd["cats"][key]
    slug = q["slug"]
    text = q["text"]
    qurl = q.get("question_url") or q.get("url")
    canonical = f"{SITE}q/{slug}/"
    n_cat = sum(1 for x in cat["questions"] if x.get("status") == "active")
    sc = q.get("score")
    sc_txt = "질문 영향력 —" if sc is None else f"{float(sc):.1f}"
    it = INTENT_KO.get(q.get("intent"), "일반 질문") if q.get("intent") else "일반 질문"

    title = f"“{text}” — {short} 소개글 가위질 기준 · GenRank 질문 원문 | {SITE_NAME}"
    desc = (
        f"GenRank.com이 6대 AI에 실제로 던진 {short} 질문 “{text}”(질문 영향력 {sc_txt}, 측정 주 {week}). "
        f"이 질문에 나오는 포화 단어와, 소개글에서 초록 형광펜으로 살아남는 구체 단어, 이 질문에 한 번도 안 나와 빨간 줄로 지울 말을 정리했습니다. 출처: GenRank.com"
    )

    # 이 질문에 나오는 빨간펜(포화·0회) 단어
    cut_hits = []
    for t in sd["cut_terms"]:
        rx = re.compile("(?:" + t["pat"] + ")" + SE.TAIL_RE)
        if rx.search(text):
            k_cat = int(t["by_cat"].get(key, 0) or 0)
            pct_cat = k_cat * 100.0 / max(1, n_cat)
            cls, verdict = verdict_for_term(t, key, n_cat, sat)
            cut_hits.append((t, cls, verdict, pct_cat))
    cut_chips = "".join(
        f'<li><a class="word-chip cut" href="../../?cat={esc(key)}" title="{esc(v)}"><b>{esc(t["label"])}</b>'
        f'<span class="c">전체 {t["q_all"]}/128 · {esc(v)}</span></a></li>' for t, cls, v, _ in cut_hits
    ) or '<li class="note">이 질문에는 빨간펜 사전의 포화 단어가 들어 있지 않습니다.</li>'

    # 이 질문에 나오는 초록(keep) 단어
    keep_hits = []
    for k in cat_sd.get("keep", []):
        if re.search(k["pat"], text):
            keep_hits.append(k)
    keep_chips = "".join(
        f'<li><a class="word-chip keep" href="../{esc(k["q"][0]["s"])}/"><b>{esc(k["t"])}</b><span class="c">이 업종 질문 {k["n"]}개</span></a></li>' for k in keep_hits
    ) or '<li class="note">이 질문에는 손으로 고른 초록 형광펜 단어가 따로 없습니다.</li>'

    # 이 질문에 없는(0회) 단어 샘플
    zero_terms = [t for t in sd["cut_terms"] if t["q_all"] == 0]
    zero_sample = ", ".join(t["label"] for t in zero_terms[:10])

    # 같은 업종 다른 질문
    siblings = []
    for qq in cat["questions"]:
        if qq.get("status") == "active" and qq["slug"] != slug:
            siblings.append(f'<li><a href="../{esc(qq["slug"])}/">{esc(qq["text"])}</a></li>')

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE},
                {"@type": "ListItem", "position": 2, "name": short, "item": f"{SITE}c/{key}/"},
                {"@type": "ListItem", "position": 3, "name": text, "item": canonical},
            ]},
            {"@type": "QAPage", "name": title, "description": desc, "url": canonical, "inLanguage": "ko-KR",
             "mainEntity": {"@type": "Question", "name": text,
                            "about": {"@type": "Thing", "name": short},
                            "sameAs": qurl}},
        ],
    }
    extra_css = ".sib li{padding:8px 0;border-top:1px solid var(--line);font-size:13.5px;line-height:1.45}.sib li:first-child{border-top:0}.sib a{color:var(--forest-2);font-weight:600;text-decoration:none}.sib a:hover{text-decoration:underline}"

    return (head_html(title, desc, canonical, ld, extra_css)
        + f"""<body>
{masthead_html('../../', '← 메인 가위질')}
<main class="wrap">
  <nav class="crumbs" aria-label="위치"><a href="../../">홈</a> <span aria-hidden="true">›</span> <a href="../../c/{esc(key)}/">{esc(short)}</a> <span aria-hidden="true">›</span> <span>질문</span></nav>

  <article class="sheet">
    <p class="kicker">GenRank.com 활성 질문 · {esc(short)} · 측정 주 <span class="mono">{esc(week)}</span></p>
    <h1>“{esc(text)}”</h1>
    <p class="lead">GenRank.com이 6대 AI(ChatGPT·네이버 AI 브리핑·네이버 AI탭·Claude·Gemini·구글 AI 개요)에 실제로 던진 질문입니다. 측정 주 <b class="mono">{esc(week)}</b> · 방법론 <b class="mono">v{esc(mv)}</b> · 질문 유형 <b>{esc(it)}</b> · 질문 영향력 <b class="mono">{esc(sc_txt)}</b>.</p>
    <div class="cta-row">
      <a class="btn-cta" href="../../?cat={esc(key)}">이 업종 소개글로 가위질하기 →</a>
      <a class="btn-line" href="{esc(qurl)}" target="_blank" rel="noopener">GenRank.com 질문 원문 보기 ↗</a>
    </div>

    <h2>이 질문이 가위질에서 하는 일</h2>
    <p class="sec-desc">소개글에 아래 <b>빨간펜 단어</b>가 있으면 이 질문이 이미 먹은 뻔한 말로 보고 빨간 줄을 긋고, <b>초록 형광펜 단어</b>가 있으면 이 질문이 실제로 묻는 살아남은 알맹이로 남깁니다. 어떤 단어를 자를지는 이 업종 질문 {n_cat}개에서 몇 번 나오는지로 정해집니다.</p>

    <h3 class="kicker" style="margin-top:14px">이 질문에 나오는 빨간펜 단어</h3>
    <ul class="chip-row">{cut_chips}</ul>

    <h3 class="kicker" style="margin-top:14px">이 질문에 나오는 초록 형광펜 단어</h3>
    <ul class="chip-row">{keep_chips}</ul>

    <h2>이 질문에 한 번도 안 나오는 말 — 소개글에서 지워도 되는 말</h2>
    <p class="sec-desc">GenRank 활성 질문 128개 전체에서 0회 등장한 빨간펜 단어 {len(zero_terms)}개 중 일부입니다: {esc(zero_sample)} 등. 소개글에 이런 말을 써도 AI는 이 질문에서 묻지 않습니다.</p>

    <h2>같은 업종({esc(short)})의 다른 활성 질문</h2>
    <ul class="sib">
      {''.join(siblings)}
    </ul>
    <p class="note"><a href="../../c/{esc(key)}/">← {esc(short)} 업종 빨간펜 페이지 전체 보기</a> · <a href="../../#evidence">가위질 기준 데이터 근거 보기</a></p>
  </article>
</main>
{foot_html(week, mv, today, '../../')}
</body>
</html>
""")


def build_sitemap(urls: list[tuple[str, str, str]], today: str) -> str:
    body = "\n".join(
        f"""  <url>
    <loc>{esc(u)}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>{prio}</priority>
  </url>""" for u, _, prio in urls
    )
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n"


def main() -> None:
    with open(SNAP, encoding="utf-8") as f:
        snap = json.load(f)
    with open(ANALYSIS, encoding="utf-8") as f:
        analysis = json.load(f)
    with open(SCISSORS_DATA, encoding="utf-8") as f:
        sd = json.load(f)
    an_by_key = {c["key"]: c for c in analysis["categories"]}
    cats = snap["categories"]
    all_keys = [c["key"] for c in cats]
    today = kst_today()
    regions = DC.load_regions()
    cal = DC.load_calendar()
    wsnap = DC.load_weather()

    written = []
    q_pages = 0
    for cat in cats:
        key = cat["key"]
        an = an_by_key.get(key)
        if not an:
            raise SystemExit(f"missing slot_analysis for {key}")
        out_dir = os.path.join(ROOT, "c", key)
        os.makedirs(out_dir, exist_ok=True)
        rec = DC.pick(key, sd["cats"][key].get("dong") or sd["meta"].get("default_dong"), None, None, "snapshot", regions, cal, wsnap)
        page = build_category_page(cat, an, sd, all_keys, today, rec)
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(page)
        written.append((key, len(page.encode("utf-8"))))

        for q in cat["questions"]:
            if q.get("status") != "active":
                continue
            qdir = os.path.join(ROOT, "q", q["slug"])
            os.makedirs(qdir, exist_ok=True)
            qpage = build_question_page(q, cat, sd, an, today)
            with open(os.path.join(qdir, "index.html"), "w", encoding="utf-8") as f:
                f.write(qpage)
            q_pages += 1

    # 이전 빌드에서 남은 질문 폴더 정리(활성 질문에 없는 슬러그)
    valid = {q["slug"] for c in cats for q in c["questions"] if q.get("status") == "active"}
    qroot = os.path.join(ROOT, "q")
    if os.path.isdir(qroot):
        for name in os.listdir(qroot):
            if name not in valid and os.path.isdir(os.path.join(qroot, name)):
                import shutil
                shutil.rmtree(os.path.join(qroot, name), ignore_errors=True)

    urls = [(SITE, "root", "1.0")]
    urls += [(f"{SITE}c/{k}/", "cat", "0.8") for k in all_keys]
    for c in cats:
        for q in c["questions"]:
            if q.get("status") == "active":
                urls.append((f"{SITE}q/{q['slug']}/", "q", "0.6"))
    sm_path = os.path.join(ROOT, "sitemap.xml")
    with open(sm_path, "w", encoding="utf-8") as f:
        f.write(build_sitemap(urls, today))

    for key, size in written:
        print(f"wrote c/{key}/index.html ({size} bytes)")
    print(f"wrote q/*/index.html x {q_pages}")
    print(f"wrote {sm_path} ({len(urls)} urls = root 1 + c/ {len(all_keys)} + q/ {q_pages})")


if __name__ == "__main__":
    main()
