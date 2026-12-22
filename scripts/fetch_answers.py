#!/usr/bin/env python3
"""GenRank.com API v2 — 실제 AI 답변 원문 수집 (「소개글 가위질」 7차).

`data/genrank_snapshot.json`의 15개 업종 활성 질문 128개의 **실제 AI 답변 원문**을
`GET /questions/results?slugs=…&language=ko` (최대 50개 일괄)로 받아
`data/answers_snapshot.json`에 저장합니다. 이 파일이 `scripts/analyze_answers.py`의
유일한 입력이며, 화면·README의 모든 답변 분석 수치는 이 원문에서 다시 셉니다.

- 키는 환경변수 GENRANK_API_KEY 로만 읽습니다 (저장소·화면에 절대 쓰지 않음).
- 대회용 한도: 분당 30건 / 하루 1,000건. `/questions/results` 는 반환한 질문 수만큼 차감
  (질문 128개 → 128건). 요청 사이 2.2초 대기, 429 는 Retry-After 만큼 대기 후 재시도.
- 실행:
    GENRANK_API_KEY="$GENRANK_API_KEY" python scripts/fetch_answers.py
    python scripts/fetch_answers.py --week 2026-12-20   # 특정 측정 주 재현
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SNAP = os.path.join(ROOT, "data", "genrank_snapshot.json")
OUT = os.path.join(ROOT, "data", "answers_snapshot.json")
API = os.environ.get("GENRANK_API_BASE", "https://www.genrank.com/api/v2")
BATCH = 25  # 128개 활성 질문 → 6회 요청 (URL 길이·한도 모두 안전)


def get_json(path: str, params: dict, key: str, tries: int = 4) -> tuple[dict, dict]:
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": "genrank-0396-bio-scissors/7.0 (https://github.com/56yg27fpg8-alt/ai-local-prescription)",
        })
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                headers = {k.lower(): v for k, v in r.headers.items()}
                return json.loads(r.read().decode("utf-8")), headers
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            if e.code == 429:
                wait = 20
                try:
                    wait = int(json.loads(body).get("retry_after_seconds") or 20)
                except Exception:
                    pass
                wait = min(wait, 65)
                print(f"  429 RATE_LIMITED — {wait}s 대기 후 재시도 ({attempt + 1}/{tries})", flush=True)
                time.sleep(wait + 1)
                continue
            if e.code in (500, 503) and attempt < tries - 1:
                time.sleep(4 * (attempt + 1))
                continue
            raise RuntimeError(f"HTTP {e.code} {path}: {body[:300]}")
        except urllib.error.URLError as e:
            if attempt < tries - 1:
                time.sleep(4 * (attempt + 1))
                continue
            raise RuntimeError(f"URLError {path}: {e}")
    raise RuntimeError(f"failed after {tries} tries: {path}")


def slim_response(r: dict) -> dict:
    """답변 원문 + 분석에 필요한 필드만 보존 (응답 크기 절감)."""
    return {
        "model_id": r.get("model_id"),
        "measured_at": r.get("measured_at"),
        "week_start": r.get("week_start"),
        "route": r.get("route"),
        "status": r.get("status"),
        "response_text": r.get("response_text") or "",
        "entities": [{"slug": e.get("slug"), "name": e.get("name"), "rank": e.get("rank")}
                     for e in (r.get("entities") or [])][:12],
        "citations": [{"url": c.get("url"), "domain": c.get("domain"), "title": c.get("title")}
                      for c in (r.get("citations") or [])][:10],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", default="", help="측정 주 (YYYY-MM-DD, 기본: API 최신)")
    ap.add_argument("--limit", type=int, default=0, help="디버그용 질문 수 제한")
    args = ap.parse_args()

    key = os.environ.get("GENRANK_API_KEY", "")
    if not key:
        sys.exit("GENRANK_API_KEY 환경변수가 비어 있습니다. GENRANK_API_KEY=\"$GENRANK_API_KEY\" python scripts/fetch_answers.py 로 실행하세요.")

    with open(SNAP, encoding="utf-8") as f:
        snap = json.load(f)

    # 1) /runs — 최신 완료 주 확인 (새 측정 주 감지의 원천)
    runs, rh = get_json("/runs", {"language": "ko", "scope": "national", "weeks": 3}, key)
    run_list = runs.get("runs") or []
    completed = [r for r in run_list if r.get("status") == "completed"]
    latest_week = args.week or (completed[0]["week_start"] if completed else snap["meta"]["week_start"])
    print(f"/runs latest completed week: {latest_week}  (runs: {[(r.get('week_start'), r.get('status'), r.get('questions_completed')) for r in run_list]})")
    time.sleep(1.0)

    # 2) 질문 목록 (업종 × 활성 질문 128)
    want = []
    for c in snap["categories"]:
        for q in c["questions"]:
            if q.get("status") == "active":
                want.append({"slug": q["slug"], "text": q["text"], "category_key": c["key"],
                             "category_name": c["name_ko"], "question_url": q.get("question_url") or q.get("url"),
                             "intent": q.get("intent")})
    if args.limit:
        want = want[: args.limit]
    print(f"active questions to fetch: {len(want)}")

    results: dict[str, dict] = {}
    missing: list[str] = []
    batches = [want[i:i + BATCH] for i in range(0, len(want), BATCH)]
    for bi, batch in enumerate(batches):
        params = {"slugs": ",".join(q["slug"] for q in batch), "language": "ko"}
        data, h = get_json("/questions/results", params, key)
        got = data.get("results") or []
        for r in got:
            slug = r["question"]["slug"]
            results[slug] = {
                "slug": slug,
                "text": r["question"]["text"],
                "intent": r["question"].get("intent"),
                "week_start": r.get("week_start"),
                "methodology_version": r.get("methodology_version"),
                "models": [{"model_id": m.get("model_id"), "name": m.get("name"), "provider": m.get("provider")}
                           for m in (r.get("models") or [])],
                "responses": [slim_response(x) for x in (r.get("responses") or [])],
            }
        missing += data.get("missing") or []
        print(f"  batch {bi + 1}/{len(batches)}: {len(got)} results · missing {len(data.get('missing') or [])} · "
              f"minute-left {h.get('x-ratelimit-remaining')} · day-left {h.get('x-quota-remaining')} · month-left {h.get('x-quota-month-remaining')}", flush=True)
        if bi < len(batches) - 1:
            time.sleep(2.2)

    # 3) 메타: 질문별 업종·원문 URL 부착
    by_slug = {q["slug"]: q for q in want}
    out_questions = []
    for q in want:
        r = results.get(q["slug"])
        if not r:
            continue
        r["category_key"] = q["category_key"]
        r["category_name"] = q["category_name"]
        r["question_url"] = q["question_url"]
        out_questions.append(r)

    n_resp = sum(len(q["responses"]) for q in out_questions)
    n_ok = sum(1 for q in out_questions for x in q["responses"] if x["status"] == "ok" and x["response_text"].strip())
    out = {
        "meta": {
            "title": "소개글 가위질 — AI 답변 원문 스냅샷",
            "source": "GenRank.com",
            "source_url": "https://www.genrank.com",
            "api": "GET /questions/results?slugs=…&language=ko (25개씩 6회) · GET /runs?language=ko&weeks=3",
            "language": "ko",
            "week_start": latest_week,
            "methodology_version": ((runs.get("meta") or {}).get("methodology_version")
                                    or next((r.get("methodology_version") for r in results.values() if r.get("methodology_version")), None)
                                    or snap["meta"].get("methodology_version")),
            "week_start_snapshot": snap["meta"]["week_start"],
            "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "fetched_at_kst": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M"),
            "question_count": len(out_questions),
            "response_count": n_resp,
            "ok_response_count": n_ok,
            "missing": missing,
            "quota_note": "/questions/results 는 반환한 질문 수만큼 하루 한도(1,000건)에서 차감 — 이 수집은 질문 128개 = 128건.",
        },
        "questions": out_questions,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {OUT} ({os.path.getsize(OUT) / 1024:.0f} KB) · questions {len(out_questions)} · responses {n_resp} · ok {n_ok} · missing {len(missing)}")


if __name__ == "__main__":
    main()
