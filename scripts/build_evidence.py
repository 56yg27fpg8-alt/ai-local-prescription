"""「소개글 가위질」 데이터 근거(details) 빌더 — v4 실측 리포트를 맨 아래 접힘 영역에 그대로 수납.

scripts/build_index.py 가 이 모듈의 build_analysis_html / build_blindspot_html / build_index_html 을
호출해 첫 HTML 안쪽 <details> 근거로 심습니다. (수치는 data/slot_analysis.json 그대로)
"""
from __future__ import annotations

import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src")
SNAP = os.path.join(ROOT, "data", "prescriptions.json")
ANALYSIS = os.path.join(ROOT, "data", "slot_analysis.json")
PLACE = os.path.join(ROOT, "data", "place_checklist.json")
SITE_SNAPSHOT = os.path.join(ROOT, "data", "genrank_snapshot.json")
OUT = os.path.join(ROOT, "index.html")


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
SVG_SHORT = {
    "places-cafes": "카페·베이커리",
    "places-dining": "식당",
    "places-study-cafes": "스터디카페",
    "services-education-art": "미술학원",
    "services-education-english": "영어학원",
    "services-beauty-hair": "미용실",
    "services-beauty-nails": "네일샵",
    "services-beauty-skincare": "에스테틱",
    "services-fitness-gyms": "헬스장",
    "services-fitness-yoga": "요가·필라테스",
    "services-pets-vets": "동물병원",
    "services-pets-grooming": "반려동물 미용",
    "services-home-cleaning": "청소업체",
    "services-home-remodeling": "인테리어",
    "services-events-photography": "사진 스튜디오",
}
INTENT_KO = {"best": "추천형", "transactional": "가격·조건형", "compare": "비교형", "choose": "선택형"}

HERO_BASE = "https://56yg27fpg8-alt.github.io/ai-local-prescription/"


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def pct_str(n: int, d: int) -> str:
    return f"{n * 100.0 / d:.1f}%" if d else "0.0%"



def build_analysis_html(data: dict, an: dict) -> str:
    cats = an["categories"]  # 이미 지역·독립 내림차순 정렬
    cls = an["classification"]
    qs = an["questions"]
    tf = qs["text_flags"]
    act = qs["active"]
    slots = cls["slots"]

    # ---- KPI ----
    top5 = [c for c in cats if c["local"] >= 4][:5]
    top5_local = sum(c["local"] for c in top5)
    top5_names = ", ".join(f"{SHORT[c['key']]} {c['local']}" for c in top5)

    kpi = f"""
  <div class="kpi-grid">
    <div class="kpi"><span class="kpi-num">108<span class="kpi-den">/ {slots}</span></span><span class="kpi-label">전국 체인·플랫폼·대형 ({cls['big_pct']}%)</span></div>
    <div class="kpi local"><span class="kpi-num">42<span class="kpi-den">/ {slots}</span></span><span class="kpi-label">지역·독립 가게 ({cls['local_pct']}%)</span></div>
    <div class="kpi"><span class="kpi-num">{len(top5)}<span class="kpi-den">개 업종</span></span><span class="kpi-label">상위 10곳 중 지역·독립 4곳 이상 ({esc(top5_names)})</span></div>
    <div class="kpi"><span class="kpi-num">0<span class="kpi-den">/ {act}</span></span><span class="kpi-label">'동네·지역' 단어가 들어간 질문</span></div>
  </div>"""

    # ---- Chart 1: share list (CSS bars, category names link to GenRank) ----
    rows = []
    for c in cats:
        w_local = c["local"] * 10
        w_big = 100 - w_local
        segs = ""
        if w_local:
            segs += f'<i class="seg local" style="width:{w_local}%"></i>'
        if w_big:
            segs += f'<i class="seg big" style="width:{w_big}%"></i>'
        aria = f"{c['name_ko']} 상위 10곳 중 지역·독립 {c['local']}곳, 전국·대형 {c['big']}곳"
        rows.append(
            f'<li class="share-row">'
            f'<a class="share-name" href="{esc(c["url"])}" target="_blank" rel="noopener">{esc(SHORT[c["key"]])}<span class="share-arrow" aria-hidden="true">↗</span></a>'
            f'<span class="share-bar" role="img" aria-label="{esc(aria)}">{segs}</span>'
            f'<span class="share-val mono">{c["local"]}/{c["slots"]}</span>'
            f'</li>'
        )
    share_list = "\n      ".join(rows)

    # ---- classification table (all 150 names) ----
    cls_blocks = []
    for c in cats:
        locals_ = [l["name"] for l in c["leaders"] if l["kind"] == "local"]
        bigs = [l["name"] for l in c["leaders"] if l["kind"] == "big"]
        loc_html = ", ".join(esc(n) for n in locals_) if locals_ else "없음"
        cls_blocks.append(
            f'<div class="cls-cat">'
            f'<p class="cls-head"><a href="{esc(c["url"])}" target="_blank" rel="noopener">{esc(c["name_ko"])} ↗</a>'
            f' <span class="mono">지역·독립 {c["local"]} · 전국·대형 {c["big"]}</span></p>'
            f'<p class="cls-row"><span class="tag local">지역·독립</span>{loc_html}</p>'
            f'<p class="cls-row"><span class="tag big">전국·대형</span>{", ".join(esc(n) for n in bigs)}</p>'
            f'</div>'
        )
    cls_html = "\n        ".join(cls_blocks)

    # ---- Chart 2: inline SVG intent distribution ----
    svg_w, row_h, top = 360, 26, 8
    label_w = 98
    bar_x = 100
    bar_max = 210  # 20 questions = full width
    max_q = max(c["active_questions"] for c in cats)
    svg_h = top + row_h * len(cats) + 8
    svg_rows = []
    for i, c in enumerate(cats):
        y = top + i * row_h
        cy = y + row_h / 2
        ic = c["intent"]
        x = bar_x
        parts = []
        for k, color in (("best", "#1B4332"), ("transactional", "#C85A32"), ("unset", "#B5AD9C")):
            n = ic.get(k, 0)
            if n <= 0:
                continue
            w = n / max_q * bar_max
            parts.append(
                f'<rect x="{x:.1f}" y="{cy - 6:.1f}" width="{w:.1f}" height="12" fill="{color}" rx="1.5"></rect>'
            )
            x += w
        total_x = bar_x + bar_max + 6
        svg_rows.append(
            f'<text x="0" y="{cy + 3.6:.1f}" class="svg-label">{esc(SVG_SHORT[c["key"]])}</text>'
            + "".join(parts)
            + f'<text x="{total_x}" y="{cy + 3.6:.1f}" class="svg-total">{c["active_questions"]}개</text>'
        )
    svg_rows_html = "\n    ".join(svg_rows)

    # intent numbers table (details)
    tbl_rows = []
    for c in cats:
        ic = c["intent"]
        tbl_rows.append(
            f'<tr><th scope="row">{esc(c["name_ko"])}</th><td>{ic["best"]}</td><td>{ic["transactional"]}</td>'
            f'<td>{ic.get("compare", 0) + ic.get("choose", 0)}</td><td>{ic["unset"]}</td><td><b>{c["active_questions"]}</b></td></tr>'
        )
    tbl_html = "\n          ".join(tbl_rows)

    # ---- 3 principles numbers ----
    price_n, price_pct = tf["price_cues"], pct_str(tf["price_cues"], act)
    time_n = tf["time_cues"]
    fr_n, fr_pct = tf["franchise_cues"], pct_str(tf["franchise_cues"], act)
    rec_n, rec_pct = tf["recommend_endings"], pct_str(tf["recommend_endings"], act)
    skill_n, skill_pct = tf["skill_cues"], pct_str(tf["skill_cues"], act)
    top5_share = pct_str(top5_local, cls["local_count"])

    return f"""
  <!-- ============================================================
       실측 분석: 상위 10곳 150슬롯 × 활성 질문 128개 (정적 HTML + 인라인 SVG)
       수치는 scripts/analyze_slots.py 가 data/slot_analysis.json 에서 계산
       ============================================================ -->
  <section id="analysis" class="sheet analysis-sheet" aria-labelledby="analysis-title">
    <header class="sheet-head">
      <p class="kicker">실측 분석 · 150슬롯 × 128질문</p>
      <h2 id="analysis-title">사각지대 근거 분석 — 상위 10곳 150슬롯 × 활성 질문 128개</h2>
      <p class="sheet-desc">GenRank.com 한국어 지수(측정 주 <b class="mono">{esc(an['week_start'])}</b> · 방법론 <b class="mono">v{esc(an['methodology_version'])}</b>)의 <b>15개 업종 상위 10곳 = 150슬롯</b>과 <b>활성 질문 128개</b>를 전수 집계했습니다. 지어낸 수치 없이 <code>scripts/analyze_slots.py</code>로 그대로 재현됩니다.</p>
    </header>
{kpi}

    <h3 class="an-h3">① 상위 10곳 150슬롯 — 전국·대형 vs 지역·독립</h3>
    <p class="an-note"><span class="swatch local"></span> 지역·독립(단일·소수 매장) <span class="swatch big"></span> 전국·대형(프랜차이즈·플랫폼·대기업·기관). 오른쪽 숫자는 <b>지역·독립 / 10곳</b>. 업종 이름을 누르면 GenRank.com 원문 페이지가 열립니다.</p>
    <ol class="share-list">
      {share_list}
    </ol>

    <details class="an-details">
      <summary>150슬롯 전체 분류표 보기 — 상위 10곳 이름 전부 ({slots}곳)</summary>
      <div class="cls-list">
        {cls_html}
      </div>
      <p class="cls-note">분류 기준: 공개 홈페이지·가맹(정보공개서) 정보를 확인해 <b>단일·소수 매장</b>은 ‘지역·독립’, <b>프랜차이즈 가맹·다점포·대형 플랫폼·대기업·호텔·대학 기관·글로벌 장비·교육 브랜드</b>는 ‘전국·대형’으로 수동 태깅했습니다. 전체 목록과 근거는 <code>scripts/analyze_slots.py</code>에 공개되어 있어 누구든 다시 계산할 수 있습니다.</p>
    </details>

    <h3 class="an-h3">② 활성 질문 128개 — 업종별 질문 의도 분포</h3>
    <p class="an-note">
      막대 길이 = 활성 질문 수(최대 {max_q}개 = 식당) · <span class="swatch best"></span> 추천형 {qs['intent']['best']}개({qs['intent_pct']['best']}%) <span class="swatch trans"></span> 가격·조건형 {qs['intent']['transactional']}개({qs['intent_pct']['transactional']}%) <span class="swatch unset"></span> 유형 미지정 {qs['intent']['unset']}개({qs['intent_pct']['unset']}%) · 비교형·선택형 0개
    </p>
    <svg class="intent-svg" viewBox="0 0 {svg_w} {svg_h}" role="img" aria-labelledby="intent-svg-t intent-svg-d" preserveAspectRatio="xMinYMin meet">
      <title id="intent-svg-t">업종별 활성 질문 의도 분포 수평 막대 차트</title>
      <desc id="intent-svg-d">15개 업종 활성 질문 128개의 의도 분포. 추천형 96개(75.0%), 가격·조건형 8개(6.3%), 유형 미지정 24개(18.8%). 업종별 막대 길이는 활성 질문 수를 나타냅니다.</desc>
    {svg_rows_html}
    </svg>
    <details class="an-details">
      <summary>의도 분포 숫자 표로 보기 (15개 업종)</summary>
      <div class="tbl-wrap">
        <table class="an-tbl">
          <thead><tr><th scope="col">업종</th><th scope="col">추천형</th><th scope="col">가격·조건형</th><th scope="col">비교·선택형</th><th scope="col">유형 미지정</th><th scope="col">활성 질문</th></tr></thead>
          <tbody>
          {tbl_html}
          </tbody>
        </table>
      </div>
    </details>

    <h3 class="an-h3">③ 동네 가게가 1위를 못 먹어도 AI 답변에 끼어들 수 있는 고유 틈새 문장 3원칙</h3>
    <ol class="principles">
      <li class="principle">
        <span class="principle-no mono">원칙 1 · 동네 이름은 AI가 묻지 않는다</span>
        <h4>질문 {act}개 중 동네·지역 단어가 들어간 질문은 <b>{tf['region_words']}개</b> — 소개글 첫 문장에 동네 이름과 업종을 직접 박아라.</h4>
        <p>활성 질문 {act}개 중 ‘동네·지역·서울·부산’ 같은 지역 단어가 들어간 질문은 <b>{tf['region_words']}개</b>이고, <b>{rec_n}개({rec_pct})</b>가 ‘…추천해 줘 / …어디야?’ 꼴의 추천형 질문이에요. AI 답변에 ‘동네’를 넣는 유일한 입력은 사장님이 쓰는 문장입니다. 문구 ① 네이버 소개글은 첫 줄을 <b>‘전주 경원동 미술학원’</b>처럼 ‘동네 이름 + 업종’으로 시작하도록 만들어 두었어요.</p>
      </li>
      <li class="principle">
        <span class="principle-no mono">원칙 2 · 프랜차이즈 질문은 피하고, 틈새 5개 업종부터</span>
        <h4>질문 {fr_n}개({fr_pct})가 ‘프랜차이즈·체인·브랜드’를 직접 묻는다 — 지역·독립이 4곳 이상인 {len(top5)}개 업종부터 공략하라.</h4>
        <p>상위 10곳 150슬롯 중 <b>{cls['big_count']}곳({cls['big_pct']}%)이 전국·대형</b>, 지역·독립은 <b>{cls['local_count']}곳({cls['local_pct']}%)</b>뿐이에요. 그 {cls['local_count']}곳 중 <b>{top5_local}곳({top5_share})</b>이 {esc(top5_names)} 5개 업종에 몰려 있어요. 반대로 스터디카페·미용실·헬스장은 10곳 모두 전국 체인이니 정면 경쟁보다 세부 조건(예: 수험생·24시간·여성 전용)으로 좁혀야 합니다. ‘소개글 가위질’은 ‘프랜차이즈·체인·브랜드’가 든 질문에만 나오는 단어를 프랜차이즈가 쓴 말로 보고 빨간 줄을 긋습니다.</p>
      </li>
      <li class="principle">
        <span class="principle-no mono">원칙 3 · 조건 단서에 숫자로 답하라</span>
        <h4>가격 단서 질문은 <b>{price_n}개({price_pct})</b>, 시간 단서는 <b>{time_n}개</b>뿐 — 조건 질문에 영업시간·가격대·주차를 숫자로 답하라.</h4>
        <p>활성 질문 중 ‘가성비·저렴·합리·비용·가격·부담’ 같은 가격 단서가 붙은 질문은 <b>{price_n}개({price_pct})</b>, ‘24시간·야간·주말’ 시간 단서는 <b>{time_n}개</b>에 그쳐요. 반면 <b>{skill_n}개({skill_pct})</b>는 ‘잘하는·유명·믿을’ 식 표현을 씁니다. 조건 질문은 브랜드명보다 ‘조건을 말하는 답변’이 인용되기 쉬워 동네 가게가 끼어들 틈이에요. 문구 ③ FAQ는 실제 질문 문장을 그대로 질문으로 쓰고, 영업시간·가격대·주차는 실제 숫자로 답하게 만듭니다.</p>
      </li>
    </ol>

    <p class="an-source">근거·출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> API v2 스냅샷 · 측정 주 <span class="mono">{esc(an['week_start'])}</span> · 방법론 <span class="mono">v{esc(an['methodology_version'])}</span> · <a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">방법론</a> · <a href="https://www.genrank.com/api/v2/docs.md" target="_blank" rel="noopener">API 문서</a> · 업종·질문 원문 링크는 아래 ‘실측 데이터 색인’과 본문 각주에 있습니다.</p>
  </section>
"""



def build_index_html(data: dict, an: dict) -> str:
    cats = data["categories"]
    an_by_key = {c["key"]: c for c in an["categories"]}
    # 0) 업종별 독립 정적 페이지 15곳 (c/{key}/ — GitHub Pages에서 실제 HTTP 200으로 열리는 주소)
    page_links = []
    for c in cats:
        key = c["key"]
        a = an_by_key.get(key, {})
        qn = sum(1 for q in c["questions"] if q.get("status") == "active")
        local_n = a.get("local", 0)
        page_links.append(
            f'<li><a class="catlink" href="c/{esc(key)}/">'
            f'<span class="catlink-name">{esc(SHORT[key])}</span>'
            f'<span class="catlink-url mono">질문 {qn}개 · 지역·독립 {local_n}/10</span>'
            f'<span class="catlink-arrow" aria-hidden="true">→</span></a></li>'
        )
    page_grid = "\n        ".join(page_links)

    # 1) 15개 업종 바로가기 (항상 보이는 링크)
    cat_links = []
    for c in cats:
        url = c.get("category_url") or c.get("url")
        cat_links.append(
            f'<li><a class="catlink" href="{esc(url)}" target="_blank" rel="noopener">'
            f'<span class="catlink-name">{esc(SHORT[c["key"]])}</span>'
            f'<span class="catlink-url mono">{esc(url.replace("https://www.", ""))}</span>'
            f'<span class="catlink-arrow" aria-hidden="true">↗</span></a></li>'
        )
    cat_grid = "\n        ".join(cat_links)

    # 2) 업종별 질문 아코디언 (접힘 details: 첫 HTML에 질문 링크 전부 포함)
    acc = []
    qcount = 0
    for c in cats:
        qs = [q for q in c["questions"] if q.get("status") == "active"]
        qcount += len(qs)
        items = []
        for q in qs:
            url = q.get("question_url") or q.get("url")
            it = q.get("intent")
            it_ko = INTENT_KO.get(it, "일반 질문") if it else "일반 질문"
            score = q.get("score")
            score_txt = " · 영향력 " + str(round(score)) if score is not None else ""
            items.append(
                f'<li><a class="idx-q" href="{esc(url)}" target="_blank" rel="noopener">'
                f'<span class="idx-qtext">{esc(q["text"])}</span>'
                f'<span class="idx-qmeta mono">{esc(it_ko)}{esc(score_txt)} · GenRank 원문 ↗</span></a>'
                f'<a class="idx-qown" href="q/{esc(q["slug"])}/">이 질문의 가위질 기준 → q/{esc(q["slug"])}/</a></li>'
            )
        acc.append(
            f'<details class="idx-cat">'
            f'<summary><span class="idx-name">{esc(c["name_ko"])}</span>'
            f'<span class="idx-count mono">질문 {len(qs)}개</span><span class="idx-chev" aria-hidden="true">＋</span></summary>'
            f'<div class="idx-body">'
            f'<a class="idx-catlink" href="{esc(c.get("category_url") or c.get("url"))}" target="_blank" rel="noopener">'
            f'GenRank.com ‘{esc(c["name_ko"])}’ 업종 페이지 · 질문 {len(qs)}개 원문 열기 ↗</a>'
            f'<ol class="idx-qs">{"".join(items)}</ol>'
            f'</div></details>'
        )
    acc_html = "\n      ".join(acc)

    week = data["meta"].get("week_start")
    return f"""
  <!-- ============================================================
       실측 데이터 색인: 업종 15 + 활성 질문 {qcount} GenRank.com 딥링크 (정적 HTML, 검색엔진·첫 HTML 크롤링용)
       ============================================================ -->
  <section id="data-index" class="sheet index-sheet" aria-labelledby="index-title">
    <header class="sheet-head">
      <p class="kicker">GenRank.com 실측 데이터 색인 · 업종 15곳 · 질문 {qcount}개</p>
      <h2 id="index-title">이 가위질이 근거로 삼는 GenRank.com 원문 링크</h2>
      <p class="sheet-desc">GenRank.com 한국어 지수(측정 주 <b class="mono">{esc(week)}</b> · 방법론 <b class="mono">v{esc(data['meta'].get('methodology_version'))}</b>)에서 수집한 <b>업종 {len(cats)}곳</b>의 카테고리 페이지와 <b>활성 질문 {qcount}개</b>의 질문 원문 페이지입니다. 업종 이름을 누르면 GenRank.com으로 바로 이동하고, ‘질문 N개’를 펼치면 그 업종의 모든 질문 링크가 보입니다.</p>
    </header>
    <h3 class="an-h3">업종별 독립 페이지 15곳 — 업종마다 따로 열리는 주소</h3>
    <p class="an-note">업종 이름을 누르면 그 업종만의 제목·설명·10슬롯 실측·활성 질문 전수·네이버 지도 검색 링크를 담은 독립 페이지(<code>c/{{key}}/</code>)가 열립니다.</p>
    <ul class="catlink-grid" aria-label="업종별 독립 페이지 15곳">
        {page_grid}
    </ul>
    <h3 class="an-h3">GenRank.com 업종 원문 15곳</h3>
    <ul class="catlink-grid" aria-label="GenRank.com 업종 15곳">
        {cat_grid}
    </ul>
    <h3 class="an-h3">활성 질문 {qcount}개 검색 · 원문 링크</h3>
    <div class="idx-search" role="search">
      <label class="idx-search-label" for="idx-q">질문 검색</label>
      <input id="idx-q" type="search" placeholder="예: 가성비, 주차, 입시" autocomplete="off" aria-controls="idx-acc">
      <button id="idx-q-reset" class="idx-reset" type="button">전체 보기</button>
      <span id="idx-q-count" class="idx-qcount mono" aria-live="polite">질문 {qcount}개</span>
    </div>
    <div id="idx-empty" class="empty-state" role="status" hidden>
      <b>‘<span id="idx-empty-q"></span>’에 맞는 질문이 없어요.</b>
      <p>다른 검색어를 입력하거나 ‘전체 보기’를 눌러 업종 15곳의 활성 질문 {qcount}개를 모두 확인해 보세요.</p>
      <button id="idx-empty-reset" type="button">전체 질문 {qcount}개 보기</button>
    </div>
    <div id="idx-acc" class="idx-acc">
      {acc_html}
    </div>
    <p class="an-source">원본 데이터: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> · <a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">방법론 v{esc(data['meta'].get('methodology_version'))}</a> · <a href="https://www.genrank.com/api/v2/docs.md" target="_blank" rel="noopener">API v2 문서</a> · 저장소 스냅샷 <code>data/prescriptions.json</code></p>
  </section>
"""



def _band_label(score: float) -> str:
    if score >= 50:
        return "빈틈 넓음 · 먼저 선점"
    if score >= 35:
        return "중간 · 좁은 틈새부터"
    return "치열 · 세부 조건으로"



def build_blindspot_html(an: dict) -> str:
    """15개 업종 사각지대 지수(Blind-Spot Score) 순위 — TOP 3 빈틈 vs TOP 3 치열."""
    bs = an["blindspot"]
    cats = {c["key"]: c for c in an["categories"]}
    ranking = bs["ranking"]
    easy = bs["top3_easy"]
    hard = bs["top3_crowded"]

    def group(title: str, sub: str, items: list, cls: str) -> str:
        cards = []
        for x in items:
            url = cats.get(x["key"], {}).get("url") or f"https://www.genrank.com/ko-kr/c/{x['key']}"
            cards.append(
                f'<a class="bs-card" href="{esc(url)}" target="_blank" rel="noopener">'
                f'<b>{esc(SHORT[x["key"]])}<span class="bs-arrow">↗</span></b>'
                f'<span class="bs-score">{x["score"]:.1f}</span></a>'
            )
        return (
            f'<div class="bs-group {cls}"><h3>{title}</h3><p class="bs-sub">{sub}</p>'
            + "".join(cards) + "</div>"
        )

    rows = []
    for r in ranking:
        c = cats.get(r["key"], {})
        url = c.get("url") or f"https://www.genrank.com/ko-kr/c/{r['key']}"
        cls = "easy" if r["rank"] <= 3 else ("hard" if r["rank"] >= len(ranking) - 2 else "")
        bar = '<i style="width:%.1f%%"></i>' % r["score"]
        rows.append(
            f'<li class="bs-row {cls}">'
            f'<span class="bs-rank">{r["rank"]}위</span>'
            f'<span class="bs-name"><a href="{esc(url)}" target="_blank" rel="noopener">{esc(SHORT[r["key"]])} ↗</a>'
            f'<small>질문 매칭 {r["match_rate"]:.1f}% · <a href="c/{esc(r["key"])}/">업종 페이지</a></small></span>'
            f'<span class="bs-bar" role="img" aria-label="{esc(SHORT[r["key"]])} 사각지대 지수 {r["score"]}">{bar}</span>'
            f'<span class="bs-val">{r["score"]:.1f}</span>'
            f'</li>'
        )
    rows_html = "\n      ".join(rows)

    return f"""
  <!-- ============================================================
       사각지대 지수(Blind-Spot Score): 15개 업종 순위 · TOP 3 빈틈 vs TOP 3 치열
       수치는 scripts/analyze_slots.py 가 data/slot_analysis.json 에 계산
       ============================================================ -->
  <section id="blindspot" class="sheet blindspot-sheet" aria-labelledby="blindspot-title">
    <header class="sheet-head">
      <p class="kicker">사각지대 지수 · Blind-Spot Score</p>
      <h2 id="blindspot-title">가장 먼저 빈틈을 잡을 업종 TOP 3 vs 치열한 업종 TOP 3</h2>
      <p class="sheet-desc">GenRank.com 한국어 지수(측정 주 <b class="mono">{esc(an['week_start'])}</b> · 방법론 <b class="mono">v{esc(an['methodology_version'])}</b>)에서 15개 업종의 상위 10곳 150슬롯과 활성 질문 128개를 그대로 계산한 <b>사각지대 지수(0~100)</b>입니다. 지수가 높을수록 동네 가게가 먼저 빈틈을 잡기 쉬운 업종이에요. 수치마다 <b>GenRank.com 원문 링크</b>가 붙어 있고, <code>scripts/analyze_slots.py</code>로 그대로 재현됩니다.</p>
    </header>

    <div class="bs-top3">
      {group("먼저 빈틈을 잡기 쉬운 업종 TOP 3", "지역·독립 점유율이 높고, 조건 질문·비브랜드 질문이 많습니다.", easy, "easy")}
      {group("치열한 업종 TOP 3", "상위 10곳을 전국 브랜드가 독점하고, 추천형·브랜드 질문이 많습니다.", hard, "hard")}
    </div>

    <h3 class="an-h3">15개 업종 전체 사각지대 지수 순위</h3>
    <p class="an-note">계산식: <b>0.50 × 지역·독립 점유율 + 0.25 × 비추천형 질문 비율 + 0.25 × 비브랜드 질문 비율</b>. 막대가 길수록 빈틈이 넓은 업종입니다. 업종 이름을 누르면 GenRank.com 업종 원문 페이지가 열리고, ‘업종 페이지’는 10슬롯 분류표·활성 질문 전수·네이버 지도 링크를 담은 이 사이트의 독립 페이지(<code>c/{{key}}/</code>)입니다.</p>
    <ol class="bs-list">
      {rows_html}
    </ol>
    <p class="an-source">근거·출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> API v2 스냅샷 · 측정 주 <span class="mono">{esc(an['week_start'])}</span> · 방법론 <span class="mono">v{esc(an['methodology_version'])}</span> · <a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">방법론</a> · 계산 스크립트 <code>scripts/analyze_slots.py</code> · 결과 <code>data/slot_analysis.json</code></p>
  </section>"""


