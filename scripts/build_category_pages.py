"""업종별 독립 정적 페이지 빌드 스크립트.

data/prescriptions.json(GenRank.com API v2 스냅샷)과 data/slot_analysis.json(150슬롯 실측)을 읽어
15개 업종 각각을 GitHub Pages에서 실제 HTTP 200으로 열리는 독립 주소
    c/{key}/index.html
로 생성하고, 루트 `/` + 15개 업종 페이지를 담은 sitemap.xml도 함께 갱신한다.

각 페이지에 들어가는 것:
  - 업종마다 다른 <title> · <meta description> · <link rel="canonical"> · OpenGraph · JSON-LD
  - 그 업종 상위 10곳(10슬롯)의 지역·독립 vs 전국·대형 요약과 분류표
  - 활성 질문 전수 + https://www.genrank.com/ko-kr/q/{slug} 원문 링크
  - 네이버 지도 실제 검색 링크(동네 입력 시 ‘동네 업종’으로 갱신)
  - "이 업종으로 처방받기 →" 버튼(../../?cat={key})

실행:
    python scripts/build_category_pages.py
"""

from __future__ import annotations

import datetime
import html
import json
import os
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SNAP = os.path.join(ROOT, "data", "prescriptions.json")
ANALYSIS = os.path.join(ROOT, "data", "slot_analysis.json")
PLACE = os.path.join(ROOT, "data", "place_checklist.json")
SITE = "https://56yg27fpg8-alt.github.io/ai-local-prescription/"
SITE_NAME = "오픈 5분 전 AI 사각지대 레이더"
OG_IMAGE = SITE + "static/og.png"

SHORT = {
    "places-cafes": "카페·베이커리",
    "places-dining": "식당",
    "places-study-cafes": "스터디카페·독서실",
    "services-education-art": "미술학원",
    "services-education-english": "영어학원",
    "services-beauty-hair": "미용실",
    "services-beauty-nails": "네일샵",
    "services-beauty-skincare": "에스테틱·피부관리샵",
    "services-fitness-gyms": "헬스장",
    "services-fitness-yoga": "요가·필라테스",
    "services-pets-vets": "동물병원",
    "services-pets-grooming": "반려동물 미용",
    "services-home-cleaning": "청소업체",
    "services-home-remodeling": "인테리어·리모델링",
    "services-events-photography": "사진 스튜디오",
}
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
:focus-visible{outline:2.5px solid var(--terra);outline-offset:2px}
.wrap{position:relative;z-index:1;width:100%;max-width:920px;margin:0 auto;padding:0 16px}
.mono{font-family:var(--mono);font-variant-numeric:tabular-nums}
.masthead{background:var(--forest);color:var(--paper);padding:12px 0;border-bottom:3px solid var(--forest-deep)}
.brand{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.brand-mark{flex:0 0 34px;width:34px;height:34px;border-radius:50%;background:var(--paper);display:grid;place-items:center;color:var(--forest);text-decoration:none}
.brand-mark svg{width:20px;height:20px;display:block}
.brand-name{font-family:var(--serif);font-weight:800;font-size:15px;line-height:1.2;text-decoration:none;white-space:nowrap;flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis}
.brand-home{margin-left:auto;display:inline-flex;align-items:center;min-height:40px;padding:0 10px;border:1.5px solid rgba(250,246,238,.5);border-radius:999px;color:var(--paper);font-size:12px;font-weight:700;text-decoration:none;white-space:nowrap}
@media(min-width:700px){.brand{gap:12px}.brand-mark{flex:0 0 40px;width:40px;height:40px}.brand-name{font-size:19px}.brand-home{min-height:44px;padding:0 12px;font-size:13px}}
.crumbs{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:12px 0 0;font-size:13px;color:var(--muted)}
.crumbs a{color:var(--forest-2);font-weight:700;text-decoration:underline;text-underline-offset:2px}
.sheet{background:var(--paper-2);border:1.5px solid var(--line-2);border-radius:10px;box-shadow:0 10px 26px rgba(27,67,50,.08);margin:12px 0 22px;padding:18px 15px 22px}
@media(min-width:700px){.sheet{padding:26px 28px 30px}}
.kicker{display:inline-flex;align-items:center;gap:8px;font-family:var(--mono);font-size:12px;font-weight:700;letter-spacing:.03em;color:var(--terra-ink)}
.kicker::before{content:'';width:18px;height:2px;background:var(--terra)}
h1{font-family:var(--serif);font-weight:800;font-size:25px;line-height:1.32;letter-spacing:-.02em;margin-top:6px}
@media(min-width:700px){h1{font-size:32px}}
.lead{font-size:14.5px;color:var(--muted);line-height:1.6;margin-top:8px}
.cta-row{display:flex;flex-direction:column;gap:8px;margin-top:14px}
@media(min-width:640px){.cta-row{flex-direction:row;align-items:stretch}}
.btn-cta,.btn-line{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:52px;padding:0 18px;border-radius:12px;font-family:var(--serif);font-weight:800;font-size:17px;text-decoration:none;text-align:center}
.btn-cta{background:var(--forest);color:var(--paper);box-shadow:0 4px 0 var(--forest-deep);flex:1 1 auto}
.btn-line{border:1.5px solid var(--forest);color:var(--forest);background:var(--paper-2);font-size:14.5px}
h2{font-family:var(--serif);font-weight:800;font-size:20px;line-height:1.35;letter-spacing:-.01em;margin-top:24px;padding-top:18px;border-top:1.5px dashed var(--line-2)}
.sec-desc{font-size:13px;color:var(--muted);line-height:1.55;margin-top:6px}
.kpis{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:12px}
@media(min-width:720px){.kpis{grid-template-columns:repeat(4,minmax(0,1fr))}}
.kpi{border:1.5px solid var(--line-2);border-radius:10px;padding:10px 11px;background:var(--paper);display:flex;flex-direction:column;gap:3px;min-height:80px}
.kpi.local{border-color:var(--terra);background:var(--terra-tint)}
.kpi-num{font-family:var(--serif);font-weight:800;font-size:24px;line-height:1.05;color:var(--forest)}
.kpi.local .kpi-num{color:var(--terra-ink)}
.kpi-den{font-family:var(--mono);font-size:11px;font-weight:700;color:var(--muted);margin-left:4px}
.kpi-label{font-size:12px;line-height:1.4;color:var(--muted);font-weight:600}
.bar{display:flex;height:18px;border-radius:4px;overflow:hidden;background:var(--paper-3);margin-top:10px;border:1px solid var(--line)}
.bar i{display:block;height:100%}
.bar .local{background:var(--terra)}
.bar .big{background:#BFD2C5}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;margin-top:6px;font-size:12px;color:var(--muted)}
.swatch{display:inline-block;width:10px;height:10px;border-radius:2px;vertical-align:-1px;margin-right:4px}
.swatch.local{background:var(--terra)}.swatch.big{background:#BFD2C5}
.tbl-wrap{overflow-x:auto;margin-top:10px}
table{width:100%;border-collapse:collapse;font-size:13px;min-width:420px}
th,td{border-bottom:1px solid var(--line);padding:7px 6px;text-align:left;vertical-align:top}
thead th{font-size:11px;color:var(--muted);font-family:var(--mono);letter-spacing:.02em}
td.num,th.num{text-align:right;white-space:nowrap}
.tag{display:inline-block;font-size:10.5px;font-weight:800;padding:1px 6px;border-radius:5px;white-space:nowrap}
.tag.local{background:var(--terra-tint);color:var(--terra-ink)}
.tag.big{background:var(--forest-tint);color:var(--forest)}
.note{font-size:12px;color:var(--muted);line-height:1.6;margin-top:8px}
.filter-bar{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:10px}
.filter-bar label{font-size:13px;font-weight:700;color:var(--forest)}
.filter-bar input{flex:1 1 180px;min-height:44px;border:1.5px solid var(--line-2);border-radius:10px;background:#fff;padding:0 12px;font:inherit;font-size:16px;color:var(--ink)}
.filter-bar input::placeholder{color:#6B746E}
.filter-bar button{min-height:44px;padding:0 14px;border-radius:10px;border:1.5px solid var(--forest);color:var(--forest);font-weight:700;font-size:13.5px;background:var(--paper-2)}
.filter-count{font-family:var(--mono);font-size:12px;font-weight:700;color:var(--forest)}
.empty-state{margin-top:12px;padding:16px 14px;border:1.5px dashed var(--terra);border-radius:10px;background:var(--terra-tint);color:var(--terra-ink);font-size:14px;line-height:1.55}
.empty-state b{display:block;font-family:var(--serif);font-size:16px;color:var(--ink);margin-bottom:3px}
.empty-state button{margin-top:8px;min-height:44px;padding:0 14px;border-radius:10px;background:var(--forest);color:var(--paper);font-weight:700;font-size:13.5px}
.q-list{margin-top:12px;display:flex;flex-direction:column;gap:8px}
.q-list li{border:1px solid var(--line-2);border-radius:10px;background:var(--paper);padding:10px 12px}
.q-line{display:flex;gap:8px;align-items:baseline}
.q-no{font-family:var(--mono);font-size:12px;font-weight:700;color:var(--terra-ink);flex:0 0 auto}
.q-text{font-family:var(--serif);font-weight:600;font-size:16px;line-height:1.45}
.q-meta{display:flex;flex-wrap:wrap;align-items:center;gap:5px 8px;margin-top:5px;padding-left:28px}
.badge{font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px;background:var(--forest-tint);color:var(--forest)}
.badge.terra{background:var(--terra-tint);color:var(--terra-ink)}
.badge.plain{background:var(--paper-3);color:var(--muted)}
.q-link{display:inline-flex;align-items:center;min-height:44px;font-size:12.5px;font-weight:600;color:var(--forest-2);text-decoration:underline;text-underline-offset:2px}
.map-box{margin-top:12px;border:1.5px solid var(--forest);border-radius:12px;background:var(--forest-tint);padding:13px}
.map-box p{font-size:13.5px;color:var(--ink);line-height:1.55}
.map-box input{width:100%;min-height:46px;margin-top:8px;border:1.5px solid var(--line-2);border-radius:10px;background:#fff;padding:0 12px;font:inherit;font-size:16px;color:var(--ink)}
.map-link{display:flex;align-items:center;justify-content:center;gap:8px;min-height:50px;margin-top:9px;padding:8px 14px;border-radius:11px;background:var(--forest);color:var(--paper);font-weight:800;font-size:14.5px;text-decoration:none;text-align:center}
.map-url{margin-top:6px;font-family:var(--mono);font-size:11px;color:var(--muted);overflow-wrap:anywhere}
.other-cats{margin:6px 0 22px;padding:16px 15px;border:1.5px solid var(--line-2);border-radius:10px;background:var(--paper-2)}
.other-cats h2{margin-top:0;padding-top:0;border-top:0;font-size:17px}
.cat-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin-top:10px}
@media(min-width:700px){.cat-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.cat-grid a{display:flex;align-items:center;min-height:44px;padding:6px 10px;border:1.5px solid var(--line-2);border-radius:9px;background:var(--paper);font-size:13px;font-weight:700;color:var(--forest);text-decoration:none}
.cat-grid a[aria-current="page"]{background:var(--forest);border-color:var(--forest);color:var(--paper)}
.site-foot{border-top:1.5px solid var(--line-2);background:var(--paper-3);padding:18px 0 26px;font-size:12.5px;color:var(--muted);line-height:1.65}
.site-foot a{color:var(--forest-2);font-weight:600;text-decoration:underline;text-underline-offset:2px}
@media(prefers-reduced-motion:reduce){*{animation-duration:.001ms!important;transition-duration:.001ms!important}}
.ob-banner{margin:10px 0 0;padding:9px 12px;border-radius:10px;background:var(--terra);color:#FFF8F2;font-size:12.5px;line-height:1.45;display:flex;flex-wrap:wrap;align-items:center;gap:3px 8px}
.ob-banner .ob-when{font-family:var(--mono);font-size:10.5px;font-weight:700;background:rgba(250,246,238,.22);padding:2px 8px;border-radius:999px;white-space:nowrap}
.ob-banner b{font-weight:800}
.bs-box{margin-top:12px;border:1.5px solid var(--forest);border-radius:12px;background:var(--forest-tint);padding:12px 13px}
.bs-box.hard{border-color:var(--terra);background:var(--terra-tint)}
.bs-box .bs-k{display:block;font-family:var(--mono);font-size:10.5px;font-weight:700;color:var(--forest);letter-spacing:.02em}
.bs-box.hard .bs-k{color:var(--terra-ink)}
.bs-box .bs-line{display:flex;flex-wrap:wrap;align-items:flex-end;gap:4px 12px;margin-top:3px}
.bs-box .bs-score{font-family:var(--serif);font-weight:800;font-size:34px;line-height:1;color:var(--forest)}
.bs-box .bs-score small{font-family:var(--mono);font-size:11px;color:var(--muted);margin-left:2px}
.bs-box .bs-rank{font-size:12.5px;font-weight:700;padding-bottom:3px}
.bs-box .bs-rank b{color:var(--terra-ink)}
.bs-box .bs-desc{font-size:12px;color:var(--muted);line-height:1.55;margin-top:6px}
.bs-box .bs-desc a{color:var(--forest-2);font-weight:700;text-decoration:underline;text-underline-offset:2px}
.mt-box{margin-top:10px;border:1.5px dashed var(--line-2);border-radius:12px;background:var(--paper-3);padding:11px 12px}
.mt-box .mt-rate{font-size:13px;line-height:1.5}
.mt-box .mt-rate b{font-family:var(--serif);font-size:21px;color:var(--forest)}
.mt-rows{margin-top:7px;display:flex;flex-direction:column;gap:3px}
.mt-row{display:grid;grid-template-columns:86px minmax(0,1fr) 40px;align-items:center;gap:6px;font-size:11px}
.mt-row .k{font-weight:700;white-space:nowrap}
.mt-row .bar{display:block;height:7px;border-radius:3px;background:rgba(27,67,50,.12);overflow:hidden;margin:0;border:0}
.mt-row .bar i{display:block;height:100%;background:var(--forest-2)}
.mt-row.zero .k{color:var(--muted)}
.mt-row .num{font-family:var(--mono);font-size:10px;color:var(--muted);text-align:right}
.mt-box .mt-note{font-size:12px;line-height:1.55;margin-top:7px}
.mt-box .mt-note b{color:var(--terra-ink)}
.mt-box .mt-sub{font-size:11.5px;color:var(--muted);line-height:1.5;margin-top:4px}
.mt-box .mt-slot{font-size:11.5px;line-height:1.5;margin-top:4px}
.mt-box .mt-slot b{font-family:var(--mono);color:var(--forest)}
"""

MAP_SCRIPT = """
<script>
(function(){
  var inp=document.getElementById('map-dong');
  var link=document.getElementById('map-link');
  var label=document.getElementById('map-link-label');
  var urlEl=document.getElementById('map-url');
  if(!inp||!link) return;
  var base=link.getAttribute('data-base');
  function apply(){
    var d=(inp.value||'').trim();
    var kw=d?d+' '+base:base;
    var href='https://map.naver.com/p/search/'+encodeURIComponent(kw);
    link.href=href;
    if(label) label.textContent="네이버 지도에서 ‘"+kw+"’ 실제 검색 결과 확인 ↗";
    if(urlEl) urlEl.textContent='map.naver.com/p/search/'+kw;
  }
  inp.addEventListener('input',apply);
  apply();
})();
</script>
"""

FILTER_SCRIPT = """
<script>
(function(){
  var inp=document.getElementById('q-filter');
  var reset=document.getElementById('q-filter-reset');
  var empty=document.getElementById('q-empty');
  var emptyBtn=document.getElementById('q-empty-reset');
  var count=document.getElementById('q-filter-count');
  var items=Array.prototype.slice.call(document.querySelectorAll('#q-list > li'));
  if(!inp||!items.length) return;
  function apply(){
    var q=(inp.value||'').trim().toLowerCase();
    var shown=0;
    items.forEach(function(li){
      var text=(li.textContent||'').toLowerCase();
      var ok=!q||text.indexOf(q)>=0;
      li.hidden=!ok;
      if(ok) shown++;
    });
    if(count) count.textContent=shown+' / '+items.length+'개 질문';
    if(empty) empty.hidden=shown>0;
  }
  inp.addEventListener('input',apply);
  function clear(){inp.value='';apply();inp.focus();}
  if(reset) reset.addEventListener('click',clear);
  if(emptyBtn) emptyBtn.addEventListener('click',clear);
  apply();
})();
</script>
"""


def _band_label(score: float) -> str:
    if score >= 50:
        return "빈틈 넓음 · 먼저 선점"
    if score >= 35:
        return "중간 · 좁은 틈새부터"
    return "치열 · 세부 조건으로"


def intent_badges(intent: str | None) -> str:
    if not intent:
        return '<span class="badge plain">유형 미지정</span>'
    return f'<span class="badge{" terra" if intent == "transactional" else ""}">{esc(INTENT_KO.get(intent, intent))}</span>'


def build_category_page(cat: dict, an: dict, snap_meta: dict, all_keys: list[str], today: str, place: dict | None = None, analysis: dict | None = None) -> str:
    key = cat["key"]
    name = cat["name_ko"]
    short = SHORT.get(key, name)
    url = cat.get("category_url") or cat.get("url") or f"https://www.genrank.com/ko-kr/c/{key}"
    canonical = f"{SITE}c/{key}/"
    week = cat.get("week_start") or snap_meta.get("week_start")
    mv = snap_meta.get("methodology_version")

    active_qs = [q for q in cat["questions"] if q.get("status") == "active"]
    retired_n = len(cat["questions"]) - len(active_qs)
    local_n = an["local"]
    big_n = an["big"]
    slots = an["slots"]
    local_pct = an["local_pct"]
    big_pct = an["big_pct"]
    ic = an.get("intent", {})
    other_n = ic.get("compare", 0) + ic.get("choose", 0)

    bs = an.get("blindspot", {})
    pm = an.get("place_match", {})
    bs_score = float(bs.get("score", 0))
    bs_rank = bs.get("rank", "—")
    title = f"{name} AI 사각지대 지수 {bs_score:.1f}점 ({bs_rank}위) — 활성 질문 {len(active_qs)}개 · 상위 10곳 중 지역·독립 {local_n}곳 | {SITE_NAME}"
    desc = (
        f"{name} 업종 사각지대 지수(Blind-Spot Score) {bs_score:.1f}/100, 15개 업종 중 {bs_rank}위. "
        f"GenRank.com이 6대 AI에 실제로 측정한 활성 질문 {len(active_qs)}개와 상위 10곳(지역·독립 {local_n}곳·전국·대형 {big_n}곳), "
        f"플레이스 필수 항목 매칭률 {float(pm.get('match_rate', 0)):.1f}%를 한 페이지에 정리했습니다. "
        f"질문 원문 링크, 네이버 지도 실제 검색, 복사해서 쓰는 홍보 문구로 바로 이어집니다. (측정 주 {week} · 방법론 v{mv} · 출처: GenRank.com)"
    )
    og_title = f"{name} AI 사각지대 지수 {bs_score:.1f}점 — 활성 질문 {len(active_qs)}개와 상위 10곳 실측 | {SITE_NAME}"

    # ---- 10슬롯 표 (slot_analysis.json의 kind 사용) ----
    slot_rows = []
    for l in an.get("leaders", []):
        kind = l.get("kind")
        kind_txt = "지역·독립" if kind == "local" else "전국·대형"
        slot_rows.append(
            f'<tr><td class="num mono">{int(l["rank"])}</td>'
            f'<td><b>{esc(l["name"])}</b></td>'
            f'<td><span class="tag {esc(kind)}">{kind_txt}</span></td>'
            f'<td class="num mono">{float(l["score"]):.1f}</td></tr>'
        )
    slot_rows_html = "\n            ".join(slot_rows)
    evidence = (an.get("evidence") or "")
    evidence_html = (
        f'<p class="note"><b>분류 근거:</b> {esc(evidence)} 공개 홈페이지·가맹(정보공개서) 정보 기준 수동 태깅이며, '
        f'전체 분류는 <code>scripts/analyze_slots.py</code>에 공개되어 있습니다.</p>'
        if evidence else
        '<p class="note">분류 기준: 공개 홈페이지·가맹(정보공개서) 정보를 확인해 단일·소수 매장은 ‘지역·독립’, 프랜차이즈 가맹·다점포·대형 플랫폼은 ‘전국·대형’으로 태깅했습니다.</p>'
    )

    # ---- 활성 질문 전수 ----
    q_rows = []
    for i, q in enumerate(active_qs, 1):
        qurl = q.get("question_url") or q.get("url") or f"https://www.genrank.com/ko-kr/q/{q['slug']}"
        score = q.get("score")
        score_txt = "질문 영향력 —" if score is None else f"질문 영향력 {float(score):.1f}"
        q_rows.append(
            f'<li><div class="q-line"><span class="q-no">Q{i}</span><p class="q-text">{esc(q["text"])}</p></div>'
            f'<div class="q-meta">{intent_badges(q.get("intent"))}'
            f'<span class="badge plain">{esc(score_txt)}</span>'
            f'<a class="q-link" href="{esc(qurl)}" target="_blank" rel="noopener">GenRank.com 질문 원문 보기 ↗</a></div></li>'
        )
    q_rows_html = "\n          ".join(q_rows)
    retired_note = (
        f' 활성 질문 {len(active_qs)}개 외에 은퇴 질문 {retired_n}개는 스냅샷에만 보존되어 있습니다.'
        if retired_n else ""
    )

    # ---- 네이버 지도 실제 검색 링크 ----
    map_base = short
    map_url = f"https://map.naver.com/p/search/{quote(map_base)}"

    # ---- 다른 업종 15개 내부 링크 ----
    other_links = []
    for k in all_keys:
        current = ' aria-current="page"' if k == key else ""
        other_links.append(f'<li><a href="../{esc(k)}/"{current}>{esc(SHORT.get(k, k))}</a></li>')
    other_links_html = "\n        ".join(other_links)

    # ---- JSON-LD ----
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE},
                    {"@type": "ListItem", "position": 2, "name": name, "item": canonical},
                ],
            },
            {
                "@type": "CollectionPage",
                "name": title,
                "description": desc,
                "url": canonical,
                "inLanguage": "ko-KR",
                "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE},
                "mainEntity": {
                    "@type": "ItemList",
                    "numberOfItems": len(active_qs),
                    "itemListElement": [
                        {
                            "@type": "ListItem",
                            "position": i,
                            "name": q["text"],
                            "url": q.get("question_url") or q.get("url"),
                        }
                        for i, q in enumerate(active_qs, 1)
                    ],
                },
            },
        ],
    }
    ld_json = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")

    # ---- 사각지대 지수 박스 ----
    bs_cls = "bs-box hard" if bs_score < 35 else "bs-box"
    bs_html = (
        f'<div class="{bs_cls}">'
        f'<span class="bs-k">사각지대 지수 · Blind-Spot Score</span>'
        f'<div class="bs-line"><span class="bs-score">{bs_score:.1f}<small>/ 100</small></span>'
        f'<span class="bs-rank">15개 업종 중 <b>{bs_rank}위</b> · {esc(_band_label(bs_score))}</span></div>'
        f'<p class="bs-desc">계산식: 0.50 × 지역·독립 점유율 + 0.25 × 비추천형 질문 비율 + 0.25 × 비브랜드 질문 비율. '
        f'<a href="../../#blindspot">15개 업종 전체 순위 보기 →</a> · <a href="{esc(url)}" target="_blank" rel="noopener">GenRank.com ‘{esc(name)}’ 원문 ↗</a></p>'
        f'</div>'
    )

    # ---- 플레이스 필수 항목 매칭률 박스 ----
    labels = {f["id"]: f["label"] for f in (place or {}).get("fields", [])}
    ex = ((place or {}).get("categories") or {}).get(key, {})
    mt_rows = []
    for fid in labels:
        n = pm.get("field_hits", {}).get(fid, 0)
        p = pm.get("field_hits_pct", {}).get(fid, 0.0)
        mt_rows.append(
            f'<div class="mt-row{" zero" if n == 0 else ""}"><span class="k">{esc(labels[fid])}</span>'
            f'<span class="bar"><i style="width:{p:.1f}%"></i></span><span class="num">{n}/{len(active_qs)}</span></div>'
        )
    blind = " · ".join(f"<b>{esc(labels.get(fid, fid))}</b>" for fid in pm.get("blind_fields", [])) or "없음"
    slots = (place or {}).get("post_slots") or []
    best = next((x for x in slots if x["id"] == pm.get("best_slot")), slots[0] if slots else None)
    best_txt = ""
    if best:
        best_txt = (f' · 이 업종 먼저: <b>{esc(best["day"])} {esc(best["time"])}</b> '
                    + (f'(시간 단서 질문 {pm.get("time_cues", 0)}개)' if pm.get("time_cues", 0) > 0 else "(시간 단서 질문 0개)"))
    mt_html = (
        f'<div class="mt-box">'
        f'<p class="mt-rate">AI 사각지대 질문 × 플레이스 필수 항목 매칭률 <b>{float(pm.get("match_rate", 0)):.1f}%</b> — 활성 질문 {len(active_qs)}개 중 {pm.get("matched_questions", 0)}개가 플레이스 필수 항목으로 바로 답할 수 있는 질문입니다.</p>'
        f'<div class="mt-rows">{"".join(mt_rows)}</div>'
        f'<p class="mt-note">AI 질문이 직접 묻지 않는 항목: {blind} — 질문이 없어도 플레이스에 먼저 채워 두면 AI 답변의 ‘동네 이름’ 단서가 됩니다.</p>'
        f'<p class="mt-sub">작성 예시 — 소개글: “{esc(ex.get("intro_example", ""))}” · 영업시간: {esc(ex.get("hours_example", ""))} · 예약: {esc(ex.get("booking_example", ""))}</p>'
        f'<p class="mt-slot">추천 게시 슬롯: <b>월 09:00</b> 오픈 5분 전 · <b>목 19:00</b> 주말 검색 전{best_txt}</p>'
        f'</div>'
    )

    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#1B4332">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(SITE_NAME)}">
<meta property="og:locale" content="ko_KR">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(OG_IMAGE)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(name)} AI 추천 질문과 상위 10곳 실측 — {esc(SITE_NAME)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(og_title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(OG_IMAGE)}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%231B4332'/%3E%3Ccircle cx='32' cy='32' r='21' fill='%23FAF6EE'/%3E%3Cpath d='M32 17v30M17 32h30' stroke='%231B4332' stroke-width='7' stroke-linecap='round'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Hahmlet:wght@500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
<link href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" rel="stylesheet">
<style>{PAGE_CSS}</style>
<script type="application/ld+json">{ld_json}</script>
</head>
<body>
<header class="masthead">
  <div class="wrap brand">
    <a class="brand-mark" href="../../" aria-label="{esc(SITE_NAME)} 메인으로">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M12 4v16M4 12h16"/></svg>
    </a>
    <a class="brand-name" href="../../">{esc(SITE_NAME)}</a>
    <a class="brand-home" href="../../">← 메인 레이더</a>
  </div>
</header>

<main class="wrap">
  <div class="ob-banner" role="note">
    <span class="ob-when">언제 여나요?</span>
    <b>매주 월요일 오전 9시 오픈 전 5분</b>
    <span>— 네이버 플레이스·인스타 문구 올리기 직전에 여는 15개 업종 빈 질문 틈새 레이더</span>
  </div>
  <nav class="crumbs" aria-label="위치"><a href="../../">홈</a> <span aria-hidden="true">›</span> <a href="../../#data-index">업종별 페이지</a> <span aria-hidden="true">›</span> <span>{esc(name)}</span></nav>

  <article class="sheet">
    <p class="kicker">업종별 독립 페이지 · {esc(key)}</p>
    <h1>{esc(name)} — AI 사각지대 지수 {bs_score:.1f}점 · 활성 질문 {len(active_qs)}개</h1>
    <p class="lead">GenRank.com 한국어 지수(측정 주 <b class="mono">{esc(week)}</b> · 방법론 <b class="mono">v{esc(mv)}</b>)에서 <b>{esc(name)}</b> 업종의 활성 질문 {len(active_qs)}개와 상위 10곳(10슬롯)을 전수 정리했습니다. 질문 원문은 GenRank.com으로, 동네 경쟁 환경은 네이버 지도 실제 검색으로 바로 이어집니다.</p>
    <div class="cta-row">
      <a class="btn-cta" href="../../?cat={esc(key)}">이 업종으로 사각지대 레이더 켜기 →</a>
      <a class="btn-line" href="{esc(url)}" target="_blank" rel="noopener">GenRank.com ‘{esc(name)}’ 업종 페이지 ↗</a>
    </div>
    {bs_html}
    {mt_html}

    <section aria-labelledby="slots-h">
      <h2 id="slots-h">① 상위 10곳 슬롯 요약 — 지역·독립 {local_n}곳 vs 전국·대형 {big_n}곳</h2>
      <p class="sec-desc">상위 10곳의 공개 홈페이지·가맹 정보를 기준으로 분류한 실제 집계입니다. 지어낸 수치 없이 <code>scripts/analyze_slots.py</code>로 재현됩니다.</p>
      <div class="kpis">
        <div class="kpi local"><span class="kpi-num">{local_n}<span class="kpi-den">/ {slots}</span></span><span class="kpi-label">지역·독립 가게 ({local_pct}%)</span></div>
        <div class="kpi"><span class="kpi-num">{big_n}<span class="kpi-den">/ {slots}</span></span><span class="kpi-label">전국·대형 ({big_pct}%)</span></div>
        <div class="kpi"><span class="kpi-num">{len(active_qs)}<span class="kpi-den">개</span></span><span class="kpi-label">활성 질문 (질문 영향력 평균 {an.get("avg_score", "—")})</span></div>
        <div class="kpi"><span class="kpi-num">{ic.get("best", 0)}<span class="kpi-den">/ {len(active_qs)}</span></span><span class="kpi-label">추천형 질문 · 가격·조건형 {ic.get("transactional", 0)} · 비교·선택형 {other_n} · 미지정 {ic.get("unset", 0)}</span></div>
      </div>
      <div class="bar" role="img" aria-label="{esc(name)} 상위 10곳 중 지역·독립 {local_n}곳, 전국·대형 {big_n}곳">
        <i class="local" style="width:{local_pct}%"></i><i class="big" style="width:{big_pct}%"></i>
      </div>
      <div class="legend"><span><span class="swatch local"></span>지역·독립 {local_n}곳</span><span><span class="swatch big"></span>전국·대형 {big_n}곳</span></div>
      <div class="tbl-wrap">
        <table>
          <thead><tr><th class="num" scope="col">순위</th><th scope="col">상위 10곳 이름</th><th scope="col">분류</th><th class="num" scope="col">점수</th></tr></thead>
          <tbody>
            {slot_rows_html}
          </tbody>
        </table>
      </div>
      {evidence_html}
    </section>

    <section aria-labelledby="qs-h">
      <h2 id="qs-h">② 활성 질문 전수 {len(active_qs)}개 — GenRank.com 원문 링크</h2>
      <p class="sec-desc">GenRank.com이 6대 AI에 실제로 던진 질문 원문입니다. 질문마다 유형·영향력 점수와 <b>GenRank.com 질문 원문 페이지</b> 링크가 붙어 있습니다.{esc(retired_note)}</p>
      <div class="filter-bar">
        <label for="q-filter">질문 검색</label>
        <input id="q-filter" type="search" placeholder="예: 가성비, 예약, 주차" autocomplete="off">
        <button id="q-filter-reset" type="button">전체 질문 보기</button>
        <span id="q-filter-count" class="filter-count" aria-live="polite">{len(active_qs)} / {len(active_qs)}개 질문</span>
      </div>
      <div id="q-empty" class="empty-state" role="status" hidden>
        <b>검색어와 맞는 질문이 없어요.</b>
        다른 검색어를 입력하거나 ‘전체 질문 보기’를 눌러 {esc(name)} 활성 질문 {len(active_qs)}개를 모두 확인해 보세요.
        <button id="q-empty-reset" type="button">전체 질문 보기</button>
      </div>
      <ol id="q-list" class="q-list">
          {q_rows_html}
      </ol>
    </section>

    <section aria-labelledby="map-h">
      <h2 id="map-h">③ 내 동네 실제 검색 결과 확인 — 네이버 지도</h2>
      <p class="sec-desc">GenRank AI 질문 데이터는 전국 기준입니다. 아래 네이버 지도 링크에서 <b>‘동네 이름 {esc(short)}’</b>을 검색해 실제 동네의 지도 경쟁 환경을 한 번에 비교해 보세요. 처방 결과 화면에서도 내 동네 이름으로 같은 링크가 만들어집니다.</p>
      <div class="map-box">
        <p><b>동네 이름을 넣으면</b> 네이버 지도 검색어가 ‘동네 {esc(short)}’으로 바뀝니다. (예: 전주 경원동 {esc(short)})</p>
        <label for="map-dong" style="position:absolute;left:-9999px">동네 이름</label>
        <input id="map-dong" type="text" maxlength="20" placeholder="예: 전주 경원동" autocomplete="off">
        <a id="map-link" class="map-link" href="{esc(map_url)}" data-base="{esc(map_base)}" target="_blank" rel="noopener">
          <span id="map-link-label">네이버 지도에서 ‘{esc(map_base)}’ 실제 검색 결과 확인 ↗</span>
        </a>
        <p id="map-url" class="map-url">map.naver.com/p/search/{esc(map_base)}</p>
      </div>
    </section>
  </article>

  <nav class="other-cats" aria-label="다른 업종 15개">
    <h2>다른 업종 15개</h2>
    <ul class="cat-grid">
        {other_links_html}
    </ul>
  </nav>
</main>

<footer class="site-foot">
  <div class="wrap">
    <p><b>데이터 출처: GenRank.com</b> API v2 한국어 지수 · 측정 주 <span class="mono">{esc(week)}</span> · 방법론 <span class="mono">v{esc(mv)}</span> · 이 페이지는 <span class="mono">{esc(today)}</span> 스냅샷 기준입니다.</p>
    <p><a href="../../">메인 사각지대 레이더로</a> · <a href="../../#blindspot">15개 업종 사각지대 지수 순위</a> · <a href="../../#analysis">150슬롯 실측 분석</a> · <a href="../../#data-index">GenRank 원문 색인</a> · <a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">GenRank.com 방법론</a> · <a href="https://www.genrank.com/api/v2/docs.md" target="_blank" rel="noopener">GenRank API 문서</a></p>
  </div>
</footer>
{MAP_SCRIPT}{FILTER_SCRIPT}
</body>
</html>
"""


def build_sitemap(keys: list[str], today: str) -> str:
    urls = [f"""  <url>
    <loc>{SITE}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>"""]
    for k in keys:
        urls.append(f"""  <url>
    <loc>{SITE}c/{k}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>""")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )


def main() -> None:
    with open(SNAP, encoding="utf-8") as f:
        snap = json.load(f)
    with open(ANALYSIS, encoding="utf-8") as f:
        analysis = json.load(f)
    place = None
    if os.path.exists(PLACE):
        with open(PLACE, encoding="utf-8") as f:
            place = json.load(f)

    an_by_key = {c["key"]: c for c in analysis["categories"]}
    cats = snap["categories"]
    all_keys = [c["key"] for c in cats]
    today = kst_today()

    written = []
    for cat in cats:
        key = cat["key"]
        an = an_by_key.get(key)
        if not an:
            raise SystemExit(f"missing slot_analysis for {key}")
        out_dir = os.path.join(ROOT, "c", key)
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "index.html")
        page = build_category_page(cat, an, snap["meta"], all_keys, today, place, analysis)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(page)
        written.append((key, len(page.encode("utf-8"))))

    sm_path = os.path.join(ROOT, "sitemap.xml")
    with open(sm_path, "w", encoding="utf-8") as f:
        f.write(build_sitemap(all_keys, today))

    for key, size in written:
        print(f"wrote c/{key}/index.html ({size} bytes)")
    print(f"wrote {sm_path} ({len(all_keys)} category pages + root)")


if __name__ == "__main__":
    main()
