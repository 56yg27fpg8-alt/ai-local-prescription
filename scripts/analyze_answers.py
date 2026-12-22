#!/usr/bin/env python3
"""「소개글 가위질」 7차 — AI 답변 원문 768편 전수 분석.

입력:  data/answers_snapshot.json   (scripts/fetch_answers.py 가 GenRank.com API v2
       GET /questions/results?slugs=…&language=ko 로 받아 저장한 실제 답변 원문)
       data/genrank_snapshot.json   (활성 질문 128개 원문 — 질문 쪽 대조용)
출력:  data/answer_analysis.json

정의(모두 재현 가능하도록 이 파일에 고정):
  · 답변 1편 = 한 질문에 대한 한 AI 모델의 response_text (128 질문 × 6 모델 = 768편)
  · ‘가게를 대지 않은 답변’ = API가 그 답변에서 뽑은 entity(entities[])가 0곳
  · ‘지역 되묻기만 한 답변’ = entities[] 가 0곳  AND  길이 400자 미만  AND
    본문에 지역/동네/도시/가까운 역 같은 지명 단어가 하나 이상 (159편 전부 해당, 최장 247자)
  · 단어 빈도 = 답변 원문(response_text)에 대한 정규식 포함 여부(포함한 답변 수 / 768)

실행:
    python scripts/analyze_answers.py
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ANS = os.path.join(ROOT, "data", "answers_snapshot.json")
SNAP = os.path.join(ROOT, "data", "genrank_snapshot.json")
OUT = os.path.join(ROOT, "data", "answer_analysis.json")

REGION_WORD_RE = re.compile(r"지역|동네|도시|가까운\s?역")

# 단어 실측에 쓰는 정규식 — 모두 본문 문자열 포함 여부
WORD_DEFS = [
    ("가격", "가격·비용·요금·단가", r"가격|비용|요금|단가"),
    ("예약", "예약", r"예약"),
    ("영업시간", "영업시간·운영시간", r"영업\s?시간|운영\s?시간|오픈\s?시간|마감\s?시간"),
    ("주차", "주차", r"주차"),
    ("최고", "최고", r"최고"),
    ("친절", "친절", r"친절"),
    ("전화", "전화·연락처", r"전화|연락처"),
    ("깨끗", "깨끗·청결", r"깨끗|청결"),
    ("취소", "취소·환불", r"취소|환불|위약금"),
    ("서울", "서울", r"서울"),
    ("전주", "전주", r"전주"),
]

# ‘가게 기본 정보 4종’ 중 하나라도 말한 답변
BASIC_DEFS = [
    ("hours", "영업시간·휴무", r"영업\s?시간|운영\s?시간|오픈\s?시간|마감\s?시간|휴무|브레이크\s?타임"),
    ("parking", "주차", r"주차"),
    ("phone", "전화", r"전화|연락처"),
    ("address", "주소", r"주소|번지|도로명"),
]

# 질문 128개 쪽 대조용 정규식 (같은 단어가 질문에 몇 개 나오는지)
Q_WORD_DEFS = [
    ("가격", r"가격|비용|요금|단가"),
    ("예약", r"예약"),
    ("영업시간", r"영업\s?시간|운영\s?시간"),
    ("주차", r"주차"),
    ("최고", r"최고"),
    ("친절", r"친절"),
]


def excerpt(text: str, m: re.Match, pad: int = 26) -> str:
    s = max(0, m.start() - pad)
    e = min(len(text), m.end() + pad)
    out = text[s:e].replace("\n", " ").strip()
    return ("…" if s > 0 else "") + out + ("…" if e < len(text) else "")


def main() -> None:
    with open(ANS, encoding="utf-8") as f:
        ans = json.load(f)
    with open(SNAP, encoding="utf-8") as f:
        snap = json.load(f)

    qs = ans["questions"]
    a_meta = ans["meta"]
    responses = [(q, r) for q in qs for r in q["responses"]]
    N_Q = len(qs)
    N_A = len(responses)
    models = [m for m in (qs[0]["models"] if qs else [])]
    model_name = {m["model_id"]: m.get("name") or m["model_id"] for m in models}
    model_count = Counter(r["model_id"] for _, r in responses)

    # ------------------------------------------------------------------
    # A. 가게를 대지 않고 ‘어느 지역에서 찾으세요?’라고 되묻기만 한 답변
    # ------------------------------------------------------------------
    no_entity = [(q, r) for q, r in responses if not r.get("entities")]
    askback = [(q, r) for q, r in no_entity if len(r["response_text"]) < 400 and REGION_WORD_RE.search(r["response_text"])]
    guide_only = [(q, r) for q, r in no_entity if (q, r) not in askback]

    ab_by_model = Counter(r["model_id"] for _, r in askback)
    ab_by_q = Counter(q["slug"] for q, r in askback)
    ab_by_cat = Counter(q["category_name"] for q, r in askback)
    cat_total = Counter(q["category_name"] for q in qs for _ in q["responses"])

    def peri_model(mid: str, n: int) -> dict:
        return {
            "model_id": mid,
            "name": model_name.get(mid, mid),
            "askback": n,
            "answers": model_count[mid],
            "pct": round(n * 100.0 / model_count[mid], 1) if model_count[mid] else 0.0,
            "per_question_ratio": f"{n}/{model_count[mid]}",
        }

    ab_models = sorted([peri_model(mid, ab_by_model.get(mid, 0)) for mid in model_count], key=lambda x: -x["askback"])

    # 예시 답변 (모델별 대표 1개, 되묻기만 한 답변)
    ab_examples = []
    seen_models = set()
    for q, r in askback:
        if r["model_id"] in seen_models:
            continue
        seen_models.add(r["model_id"])
        ab_examples.append({
            "slug": q["slug"], "question": q["text"], "question_url": q["question_url"],
            "category": q["category_name"], "model_id": r["model_id"], "model_name": model_name.get(r["model_id"], r["model_id"]),
            "response_excerpt": r["response_text"].strip()[:180],
        })
        if len(ab_examples) >= 4:
            break

    # 되묻기 많은 질문 예시 (대표 질문 원문 링크용)
    ab_q_rows = []
    for slug, n in ab_by_q.most_common():
        qq = next(x for x in qs if x["slug"] == slug)
        ab_q_rows.append({"slug": slug, "question": qq["text"], "question_url": qq["question_url"],
                          "category": qq["category_name"], "askback_count": n})
        if len(ab_q_rows) >= 8:
            break

    askback_block = {
        "answers_total": N_A,
        "questions_total": N_Q,
        "askback_only": len(askback),
        "askback_pct": round(len(askback) * 100.0 / N_A, 1),
        "no_entity_answers": len(no_entity),
        "no_entity_pct": round(len(no_entity) * 100.0 / N_A, 1),
        "guide_only_answers": len(guide_only),
        "guide_only_pct": round(len(guide_only) * 100.0 / N_A, 1),
        "questions_with_askback": len(ab_by_q),
        "questions_with_askback_pct": round(len(ab_by_q) * 100.0 / N_Q, 1),
        "by_model": ab_models,
        "by_category": [{"category": c, "askback": n, "answers": cat_total.get(c, 0), "pct": round(n * 100.0 / cat_total.get(c, 1), 1)}
                        for c, n in ab_by_cat.most_common()],
        "top_questions": ab_q_rows,
        "examples": ab_examples,
        "definition": "entities[] 가 0곳(가게를 한 곳도 대지 않음) AND 답변 길이 400자 미만 AND 본문에 지역/동네/도시/가까운 역 단어 포함",
    }

    # ------------------------------------------------------------------
    # B. AI 답변 768편에 나온 단어 실측
    # ------------------------------------------------------------------
    words = []
    for key, label, pat in WORD_DEFS:
        rx = re.compile(pat, re.I)
        hits = [(q, r, rx.search(r["response_text"])) for q, r in responses if rx.search(r["response_text"])]
        ex = None
        if hits:
            q0, r0, m0 = hits[0]
            ex = {"slug": q0["slug"], "question": q0["text"], "question_url": q0["question_url"],
                  "model_name": model_name.get(r0["model_id"], r0["model_id"]), "excerpt": excerpt(r0["response_text"], m0)}
        # 대표 링크용: 가능하면 식당·미용실 등 대표 업종 말고 서로 다른 질문
        qlinks = []
        seen = set()
        for q0, r0, m0 in hits:
            if q0["slug"] in seen:
                continue
            seen.add(q0["slug"])
            qlinks.append({"slug": q0["slug"], "question": q0["text"], "question_url": q0["question_url"],
                           "category": q0["category_name"], "model_name": model_name.get(r0["model_id"], r0["model_id"]),
                           "excerpt": excerpt(r0["response_text"], m0)})
            if len(qlinks) >= 3:
                break
        words.append({
            "key": key, "label": label, "pat": pat,
            "count": len(hits), "total": N_A, "pct": round(len(hits) * 100.0 / N_A, 1),
            "example": ex, "question_links": qlinks,
        })
    word_by_key = {w["key"]: w for w in words}

    # ------------------------------------------------------------------
    # C. 가게 기본 정보 4종(영업시간·주차·전화·주소) 언급
    # ------------------------------------------------------------------
    basic_hit = Counter()
    basic_any = 0
    for q, r in responses:
        t = r["response_text"]
        hit = False
        for key, label, pat in BASIC_DEFS:
            if re.search(pat, t):
                basic_hit[key] += 1
                hit = True
        if hit:
            basic_any += 1
    basic = {
        "items": [{"key": k, "label": lab, "count": basic_hit.get(k, 0),
                   "pct": round(basic_hit.get(k, 0) * 100.0 / N_A, 1)} for k, lab, _ in BASIC_DEFS],
        "any_count": basic_any,
        "any_pct": round(basic_any * 100.0 / N_A, 1),
        "none_count": N_A - basic_any,
        "none_pct": round((N_A - basic_any) * 100.0 / N_A, 1),
        "definition": "영업시간·휴무 / 주차 / 전화·연락처 / 주소 중 하나라도 답변 원문에 나온 답변 수",
    }

    # ------------------------------------------------------------------
    # D. 질문 128개 쪽 대조 (같은 단어가 질문에 몇 개인지)
    # ------------------------------------------------------------------
    q_texts = [q["text"] for c in snap["categories"] for q in c["questions"] if q.get("status") == "active"]
    q_side = []
    for key, pat in Q_WORD_DEFS:
        rx = re.compile(pat, re.I)
        hit = [t for t in q_texts if rx.search(t)]
        q_side.append({"key": key, "questions": len(hit), "total": len(q_texts),
                       "pct": round(len(hit) * 100.0 / len(q_texts), 1)})
    region_q = sum(1 for t in q_texts if re.search(r"지역|동네|근처|주변|인근", t))

    # ------------------------------------------------------------------
    # 출력
    # ------------------------------------------------------------------
    out = {
        "meta": {
            "title": "소개글 가위질 — AI 답변 원문 768편 전수 실측",
            "source": "GenRank.com",
            "source_url": "https://www.genrank.com",
            "api_route": "GET /questions/results?slugs=…&language=ko (25개씩 6회) · GET /runs?language=ko&weeks=3",
            "week_start": a_meta.get("week_start"),
            "methodology_version": (a_meta.get("methodology_version")
                                    or next((q.get("methodology_version") for q in qs if q.get("methodology_version")), None)
                                    or snap["meta"].get("methodology_version")),
            "fetched_at": a_meta.get("fetched_at"),
            "fetched_at_kst": a_meta.get("fetched_at_kst"),
            "question_count": N_Q,
            "answer_count": N_A,
            "ok_answers": a_meta.get("ok_response_count"),
            "models": [{"model_id": mid, "name": model_name.get(mid, mid), "answers": model_count[mid]} for mid in model_count],
            "answer_chars_total": sum(len(r["response_text"]) for _, r in responses),
            "answer_chars_avg": round(sum(len(r["response_text"]) for _, r in responses) / max(1, N_A)),
            "reproduce": ["python scripts/fetch_answers.py", "python scripts/analyze_answers.py"],
            "snapshot_file": "data/answers_snapshot.json (768 responses, response_text 원문)",
            "definition_note": "모든 수치는 data/answers_snapshot.json 원문에서 이 스크립트가 정규식 포함 여부로 다시 센 값입니다(지어낸 수치 0).",
        },
        "askback": askback_block,
        "words": words,
        "basic_info": basic,
        "question_side": {"words": q_side, "region_word_questions": region_q, "questions_total": len(q_texts)},
        "headline": {
            "askback_only": len(askback), "askback_pct": round(len(askback) * 100.0 / N_A, 1),
            "answers": N_A, "questions": N_Q,
            "gaji": word_by_key["가격"]["count"], "gaji_pct": word_by_key["가격"]["pct"],
            "yeyak": word_by_key["예약"]["count"], "yeyak_pct": word_by_key["예약"]["pct"],
            "chinjeol": word_by_key["친절"]["count"], "chinjeol_pct": word_by_key["친절"]["pct"],
            "jucha": word_by_key["주차"]["count"], "jucha_pct": word_by_key["주차"]["pct"],
            "yeongup": word_by_key["영업시간"]["count"], "yeongup_pct": word_by_key["영업시간"]["pct"],
            "choigo": word_by_key["최고"]["count"], "choigo_pct": word_by_key["최고"]["pct"],
            "seoul": word_by_key["서울"]["count"], "seoul_pct": word_by_key["서울"]["pct"],
            "jeonju": word_by_key["전주"]["count"], "jeonju_pct": word_by_key["전주"]["pct"],
        },
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {OUT} ({os.path.getsize(OUT)} bytes)")
    print("askback:", {k: askback_block[k] for k in ("askback_only", "askback_pct", "no_entity_answers", "guide_only_answers", "questions_with_askback", "questions_with_askback_pct")})
    print("askback by model:", [(m["name"], m["askback"], m["answers"], m["pct"]) for m in ab_models])
    print("words:", [(w["label"], w["count"], w["pct"]) for w in words])
    print("basic:", basic["any_count"], basic["any_pct"], "none", basic["none_pct"], [(i["label"], i["count"]) for i in basic["items"]])
    print("q side:", [(x["key"], x["questions"]) for x in q_side], "region_q", region_q)


if __name__ == "__main__":
    main()
