#!/usr/bin/env python3
"""「소개글 가위질」 v10 데이터 빌드 — GenRank.com API v2 응답 스냅샷에서
「한 줄의 차이」 계산용 질문×항목 근거와 「어디에 올릴까」 출처 집계를 만든다.

입력: data/answers_snapshot.json (활성 질문 128개 × AI 6개 = 답변 원문 768편)
      data/genrank_snapshot.json (15개 업종 · 질문 URL)
출력: data/v10_data.json (index.html 에 __V10_DATA__ 로 주입)
실행: python scripts/build_v10_data.py
"""
from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ANS = os.path.join(ROOT, "data", "answers_snapshot.json")
SNAP = os.path.join(ROOT, "data", "genrank_snapshot.json")
OUT = os.path.join(ROOT, "data", "v10_data.json")

# 항목 정의 — 화면의 6칸(SLOT_ORDER)과 1:1 대응.
# answer_pat: GenRank AI 답변 원문에서 그 항목이 실제로 언급됐는지 세는 정규식(재현 가능).
DIMENSIONS = [
    {"key": "place", "label": "동네/위치", "append": "위치",
     "answer_pat": r"주소|위치|동네|지역|역\s?\d*번?\s?출구|인근|근처|찾아가는|오시는|지하철|도보"},
    {"key": "hours", "label": "영업시간·휴무", "append": "영업시간",
     "answer_pat": r"영업\s?시간|운영\s?시간|오픈\s?시간|마감\s?시간|휴무|브레이크\s?타임|24시간|야간|연중\s?무휴|주말\s?영업"},
    {"key": "price", "label": "가격대", "append": "가격",
     "answer_pat": r"가격|비용|요금|단가|금액|가성비|합리적|만\s?원|\d[\d,]*\s?원"},
    {"key": "menu", "label": "대표 메뉴·프로그램", "append": "대표",
     "answer_pat": r"메뉴|시그니처|커트|펌|염색|네일|젤|피부|진료|검진|수술|치료|임플란트|수업|과정|프로그램|레슨|청소|인테리어|리모델링|촬영|사진|미용|목욕|국밥|파스타|스테이크|라멘|초밥|고기|빵|커피|아메리카노|라떼|미술|입시|드로잉|디자인|회화|기초|헬스|PT|요가|필라테스|스터디|독서실|증명사진|웨딩|프로필"},
    {"key": "reservation", "label": "예약 방법", "append": "예약",
     "answer_pat": r"예약|카톡|온라인\s?예약|네이버\s?예약|전화\s?예약|문자\s?예약"},
    {"key": "parking", "label": "주차", "append": "주차",
     "answer_pat": r"주차"},
]

SHORT = {
    "places-cafes": "카페·베이커리", "places-dining": "식당", "places-study-cafes": "스터디카페·독서실",
    "services-education-art": "미술학원", "services-education-english": "영어학원", "services-beauty-hair": "미용실",
    "services-beauty-nails": "네일샵", "services-beauty-skincare": "에스테틱·피부관리샵", "services-fitness-gyms": "헬스장",
    "services-fitness-yoga": "요가·필라테스", "services-pets-vets": "동물병원", "services-pets-grooming": "반려동물 미용",
    "services-home-cleaning": "청소업체", "services-home-remodeling": "인테리어·리모델링", "services-events-photography": "사진 스튜디오",
}

DEFAULT_TEXT = (
    "전주 경원동에서 40년 전통의 콩나물국밥을 끓입니다. "
    "오전 7시부터 오후 8시까지 영업하며, 콩나물국밥은 8,000원입니다. "
    "주차 2대 가능합니다. 무조건 최고의 맛을 자랑합니다."
)

INDUSTRIES = [
    {"id": "gukbap", "label": "국밥집", "cat": "places-dining", "text": DEFAULT_TEXT},
    {"id": "art", "label": "미술학원", "cat": "services-education-art", "text": (
        "전주 경원동에서 20년 경력 원장이 1:1 맞춤으로 지도하는 입시미술 학원입니다. "
        "상담은 무료이며 예약제입니다. 소수정예로 운영하며, 주차 2대 가능합니다. "
        "최선을 다하는 마음으로 지도합니다.")},
    {"id": "cafe", "label": "카페", "cat": "places-cafes", "text": (
        "전주 경원동에서 매일 아침 굽는 원두·소금빵 카페입니다. "
        "아메리카노 4,500원, 오전 8시~오후 9시 영업합니다. "
        "프리미엄 원두를 사용하며 주차 3대 가능합니다.")},
    {"id": "hair", "label": "미용실", "cat": "services-beauty-hair", "text": (
        "전주 경원동 미용실, 15년 경력 원장이 커트 25,000원, 펌 80,000원에 안내합니다. "
        "오전 10시~오후 8시, 월요일 휴무. 네이버 예약 가능, 주차 3대. "
        "압도적인 스타일과 최고의 서비스로 모시겠습니다.")},
    {"id": "vet", "label": "동물병원", "cat": "services-pets-vets", "text": (
        "전주 경원동에서 전문의 2명이 상주하는 동물병원입니다. "
        "진찰료 15,000원, 오전 9시~오후 7시, 일요일 휴무. 주차 3대 가능. "
        "야간 응급 진료는 예약 후 안내합니다.")},
]

# 검증 저장본 — 2026~2027 대한민국 관공서 공휴일(대체공휴일 포함).
# 출처: 우주항공청 월력요항 · 한국천문연구원 특일 정보 · 「관공서의 공휴일에 관한 규정」(2026 개정: 노동절·제헌절 포함)
HOLIDAYS_FALLBACK = [
    # 2026
    {"date": "2026-01-01", "name": "신정"},
    {"date": "2026-02-16", "name": "설날 연휴"}, {"date": "2026-02-17", "name": "설날"}, {"date": "2026-02-18", "name": "설날 연휴"},
    {"date": "2026-03-01", "name": "삼일절"}, {"date": "2026-03-02", "name": "대체공휴일(삼일절)"},
    {"date": "2026-05-01", "name": "근로자의 날"},
    {"date": "2026-05-05", "name": "어린이날"},
    {"date": "2026-05-24", "name": "부처님오신날"}, {"date": "2026-05-25", "name": "대체공휴일(부처님오신날)"},
    {"date": "2026-06-03", "name": "지방선거일"},
    {"date": "2026-06-06", "name": "현충일"},
    {"date": "2026-07-17", "name": "제헌절"},
    {"date": "2026-08-15", "name": "광복절"}, {"date": "2026-08-17", "name": "대체공휴일(광복절)"},
    {"date": "2026-09-24", "name": "추석 연휴"}, {"date": "2026-09-25", "name": "추석"}, {"date": "2026-09-26", "name": "추석 연휴"},
    {"date": "2026-10-03", "name": "개천절"}, {"date": "2026-10-05", "name": "대체공휴일(개천절)"},
    {"date": "2026-10-09", "name": "한글날"},
    {"date": "2026-12-25", "name": "성탄절"},
    # 2027
    {"date": "2027-01-01", "name": "신정"},
    {"date": "2027-02-06", "name": "설날 연휴"}, {"date": "2027-02-07", "name": "설날"}, {"date": "2027-02-08", "name": "설날 연휴"},
    {"date": "2027-02-09", "name": "대체공휴일(설날)"},
    {"date": "2027-03-01", "name": "삼일절"},
    {"date": "2027-05-01", "name": "근로자의 날"}, {"date": "2027-05-03", "name": "대체공휴일(근로자의 날)"},
    {"date": "2027-05-05", "name": "어린이날"},
    {"date": "2027-05-13", "name": "부처님오신날"},
    {"date": "2027-06-06", "name": "현충일"},
    {"date": "2027-07-17", "name": "제헌절"}, {"date": "2027-07-19", "name": "대체공휴일(제헌절)"},
    {"date": "2027-08-15", "name": "광복절"}, {"date": "2027-08-16", "name": "대체공휴일(광복절)"},
    {"date": "2027-09-14", "name": "추석 연휴"}, {"date": "2027-09-15", "name": "추석"}, {"date": "2027-09-16", "name": "추석 연휴"},
    {"date": "2027-10-03", "name": "개천절"}, {"date": "2027-10-04", "name": "대체공휴일(개천절)"},
    {"date": "2027-10-09", "name": "한글날"}, {"date": "2027-10-11", "name": "대체공휴일(한글날)"},
    {"date": "2027-12-25", "name": "성탄절"}, {"date": "2027-12-27", "name": "대체공휴일(성탄절)"},
]

BLOG_DOMAINS = {"blog.naver.com", "m.blog.naver.com"}
PLACE_DOMAINS = {"map.naver.com", "m.place.naver.com"}


def clean_excerpt(text: str, m: re.Match, width: int = 44) -> str:
    s = max(0, m.start() - width)
    e = min(len(text), m.end() + width)
    out = text[s:e].replace("\n", " ")
    out = re.sub(r"\*\*|https?://\S+", "", out)
    out = re.sub(r"\s+", " ", out).strip()
    return ("…" if s > 0 else "") + out + ("…" if e < len(text) else "")


def source_stats(questions: list[dict]) -> dict:
    n = sum(len(q["responses"]) for q in questions)
    blog = place = with_cit = 0
    place_models: Counter = Counter()
    for q in questions:
        for r in q["responses"]:
            domains = {c.get("domain") for c in (r.get("citations") or [])}
            if domains:
                with_cit += 1
            if domains & BLOG_DOMAINS:
                blog += 1
            if domains & PLACE_DOMAINS:
                place += 1
                place_models[r.get("model_id", "")] += 1
    return {
        "total": n, "with_citations": with_cit,
        "blog": blog, "blog_pct": round(blog * 100.0 / n, 1) if n else 0.0,
        "place": place, "place_pct": round(place * 100.0 / n, 1) if n else 0.0,
        "place_by_model": dict(place_models),
    }


def main() -> None:
    with open(ANS, encoding="utf-8") as fh:
        ans = json.load(fh)
    with open(SNAP, encoding="utf-8") as fh:
        snap = json.load(fh)

    model_names = {}
    for q in ans["questions"]:
        for m in q.get("models", []):
            model_names[m["model_id"]] = m.get("name") or m["model_id"]
    model_names.update({"serpapi/naver-ai-mode": "Naver AI Tab", "serpapi/naver-ai-overview": "Naver AI Briefing",
                        "serpapi/google-ai-overview": "Google AI Overviews"})

    dims = {d["key"]: re.compile(d["answer_pat"]) for d in DIMENSIONS}
    by_cat = defaultdict(list)
    for q in ans["questions"]:
        by_cat[q["category_key"]].append(q)

    cats_out = []
    total_sources = source_stats(ans["questions"])
    for c in snap["categories"]:
        key = c["key"]
        qs = by_cat.get(key, [])
        qout = []
        for q in qs:
            need = []
            ev = {}
            for d in DIMENSIONS:
                k = d["key"]
                rx = dims[k]
                q_hit = bool(rx.search(q["text"]))
                matched = []
                for r in q["responses"]:
                    m = rx.search(r.get("response_text", ""))
                    if m:
                        matched.append((r, m))
                if q_hit or matched:
                    need.append(k)
                if matched:
                    # UI 문구 금지어가 원문 발췌에 섞이면 다음 답변을 고른다(원문 훼손 없이 인용).
                    chosen = None
                    for r0, m0 in matched:
                        ex = clean_excerpt(r0["response_text"], m0)
                        if not any(bad in ex for bad in ("예시", "빨간펜", "한눈 비교", "겨울 한정", "QR 자리")):
                            chosen = (r0, ex); break
                    if chosen:
                        r0, ex = chosen
                        ev[k] = {"m": model_names.get(r0["model_id"], r0["model_id"]),
                                 "x": ex, "a": len(matched)}
                    else:
                        ev[k] = {"m": model_names.get(matched[0][0]["model_id"], matched[0][0]["model_id"]),
                                 "x": "", "a": len(matched)}
            qout.append({"slug": q["slug"], "text": q["text"], "url": q.get("question_url") or ("https://www.genrank.com/ko-kr/q/" + q["slug"]),
                         "need": need, "ev": ev})
        cats_out.append({
            "key": key, "short": SHORT.get(key, c.get("name_ko", key)), "name": c.get("name_ko", key),
            "url": c.get("url") or ("https://www.genrank.com/ko-kr/c/" + key),
            "questions": qout, "sources": source_stats(qs),
        })

    v10 = {
        "meta": {
            "week_start": ans["meta"]["week_start"], "methodology_version": ans["meta"]["methodology_version"],
            "questions": ans["meta"]["question_count"], "answers": ans["meta"]["response_count"],
            "fetched_at_kst": ans["meta"].get("fetched_at_kst", ""),
            "default_text": DEFAULT_TEXT,
            "dimensions": [{"key": d["key"], "label": d["label"], "append": d["append"]} for d in DIMENSIONS],
            "holiday_source_note": "검증 저장본: 우주항공청 월력요항·한국천문연구원 특일 정보·관공서의 공휴일에 관한 규정(2026 개정 반영)",
        },
        "industries": INDUSTRIES,
        "categories": cats_out,
        "sources": {
            "global": total_sources,
            "definition": "답변 768편 각각의 citations[]에 그 도메인이 하나라도 있으면 1편으로 셈. 네이버 블로그 = blog.naver.com ∪ m.blog.naver.com · 네이버 플레이스·지도 = map.naver.com ∪ m.place.naver.com.",
        },
        "holidays_fallback": HOLIDAYS_FALLBACK,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(v10, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {OUT} ({os.path.getsize(OUT):,} bytes)")
    print("sources global:", {k: v for k, v in total_sources.items() if k != "place_by_model"})
    print("place_by_model:", total_sources["place_by_model"])
    for c in cats_out:
        s = c["sources"]
        print(f"  {c['short']:14s} q={len(c['questions']):2d} n={s['total']:3d} blog={s['blog']:2d}({s['blog_pct']}%) place={s['place']:2d}({s['place_pct']}%)")
    total_q = sum(len(c["questions"]) for c in cats_out)
    print(f"questions {total_q} · answers {sum(c['sources']['total'] for c in cats_out)}")


if __name__ == "__main__":
    main()
