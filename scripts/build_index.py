"""index.html 빌드 스크립트.

src/ 의 템플릿 조각(머리말·본문·데이터·문구 팩·앱 로직)을 합치고,
data/slot_analysis.json 으로 정적 분석 섹션(인라인 SVG 차트 포함)과
GenRank.com 실측 데이터 색인(업종 15 + 활성 질문 128 링크)을 첫 HTML에 심는다.

실행:
    python scripts/analyze_slots.py     # data/slot_analysis.json 갱신
    python scripts/build_index.py       # index.html 생성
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
OUT = os.path.join(ROOT, "index.html")

PARTS = ["part1_head.html", "part2_body.html", "part3a_data.js", "part3b_packs1.js", "part3b_packs2.js", "part3c_app.js"]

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
      <h2 id="analysis-title">AI 추천 150슬롯 실측 분석: 동네 가게가 뚫을 수 있는 틈새</h2>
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
        <p>활성 질문 {act}개 중 ‘동네·지역·서울·부산’ 같은 지역 단어가 들어간 질문은 <b>{tf['region_words']}개</b>이고, <b>{rec_n}개({rec_pct})</b>가 ‘…추천해 줘 / …어디야?’ 꼴의 추천형 질문이에요. AI 답변에 ‘동네’를 넣는 유일한 입력은 사장님이 쓰는 문장입니다. 처방 ① 네이버 소개글은 첫 줄을 <b>‘전주 경원동 미술학원’</b>처럼 ‘동네 이름 + 업종’으로 시작하도록 만들어 두었어요.</p>
      </li>
      <li class="principle">
        <span class="principle-no mono">원칙 2 · 프랜차이즈 질문은 피하고, 틈새 5개 업종부터</span>
        <h4>질문 {fr_n}개({fr_pct})가 ‘프랜차이즈·체인·브랜드’를 직접 묻는다 — 지역·독립이 4곳 이상인 {len(top5)}개 업종부터 공략하라.</h4>
        <p>상위 10곳 150슬롯 중 <b>{cls['big_count']}곳({cls['big_pct']}%)이 전국·대형</b>, 지역·독립은 <b>{cls['local_count']}곳({cls['local_pct']}%)</b>뿐이에요. 그 {cls['local_count']}곳 중 <b>{top5_local}곳({top5_share})</b>이 {esc(top5_names)} 5개 업종에 몰려 있어요. 반대로 스터디카페·미용실·헬스장은 10곳 모두 전국 체인이니 정면 경쟁보다 세부 조건(예: 수험생·24시간·여성 전용)으로 좁혀야 합니다. 처방전은 ‘프랜차이즈·체인·순위’를 묻는 질문을 후보에서 먼저 빼요.</p>
      </li>
      <li class="principle">
        <span class="principle-no mono">원칙 3 · 조건 단서에 숫자로 답하라</span>
        <h4>가격 단서 질문은 <b>{price_n}개({price_pct})</b>, 시간 단서는 <b>{time_n}개</b>뿐 — 조건 질문에 영업시간·가격대·주차를 숫자로 답하라.</h4>
        <p>활성 질문 중 ‘가성비·저렴·합리·비용·가격·부담’ 같은 가격 단서가 붙은 질문은 <b>{price_n}개({price_pct})</b>, ‘24시간·야간·주말’ 시간 단서는 <b>{time_n}개</b>에 그쳐요. 반면 <b>{skill_n}개({skill_pct})</b>는 ‘잘하는·유명·믿을’ 식 표현을 씁니다. 조건 질문은 브랜드명보다 ‘조건을 말하는 답변’이 인용되기 쉬워 동네 가게가 끼어들 틈이에요. 처방 ③ FAQ는 실제 질문 문장을 그대로 질문으로 쓰고, 영업시간·가격대·주차는 실제 숫자로 답하게 만듭니다.</p>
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
                f'<span class="idx-qmeta mono">{esc(it_ko)}{esc(score_txt)} · q/{esc(q["slug"])} ↗</span></a></li>'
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
      <h2 id="index-title">이 처방전이 근거로 삼는 GenRank.com 원문 링크</h2>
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


def build_example_html() -> str:
    """실제 발급 예시(전주 경원동 미술학원)를 첫 HTML에 정적 수록한다.

    src/example_rx.json 은 앱의 발급 로직(buildPrescription)이 실제로 만든 결과를
    추출한 것(질문 4개 + 네이버 소개글 + 인스타 초안 + FAQ 3쌍 + 체크리스트).
    """
    ex_path = os.path.join(SRC, "example_rx.json")
    if not os.path.exists(ex_path):
        return '<section id="example" class="sheet example-sheet"><p>예시 준비 중</p></section>'
    rx = json.load(open(ex_path, encoding="utf-8"))
    qs = []
    for i, q in enumerate(rx["questions"], 1):
        it = q.get("intent")
        it_ko = INTENT_KO.get(it, "일반 질문") if it else "일반 질문"
        cls = "badge terra" if it == "transactional" else "badge"
        score = q.get("score")
        score_txt = "—" if score is None else f"{float(score):.0f}"
        match_badge = ""
        if q.get("matched"):
            match_badge = f'<span class="badge">{"내 주 고객과 맞는 질문" if q.get("matchedTarget") else "내 강점과 맞는 질문"}</span>'
        qs.append(
            f'<li><div class="q-line"><span class="q-no">Q{i}</span><p class="q-text">{esc(q["text"])}</p></div>'
            f'<div class="q-meta"><span class="{cls}">{esc(it_ko)}</span>'
            f'<span class="badge plain">질문 영향력 {esc(score_txt)}</span>{match_badge}'
            f'<a class="q-link" href="{esc(q["url"])}" target="_blank" rel="noopener">GenRank에서 질문 원문 보기 ↗</a></div></li>'
        )
    qs_html = "\n      ".join(qs)
    faq_html = "".join(
        f'<div class="qa"><span class="qq">Q{i}. {esc(x["q"])}</span><span class="aa">A{i}. {esc(x["a"])}</span></div>'
        for i, x in enumerate(rx["faq"], 1)
    )
    chk_html = "".join(f'<li>{i}일차 · {esc(t)}</li>' for i, t in enumerate(rx["checklist"], 1))
    from urllib.parse import quote as _quote
    ex_map_kw = f"{rx['D']} {rx['short']}"
    ex_map_url = "https://map.naver.com/p/search/" + _quote(ex_map_kw)
    return f"""
  <!-- ============================================================
       실제 발급 예시 미리보기: 전주 경원동 미술학원 (정적 HTML, JS 클릭 전에도 크롤러가 읽음)
       원본: src/example_rx.json (앱의 buildPrescription() 실행 결과)
       ============================================================ -->
  <section id="example" class="sheet example-sheet" aria-labelledby="example-title">
    <header class="sheet-head">
      <p class="kicker">실제 발급 예시 · 첫 HTML에 미리 수록</p>
      <h2 id="example-title">실제 발급 예시 미리보기 — 전주 경원동 미술학원</h2>
      <p class="sheet-desc">아래는 위 입력 폼에서 <b>업종 미술학원 · 동네 전주 경원동 · 특징 입시미술 1:1 소수정예 · 주 고객 학생·학부모 · 강점 1:1 맞춤 + 전문 경력</b>을 골라 실제로 발급한 결과입니다. GenRank.com 실제 질문 원문(Q1~Q4)과 네이버 소개글·인스타그램 초안·FAQ 3쌍이 그대로 들어 있어요.</p>
    </header>
    <div class="example-context">
      <span class="ctx-chip">처방번호 <b class="mono">{esc(rx['no'])}</b></span>
      <span class="ctx-chip">측정 주 <b class="mono">{esc(rx['week'])}</b></span>
      <span class="ctx-chip">방법론 <b class="mono">v{esc(rx['mv'])}</b></span>
      <span class="ctx-chip">주 고객 <b>{esc(rx['targetLabel'])}</b></span>
      <span class="ctx-chip">강점 <b>{esc(rx['sLabels'][0])} · {esc(rx['sLabels'][1])}</b></span>
    </div>
    <h3 class="an-h3" style="margin-top:16px; padding-top:0; border-top:0">① 실제 질문 Q1~Q4 — GenRank.com 원문 링크</h3>
    <ol class="ex-q">
      {qs_html}
    </ol>
    <p class="map-check"><a class="map-link" href="{esc(ex_map_url)}" target="_blank" rel="noopener">내 동네 실제 검색 결과 확인 — 네이버 지도에서 ‘{esc(ex_map_kw)}’ 검색 ↗</a></p>
    <details class="ex-copies" open>
      <summary>복붙용 처방 3종 — 네이버 소개글 · 인스타그램 초안 · FAQ 3쌍</summary>
      <div class="ex-body">
        <div class="copy-grid">
          <div class="copy-card">
            <div class="copy-head"><div><span class="copy-tag">처방 ①</span><h4 class="copy-title">네이버 플레이스 · 지도 소개글</h4></div></div>
            <pre class="copy-pre">{esc(rx['naver'])}</pre>
          </div>
          <div class="copy-card">
            <div class="copy-head"><div><span class="copy-tag">처방 ②</span><h4 class="copy-title">인스타그램 · 스레드 게시물 초안 + 해시태그</h4></div></div>
            <pre class="copy-pre">{esc(rx['insta'])}</pre>
          </div>
          <div class="copy-card wide">
            <div class="copy-head"><div><span class="copy-tag">처방 ③</span><h4 class="copy-title">AI가 좋아할 자주 묻는 질문(FAQ) 3쌍</h4></div></div>
            <div class="copy-pre faq-pre">{faq_html}</div>
          </div>
        </div>
        <p class="rx-foot-note">가게마다 다른 가격·시간 항목은 ‘상담 시 안내’처럼 완성된 문장으로 적혀 있습니다. 위 입력 폼에서 조건을 바꾸면 나에게 맞는 처방전이 새로 발급됩니다.</p>
      </div>
    </details>
    <details class="an-details">
      <summary>이 예시의 7일 실행 체크리스트 보기</summary>
      <ol class="checks" style="padding:0 12px 12px; margin-top:0">{chk_html}</ol>
    </details>
  </section>
"""


def main() -> None:
    with open(SNAP, encoding="utf-8") as f:
        data = json.load(f)
    with open(ANALYSIS, encoding="utf-8") as f:
        an = json.load(f)

    html_out = "".join(open(os.path.join(SRC, p), encoding="utf-8").read() for p in PARTS)

    example_html = build_example_html()

    analysis_html = build_analysis_html(data, an)
    index_html = build_index_html(data, an)

    for ph, block in (("<!-- @@ANALYSIS@@ -->", analysis_html), ("<!-- @@EXAMPLE@@ -->", example_html), ("<!-- @@INDEX@@ -->", index_html)):
        if ph not in html_out:
            raise SystemExit(f"placeholder missing: {ph}")
        html_out = html_out.replace(ph, block, 1)

    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    if "__RX_DATA__" not in html_out:
        raise SystemExit("__RX_DATA__ missing")
    html_out = html_out.replace("__RX_DATA__", js, 1)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html_out)

    cats_n = len(re.findall(r'https://www\.genrank\.com/ko-kr/c/', html_out))
    qs_n = len(re.findall(r'https://www\.genrank\.com/ko-kr/q/', html_out))
    uniq_c = len(set(re.findall(r'https://www\.genrank\.com/ko-kr/c/[a-z0-9\-]+', html_out)))
    uniq_q = len(set(re.findall(r'https://www\.genrank\.com/ko-kr/q/[a-z0-9\-]+', html_out)))
    print(f"wrote {OUT} ({len(html_out.encode('utf-8'))} bytes)")
    print(f"GenRank deep links in first HTML: /c/ occurrences {cats_n} (unique {uniq_c}), /q/ occurrences {qs_n} (unique {uniq_q})")


if __name__ == "__main__":
    main()
