"""150슬롯(15개 업종 × 상위 10곳) 실측 분석 스크립트.

입력 : data/prescriptions.json (GenRank.com API v2 스냅샷)
출력 : data/slot_analysis.json  (+ 콘솔 요약)

이 스크립트는 지어낸 수치 없이 스냅샷에서 정확히 계산할 수 있는 것만 담는다.
- 상위 10곳 150슬롯을 '지역·독립(단일·소수 매장)'과 '전국·대형(프랜차이즈·플랫폼·대기업·기관·글로벌 브랜드)'
  으로 나눈 분류는 API 응답에 없는 사람의 판단이므로, 아래 LOCAL_LEADERS 에
  근거(공개 홈페이지·가맹정보 기준 확인)와 함께 전체 목록을 명시한다. 나머지는 전국·대형으로 센다.
- 질문 통계는 활성 질문 128개의 text / intent / score 를 그대로 집계한다.

다시 실행:  python scripts/analyze_slots.py
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SNAP = os.path.join(ROOT, "data", "prescriptions.json")
CHECKLIST = os.path.join(ROOT, "data", "place_checklist.json")
OUT = os.path.join(ROOT, "data", "slot_analysis.json")

# 사각지대 지수(Blind-Spot Score) 가중치 — 계산식을 화면·README와 같이 공개한다
BLINDSPOT_WEIGHTS = {"local_pct": 0.50, "nonbest_pct": 0.25, "nonbrand_pct": 0.25}
BLINDSPOT_FORMULA = (
    "사각지대 지수(0~100) = 0.50 × 지역·독립 점유율(상위 10곳 중 지역·독립 %) "
    "+ 0.25 × 비추천형 질문 비율(가격·조건형 + 유형 미지정 질문 %) "
    "+ 0.25 × 비브랜드 질문 비율(프랜차이즈·체인·브랜드 단서가 없는 질문 %)"
)
BOOKING_RE = re.compile(r"예약|상담|문의|전화|카톡|카카오톡|방문")

KST = timezone(timedelta(hours=9))

# ---------------------------------------------------------------------------
# 지역·독립(단일·소수 매장)으로 분류한 상위 10곳 목록 (2026-12-22 공개 정보 기준 수동 태깅)
# 나머지 리더는 전국·대형(프랜차이즈 가맹·다점포 / 대형 플랫폼 / 대기업 / 호텔·대학 기관 / 글로벌 브랜드)
# ---------------------------------------------------------------------------
LOCAL_LEADERS: dict[str, list[str]] = {
    "places-cafes": ["성심당"],  # 대전 단일 명물 빵집
    "places-dining": ["밍글스"],  # 강남 단일 파인다이닝
    "places-study-cafes": [],  # 10곳 모두 스터디카페 체인
    "services-education-art": ["메리메리 유학미술학원", "YLAB Academy"],  # 압구정 단일 / 마포 단일
    "services-education-english": ["어셔어학원", "PEAI", "ILE"],  # 서초·대치 단일 운영
    "services-beauty-hair": [],
    "services-beauty-nails": ["Unistella", "네일유메", "드네일", "신꼼꼼 네일"],  # 청담·신사·신천동·압구정 단일샵
    "services-beauty-skincare": ["뷰티비치", "라플러스에스떼", "끼담에스테틱"],
    "services-fitness-gyms": [],
    "services-fitness-yoga": ["아스테 요가 필라테스 스튜디오", "무이스요가", "더플라잉핫요가 바레&필라테스"],
    "services-pets-vets": [
        "예은동물의료센터", "월드펫동물메디컬센터", "백산동물병원", "에코특수동물병원",
        "넬동물의료센터", "24시수동물메디컬센터", "24시 강서 젠틀리동물의료센터", "해마루 이차진료 동물병원",
    ],  # 서울권 개별 병원 (서울대 수의과대학 동물병원·VIP동물의료센터(5개 지점)는 전국·대형 쪽)
    "services-pets-grooming": ["PetVIP", "레몬이네그루밍샵", "도그아모르", "사랑할개", "젤리펫살롱", "도그넷애견미용실"],
    "services-home-cleaning": ["특수청소에버그린", "우아한정리", "한스클린", "당신의 집사", "홈클린즈"],
    "services-home-remodeling": ["하이픈디자인", "스매치디자인 (오피스 인테리어 업체)"],
    "services-events-photography": ["홍대 스튜디오피플", "헬독스 스튜디오 (바디프로필)", "가을스튜디오", "피아스튜디오"],
}

# 분류에 참고한 공개 근거 예시 (README·화면 각주용)
CLASSIFICATION_EVIDENCE = {
    "services-education-art": "비끄아트(viggueart.com 가맹안내), 미술로생각하기(misulo.com 가맹), C&C미술학원(cncart.co.kr 전국 150여 캠퍼스), 놀작마이아트(전국 400여 교육원), 아트아뜰리에(전국 9개 지점), AB웹툰아카데미(6개 직영센터) 확인",
    "services-education-english": "612어학원 3개 지점(612.co.kr), 어셔어학원·PEAI·ILE는 단일(대치·서초) 학원",
    "services-beauty-hair": "리안(473개)·에이바헤어(342개)·블루클럽(334개) 등 가맹점 수 공시(창업반장 2026-12-22), 로이드밤헤어·나이스가이 가맹모집 페이지 확인",
    "services-beauty-nails": "포쉬네일·반디인하우스(31개)·골든네일(21개) 가맹 공시, 공간네일 18개 지점, 레푸스·시그니초네일 다지점 확인 / Unistella·네일유메·드네일·신꼼꼼 네일은 단일 매장",
    "services-beauty-skincare": "약손명가(125개)·결이고은(32개)·더맑은스킨(29개)·닥터수(10개) 가맹 공시, 선에스테스파 10개 지점·에스테티아 가맹 안내 확인",
    "services-fitness-yoga": "아메리카요가(27개)·모던필라테스(87개)·리본필라테스(13개) 가맹 공시, STOTT PILATES·Balanced Body 글로벌 브랜드, 에스바디워크필라테스 체인",
    "services-pets-grooming": "야옹아멍멍해봐(92개)·폴리파크(75개)·함께냥(5개)·마이뷰티독 가맹 공시(공정위 정보공개서 집계)",
    "services-pets-vets": "VIP동물의료센터 5개 지점(청담·성북·동대문·노원·서초), 서울대학교 수의과대학 동물병원은 대학 기관",
    "services-home-cleaning": "미소·청소연구소·대리주부 홈서비스 플랫폼, 숨고는 재능거래 플랫폼",
    "services-home-remodeling": "오늘의집·집닥·숨고 플랫폼, 한샘리하우스·아파트멘터리 브랜드, LX하우시스·대림바스·한샘 대기업",
    "services-events-photography": "오디티모드 6개 지점(odtmode.com), 포토이즘·포토매틱·인생네컷·하루필름·우리동네사진관 셀프사진관 체인",
}

INTENT_KO = {"best": "추천형", "transactional": "가격·조건형", "compare": "비교형", "choose": "선택형"}

REGION_RE = re.compile(r"동네|지역|서울|부산|대구|인천|광주|대전|울산|경기|전주|수원|강남|판교")
PRICE_RE = re.compile(r"가성비|저렴|합리|비용|가격|부담")
TIME_RE = re.compile(r"24시간|야간|주말|저녁")
FRANCHISE_RE = re.compile(r"프랜차이즈|체인|브랜드")
RECOMMEND_ENDING_RE = re.compile(r"추천해 ?줘|알려줘|알려 줘|어디야\?|어디인가요|좋아\?")
SKILL_RE = re.compile(r"잘하는|유명|믿을|신뢰|전문")


def pct(n: int, d: int) -> float:
    return round(n * 100.0 / d, 1) if d else 0.0


def match_fields(text: str, rules: dict) -> list:
    """질문 원문에 플레이스 체크리스트 필드 키워드가 들어 있는지 판정한다."""
    hits = []
    for fid, words in rules.items():
        if any(w in text for w in words):
            hits.append(fid)
    return hits


def main() -> None:
    with open(SNAP, encoding="utf-8") as f:
        snap = json.load(f)
    with open(CHECKLIST, encoding="utf-8") as f:
        checklist = json.load(f)
    rules = checklist.get("match_rules", {})

    meta = snap["meta"]
    categories = snap["categories"]

    cat_rows = []
    tot_big = tot_local = 0
    act_total = ret_total = 0
    intent_total = {"best": 0, "transactional": 0, "compare": 0, "choose": 0, "unset": 0}
    text_flags = {k: 0 for k in ("region", "price", "time", "franchise", "recommend_ending", "skill")}
    score_missing = 0
    total_active_for_checks = 0

    for c in categories:
        key = c["key"]
        leaders = c.get("leaders", [])[:10]
        cat_meta = checklist.get("categories", {}).get(key, {})
        local_names = LOCAL_LEADERS.get(key, [])
        leader_names = [l["name"] for l in leaders]
        missing_local = [n for n in local_names if n not in leader_names]
        if missing_local:
            raise SystemExit(f"LOCAL_LEADERS mismatch in {key}: {missing_local} not in snapshot leaders")

        leader_rows = []
        n_local = 0
        for l in leaders:
            is_local = l["name"] in local_names
            n_local += 1 if is_local else 0
            leader_rows.append({
                "rank": l["rank"], "name": l["name"], "score": l["score"],
                "kind": "local" if is_local else "big",
            })
        n_big = len(leaders) - n_local
        tot_big += n_big
        tot_local += n_local

        qs = c.get("questions", [])
        active = [q for q in qs if q.get("status") == "active"]
        retired = [q for q in qs if q.get("status") != "active"]
        act_total += len(active)
        ret_total += len(retired)

        ic = {"best": 0, "transactional": 0, "compare": 0, "choose": 0, "unset": 0}
        c_flags = {k: 0 for k in ("region", "price", "time", "franchise", "recommend_ending", "skill", "booking")}
        field_hits = {f["id"]: 0 for f in checklist.get("fields", [])}
        matched_q = 0
        unmatched_q = []
        for q in active:
            it = q.get("intent")
            k = it if it in ic and it else "unset"
            ic[k] += 1
            if q.get("score") is None:
                score_missing += 1
            total_active_for_checks += 1
            t = q.get("text") or ""
            if REGION_RE.search(t):
                c_flags["region"] += 1
            if PRICE_RE.search(t):
                c_flags["price"] += 1
            if TIME_RE.search(t):
                c_flags["time"] += 1
            if FRANCHISE_RE.search(t):
                c_flags["franchise"] += 1
            if RECOMMEND_ENDING_RE.search(t):
                c_flags["recommend_ending"] += 1
            if SKILL_RE.search(t):
                c_flags["skill"] += 1
            if BOOKING_RE.search(t):
                c_flags["booking"] += 1
            if REGION_RE.search(t):
                text_flags["region"] += 1
            if PRICE_RE.search(t):
                text_flags["price"] += 1
            if TIME_RE.search(t):
                text_flags["time"] += 1
            if FRANCHISE_RE.search(t):
                text_flags["franchise"] += 1
            if RECOMMEND_ENDING_RE.search(t):
                text_flags["recommend_ending"] += 1
            if SKILL_RE.search(t):
                text_flags["skill"] += 1
            # 플레이스 필수 항목(업체명·업종)은 모든 질문에 업종 단어가 들어가므로 active 전체가 매칭된다
            for f in checklist.get("fields", []):
                if f["id"] == "name":
                    field_hits["name"] += 1
            # 프랜차이즈·체인·브랜드·순위를 묻는 질문은 동네 가게의 플레이스 항목으로 답할 수 없어 매칭에서 뺀다
            if FRANCHISE_RE.search(t):
                fh = []
            else:
                cat_rules = dict(rules)
                cat_rules["intro"] = list(rules.get("intro", [])) + list(cat_meta.get("intro_words", []))
                fh = match_fields(t, cat_rules)
            for fid in fh:
                if fid in field_hits:
                    field_hits[fid] += 1
            if fh:
                matched_q += 1
            else:
                unmatched_q.append(q["slug"])
        for k in ic:
            intent_total[k] += ic[k]

        n_active = len(active)
        local_pct_v = pct(n_local, len(leaders))
        nonbest_pct = pct(n_active - ic["best"], n_active)
        nonbrand_pct = pct(n_active - c_flags["franchise"], n_active)
        blindspot_score = round(
            BLINDSPOT_WEIGHTS["local_pct"] * local_pct_v
            + BLINDSPOT_WEIGHTS["nonbest_pct"] * nonbest_pct
            + BLINDSPOT_WEIGHTS["nonbrand_pct"] * nonbrand_pct, 1)
        field_ids = [f["id"] for f in checklist.get("fields", [])]
        match_fields_hit = [fid for fid in field_ids if field_hits.get(fid, 0) > 0]
        blind_fields = [fid for fid in field_ids if field_hits.get(fid, 0) == 0]
        place_match = {
            "matched_questions": matched_q,
            "unmatched_questions": len(unmatched_q),
            "unmatched_slugs": unmatched_q,
            "match_rate": pct(matched_q, n_active),
            "field_hits": field_hits,
            "field_hits_pct": {fid: pct(field_hits.get(fid, 0), n_active) for fid in field_ids},
            "covered_fields": match_fields_hit,
            "blind_fields": blind_fields,
            "time_cues": c_flags["time"],
            "best_slot": "thu1900" if c_flags["time"] > 0 else "mon0900",
        }

        scored = [q["score"] for q in active if q.get("score") is not None]
        cat_rows.append({
            "key": key,
            "name_ko": c["name_ko"],
            "url": c.get("category_url") or c.get("url"),
            "week_start": c.get("week_start"),
            "total_questions": c.get("total_questions"),
            "active_questions": len(active),
            "retired_questions": len(retired),
            "intent": ic,
            "avg_score": round(sum(scored) / len(scored), 1) if scored else None,
            "scored_questions": len(scored),
            "text_flags": c_flags,
            "blindspot": {
                "score": blindspot_score,
                "local_pct": local_pct_v,
                "nonbest_pct": nonbest_pct,
                "nonbrand_pct": nonbrand_pct,
                "nonbest_n": n_active - ic["best"],
                "nonbrand_n": n_active - c_flags["franchise"],
                "active_questions": n_active,
            },
            "place_match": place_match,
            "slots": len(leaders),
            "big": n_big,
            "local": n_local,
            "local_pct": pct(n_local, len(leaders)),
            "big_pct": pct(n_big, len(leaders)),
            "leaders": leader_rows,
            "questions": [
                {"slug": q["slug"], "text": q["text"], "intent": q.get("intent"), "score": q.get("score"),
                 "url": q.get("question_url") or q.get("url")}
                for q in active
            ],
        })

    slots_total = sum(r["slots"] for r in cat_rows)
    assert slots_total == 150, slots_total
    assert act_total == meta.get("active_question_count"), (act_total, meta.get("active_question_count"))

    # 사각지대 지수 순위 (내림차순: 1위 = 가장 먼저 빈틈을 잡기 쉬운 업종)
    ranked = sorted(cat_rows, key=lambda r: (-r["blindspot"]["score"], -r["local"], r["key"]))
    for i, r in enumerate(ranked, 1):
        r["blindspot"]["rank"] = i
    blindspot_summary = {
        "formula": BLINDSPOT_FORMULA,
        "weights": BLINDSPOT_WEIGHTS,
        "ranking": [
            {"rank": r["blindspot"]["rank"], "key": r["key"], "name_ko": r["name_ko"],
             "score": r["blindspot"]["score"], "local_pct": r["blindspot"]["local_pct"],
             "nonbest_pct": r["blindspot"]["nonbest_pct"], "nonbrand_pct": r["blindspot"]["nonbrand_pct"],
             "match_rate": r["place_match"]["match_rate"]}
            for r in ranked
        ],
        "top3_easy": [{"rank": r["blindspot"]["rank"], "key": r["key"], "name_ko": r["name_ko"], "score": r["blindspot"]["score"]} for r in ranked[:3]],
        "top3_crowded": [{"rank": r["blindspot"]["rank"], "key": r["key"], "name_ko": r["name_ko"], "score": r["blindspot"]["score"]} for r in ranked[-3:][::-1]],
        "findings": {
            "region_word_questions": text_flags["region"],
            "active_questions": act_total,
            "big_slots": tot_big,
            "slots_total": slots_total,
            "big_pct": pct(tot_big, slots_total),
            "local_pct": pct(tot_local, slots_total),
            "franchise_questions": text_flags["franchise"],
        },
        "place_checklist_source": checklist.get("source_note"),
        "match_rules": rules,
        "post_slots": checklist.get("post_slots"),
    }

    # 정렬: 지역·독립 비중 내림차순 (같으면 지역 수, 이름) — categories 의 순서는 그대로 두고 blindspot.rank 로 순위 표시
    sorted_rows = sorted(cat_rows, key=lambda r: (-r["local"], -r["local_pct"], r["key"]))

    summary = {
        "generated_at": datetime.now(KST).isoformat(timespec="seconds"),
        "source": "GenRank.com API v2 snapshot (data/prescriptions.json)",
        "week_start": meta.get("week_start"),
        "methodology_version": meta.get("methodology_version"),
        "snapshot_generated_at": meta.get("generated_at"),
        "classification": {
            "rule": "상위 10곳(업종당) 150슬롯을 공개 홈페이지·가맹 정보 기준으로 수동 태깅. "
                    "'지역·독립' = 단일 또는 소수 매장의 개인·지역 브랜드 / '전국·대형' = 프랜차이즈 가맹·다점포, "
                    "대형 플랫폼, 대기업, 호텔·대학 기관, 글로벌 장비·교육 브랜드.",
            "local_count": tot_local,
            "big_count": tot_big,
            "slots": slots_total,
            "local_pct": pct(tot_local, slots_total),
            "big_pct": pct(tot_big, slots_total),
            "evidence": CLASSIFICATION_EVIDENCE,
        },
        "questions": {
            "active": act_total,
            "retired": ret_total,
            "collected": act_total + ret_total,
            "intent": intent_total,
            "intent_pct": {k: pct(v, act_total) for k, v in intent_total.items()},
            "score_missing": score_missing,
            "text_flags": {
                "region_words": text_flags["region"],
                "price_cues": text_flags["price"],
                "time_cues": text_flags["time"],
                "franchise_cues": text_flags["franchise"],
                "recommend_endings": text_flags["recommend_ending"],
                "skill_cues": text_flags["skill"],
                "total_checked": total_active_for_checks,
            },
        },
        "blindspot": blindspot_summary,
        "place_fields": checklist.get("fields"),
        "categories": sorted_rows,
    }

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
        f.write("\n")

    # ---- console summary ----
    print(f"wrote {OUT}")
    print(f"week {summary['week_start']} / methodology v{summary['methodology_version']}")
    print(f"slots {slots_total}: 전국·대형 {tot_big} ({summary['classification']['big_pct']}%) / "
          f"지역·독립 {tot_local} ({summary['classification']['local_pct']}%)")
    print(f"active questions {act_total} (retired {ret_total}), intent: {intent_total}")
    print(f"text flags: {summary['questions']['text_flags']}")
    print("by category (local desc):")
    for r in sorted_rows:
        bs = r["blindspot"]
        pm = r["place_match"]
        print(f"  {r['key']:30s} local {r['local']}/{r['slots']}  active {r['active_questions']:2d}  "
              f"intent {r['intent']}  avg {r['avg_score']}  "
              f"blindspot {bs['score']:5.1f} (#{bs['rank']})  match {pm['match_rate']:5.1f}% blind {pm['blind_fields']}")
    print("blindspot top3 easy:", [(x['name_ko'], x['score']) for x in blindspot_summary['top3_easy']])
    print("blindspot top3 crowded:", [(x['name_ko'], x['score']) for x in blindspot_summary['top3_crowded']])


if __name__ == "__main__":
    main()
