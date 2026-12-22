#!/usr/bin/env python3
"""GenRank.com 새 측정 주 감지 — GET /runs?language=ko&weeks=2.

`data/genrank_snapshot.json` · `data/answers_snapshot.json` 의 측정 주와
GenRank.com 의 최신 완료 주(`/runs`)를 비교합니다.

- 새 측정 주가 있으면(new_week=true) → `scripts/fetch_answers.py` · `export_snapshot.py` ·
  `analyze_bio.py` · `build_index.py` · `build_category_pages.py` 를 다시 돌려
  응답을 저장하고 화면을 갱신합니다. GitHub Actions `.github/workflows/weekly-refresh.yml`
  이 매주 일요일 00:20 KST + `workflow_dispatch` 로 이 스크립트를 실행합니다.
- 키는 환경변수 GENRANK_API_KEY 로만 읽습니다(저장소·화면에 쓰지 않음).

실행:
    GENRANK_API_KEY="$GENRANK_API_KEY" python scripts/check_new_week.py
    python scripts/check_new_week.py --github-output    # $GITHUB_OUTPUT 에 new_week=…, week=… 기록
종료 코드: 0 = 확인 성공(새 주 여부와 무관) · 1 = 키 없음/API 오류
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
API = os.environ.get("GENRANK_API_BASE", "https://www.genrank.com/api/v2")


def snapshot_week(name: str) -> str | None:
    p = os.path.join(ROOT, "data", name)
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return (json.load(f).get("meta") or {}).get("week_start")
    except Exception:
        return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int, default=2)
    ap.add_argument("--github-output", action="store_true")
    args = ap.parse_args()

    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        print("GENRANK_API_KEY 가 비어 있습니다.", file=sys.stderr)
        sys.exit(1)

    url = f"{API}/runs?{urllib.parse.urlencode({'language': 'ko', 'scope': 'national', 'weeks': args.weeks})}"
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {key}", "Accept": "application/json",
        "User-Agent": "genrank-0396-weekly-check/7.0",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except (urllib.error.HTTPError, urllib.error.URLError) as e:
        print(f"/runs 호출 실패: {e}", file=sys.stderr)
        sys.exit(1)

    runs = data.get("runs") or []
    completed = [r for r in runs if r.get("status") == "completed"]
    latest = completed[0]["week_start"] if completed else None

    snap_week = snapshot_week("genrank_snapshot.json") or snapshot_week("prescriptions.json")
    ans_week = snapshot_week("answers_snapshot.json")
    new_week = bool(latest and ((snap_week and latest > snap_week) or (ans_week and latest > ans_week)))

    out = {
        "source": "GenRank.com",
        "api_route": f"GET /runs?language=ko&weeks={args.weeks}",
        "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "latest_completed": latest,
        "snapshot_week": snap_week,
        "answers_snapshot_week": ans_week,
        "new_week": new_week,
        "runs": [{"week_start": r.get("week_start"), "status": r.get("status"),
                  "questions_completed": r.get("questions_completed")} for r in runs],
        "methodology_version": (data.get("meta") or {}).get("methodology_version"),
    }
    print(json.dumps(out, ensure_ascii=False))

    if args.github_output:
        path = os.environ.get("GITHUB_OUTPUT")
        if path:
            with open(path, "a", encoding="utf-8") as f:
                f.write(f"new_week={'true' if new_week else 'false'}\n")
                f.write(f"week={latest or ''}\n")


if __name__ == "__main__":
    main()
