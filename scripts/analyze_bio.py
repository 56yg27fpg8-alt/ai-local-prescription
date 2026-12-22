#!/usr/bin/env python3
"""「소개글 가위질」 데이터 빌드 — data/scissors_data.json.

data/genrank_snapshot.json(=data/prescriptions.json, GenRank.com API v2 한국어 스냅샷)의
활성 질문 128개와 상위 10곳 150슬롯을 읽어, scripts/scissors_lexicon.py의 빨간펜(취소) 사전과
초록 형광펜(보존) 사전에 '실측 빈도'를 붙입니다. 지어낸 수치는 없습니다.

산출:
  data/scissors_data.json
    meta        측정 주 · 방법론 · 활성 질문 128 · 업종 15 · 상위 슬롯 150 · 지역명 질문 0 등
    cut_terms   취소 사전 50여 개: 질문 128개 중 몇 개에 나오는지, 업종별 몇 개인지, 실제 예시 질문+GenRank 원문 URL
    cats[15]    업종별: 보존(초록) 단어 + 근거 질문, 보호 단어(업종명), 조건 예시, 예시 소개글, 기본 동네

실행:
    python scripts/analyze_bio.py
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import scissors_lexicon as LX  # noqa: E402

# analyze_slots.py 와 같은 단서: '프랜차이즈|체인|브랜드' 가 든 질문은 체인·브랜드 질문으로 본다.
FRANCHISE_RE = re.compile(r"프랜차이즈|체인|브랜드")

SNAP = os.path.join(ROOT, "data", "genrank_snapshot.json")
ANALYSIS = os.path.join(ROOT, "data", "slot_analysis.json")
OUT = os.path.join(ROOT, "data", "scissors_data.json")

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


def q_url(q, cat):
    return q.get("question_url") or q.get("url") or f"https://www.genrank.com/ko-kr/q/{q.get('slug')}"


def main() -> None:
    with open(SNAP, encoding="utf-8") as f:
        snap = json.load(f)
    an = None
    if os.path.exists(ANALYSIS):
        with open(ANALYSIS, encoding="utf-8") as f:
            an = json.load(f)

    cats = snap["categories"]
    cat_keys = [c["key"] for c in cats]
    name_by_key = {c["key"]: c["name_ko"] for c in cats}
    short_by_key = {c["key"]: SHORT.get(c["key"], c["name_ko"]) for c in cats}
    url_by_key = {c["key"]: (c.get("category_url") or c.get("url")) for c in cats}

    # 활성 질문 전수 (128개)
    active = []
    nf_total_by_cat = {}
    for c in cats:
        nf = 0
        for q in c["questions"]:
            if q.get("status") == "active":
                active.append((c["key"], q))
                if not FRANCHISE_RE.search(q["text"]):
                    nf += 1
        nf_total_by_cat[c["key"]] = nf
    n_active = len(active)

    # 상위 10곳 150슬롯
    leaders = []
    for c in cats:
        for l in c["leaders"][:10]:
            leaders.append((c["key"], l))
    n_leaders = len(leaders)

    # ── 취소(빨간펜) 사전 실측 ──────────────────────────────────────────
    cut_terms = []
    for tid, label, pat in LX.CUT_TERMS:
        rx = re.compile("(?:" + pat + ")" + LX.TAIL)
        hits_all = []
        by_cat = {}
        by_cat_nf = {}
        for ck, q in active:
            if rx.search(q["text"]):
                hits_all.append((ck, q))
                by_cat[ck] = by_cat.get(ck, 0) + 1
                if not FRANCHISE_RE.search(q["text"]):
                    by_cat_nf[ck] = by_cat_nf.get(ck, 0) + 1
        leader_hits = sum(1 for ck, l in leaders if rx.search(l["name"]))
        # 예시 질문: 질문 영향력(score) 높은 순 3개
        def _sc(item):
            s = item[1].get("score")
            return s if isinstance(s, (int, float)) else -1
        hits_sorted = sorted(hits_all, key=_sc, reverse=True)[:3]
        examples = [{
            "c": ck, "s": q.get("slug"), "t": q["text"], "u": q_url(q, ck),
            "sc": q.get("score"), "cat": short_by_key[ck],
        } for ck, q in hits_sorted]
        cut_terms.append({
            "id": tid,
            "label": label,
            "pat": pat,
            "q_all": len(hits_all),
            "pct": round(len(hits_all) * 100.0 / n_active, 1) if n_active else 0.0,
            "by_cat": by_cat,
            "by_cat_nf": by_cat_nf,
            "leaders": leader_hits,
            "examples": examples,
        })

    # ── 업종별: 보존(초록) 단어 · 보호 단어 · 조건 · 예시 소개글 ─────────────
    out_cats = {}
    warnings = []
    for c in cats:
        key = c["key"]
        qs = [q for q in c["questions"] if q.get("status") == "active"]
        keep_out = []
        for term, pat in LX.KEEP_TERMS.get(key, []):
            rx = re.compile(pat)
            hits = [q for q in qs if rx.search(q["text"])]
            if not hits:
                warnings.append(f"keep term not in questions: {key} / {term}")
                continue
            def _sc(item):
                s = item.get("score")
                return s if isinstance(s, (int, float)) else -1
            hits_sorted = sorted(hits, key=_sc, reverse=True)[:3]
            keep_out.append({
                "t": term,
                "pat": pat,
                "n": len(hits),
                "q": [{"s": q.get("slug"), "t": q["text"], "u": q_url(q, key), "sc": q.get("score")} for q in hits_sorted],
            })
        cond, presets = LX.CONDITION.get(key, ("", []))
        def _scq(q):
            v = q.get("score")
            return v if isinstance(v, (int, float)) else -1
        top_q = max(qs, key=_scq) if qs else None
        out_cats[key] = {
            "key": key,
            "name_ko": c["name_ko"],
            "short": short_by_key[key],
            "url": url_by_key[key],
            "week_start": c.get("week_start") or snap["meta"].get("week_start"),
            "questions": len(qs),
            "nf_questions": nf_total_by_cat.get(key, len(qs)),
            "protected": LX.PROTECTED.get(key, []),
            "keep": keep_out,
            "condition": cond,
            "presets": presets,
            "example_bio": LX.EXAMPLE_BIO.get(key, ""),
            "top_question": ({"s": top_q.get("slug"), "t": top_q["text"], "u": q_url(top_q, key), "sc": top_q.get("score")} if top_q else None),
            "dong": LX.DEFAULT_DONG,
            "leaders": [{"rank": l.get("rank"), "name": l.get("name"), "score": l.get("score")} for l in c["leaders"][:10]],
        }

    # ── 실측 사실(첫 화면 문구에 쓰는 수치) ───────────────────────────────
    facts = {
        "active_questions": n_active,
        "categories": len(cats),
        "slots": n_leaders,
    }
    if an:
        qf = an.get("questions", {})
        cls = an.get("classification", {})
        facts.update({
            "region_word_questions": qf.get("text_flags", {}).get("region_words", 0),
            "recommend_endings": qf.get("text_flags", {}).get("recommend_endings", 0),
            "recommend_endings_pct": round(qf.get("text_flags", {}).get("recommend_endings", 0) * 100.0 / n_active, 1),
            "franchise_cues": qf.get("text_flags", {}).get("franchise_cues", 0),
            "big_slots": cls.get("big_count", 0),
            "local_slots": cls.get("local_count", 0),
            "big_pct": cls.get("big_pct", 0.0),
            "local_pct": cls.get("local_pct", 0.0),
        })

    # ── 역발상 실측 발견 (대비 카드 · 전부 활성 질문 128개 원문에서 그대로 센 숫자) ──
    def _score(q):
        v = q.get("score")
        return v if isinstance(v, (int, float)) else -1

    zero_terms = [t for t in cut_terms if t["q_all"] == 0]
    term_hits_total = sum(t["q_all"] for t in cut_terms)
    top_words_out = []
    for w in ["추천", "좋은", "잘하는", "브랜드", "업체", "맛있는"]:
        hits = [(ck, q) for ck, q in active if w in q["text"]]
        hits.sort(key=lambda it: _score(it[1]), reverse=True)
        ex_ck, ex_q = hits[0] if hits else (None, None)
        top_words_out.append({
            "word": w,
            "count": len(hits),
            "pct": round(len(hits) * 100.0 / n_active, 1) if n_active else 0.0,
            "example": ({"c": ex_ck, "s": ex_q.get("slug"), "t": ex_q["text"], "u": q_url(ex_q, ex_ck)} if ex_q else None),
        })
    zero_candidates = ["최고", "완벽", "친절", "체계적", "커리큘럼"]
    zero_map = {t["label"]: t for t in zero_terms}
    zero_examples = [lbl for lbl in zero_candidates if lbl in zero_map]
    default_cat_url = url_by_key.get("services-education-art") or url_by_key.get(cat_keys[0])
    discovery = {
        "n_questions": n_active,
        "cut_terms_total": len(cut_terms),
        "zero_terms": len(zero_terms),
        "zero_pct": 0.0,
        "zero_labels": [t["label"] for t in zero_terms],
        "zero_examples": zero_examples,
        "term_hits_total": term_hits_total,
        "top_word": top_words_out[0]["word"],
        "top_word_count": top_words_out[0]["count"],
        "top_word_pct": top_words_out[0]["pct"],
        "top_word_share_of_hits": round(top_words_out[0]["count"] * 100.0 / term_hits_total, 1) if term_hits_total else 0.0,
        "top_words": top_words_out,
        "zero_rows": [{"word": lbl, "count": 0, "pct": 0.0, "url": default_cat_url,
                       "cat": short_by_key.get("services-education-art", "미술학원")} for lbl in zero_examples],
        "region_word_questions": facts.get("region_word_questions", 0),
        "note": "data/genrank_snapshot.json 활성 질문 128개 원문에서 문자열 포함 빈도로 직접 센 값입니다(지어낸 수치 없음).",
    }

    out = {
        "meta": {
            "app": "소개글 가위질",
            "subtitle": "내 가게 소개글에서 AI가 이미 뺏어 간 뻔한 말만 빨간 줄로 지워 드립니다",
            "source": "GenRank.com",
            "source_url": "https://www.genrank.com",
            "week_start": snap["meta"].get("week_start"),
            "methodology_version": snap["meta"].get("methodology_version"),
            "generated_at": snap["meta"].get("generated_at"),
            "snapshot_note": snap["meta"].get("snapshot_note", ""),
            "saturated_pct": LX.SATURATED_PCT,
            "default_dong": LX.DEFAULT_DONG,
            "default_cat": "services-education-art",
            "facts": facts,
        },
        "cut_terms": cut_terms,
        "discovery": discovery,
        "cats": out_cats,
    }

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

    print(f"wrote {OUT} ({os.path.getsize(OUT)} bytes)")
    print(f"active questions {n_active} · leaders {n_leaders} · cut terms {len(cut_terms)}")
    zero = [t["label"] for t in cut_terms if t["q_all"] == 0]
    nz = [(t["label"], t["q_all"]) for t in cut_terms if t["q_all"] > 0]
    print(f"cut terms with 0 questions ({len(zero)}): {' · '.join(zero)}")
    print("cut terms with >0 questions:", nz)
    print("discovery:", {k: discovery[k] for k in ("zero_terms", "cut_terms_total", "term_hits_total", "top_word", "top_word_count", "top_word_pct", "top_word_share_of_hits")})
    print("  top words:", [(w["word"], w["count"], w["pct"]) for w in discovery["top_words"]])
    print("  zero examples:", discovery["zero_examples"])
    for k in cat_keys:
        cc = out_cats[k]
        print(f"  {k:32s} keep {len(cc['keep']):2d} · protected {len(cc['protected'])} · q {cc['questions']}")
    if warnings:
        print("WARN:")
        for w in warnings:
            print("  ", w)


if __name__ == "__main__":
    main()
