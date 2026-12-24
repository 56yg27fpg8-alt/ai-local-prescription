#!/usr/bin/env python3
"""「소개글 가위질」 v10 3단 처방 엔진 자동 검증 — 실제 업종 소개글 30건.

확인 항목 (전부 0건이어야 통과):
  · 깨진 조사·문장: 고아 조사 토큰, 문장 끝 수식어, 이중 구두점, 앞 공백
  · 사실 삭제: 엔진이 보존으로 잡은 사실이 완성 소개글에서 사라진 경우
  · 허위 문구 추가: 완성 소개글에 입력에 없던 토큰이 생긴 경우
  · 숫자·단위 삭제: 삭제 구간에 숫자가 들어간 경우

실행:
    python scripts/test_v10_engine.py
    python scripts/test_v10_engine.py --out /workspace/downloads/genrank_demo/v10_engine_test_report.json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import v9_engine as E  # noqa: E402

CASES = os.path.join(ROOT, "data", "v10_cases.json")

ORPHAN_RE = re.compile(r"(?:^|\s)(?:의|은|는|이|가|을|를|과|와|도|만|로|으로|에|에서|까지|부터|처럼|보다|이다|입니다|이에요|예요)(?=\s|[.,!?]|$)")
LEAD_PARTICLE_RE = re.compile(r"^[의은는이가을를과와도만로으로에에서까지부터처럼보다]\s")
DOUBLE_PUNCT_RE = re.compile(r"[,.!?·]{2,}")
SPACE_PUNCT_RE = re.compile(r"\s+[,.!?]")
DOUBLE_SPACE_RE = re.compile(r"[ \t]{2,}")
TOKEN_RE = re.compile(r"[가-힣A-Za-z0-9]+")


def tokens(s: str) -> set[str]:
    return set(TOKEN_RE.findall(s))


def check_case(c: dict) -> dict:
    r = E.analyze(c["text"])
    comp = r["completed"]
    issues = []
    # 기대값
    for p in c.get("preserve", []):
        if p not in comp:
            issues.append(f"사실 삭제: '{p}' 가 완성 문장에 없음")
    del_labels = [d["text"] for d in r["deleted"]]
    for d in c.get("deleted", []):
        if d not in del_labels:
            issues.append(f"삭제 기대: '{d}' 가 삭제되지 않음 (실제 {del_labels})")
    flag_texts = [f["text"] for f in r["flagged"]]
    for f in c.get("flagged", []):
        if not any(f in x for x in flag_texts):
            issues.append(f"확인 권장 기대: '{f}' 가 표시되지 않음 (실제 {flag_texts})")
    present = [k for k in E.SLOT_ORDER if r["slots"][k]["present"]]
    for k in c.get("present", []):
        if k not in present:
            issues.append(f"슬롯 감지: '{k}' 가 있는데 없다고 판정")
    for k in c.get("missing", []):
        if k in present:
            issues.append(f"슬롯 감지: '{k}' 가 빈칸인데 있다고 판정 ({r['slots'][k]['evidence']})")
    # 구조 무결성
    for d in c.get("deleted", []):
        if not any(x == d for x in del_labels):
            continue
    for d in r["deleted"]:
        if re.search(r"\d", d["text"]):
            issues.append(f"숫자 삭제: '{d['text']}'")
    # 보존 사실 전부 남아 있는가
    for p in r["preserved"]:
        probe = p["text"][:20] if p["text"].endswith("…") else p["text"]
        if probe and probe not in comp:
            issues.append(f"보존 사실 누락: '{p['text']}' ({p['label']})")
    # 허위 추가: 완성 문장 토큰 ⊆ 입력 토큰 (단, 빈칸 값은 넣지 않았으므로 그대로)
    extra = tokens(comp) - tokens(c["text"])
    if extra:
        issues.append(f"허위 문구 추가: {sorted(extra)}")
    # 깨진 조사·구두점
    if ORPHAN_RE.search(comp):
        issues.append(f"고아 조사: {ORPHAN_RE.search(comp).group(0)!r}")
    if LEAD_PARTICLE_RE.search(comp):
        issues.append("문장이 조사로 시작")
    if DOUBLE_PUNCT_RE.search(comp):
        issues.append("이중 구두점")
    if SPACE_PUNCT_RE.search(comp):
        issues.append("구두점 앞 공백")
    if DOUBLE_SPACE_RE.search(comp):
        issues.append("이중 공백")
    if re.search(r"(?:한|하는|적인|스러운|다운|최고의|최상의)\s*[.!?]", comp):
        issues.append("문장 끝 수식어")
    # v10 회귀: v9이 만들어내던 깨진 문장 조각이 다시 나오면 실패
    BROKEN_FRAGMENTS = [
        "친절한 직원과 맛.", "케어로 마음을", "미용사가 미용을 합니다", "청소를 약속드립니다",
        "보정으로 결과를", "마음으로 모시겠습니다", "서비스로 보답하겠습니다",
        "원두를 사용하며 주차", "강사진과 체계적인 커리큘럼", "서비스로 만족드립니다", "컷과 분위기.",
    ]
    for frag in BROKEN_FRAGMENTS:
        # 입력 원문에 이미 있던 표현은 깨진 것이 아니다 — 삭제 후 새로 생긴 조각만 잡는다.
        if frag in comp and frag not in c["text"]:
            issues.append(f"깨진 문장 조각: '{frag}'")
            break
    # v10 회귀: 관형 수식어는 자동 삭제하지 않는다(직접 다듬기 권장으로만 표시)
    for bad in ("최고의", "최상의", "프리미엄", "완벽한", "압도적인", "최선을 다하는", "정성을 다하는", "최고급"):
        if bad in c["text"] and bad not in comp and bad != "최고급":
            issues.append(f"관형 수식어 자동 삭제됨: '{bad}'")
    return {
        "id": c["id"], "industry": c["industry"], "input": c["text"], "completed": comp,
        "deleted": [d["text"] for d in r["deleted"]],
        "flagged": [f["text"] for f in r["flagged"]],
        "preserved": [p["text"] for p in r["preserved"]],
        "slots": {k: r["slots"][k]["present"] for k in E.SLOT_ORDER},
        "issues": issues,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "v10_engine_test_report.json"))
    ap.add_argument("--js", default="", help="Playwright 로 받은 JS 엔진 결과 JSON (완성 문장 대조용)")
    args = ap.parse_args()
    with open(CASES, encoding="utf-8") as fh:
        cases = json.load(fh)["cases"]
    rows = [check_case(c) for c in cases]
    n_issue = sum(len(r["issues"]) for r in rows)
    totals = {
        "cases": len(rows),
        "passed": sum(1 for r in rows if not r["issues"]),
        "broken_particles": 0, "facts_deleted": 0, "hallucinated_additions": 0, "digits_deleted": 0,
    }
    for r in rows:
        for x in r["issues"]:
            if "고아 조사" in x or "조사로 시작" in x or "구두점" in x or "이중 공백" in x or "문장 끝 수식어" in x:
                totals["broken_particles"] += 1
            elif "사실 삭제" in x or "보존 사실 누락" in x:
                totals["facts_deleted"] += 1
            elif "허위 문구" in x:
                totals["hallucinated_additions"] += 1
            elif "숫자 삭제" in x:
                totals["digits_deleted"] += 1
    js_match = None
    if args.js and os.path.exists(args.js):
        with open(args.js, encoding="utf-8") as fh:
            js = json.load(fh)
        js_by = {x["id"]: x for x in js}
        mism = []
        for r in rows:
            j = js_by.get(r["id"])
            if not j:
                mism.append(f"{r['id']}: JS 결과 없음")
            elif j["completed"] != r["completed"]:
                mism.append(f"{r['id']}: PY={r['completed']!r} JS={j['completed']!r}")
            elif j.get("issues"):
                mism.append(f"{r['id']}: JS issues {j['issues']}")
        js_match = {"compared": len(rows), "mismatches": mism}
    report = {"engine": "v10 3단 처방(보존·삭제 보류·보완)", "totals": totals, "issue_count": n_issue,
              "js_match": js_match, "rows": rows}
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(f"cases {totals['cases']} · passed {totals['passed']} · issues {n_issue}")
    for k in ("broken_particles", "facts_deleted", "hallucinated_additions", "digits_deleted"):
        print(f"  {k}: {totals[k]}")
    if js_match is not None:
        print(f"  js_match: compared {js_match['compared']} · mismatches {len(js_match['mismatches'])}")
        for m in js_match["mismatches"][:10]:
            print("   !", m)
    for r in rows:
        if r["issues"]:
            print("FAIL", r["id"], r["issues"])
    print(f"report → {args.out}")
    if n_issue or (js_match and js_match["mismatches"]):
        sys.exit(1)


if __name__ == "__main__":
    main()
