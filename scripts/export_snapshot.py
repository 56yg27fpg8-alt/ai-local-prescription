#!/usr/bin/env python3
"""Refresh data/prescriptions.json from the live GenRank.com API v2.

Usage:
    GENRANK_API_KEY=... python scripts/export_snapshot.py

Calls (all GET, language=ko):
    /runs?language=ko&weeks=2
    /categories/{key}/questions?language=ko&limit=200
    /categories/{key}/rankings?language=ko&limit=10

Only the 15 neighborhood-business categories below are kept (30 API calls per run;
the contest key allows 30/min, so the script sleeps 2.2s between calls).
The API key is read from the environment and never written anywhere.
Source: GenRank.com
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import urllib.error

BASE = "https://www.genrank.com/api/v2"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "prescriptions.json")

KEYS = [
    "places-cafes", "places-dining", "places-study-cafes",
    "services-education-art", "services-education-english",
    "services-beauty-hair", "services-beauty-nails", "services-beauty-skincare",
    "services-fitness-gyms", "services-fitness-yoga",
    "services-pets-vets", "services-pets-grooming",
    "services-home-cleaning", "services-home-remodeling",
    "services-events-photography",
]


def get(path, params, key):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + key,
        "Accept": "application/json",
        "User-Agent": "local-ai-prescription-export/1.0",
    })
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8")), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After") or 20)
                print("429 rate limited, waiting %ds" % wait, flush=True)
                time.sleep(min(wait + 1, 60))
                continue
            print("HTTP %s on %s" % (e.code, path), flush=True)
            return None, {}
        except Exception as e:  # network error
            print("error on %s: %s" % (path, type(e).__name__), flush=True)
            time.sleep(3)
    return None, {}


def main():
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        sys.exit("GENRANK_API_KEY is not set")
    runs, _ = get("/runs", {"language": "ko", "weeks": 2}, key)
    if not runs:
        sys.exit("could not read /runs")

    cats = []
    for k in KEYS:
        q, _ = get("/categories/%s/questions" % k, {"language": "ko", "limit": 200}, key)
        time.sleep(2.2)
        r, _ = get("/categories/%s/rankings" % k, {"language": "ko", "limit": 10}, key)
        time.sleep(2.2)
        if not q or not r:
            sys.exit("could not read category " + k)
        rows = []
        for x in q["questions"]:
            rows.append({
                "slug": x["slug"], "text": x["text"], "intent": x.get("intent"), "status": x.get("status"),
                "score": (x.get("rank") or {}).get("score"),
                "url": "https://www.genrank.com/ko-kr/q/" + x["slug"],
                "question_url": "https://www.genrank.com/ko-kr/q/" + x["slug"],
                "first_measured_week": x.get("first_measured_week"),
                "weeks_measured": x.get("weeks_measured"),
            })
        rows.sort(key=lambda a: (a["score"] is None, -(a["score"] or 0), a["slug"]))
        active = [a for a in rows if a["status"] == "active"]
        cats.append({
            "key": k,
            "category_key": k,
            "name_ko": q["category"].get("name_ko"),
            "name_en": q["category"].get("name_en"),
            "url": "https://www.genrank.com/ko-kr/c/" + k,
            "category_url": "https://www.genrank.com/ko-kr/c/" + k,
            "total_questions": q.get("total"),
            "active_questions": len(active),
            "total_ranked": r.get("total"),
            "week_start": r.get("week_start"),
            "questions": rows,
            "leaders": [{"rank": x["rank"], "name": x["name"], "slug": x["slug"], "score": round(x["score"], 2)} for x in r["rankings"][:10]],
        })
        print(k, "ok — active questions", len(active), flush=True)

    out = {
        "meta": {
            "title": "오픈 5분 전 AI 사각지대 레이더",
            "source": "GenRank.com",
            "source_url": "https://www.genrank.com",
            "language": "ko",
            "week_start": cats[0]["week_start"] or runs["runs"][0].get("week_start"),
            "methodology_version": runs["meta"].get("methodology_version"),
            "generated_at": runs["meta"].get("generated_at"),
            "api_base": BASE,
            "api_routes": [
                "GET /runs?language=ko&weeks=2",
                "GET /categories/{key}/questions?language=ko&limit=200",
                "GET /categories/{key}/rankings?language=ko&limit=10",
            ],
            "category_count": len(cats),
            "active_question_count": sum(c["active_questions"] for c in cats),
            "snapshot_note": "GenRank.com API v2 응답 스냅샷. 측정 주는 매주 일요일 00:00(KST)에 시작합니다.",
        },
        "categories": cats,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", OUT, "— week", out["meta"]["week_start"], "— active questions", out["meta"]["active_question_count"])


if __name__ == "__main__":
    main()
